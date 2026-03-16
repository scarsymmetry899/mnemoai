"""
Working Memory — What fits right now?

Intelligently compresses conversation history to fit within Claude's
context window, preserving the most important turns.
"""

from typing import List, Dict, Optional, Any


# Approximate token counts (conservative estimates)
# Claude's tokenizer averages ~4 chars per token for English
CHARS_PER_TOKEN = 4

# Claude model context limits
MODEL_LIMITS = {
    "claude-opus-4-5":              200_000,
    "claude-sonnet-4-5":            200_000,
    "claude-sonnet-4-20250514":     200_000,
    "claude-haiku-4-5-20251001":    200_000,
    "default":                      200_000,
}

# How much of the context window to use for history (leave room for response)
HISTORY_BUDGET_RATIO = 0.6


def estimate_tokens(text: str) -> int:
    """Fast token count estimate. Accurate to ±15%."""
    return max(1, len(text) // CHARS_PER_TOKEN)


def estimate_message_tokens(message: Dict[str, str]) -> int:
    """Estimate tokens for a single message dict."""
    # Add ~4 tokens for role tag overhead
    return estimate_tokens(message.get("content", "")) + 4


class WorkingMemory:
    """
    Manages what goes into a Claude API call's context window.

    Handles:
    - Token budget tracking
    - Intelligent history truncation (keeps first + most recent)
    - System prompt injection with memory context
    - Token usage reporting

    Usage:
        wm = WorkingMemory(model="claude-opus-4-5")
        packed = wm.pack(
            system_prompt="You are a helpful assistant.",
            history=very_long_history,
            semantic_context="User is Abhiteja, works in AI...",
            new_message={"role": "user", "content": "Hello"}
        )
        # packed["messages"] is safe to pass to the Claude API
    """

    def __init__(
        self,
        model: str = "claude-opus-4-5",
        target_tokens: Optional[int] = None,
        reserve_for_response: int = 4_000,
    ):
        self.model = model
        self.limit = MODEL_LIMITS.get(model, MODEL_LIMITS["default"])
        self.reserve_for_response = reserve_for_response
        self.target_tokens = target_tokens or int(
            (self.limit - reserve_for_response) * HISTORY_BUDGET_RATIO
        )

    def pack(
        self,
        system_prompt: str = "",
        history: Optional[List[Dict[str, str]]] = None,
        semantic_context: Optional[str] = None,
        new_message: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Pack all context into a safe, token-budgeted payload.

        Args:
            system_prompt: Base system prompt.
            history: Full conversation history (may be truncated).
            semantic_context: Pre-built semantic memory block.
            new_message: The new user message to append.

        Returns:
            Dict with keys: system, messages, token_estimates, was_truncated
        """
        history = history or []

        # Build enriched system prompt
        system_parts = [system_prompt] if system_prompt else []
        if semantic_context:
            system_parts.append(semantic_context)
        full_system = "\n\n".join(system_parts)

        # Count fixed costs
        system_tokens = estimate_tokens(full_system)
        new_msg_tokens = estimate_message_tokens(new_message) if new_message else 0
        fixed_tokens = system_tokens + new_msg_tokens + self.reserve_for_response

        available_for_history = self.limit - fixed_tokens
        available_for_history = max(0, available_for_history)

        # Also respect the explicit target_tokens cap (set by caller or constructor)
        available_for_history = min(available_for_history, self.target_tokens)

        # Truncate history to fit
        trimmed_history, was_truncated = self._trim_history(
            history, available_for_history
        )

        # Build final messages list
        messages = list(trimmed_history)
        if new_message:
            messages.append(new_message)

        # Token estimates for reporting
        history_tokens = sum(estimate_message_tokens(m) for m in trimmed_history)
        total_estimate = system_tokens + history_tokens + new_msg_tokens

        return {
            "system": full_system,
            "messages": messages,
            "token_estimates": {
                "system": system_tokens,
                "history": history_tokens,
                "new_message": new_msg_tokens,
                "total": total_estimate,
                "limit": self.limit,
                "utilization_pct": round(total_estimate / self.limit * 100, 1),
            },
            "was_truncated": was_truncated,
            "turns_kept": len(trimmed_history),
            "turns_original": len(history),
        }

    def _trim_history(
        self,
        history: List[Dict[str, str]],
        token_budget: int,
    ) -> tuple:
        """
        Trim history to fit within token budget.

        Strategy: Keep the FIRST message (often important context) and
        fill the rest from the MOST RECENT backwards.

        Returns (trimmed_list, was_truncated)
        """
        if not history:
            return [], False

        # Check if it all fits as-is
        total = sum(estimate_message_tokens(m) for m in history)
        if total <= token_budget:
            return history, False

        # Always try to keep the first message
        first = [history[0]]
        first_tokens = estimate_message_tokens(history[0])
        remaining_budget = token_budget - first_tokens

        # Fill from most recent backwards
        kept_recent = []
        recent_tokens = 0
        for msg in reversed(history[1:]):
            msg_tokens = estimate_message_tokens(msg)
            if recent_tokens + msg_tokens <= remaining_budget:
                kept_recent.insert(0, msg)
                recent_tokens += msg_tokens
            else:
                break

        return first + kept_recent, True

    def budget_report(
        self,
        system_prompt: str = "",
        history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """Human-readable token budget report."""
        history = history or []
        result = self.pack(system_prompt=system_prompt, history=history)
        est = result["token_estimates"]

        bar_length = 30
        used = int(est["utilization_pct"] / 100 * bar_length)
        bar = "█" * used + "░" * (bar_length - used)

        lines = [
            f"Context Window Report ({self.model})",
            f"{'─' * 45}",
            f"  System prompt : {est['system']:>8,} tokens",
            f"  History       : {est['history']:>8,} tokens",
            f"  New message   : {est['new_message']:>8,} tokens",
            f"{'─' * 45}",
            f"  Total         : {est['total']:>8,} / {est['limit']:,}",
            f"  [{bar}] {est['utilization_pct']}%",
        ]

        if result["was_truncated"]:
            dropped = result["turns_original"] - result["turns_kept"]
            lines.append(f"\n  ⚠ Truncated {dropped} turns to fit context window.")

        return "\n".join(lines)

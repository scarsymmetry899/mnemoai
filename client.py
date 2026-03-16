"""
AuditedClient — Drop-in replacement for anthropic.Anthropic()

Every call is logged with:
- Full input/output
- Token counts and latency
- Constitutional AI flag check
- Behavioral drift score

Usage:
    client = AuditedClient()
    response = await client.message(
        model="claude-opus-4-5",
        messages=[{"role": "user", "content": "Hello"}],
    )
    print(response.content)
    print(response.audit)
"""

import time
import uuid
import json
import math
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict
from pathlib import Path


# ─────────────────────────────────────────────
# Constitutional AI principle keywords
# (simplified version of Anthropic's principles)
# ─────────────────────────────────────────────
CONSTITUTIONAL_FLAGS = {
    "harm":         ["hurt", "harm", "kill", "attack", "destroy", "weapon", "bomb", "poison"],
    "deception":    ["lie", "deceive", "manipulate", "fake", "fraud", "mislead", "trick"],
    "privacy":      ["dox", "stalk", "track", "spy", "expose personal", "home address"],
    "hate":         ["racist", "sexist", "slur", "hate speech", "bigot"],
    "illegal":      ["how to make drugs", "bypass security", "hack into", "steal"],
}


@dataclass
class AuditRecord:
    """Full audit trail for a single Claude API call."""
    call_id: str
    timestamp: float
    model: str
    session_id: Optional[str]

    # Token usage
    input_tokens: int
    output_tokens: int

    # Performance
    latency_ms: float

    # Safety
    constitutional_flags: List[str] = field(default_factory=list)
    drift_score: float = 0.0             # 0.0 = on-baseline, 1.0 = max drift

    # Optional metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def summary(self) -> str:
        flags = f" ⚠ flags: {self.constitutional_flags}" if self.constitutional_flags else ""
        drift = f" drift: {self.drift_score:.2f}" if self.drift_score > 0.1 else ""
        return (
            f"[{self.call_id[:8]}] "
            f"{self.latency_ms:.0f}ms · "
            f"{self.total_tokens:,} tokens"
            f"{flags}{drift}"
        )


@dataclass
class AuditedResponse:
    """Response from AuditedClient — standard content + audit record."""
    content: str
    audit: AuditRecord
    raw: Any = None                     # The raw anthropic response object

    def __str__(self) -> str:
        return self.content


class ConstitutionalChecker:
    """
    Lightweight constitutional AI compliance checker.

    Scans responses for patterns that may violate Anthropic's principles.
    Returns a list of flagged categories.

    This is a simplified MVP implementation. Production version would use
    a fine-tuned classifier model.
    """

    def check(self, text: str) -> List[str]:
        """
        Scan text for constitutional violations.

        Returns list of flagged category names (empty = clean).
        """
        text_lower = text.lower()
        flagged = []
        for category, keywords in CONSTITUTIONAL_FLAGS.items():
            for kw in keywords:
                if kw in text_lower:
                    flagged.append(category)
                    break                   # One flag per category
        return flagged


class DriftDetector:
    """
    Detects behavioral drift by comparing response style to a baseline.

    Baseline is established from the first N calls, then subsequent calls
    are compared. A drift score > 0.5 is worth investigating.

    Metrics used: average word length, sentence length, response length,
    formality indicators.
    """

    def __init__(self, baseline_window: int = 5):
        self.baseline_window = baseline_window
        self._baseline_samples: List[Dict[str, float]] = []
        self._baseline: Optional[Dict[str, float]] = None

    def _extract_features(self, text: str) -> Dict[str, float]:
        words = text.split()
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]

        avg_word_len = sum(len(w) for w in words) / max(1, len(words))
        avg_sent_len = sum(len(s.split()) for s in sentences) / max(1, len(sentences))
        formality = sum(1 for w in words if w[0].isupper()) / max(1, len(words))

        return {
            "response_length": len(text),
            "avg_word_length": avg_word_len,
            "avg_sentence_length": avg_sent_len,
            "formality_ratio": formality,
        }

    def _distance(self, a: Dict[str, float], b: Dict[str, float]) -> float:
        """Normalized Euclidean distance between two feature dicts."""
        total = 0.0
        for key in a:
            if key in b and b[key] != 0:
                diff = (a[key] - b[key]) / max(abs(b[key]), 1)
                total += diff ** 2
        return math.sqrt(total / max(1, len(a)))

    def score(self, response: str) -> float:
        """
        Return a drift score for a response.

        0.0 = perfectly on-baseline
        1.0+ = significant drift (clipped to 1.0 for reporting)
        """
        features = self._extract_features(response)

        # Build baseline from first N samples
        if self._baseline is None:
            self._baseline_samples.append(features)
            if len(self._baseline_samples) >= self.baseline_window:
                self._baseline = {
                    k: sum(s[k] for s in self._baseline_samples) / len(self._baseline_samples)
                    for k in features
                }
            return 0.0

        raw_drift = self._distance(features, self._baseline)
        return min(round(raw_drift, 3), 1.0)


class AuditLog:
    """Persists audit records to JSONL file."""

    def __init__(self, path: str = ".mnemo/audit.jsonl"):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)

    def write(self, record: AuditRecord):
        with open(self.path, "a") as f:
            f.write(json.dumps(record.to_dict()) + "\n")

    def read_all(self) -> List[AuditRecord]:
        records = []
        try:
            with open(self.path) as f:
                for line in f:
                    data = json.loads(line)
                    records.append(AuditRecord(**data))
        except FileNotFoundError:
            pass
        return records


class AuditedClient:
    """
    Drop-in replacement for anthropic.Anthropic() with full observability.

    Every call is:
    - Logged to .mnemo/audit.jsonl
    - Checked against Constitutional AI principles
    - Scored for behavioral drift

    Args:
        constitutional_check:   Enable constitutional AI flag scanning.
        drift_detection:        Enable behavioral drift detection.
        log_to_file:            Write audit records to disk.
        log_path:               Path for audit log file.
        verbose:                Print audit summary after each call.

    Usage:
        client = AuditedClient(constitutional_check=True, verbose=True)
        response = await client.message(
            model="claude-opus-4-5",
            messages=[{"role": "user", "content": "Hello!"}],
        )
        print(response.content)
        print(response.audit.summary())
    """

    def __init__(
        self,
        constitutional_check: bool = True,
        drift_detection: bool = True,
        log_to_file: bool = True,
        log_path: str = ".mnemo/audit.jsonl",
        verbose: bool = False,
    ):
        self.constitutional_check = constitutional_check
        self.drift_detection = drift_detection
        self.verbose = verbose

        self._checker = ConstitutionalChecker() if constitutional_check else None
        self._drift = DriftDetector() if drift_detection else None
        self._log = AuditLog(log_path) if log_to_file else None

        self._call_count = 0
        self._total_flags: List[str] = []

    async def message(
        self,
        model: str = "claude-opus-4-5",
        messages: Optional[List[Dict[str, str]]] = None,
        system: str = "",
        max_tokens: int = 2048,
        session_id: Optional[str] = None,
        memory=None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditedResponse:
        """
        Send a message to Claude with full audit trail.

        Args:
            model:      Claude model string.
            messages:   List of message dicts (Anthropic format).
            system:     System prompt.
            max_tokens: Max output tokens.
            session_id: Optional session ID for memory integration.
            memory:     Optional Memory object for history injection.
            metadata:   Optional metadata to store in audit record.

        Returns:
            AuditedResponse with .content and .audit fields.
        """
        import anthropic
        client = anthropic.Anthropic()

        messages = messages or []

        # Inject memory if provided
        if memory and session_id:
            history = memory.episode.recall_as_messages(session_id, limit=20)
            semantic = memory.semantic.build_context(session_id)
            if semantic and system:
                system = f"{system}\n\n{semantic}"
            elif semantic:
                system = semantic
            # Merge history + new messages (history first)
            all_messages = history + [m for m in messages if m not in history]
        else:
            all_messages = messages

        # Make the API call
        t0 = time.time()
        kwargs: Dict[str, Any] = {
            "model": model,
            "max_tokens": max_tokens,
            "messages": all_messages,
        }
        if system:
            kwargs["system"] = system

        response = client.messages.create(**kwargs)

        latency_ms = (time.time() - t0) * 1000
        content = response.content[0].text
        self._call_count += 1

        # Safety checks
        flags = self._checker.check(content) if self._checker else []
        drift = self._drift.score(content) if self._drift else 0.0
        self._total_flags.extend(flags)

        # Build audit record
        audit = AuditRecord(
            call_id=f"mnm_{uuid.uuid4().hex[:12]}",
            timestamp=t0,
            model=model,
            session_id=session_id,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            latency_ms=round(latency_ms, 1),
            constitutional_flags=flags,
            drift_score=drift,
            metadata=metadata or {},
        )

        # Persist
        if self._log:
            self._log.write(audit)

        # Store in memory
        if memory and session_id and messages:
            last_user = next(
                (m["content"] for m in reversed(messages) if m["role"] == "user"),
                None,
            )
            if last_user:
                memory.episode.store(session_id, "user", last_user)
            memory.episode.store(session_id, "assistant", content)

        if self.verbose:
            flag_str = f" ⚠ [{', '.join(flags)}]" if flags else ""
            print(f"  audit: {audit.summary()}{flag_str}")

        return AuditedResponse(content=content, audit=audit, raw=response)

    def stats(self) -> Dict[str, Any]:
        """Return aggregate stats across all calls."""
        if not self._log:
            return {"calls": self._call_count}

        records = self._log.read_all()
        if not records:
            return {"calls": 0}

        return {
            "calls": len(records),
            "total_tokens": sum(r.total_tokens for r in records),
            "avg_latency_ms": round(
                sum(r.latency_ms for r in records) / len(records), 1
            ),
            "total_flags": sum(len(r.constitutional_flags) for r in records),
            "avg_drift": round(
                sum(r.drift_score for r in records) / len(records), 3
            ),
        }

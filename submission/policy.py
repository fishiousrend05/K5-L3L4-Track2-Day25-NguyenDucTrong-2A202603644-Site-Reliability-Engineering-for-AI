"""Gateway reliability policy — THIS is the file you edit (Parts B and C).

The frozen gateway (vlab/gateway.py) imports this module and calls the hooks
below on every request. The starter version runs, but it is naive on purpose:
no retry, no circuit breaker, no per-tenant limit, no load shedding. Measure
it first (`make baseline`, `make chaos`), then improve one hook at a time and
measure again. Keep every change you can justify with a number.

Rules: standard library only; do not import from vlab/; keep hook signatures.
"""
from __future__ import annotations

import random
import threading
import time

# --------------------------------------------------------------------------
# Tunables. The lab reads these; justify each value in REPORT.md.
# --------------------------------------------------------------------------
CONFIG = {
    "primary_model": "main-large",
    "fallback_model": None,          # e.g. "fallback-small"; None = no fallback
    "max_attempts": 1,               # total tries per model (1 = no retry)
    "request_timeout_s": 10.0,       # per provider call
    "max_inflight": 1000,            # gateway concurrency cap (C)
    "tenant_rate_per_s": 1000.0,     # token-bucket refill per tenant, requests/s (C)
    "tenant_burst": 1000,            # token-bucket capacity per tenant (C)
    "breaker_failure_threshold": 5,  # consecutive failures that open the breaker (B)
    "breaker_reset_s": 2.0,          # how long the breaker stays open (B)
}


# --------------------------------------------------------------------------
# B1 · Retry with backoff
# --------------------------------------------------------------------------
def backoff_delay(attempt: int, retry_after_s: float | None, rng: random.Random) -> float:
    """Seconds to wait before retry number `attempt` (1 = first retry).

    `retry_after_s` is the provider's `retry-after` header when it sent a 429,
    else None. TODO: exponential backoff with full jitter, honour retry-after,
    and cap the delay so a retry never blows the TTFT SLO on its own.
    """
    return 0.0


def is_retryable(status: int) -> bool:
    """Which provider statuses are worth retrying? TODO: decide and justify."""
    return False


# --------------------------------------------------------------------------
# B2 · Circuit breaker (one instance per model)
# --------------------------------------------------------------------------
class CircuitBreaker:
    """Thread-safe Closed -> Open -> Half-open breaker with a single probe."""

    def __init__(self, failure_threshold: int, reset_s: float):
        self.failure_threshold = max(1, int(failure_threshold))
        self.reset_s = max(0.0, float(reset_s))
        self.state = "closed"
        self._failures = 0
        self._opened_at = 0.0
        self._lock = threading.Lock()

    def allow(self) -> bool:
        """Allow calls when closed; after reset, admit exactly one probe."""
        with self._lock:
            if self.state == "closed":
                return True
            if self.state == "open":
                if time.monotonic() - self._opened_at < self.reset_s:
                    return False
                self.state = "half-open"
                return True
            # A probe is already in flight; do not admit another request.
            return False

    def record(self, success: bool) -> None:
        """Record an allowed call and transition the breaker if necessary."""
        with self._lock:
            if self.state == "open":
                # Ignore results from calls admitted before the breaker opened.
                return
            if self.state == "half-open":
                if success:
                    self.state = "closed"
                    self._failures = 0
                    self._opened_at = 0.0
                else:
                    self.state = "open"
                    self._opened_at = time.monotonic()
                return

            if success:
                self._failures = 0
            else:
                self._failures += 1
                if self._failures >= self.failure_threshold:
                    self.state = "open"
                    self._opened_at = time.monotonic()


# --------------------------------------------------------------------------
# C1 · Per-tenant token bucket
# --------------------------------------------------------------------------
class TokenBucket:
    """Thread-safe in-memory token bucket; one instance per tenant."""

    def __init__(self, rate_per_s: float, burst: int):
        self.rate_per_s = max(0.0, float(rate_per_s))
        self.burst = max(0.0, float(burst))
        self.tokens = self.burst
        self._updated_at = time.monotonic()
        self.lock = threading.Lock()

    def allow(self) -> bool:
        """Refill from monotonic elapsed time and atomically consume one token."""
        with self.lock:
            current = time.monotonic()
            elapsed = max(0.0, current - self._updated_at)
            self.tokens = min(self.burst, self.tokens + elapsed * self.rate_per_s)
            self._updated_at = current
            if self.tokens < 1.0:
                return False
            self.tokens -= 1.0
            return True


# --------------------------------------------------------------------------
# C2 · Admission control / load shedding
# --------------------------------------------------------------------------
def should_shed(inflight: int, recent_p95_ttft_ms: float | None) -> bool:
    """Reject before admission at the concurrency cap or near the TTFT SLO.

    650ms leaves 150ms of headroom below the 800ms SLO for provider and
    scheduling variability. None means there is not enough latency history.
    """
    if int(inflight) >= int(CONFIG["max_inflight"]):
        return True
    if recent_p95_ttft_ms is not None:
        try:
            return float(recent_p95_ttft_ms) >= 650.0
        except (TypeError, ValueError, OverflowError):
            return False
    return False


def now() -> float:
    return time.monotonic()

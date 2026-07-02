"""Simulate an agent building an app against a backend, and count the tokens.

The two dominant token sinks, per the MCPMark-style comparison, are:

1. Discovery overhead - fat docs dumps and piecemeal state reads.
2. Error retry loops - each retry re-sends the *entire growing conversation
   history*, so a wrong guess does not cost one error message, it costs the whole
   transcript again. This is where the gap between backends explodes.

The simulator charges history re-sends explicitly so you can see the compounding.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Turn:
    label: str
    new_tokens: int          # fresh content produced this turn
    resend_history: bool     # does this turn re-send the whole transcript so far?


@dataclass
class RunResult:
    backend: str
    total_tokens: int
    turns: int
    error_turns: int
    breakdown: list[tuple[str, int]] = field(default_factory=list)


# A DocuRAG-style build touches auth, storage, a table, vectors, and an edge
# function. Each phase needs some docs, some state, and some code.
BUILD_PHASES = ["auth", "storage", "documents-table", "vector-index", "edge-function"]
CODE_TOKENS_PER_PHASE = 600


def simulate(backend, max_error_retries: int) -> RunResult:
    """Run one build. Returns total tokens including history re-sends."""
    turns: list[Turn] = []

    # Session start (skills metadata for the structured backend; nothing here for
    # the dump-everything backend, which has no progressive-disclosure layer).
    if hasattr(backend, "session_start"):
        turns.append(Turn("session-start (skill metadata)", backend.session_start(), False))

    # Initial discovery + build across phases.
    turns.append(Turn("inspect backend state", backend.read_state().tokens, False))
    for phase in BUILD_PHASES:
        docs = backend.read_docs(phase).tokens
        turns.append(Turn(f"docs: {phase}", docs, False))
        turns.append(Turn(f"write code: {phase}", CODE_TOKENS_PER_PHASE, False))

    # The auth/edge-function integration hits an error. The agent retries until
    # it sees the real cause. Every retry re-sends the whole transcript so far.
    error_turns = 0
    for attempt in range(max_error_retries):
        res = backend.error()
        error_turns += 1
        turns.append(Turn(f"error attempt {attempt + 1}", res.tokens, resend_history=True))
        if res.fixed_root_cause:
            break  # structured error revealed the cause; loop ends immediately

    # Tally, charging history re-sends.
    running = 0
    total = 0
    breakdown: list[tuple[str, int]] = []
    for t in turns:
        cost = t.new_tokens + (running if t.resend_history else 0)
        total += cost
        running += t.new_tokens
        breakdown.append((t.label, cost))

    return RunResult(
        backend=backend.name,
        total_tokens=total,
        turns=len(turns),
        error_turns=error_turns,
        breakdown=breakdown,
    )

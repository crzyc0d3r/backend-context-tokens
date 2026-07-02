"""Two backend context strategies an agent can talk to.

The point is not to model a real database. It is to model how many tokens an
agent burns depending on how the backend *exposes information to it*:

    DumpEverythingBackend
        - every docs lookup returns the full domain metadata (5-10x bloat)
        - no single "what does my backend look like?" call, so state must be
          reassembled from several partial reads
        - errors come back as raw strings with no structured cause, which sends
          the agent into a retry loop

    StructuredBackend
        - skills expose knowledge with progressive disclosure: only ~100-token
          metadata loads up front; full content loads only when a task needs it
        - one metadata() call returns the whole backend topology in a compact,
          structured form
        - errors are structured (code + cause + hint), so the agent fixes the
          real problem instead of guessing

Token counts are illustrative constants chosen to reflect the qualitative gaps
described by the MCPMark-style comparison, not measurements of any product.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ToolResult:
    tokens: int
    fixed_root_cause: bool  # did the response reveal the true cause of an error?


class DumpEverythingBackend:
    """MCP-style backend that dumps full domain metadata and raw errors."""

    name = "dump-everything"

    # A docs lookup returns the whole domain, not just the slice asked for.
    DOCS_FULL_DOMAIN = 4000
    # State must be pieced together from several partial reads.
    PARTIAL_STATE_READ = 700
    STATE_READS_NEEDED = 4
    # Raw error string: no structured cause.
    RAW_ERROR = 500

    def read_docs(self, _topic: str) -> ToolResult:
        return ToolResult(tokens=self.DOCS_FULL_DOMAIN, fixed_root_cause=False)

    def read_state(self) -> ToolResult:
        return ToolResult(
            tokens=self.PARTIAL_STATE_READ * self.STATE_READS_NEEDED,
            fixed_root_cause=False,
        )

    def error(self) -> ToolResult:
        # Raw error never distinguishes platform-level from code-level failures.
        return ToolResult(tokens=self.RAW_ERROR, fixed_root_cause=False)


class StructuredBackend:
    """Skills + progressive disclosure + one structured metadata call."""

    name = "structured"

    SKILL_METADATA = 150     # per skill, loaded at session start
    NUM_SKILLS = 4
    SKILL_FULL_CONTENT = 900  # loaded once, only for the matching task
    METADATA_CALL = 500       # whole backend topology in one call
    STRUCTURED_ERROR = 350    # code + cause + hint

    def __init__(self) -> None:
        self._skill_loaded = False

    def session_start(self) -> int:
        return self.SKILL_METADATA * self.NUM_SKILLS

    def read_docs(self, _topic: str) -> ToolResult:
        # Progressive disclosure: full content loads at most once.
        if self._skill_loaded:
            return ToolResult(tokens=0, fixed_root_cause=False)
        self._skill_loaded = True
        return ToolResult(tokens=self.SKILL_FULL_CONTENT, fixed_root_cause=False)

    def read_state(self) -> ToolResult:
        return ToolResult(tokens=self.METADATA_CALL, fixed_root_cause=False)

    def error(self) -> ToolResult:
        # Structured error names the real cause, so the retry loop ends.
        return ToolResult(tokens=self.STRUCTURED_ERROR, fixed_root_cause=True)

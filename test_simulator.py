"""Checks on the token-budget simulation."""

from backends import DumpEverythingBackend, StructuredBackend
from simulator import simulate


def test_structured_uses_fewer_tokens():
    dump = simulate(DumpEverythingBackend(), max_error_retries=8)
    structured = simulate(StructuredBackend(), max_error_retries=8)
    assert structured.total_tokens < dump.total_tokens


def test_structured_error_stops_retry_loop():
    structured = simulate(StructuredBackend(), max_error_retries=8)
    # A structured error names the cause on the first attempt, so the agent does
    # not burn the full retry budget.
    assert structured.error_turns == 1


def test_dump_backend_exhausts_retries():
    dump = simulate(DumpEverythingBackend(), max_error_retries=8)
    assert dump.error_turns == 8


def test_gap_is_meaningful():
    dump = simulate(DumpEverythingBackend(), max_error_retries=8)
    structured = simulate(StructuredBackend(), max_error_retries=8)
    assert dump.total_tokens / structured.total_tokens >= 2.0


if __name__ == "__main__":
    test_structured_uses_fewer_tokens()
    test_structured_error_stops_retry_loop()
    test_dump_backend_exhausts_retries()
    test_gap_is_meaningful()
    print("all tests passed")

"""Compare token usage of a dump-everything backend vs a structured one.

Run this to reproduce the qualitative finding that a backend engineered for
agents (structured metadata + progressive-disclosure skills + structured errors)
uses a small fraction of the tokens of one that dumps full docs and raw errors,
with most of the gap coming from the error retry loop.
"""

from __future__ import annotations

from backends import DumpEverythingBackend, StructuredBackend
from simulator import simulate


def print_run(res) -> None:
    print(f"\n[{res.backend}] total = {res.total_tokens:,} tokens "
          f"across {res.turns} turns ({res.error_turns} error attempts)")
    for label, cost in res.breakdown:
        print(f"    {label:32s} {cost:>8,}")


def main() -> None:
    # The dump-everything backend keeps guessing because raw errors never reveal
    # the true cause, so it burns the full retry budget. The structured backend
    # gets the cause on the first structured error and stops immediately.
    dump = simulate(DumpEverythingBackend(), max_error_retries=8)
    structured = simulate(StructuredBackend(), max_error_retries=8)

    print("=" * 60)
    print("Backend context engineering: token comparison")
    print("=" * 60)
    print_run(dump)
    print_run(structured)

    ratio = dump.total_tokens / structured.total_tokens
    print("\n" + "=" * 60)
    print(f"Structured backend used {ratio:.1f}x fewer tokens.")
    print("=" * 60)
    print(
        "\nWhere the gap comes from:\n"
        "  - docs: full-domain dumps vs one progressively disclosed skill load\n"
        "  - state: several partial reads vs one structured metadata call\n"
        "  - errors: a raw-error retry loop (each retry re-sends the whole\n"
        "    transcript) vs a single structured error that names the cause."
    )


if __name__ == "__main__":
    main()

# backend-context-tokens

An offline, measurable simulation of **backend context engineering**: why the way
a backend exposes information to an AI agent can change token usage by several
times, and where the difference actually comes from.

## The counterintuitive finding

When a coding agent drives a backend through a tool server, a *smarter* model can
end up spending *more* tokens, not fewer. The reason has nothing to do with the
model. When the backend gives incomplete or unstructured context, a more capable
model does not skip the gap. It spends tokens reasoning about it, runs more
discovery queries, and retries more often. Missing context does not disappear
with a better model; it gets more expensive.

This repo models two backend strategies and counts the tokens an agent burns
building the same app against each.

## The two strategies

**Dump-everything backend** (how most backends behave when an MCP layer is bolted
on after the fact):

- documentation lookups return the whole domain's metadata, 5-10x more than the
  agent asked for;
- there is no single "what does my backend look like?" call, so the agent
  reassembles state from several partial reads;
- errors come back as raw strings with no structured cause, so the agent guesses
  and retries.

**Structured backend** (engineered for agents):

- knowledge lives in *skills* with **progressive disclosure**: only ~100-token
  metadata loads at session start, and full content loads only when a task needs
  it;
- one `metadata()` call returns the whole backend topology in a compact
  structured form;
- errors are structured (code + cause + hint), so the agent fixes the real
  problem instead of looping.

## Where the tokens go (and why the gap explodes)

The biggest sink is the **error retry loop**. Each retry re-sends the entire
growing conversation history, so a wrong guess does not cost one error message,
it costs the whole transcript again. A raw-error backend keeps guessing (the
error never says whether the failure is platform-level or code-level), so it
burns the full retry budget and re-sends history every time. A structured error
names the cause on the first attempt and the loop ends. The simulator charges
history re-sends explicitly so you can watch this compound.

## Code map

| File | Purpose |
|------|---------|
| `backends.py` | `DumpEverythingBackend` and `StructuredBackend` with the per-call token costs of docs, state reads, and errors. |
| `simulator.py` | Runs an agent building a DocuRAG-style app across phases and tallies tokens, charging conversation-history re-sends on each error retry. |
| `demo.py` | Prints a side-by-side breakdown and the overall token ratio. |
| `test_simulator.py` | Asserts the structured backend wins, its error loop stops on the first attempt, and the gap is meaningful. |
| `requirements.txt` | Empty — standard library only. |

## Agent / backend interaction

```mermaid
flowchart TD
    A[Agent] -->|read docs| D{Backend}
    A -->|read state| D
    A -->|hits error| D
    D -->|dump-everything| R1[Full domain dump / partial reads / raw error]
    D -->|structured| R2[Progressive skill / one metadata call / structured error]
    R1 --> L[Retry loop: re-send whole transcript each attempt]
    R2 --> F[Cause known: loop ends on first attempt]
```

## Run it

```bash
python demo.py
python test_simulator.py   # or: pytest
```

## Notes

The token constants are illustrative and chosen to reflect the qualitative gaps
reported in agent-vs-backend comparisons; they are not measurements of any
product. The idea of an agent-first backend (structured metadata, skills with
progressive disclosure, structured errors) is implemented in the open-source
[InsForge](https://github.com/InsForge/InsForge) project (Apache 2.0). This repo
is an independent teaching simulation of the token dynamics, not a client for it.

API keys, if you extended this to a real backend, should be supplied only via
placeholder environment variables (e.g. `BACKEND_API_KEY`).

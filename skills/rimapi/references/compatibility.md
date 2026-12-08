# Compatibility and capability checks

## Target

This is a development-preview skill for **upcoming RIMAPI 2.0 on RimWorld 1.7**.
The mod release number and HTTP API version are separate: `/api/v1` is the
baseline prefix. RimWorld 1.5/1.6 and legacy transport behavior are outside this
skill's target.

The initial instructions were checked against RIMAPI's local 2.0 preparation
revision `2a2d7c6feae5e624c7181c796267322330139f8d` on 2026-12-08. That source
revision is not a published 2.0 release. Preview metadata can still report an
earlier mod version. Use the running build's contract and available features,
and record its actual version rather than relabeling it as 2.0.

The helper is tested with a local HTTP fixture. This skill has not yet been
validated end to end by an agent against a running RimWorld 1.7 instance.

## Baseline reviewed in source

| Capability | How to establish it |
|---|---|
| Version and current game state | Read `/version` and `/game/state` under `/api/v1`. |
| Route discovery and generated JSON docs | Read `/dev/endpoints` and `/docs?format=json`. |
| Debug-action discovery and invocation | Discover both routes; use returned IDs and `is_runnable`. |
| Save with write completion | Confirm `wait_for_write` in the build's contract and require returned file metadata. |
| Explicit failure codes and statuses | Inspect real responses; tolerate custom codes and missing codes in other builds. |
| Domain reads, gameplay commands, screenshots | Discover the relevant route and its input shape. |

SSE exists at `GET /api/v1/events` in the reviewed source and is registered
outside controllers. It may be missing from generated route listings. Consult
the matching build documentation before using it. Do not assume replay,
`Last-Event-ID`, or reliable delivery of every game change.

## Roadmap features requiring discovery

An aggregate snapshot, exact N-tick stepping, HTTP log retrieval, operation
status IDs, session IDs, request correlation, idempotency keys, and an MCP
adapter are **not guaranteed by this baseline**. Their inclusion in a plan
does not define their route, input, or semantics.

Use such a feature only after finding its actual contract in the running build
or matching source. If absent, use established domain reads and report their
limits: multiple reads are not atomic, speed changes are not exact stepping,
and a generic success response is not evidence of operation completion.

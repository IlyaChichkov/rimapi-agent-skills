# Request and response contracts

## Discover the running contract

`GET /api/v1/dev/endpoints` returns `data.endpoints`, whose entries include
`method`, `path`, `description`, `category`, `tags`, and `is_deprecated`.
`GET /api/v1/docs?format=json` returns generated documentation in `data`, with
sections and endpoint records. Use these to find routes, then read the exact
request contract. Their examples are guidance, not complete JSON Schemas.

Official sources:

- [RIMAPI documentation](https://ilyachichkov.github.io/RIMAPI/).
- [API conventions](https://github.com/IlyaChichkov/RIMAPI/blob/develop/docs/developer_guide/api_conventions.md).
- [Controller source](https://github.com/IlyaChichkov/RIMAPI/tree/develop/Source/RIMAPI/RimworldRestApi/Controllers).
- [DTO source](https://github.com/IlyaChichkov/RIMAPI/tree/develop/Source/RIMAPI/RimworldRestApi/Models).

Published `develop` can differ from a preview build. Match a build revision when
available; record the uncertainty if only current upstream source is accessible.

## Encoding and identities

- Send JSON with `Content-Type: application/json`. Body fields normally use
  `snake_case`; a field's explicit documented override takes precedence.
- Query names are exact and can use mixed casing. URL-encode values, especially
  debug-action IDs containing spaces, punctuation, or generic arity.
- Use numbers for numeric IDs. Entity IDs and map IDs have different meanings;
  do not infer a map from a pawn's ID. Use exact, case-sensitive `defName` values
  obtained from this build instead of translated names.
- Unknown JSON fields can be silently ignored. An HTTP success does not prove
  that a guessed option such as an unsupported wait flag was honored.
- Map cells normally use `{ "x": 120, "y": 0, "z": 130 }`. Camera endpoints
  have their own argument conventions; inspect their documentation.
- A few GET handlers accept a JSON body. Preserve the documented method and
  parameter placement; prefer a documented query alternative when available.

## Envelopes and failures

A typical data response:

```json
{
  "success": true,
  "data": {},
  "errors": [],
  "warnings": [],
  "timestamp": "2026-12-08T09:00:00Z"
}
```

`data` can be absent, including on successful mutations. Null fields are usually
omitted. Preserve warnings: a response can be successful while describing partial
work. Do not require a fixed payload type for unrelated routes.

The 2.0 preparation adds explicit HTTP statuses and an `error_code` on failures:

| HTTP | Typical code | Response handling |
|---|---|---|
| 400 | `validation_error` | Correct arguments or satisfy the stated precondition. |
| 403 | `forbidden` | Report the restriction; browser requests may be rejected by CORS. |
| 404 | `not_found` | Distinguish an unknown route from a missing entity; rediscover as needed. |
| 409 | `conflict` | Re-read the current state before choosing another action. |
| 500 | `internal_error` | Preserve evidence; determine whether the mutation happened. |
| 501 | `not_implemented` | Report that this capability is unavailable. |

Other statuses and custom codes are possible. Tolerate unknown codes and retain
the human-readable `errors`. A missing `error_code` can indicate a different
preview or extension contract; keep checking `success` and HTTP status. HTML or
an unexpected envelope can indicate the wrong address or a proxy response.

Do not infer retryability from error text or status alone. HTTP 500 and a network
timeout do not prove that the game was unchanged. Do not automatically replay
debug actions, spawns, jobs, trades, saves, or start/load requests.

## Timing and observation

Requests are processed through the game thread, so wall-clock response time
depends on game responsiveness. A responsive HTTP server and a successful
start/load acknowledgment do not by themselves establish that a map is ready.

`GET /api/v1/game/state` includes `game_tick`, `program_state`, `current_view`,
`map_count`, and `is_paused`. `NotInitialized` can describe a menu or incomplete
initialization; it is not a dedicated loading-progress signal. Zero ticks do not
necessarily indicate failure. Use the state together with a relevant map/entity
read, and require evidence of the intended transition when replacing a game.

Dependent writes should be sequential. Collect observations with their ticks
where available; separate requests do not form an atomic snapshot. Pausing an
authorized test can reduce changes between reads, but does not guarantee cache
freshness or deterministic replay across mods.

Use documented summaries and filters. Avoid dumping every definition, map cell,
thing, or base64 screenshot into the model context. Store large responses as
artifacts and inspect the relevant parts.

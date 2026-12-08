# Debugging and live-test workflows

## Reproduce a gameplay issue

1. Write down the expected observable outcome and find the smallest useful
   before-state: relevant pawn, item, map, position, job, or equipment.
2. Record versions and, when relevant, the active mod list. Use
   `GET /api/v1/maps` and appropriate domain reads to obtain this session's IDs.
3. Reproduce the reported request with those IDs. Keep its method, path, query,
   JSON body, HTTP status, response, and timing.
4. Observe the actual outcome. For an equip request, check the selected pawn's
   equipment or apparel after the job has had an opportunity to execute.
   A queued job alone is insufficient evidence of an equipped weapon.
5. If comparing another endpoint, return to an equivalent authorized starting
   state first. Record whether each path failed validation, assigned a job, or
   produced the expected result. One working alternative does not establish a
   root cause in a utility method.

If the game stays paused, a job can remain pending indefinitely. If advancing
time is authorized, use the discovered speed controls and monitor the outcome;
restore the prior speed/pause state when the test ends. A timed speed change is
not exact tick stepping.

## Invoke a mod's debug action

```http
GET /api/v1/dev/debug-actions?filter=YourTestMod
```

Read `data.actions` and match the intended action by `assembly`,
`declaring_type`, `signature`, `name`, and `category`. Use the exact returned
`id`; IDs derive from assembly and method signature and can change when a mod
changes its methods. Display names need not be unique.

`is_runnable: true` requires a parameterless, non-generic static `void` method
with `DebugActionType.Action`. Target tools (`ToolMap`, `ToolMapForPawns`,
`ToolWorld`), instance methods, methods with parameters, and open generics are
listed but cannot be invoked through this route. Game state, map/world view,
and DLC requirements are checked again at invocation.

With `RIMAPI_ORIGIN` set to the confirmed origin and `ACTION_ID` set to the exact
discovered ID, URL-encode the query value:

```bash
curl --silent --show-error --max-time 60 \
  --request POST --get --data-urlencode "id=$ACTION_ID" \
  "$RIMAPI_ORIGIN/api/v1/dev/debug-actions/run"
```

Do not automatically run every action that matches a filter. Test setup and
assertion actions can have side effects. A successful response proves that the
method returned without throwing; a method can schedule later work. Inspect
the expected postcondition or call a specifically documented test assertion.

## Start or load a game

Use these only when the task authorizes changing the active game. A game-start
endpoint initializes a game inside the running application; it does not start
the RimWorld process.

`POST /api/v1/game/start/devquick` queues a quick test game. Loading uses:

```http
POST /api/v1/game/load
Content-Type: application/json

{"file_name":"TestBaseline","check_version":true,"skip_mod_mismatch":false}
```

Use the documented save name, normally without `.rws`. Do not bypass mismatch
checks merely to make a load succeed. These baseline endpoints can acknowledge
scheduling before the new game is ready. Poll state at a modest interval, such
as one second, with a stated deadline. Check maps and a distinguishing property
of the intended test save or setup; the old game can still report `Playing`
after a load was requested. If the transition cannot be established, report
completion as unverified. Do not issue the start/load request again to poll it.

When a newer build advertises operation tracking, use its documented completion
contract. Do not invent an operation route or `wait_for_completion` field.

## Save and wait for the file

When the running build supports `wait_for_write`:

```http
POST /api/v1/game/save
Content-Type: application/json

{"file_name":"AgentTestBaseline","wait_for_write":true}
```

Use a unique test save name unless overwriting is intended. On permadeath games,
the game uses its existing unique save name instead of the requested name.

A successful waiting response contains `data.file_name`, `data.path`,
`data.bytes`, and `data.tick`. Verify the returned file metadata is present
before proceeding. An old build may silently ignore the wait field and return
an ordinary scheduling acknowledgment. In that case, report that completion is
unverified; do not treat HTTP success as a completed write.

The reviewed implementation waits up to 120 seconds. Set a client deadline
longer than that when appropriate, for example 150 seconds. An expired wait
does not cancel the save. Without `wait_for_write`, success only acknowledges
scheduling. `path` is on the game's host, which may be a different computer;
use an authorized host-side file mechanism if the task requires copying it.

## Collect failure evidence

Keep the reproduction request, response, before/after observations and ticks,
versions, and relevant mod information. Add a screenshot only when it clarifies
the failure; discover its request body and store image data outside the text
context. A host-side screenshot path is not a local download.

`POST /api/v1/dev/console` supports logging and log-clearing actions. It is not
a C# evaluator or a log-read endpoint. Preserve logs during investigation.
Read a game's log through an authorized host-side tool, or a separately
discovered log endpoint if the build provides one. Otherwise state that logs
were unavailable. Correlation between a later log error and a command is an
observation, not proof of causation.

Describe a check as passed only when the expected outcome was observed. List
blocked or unverified checks explicitly; keep source review and live execution
results separate. Uploading the report, screenshots, or saves is a separate
action requiring authorization from the user's task.

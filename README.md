# RIMAPI Agent Skills

Agent skills for interacting with [RIMAPI](https://github.com/IlyaChichkov/RIMAPI).

## Development preview

The [`rimapi` skill](skills/rimapi/SKILL.md) targets **upcoming RIMAPI 2.0 for
RimWorld 1.7**. The HTTP API remains under `/api/v1`. It helps an agent discover
the running API, inspect a game, reproduce a bug, invoke mod debug actions,
verify gameplay outcomes, and save a test baseline.

This is a draft on `develop`, not a release or a claim that every planned 2.0
feature exists. See [compatibility](skills/rimapi/references/compatibility.md)
for the source baseline, capability checks, and validation status. Runtime
validation against a real game is still pending.

## Install the preview

Clone `develop` and copy **the entire `skills/rimapi` directory**, including its
references and scripts, into your agent's skill directory. For Codex's
[documented user skill location](https://learn.chatgpt.com/docs/build-skills),
run the following in a POSIX shell; choose another target if your setup uses
a custom skills directory:

```bash
git clone --branch develop --single-branch \
  https://github.com/IlyaChichkov/rimapi-agent-skills.git
```

From the clone, install without replacing an existing skill:

```bash
python3 - <<'PY'
from pathlib import Path
import shutil

target = Path.home() / ".agents" / "skills" / "rimapi"
target.parent.mkdir(parents=True, exist_ok=True)
shutil.copytree(Path("skills/rimapi"), target)
print(f"Installed to {target}")
PY
```

Open a new agent session so it can discover the installed skill. Other agents
can install the same skill directory using their supported skill mechanism;
product-specific UI metadata is in `agents/openai.yaml`.

The optional discovery helper requires Python 3.10+ and uses only the standard
library. The skill itself can use the agent's available HTTP client. A running
RimWorld instance with RIMAPI and a reachable server address is required; the
skill does not install or launch the game, provide an LLM, or require MCP.

## Example requests

- "Use $rimapi at http://localhost:8765 to inspect the colony and summarize
  problems. Keep this investigation read-only."
- "Use $rimapi at http://HOST:8765 to reproduce the equip issue with a pawn and
  weapon from this test game. Compare the API response with actual equipment."
- "Use $rimapi to run my test mod's setup and check actions on the disposable
  test instance, then save a baseline and verify the file was written."

For a remote game, replace the example origin with that host's actual address.
`localhost` refers to the machine making the HTTP request.

## Discovery artifacts

From this clone, collect a small summary and full JSON artifacts:

```bash
python3 skills/rimapi/scripts/discover.py \
  --base-url http://localhost:8765 \
  --output .rimapi/run-001 \
  --match debug-actions
```

The helper sends four GET requests, with no automatic retries or mutations. A
new output directory is required. It saves `version.json`, `state.json`,
`endpoints.json`, and `docs.json` when the response is valid JSON, including API
failure responses. `manifest.json` records HTTP status and discovery failures.
The summary prints at most 40 matching routes. Responses larger than 16 MiB
are rejected. `--timeout` sets the socket timeout, defaulting to 20 seconds.

Exit codes: `0` complete discovery; `1` partial/failed discovery; `2` invalid
arguments or an output-directory error. Menu state alone is not a failure.

## Development and releases

- `develop`: ongoing changes; pull requests use **Rebase and merge**.
- `master`: release merges from `develop` using **Create a merge commit**.
- The initial repository bootstrap is the only root commit on `master`;
  subsequent first-parent commits must be release merges.

See [contributing](CONTRIBUTING.md) for validation and required GitHub settings,
and [maintainer questions](MAINTAINER_QUESTIONS.md) for outstanding setup.

[RIMAPI documentation](https://ilyachichkov.github.io/RIMAPI/) remains the
source for the API; this repository maintains agent workflows rather than a
copy of the endpoint catalog.

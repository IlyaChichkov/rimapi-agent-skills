# Repository instructions

## Branches

- `develop` is the integration branch. Merge incoming pull requests with
  **Rebase and merge** so its history stays linear.
- `master` receives release pull requests from this repository's `develop`
  branch, merged with **Create a merge commit**. Do not squash, rebase, or
  directly commit feature changes onto `master`.
- The initial bootstrap root commit is the exception needed to create an empty
  repository. Do not rewrite or force-push either shared branch.
- When the user explicitly asks for work directly on `develop`, keep it there.
  Otherwise use a short-lived feature branch and target `develop`.

## Skill maintenance

- Target upcoming RIMAPI 2.0 / RimWorld 1.7. Preserve the `/api/v1` prefix unless
  the actual server contract changes it. Keep skill content in English.
- Keep `skills/rimapi/SKILL.md` short and route details to relevant references.
  Obtain endpoint catalogs from the running game; do not maintain a static copy.
- Verify concrete request examples against matching RIMAPI controller/DTO source
  or a running server. Clearly separate implemented behavior from roadmap ideas.
- Do not add a provider-specific LLM dependency or claim an MCP server exists.
- The discovery helper must remain read-only, with explicit server selection,
  bounded response sizes, preserved error evidence, and no automatic retries.
- Validate metadata and local links, and run helper HTTP tests when changing it.
  Do not claim real-game validation from fixtures or source review.
- Record decisions requiring the owner in `MAINTAINER_QUESTIONS.md`, continue
  independent work, and do not invent answers or publish a release to bypass them.

Use the commands in [CONTRIBUTING.md](CONTRIBUTING.md) for repository checks.

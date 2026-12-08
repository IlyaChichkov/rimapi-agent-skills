# Contributing

## Branch and merge policy

Changes normally arrive in `develop` through pull requests using **Rebase and
merge**. Keep those commits linear. Release pull requests go from this
repository's `develop` to `master` using **Create a merge commit**. Do not use
squash merges. The bootstrap root commit initializes `master`; all later
first-parent commits there must be merges from `develop`.

The workflow checks pull-request source rules and pushed history. A check
failure after a direct push does not undo that push; GitHub branch protection
must also be enabled to prevent bypasses.

Required owner settings:

1. Enable merge commits and rebase merging; disable squash merging. Keep both
   long-lived branches, including `develop` after release PRs.
2. Protect `develop`: require pull requests and the `Branch policy` and
   `Skill validation` checks; require linear history; block force pushes and
   deletion. Use **Rebase and merge** for incoming PRs.
3. Protect `master`: require pull requests and both checks; allow merge commits
   and block force pushes and deletion. **Do not require linear history** on
   `master`. The `Branch policy` PR check requires the source to be this
   repository's `develop` branch. Use **Create a merge commit**.
4. Apply protections to administrators where supported and appropriate. Keep
   `develop` as the default during this preview; revisit the default when
   publishing the first release on `master`.

If the GitHub rules UI supports allowed merge methods per target branch, limit
`develop` to rebase and `master` to merge commits. Global settings alone do not
select different merge methods for different branches. Document any remaining
manual step instead of treating workflow checks as branch protection.

## Validate

Use Python 3.10+; PyYAML is needed only for repository metadata validation:

```bash
python3 -m pip install 'PyYAML>=6,<7'
python3 scripts/validate_skills.py
python3 -m unittest discover -s tests -v
git diff --check
```

Tests use local HTTP fixtures and temporary git repositories. They do not
contact or mutate a game, and require no RIMAPI installation. When changing a
request example, also compare it with the matching RIMAPI source or runtime
contract. Keep the compatibility reference current when the baseline changes.

For a release, review the target-build compatibility and complete a real-agent
test against RimWorld 1.7: discover, inspect state, invoke a known test action,
check its outcome, and save with write completion. Use a disposable test game.
Record game/mod versions and separate passed, failed, and unverified checks.

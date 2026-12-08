# Decisions and setup requiring the owner

## GitHub repository settings

SSH permits creating and pushing `master` and `develop`. No GitHub API
credential was available while preparing the initial skill, so merge-method
settings and branch protections have **not** been configured. A public API
check after the initial push confirmed that both branches are unprotected;
`develop` is the current default branch. Merge-method settings were not
available through that unauthenticated response.

Please apply the settings in [CONTRIBUTING.md](CONTRIBUTING.md). In particular:
rebase merges and linear history for `develop`, merge commits from `develop`
for `master`, required checks, and no automatic deletion of `develop`.
The bundled checks detect violations but cannot prevent unprotected direct
pushes. No release merge is being made as part of this initial draft.

## License

Which license should this separate repository use? It currently has no license
declaration. Choose the license before the first release; the RIMAPI project's
license is not automatically a choice for independently authored skill files.

## Real-game validation window

The skill targets future RIMAPI 2.0 and its helper is tested against HTTP
fixtures. A real RimWorld 1.7 test instance with the target build is needed for
the end-to-end agent check before promoting the skill to `master`. Record the
tested build and results in the compatibility reference when available.

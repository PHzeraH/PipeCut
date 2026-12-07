# Security policy

## Supported versions

Only the latest release receives fixes. PipeCut is at an early stage (0.x).

## Reporting a vulnerability

Please **do not** open a public issue for security problems. Use GitHub's private
vulnerability reporting ("Report a vulnerability" under the repository's Security tab), or
contact the maintainer through the GitHub profile and ask for a private channel.

Include what is affected, how to reproduce it, and the impact you expect. You will get an
answer as soon as possible; please allow time for a fix before disclosing.

## Design rules that keep users safe

- The bootstrap installs only inside the project folder, never uses sudo or admin rights,
  never changes PATH, and never downloads and executes remote scripts.
- Downloads come only from the hosts and URLs pinned in `manifest.lock.json`, over HTTPS,
  and are checked against sha256. Unverified items (`TO_VERIFY`) are refused unless the user
  passes `--allow-unverified`.
- Archives are extracted with path checks (no absolute paths, no `..`, no links leaving the
  target folder).
- npm packages are installed with `--ignore-scripts`.
- No telemetry.

Problems in third-party tools should be reported to their own projects (see `LICENCAS.md`).

# Maintainer release checklist

Use this checklist for the commit submitted to the Decky Plugin Database. Decky
testing occurs during pull request review; it is not a prerequisite for opening
the pull request.

This checklist tracks the candidate containing the submission feedback and
native control fixes. The existing store pull request still points to an older
commit. Repeat validation against the final candidate before moving the store
submodule.

## Candidate validation

- [x] Version, metadata, user-facing text, license, notices, and preview image
      are ready. Verified `0.1.0-beta.2` in `package.json`/`plugin.json`,
      BSD-3-Clause `LICENSE`, `docs/THIRD_PARTY_NOTICES.md`, and
      `assets/preview.png` are all present on the candidate commit.
- [x] Repository and `plugin.json` preview URL are publicly accessible.
- [ ] Formatting, Python tests, frontend tests, type checking, build, native
      tests, packaging, and archive inspection pass. Verified locally on
      2026-12-13: `pnpm run format:check` (clean), Python unittest discovery
      (127 passed), `pnpm test` (49 passed), `pnpm run build` (typecheck +
      rollup build, clean), `ctest` native suite (80 passed), and
      `pnpm run package:decky` (archive produced and self-validated).
- [ ] Validate the tracked Linux backend in the final Decky CLI archive and on
      the target device. The replacement backend was built from shared source
      `62fb896` by the plugin's Linux CI with Clang and has SHA-256
      `4d53108198817b854c9d724b0f659ce72561323fd61c4bf72945de5a59027acf`. It
      rejects malformed control parameters in an isolated PipeWire test; the
      previous tracked executable did not.
- [ ] Confirm CI and CodeQL pass for the final published release tree.
- [x] Production and development dependencies are audited for this candidate.
      `.venv` `pip-audit -r requirements-dev.txt`: no known vulnerabilities.
      `pnpm audit`: 8 advisories (1 critical, 2 high, 5 moderate) in
      `cross-spawn`, `glob`, and `minimatch`, all transitive **devDependencies**
      pulled in via `@decky/rollup` → `@rollup/plugin-commonjs` → `glob` →
      `foreground-child` → `cross-spawn`. These are build-tooling only and do
      not ship in `dist/` or the release archive; no action required unless
      `@decky/rollup` publishes an update that bumps them.
- [ ] The packaged plugin loads in Game Mode, enables cleanly, plays the bundled
      sample, applies its focus modes, and leaves backend diagnostics healthy. A
      development checkout built, started after reboot, and loaded in Game Mode
      on a Steam Machine on 2026-12-20. Audible playback, focus modes,
      separate-ear controls, and installation of a distribution archive remain
      unverified. Investigate the reported five-second shutdown timeout.

## Candidate artifact

- Version: `0.1.0-beta.2`
- Archive and SHA-256: regenerate for the final candidate.
- Native dependencies and license notices: verify against the rebuilt executable
  and update `THIRD_PARTY_NOTICES.md` if needed.
- Known cosmetic limitation: an `ear-tuner` entry may appear in the SteamOS
  audio output selector while the plugin is running.

## Plugin Database submission

- [x] Fork the Decky Plugin Database and add this repository as a plugin
      submodule.
- [x] Open a **Plugin addition** pull request.
- [ ] Update the submodule to the tested candidate when authorized.
- [x] Declare custom backend other than Python: **Yes**.
- [x] Declare third-party FOSS with dynamically linked dependencies: **Yes**.
- [x] Declare custom binary with all dependencies statically linked: **No**.
- [ ] Leave third-party testing boxes unchecked until a tester comments on the
      pull request.
- [ ] Address review feedback and any functionality-breaking issues found by
      SteamOS Preview testing.

Do not move the submitted submodule to another commit without rebuilding and
retesting that commit.

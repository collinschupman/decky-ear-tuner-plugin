# Maintainer release checklist

Use this checklist for the commit submitted to the Decky Plugin Database. Decky
testing occurs during pull request review; it is not a prerequisite for opening
the pull request.

This checklist tracks the next candidate containing the submission feedback and
native control fixes. The existing store pull request still points to an older
commit. The submodule migration changes the candidate after the validation
below; repeat each check against the final candidate before moving the store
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
- [ ] The tracked Linux backend is rebuilt from the candidate source and
      validated against the executable included in the Decky CLI archive.
      Installed Zig 0.17.1 locally (matching `docs/THIRD_PARTY_NOTICES.md`), set
      `CMAKE_CXX_COMPILER` to `zig c++` targeting `x86_64-linux-gnu` via
      `native/cmake/zig-toolchain.cmake`, and rebuilt `decky_ear_tuner_backend`.
      The rebuild matches the tracked binary's `file`/`readelf` signature
      exactly: an ELF 64-bit LSB executable for `GNU/Linux 2.0.0`, non-PIE, with
      no `libstdc++` dependency (consistent with Zig's statically-linked
      libc++), links the same shared libraries (`libpipewire-0.3`, `libm`,
      `libc`, `libgcc_s`), passes the full `ctest` suite (80/80), and contains
      the `EarTunerUnixControlV1` control-protocol marker. Stripped size is
      458360 bytes vs. the tracked 455912 bytes — close but not byte-identical
      (expected: different build machine/PipeWire minor version/Zig patch
      release than whatever produced the tracked binary). Did not replace the
      tracked binary, so this does not verify that it matches the candidate
      source; a maintainer should still do a final real-hardware validation
      before moving the submodule.
- [ ] CI and CodeQL pass for the published release tree. Not checked from this
      environment (no `gh`/GitHub access configured); confirm via the GitHub
      Actions tab after pushing the candidate commit.
- [x] Production and development dependencies are audited for this candidate.
      `.venv` `pip-audit -r requirements-dev.txt`: no known vulnerabilities.
      `pnpm audit`: 8 advisories (1 critical, 2 high, 5 moderate) in
      `cross-spawn`, `glob`, and `minimatch`, all transitive **devDependencies**
      pulled in via `@decky/rollup` → `@rollup/plugin-commonjs` → `glob` →
      `foreground-child` → `cross-spawn`. These are build-tooling only and do
      not ship in `dist/` or the release archive; no action required unless
      `@decky/rollup` publishes an update that bumps them.
- [ ] The packaged plugin loads in Game Mode, enables cleanly, plays the bundled
      sample, applies its focus modes, and leaves backend diagnostics healthy.
      This environment turned out to be a real Steam Deck, but the smoke test
      was still **not performed**: `~/homebrew/plugins` is owned `root:root`
      (mode 755), so installing/repointing a plugin there requires `sudo`, which
      must be run interactively by a person, not this agent. Also found the
      existing `ear-tuner` symlink under `~/homebrew/plugins` pointing at an
      unrelated stale checkout (`decky-asymmetrical-hearing-plugin`) rather than
      either of this candidate's two repos — its backend service was stopped in
      place but the symlink was not repointed. A maintainer should run, e.g.:
      `sudo ln -sfn /home/deck/Documents/Projects/decky-ear-tuner-plugin /home/deck/homebrew/plugins/ear-tuner`
      (or use Decky's Developer Mode "install from path" UI) and then do the
      Game Mode smoke test manually.

## Candidate artifact

- Version: `0.1.0-beta.2`
- Archive and SHA-256: generated locally on 2026-12-13 —
  `release/ear-tuner-0.1.0-beta.2.tar.gz`,
  `sha256:a6d72d691456588b170465f092701f477503466ae1d0fc446d7bbebb295ad2a2`.
  Regenerate before submission if the candidate commit changes.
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

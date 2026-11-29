# Maintainer release checklist

Use this checklist for the commit submitted to the Decky Plugin Database. Decky
testing occurs during pull request review; it is not a prerequisite for opening
the pull request.

This checklist tracks the `0.1.0-beta.2` candidate containing the submission
feedback fixes. Complete each validation against the final candidate commit
before moving the Plugin Database submodule.

## Candidate validation

- [x] Version, metadata, user-facing text, license, notices, and preview image
      are ready.
- [x] Repository and `plugin.json` preview URL are publicly accessible.
- [x] Formatting, Python tests, frontend tests, type checking, build, native
      tests, packaging, and archive inspection pass.
- [x] CI and CodeQL pass for the published release tree.
- [x] Production dependency audit reports no known vulnerabilities; remaining
      audit findings are confined to build-only dependencies.
- [x] The packaged plugin loads in Game Mode, enables cleanly, plays the bundled
      sample, applies its focus modes, and leaves backend diagnostics healthy.

## Candidate artifact

- Version: `0.1.0-beta.2`
- Archive: `release/ear-tuner-0.1.0-beta.2.tar.gz`
- SHA-256: `dc3c1f6bdf520ba7bfd26e847bd3428461032b47571449de98bcac0a6c2b6a65`
- Native dependencies: `libpipewire-0.3`, `libm`, `libc`, and the system ELF
  loader. The tracked executable includes the LLVM C++ runtime; see
  `THIRD_PARTY_NOTICES.md`.
- Known cosmetic limitation: an `ear-tuner` entry may appear in the SteamOS
  audio output selector while the plugin is running.

## Plugin Database submission

- [x] Fork the Decky Plugin Database and add this repository under `plugins/` as
      a submodule pinned to the candidate commit.
- [x] Open a **Plugin addition** pull request.
- [x] Declare custom backend other than Python: **Yes**.
- [x] Declare third-party FOSS with dynamically linked dependencies: **Yes**.
- [x] Declare custom binary with all dependencies statically linked: **No**.
- [ ] Leave third-party testing boxes unchecked until a tester comments on the
      pull request.
- [ ] Address review feedback and any functionality-breaking issues found by
      SteamOS Preview testing.

Do not move the submitted submodule to another commit without rebuilding and
retesting that commit.

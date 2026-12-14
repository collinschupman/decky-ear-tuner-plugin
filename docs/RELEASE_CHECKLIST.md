# Maintainer release checklist

Use this checklist for the commit submitted to the Decky Plugin Database. Decky
testing occurs during pull request review; it is not a prerequisite for opening
the pull request.

This checklist tracks the next candidate containing the submission feedback and
native control fixes. The existing store pull request still points to an older
commit. Complete each validation against the final candidate commit before
moving the Plugin Database submodule.

## Candidate validation

- [ ] Version, metadata, user-facing text, license, notices, and preview image
      are ready.
- [x] Repository and `plugin.json` preview URL are publicly accessible.
- [ ] Formatting, Python tests, frontend tests, type checking, build, native
      tests, packaging, and archive inspection pass.
- [ ] The tracked Linux backend is rebuilt from the candidate source and
      validated against the executable included in the Decky CLI archive.
- [ ] CI and CodeQL pass for the published release tree.
- [ ] Production and development dependencies are audited for this candidate.
- [ ] The packaged plugin loads in Game Mode, enables cleanly, plays the bundled
      sample, applies its focus modes, and leaves backend diagnostics healthy.

## Candidate artifact

- Version: `0.1.0-beta.2`
- Archive and SHA-256: not yet generated for this candidate.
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

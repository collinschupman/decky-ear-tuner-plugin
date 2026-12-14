# Shared code and Decky updates

The
[cross-platform `ear-tuner` repository](https://github.com/collinschupman/ear-tuner)
is the source of truth for shared audio processing, Linux runtime, and
application behavior. This repository owns the Decky integration and releases.
It includes a reviewed source snapshot so the Decky store builder does not need
another repository or a network fetch.

The initial shared snapshot comes from `ear-tuner` commit
[`7be6237adfb75d14b029ba6d3a0232d0be27b273`](https://github.com/collinschupman/ear-tuner/commit/7be6237adfb75d14b029ba6d3a0232d0be27b273).

## Updating the snapshot

1. Select and test a specific `ear-tuner` commit. Compare it with the previous
   recorded commit and choose the changes relevant to Decky; desktop-only
   changes must not be copied.
2. Review updates to `src/dsp/`, `src/native/core/`, the Linux and POSIX
   adapters under `src/native/platform/`, and their tests. Review shared
   application modules and UI changes separately because those also contain
   Decky-specific integration.
3. Apply the selected changes, preserve Decky's build and packaging, and update
   the recorded source commit. Bring Decky fixes to `ear-tuner` first so later
   syncs do not overwrite them. Resolve conflicts explicitly rather than
   replacing whole directories.
4. Run both repositories' relevant tests, build and inspect the actual Decky CLI
   artifact, and test the candidate on SteamOS. Only then consider updating the
   existing store PR's pinned commit.

This is a manual review process, not automatic synchronization. Build and
release the two products independently.

# Shared code and Decky updates

The
[cross-platform `ear-tuner` repository](https://github.com/collinschupman/ear-tuner)
owns the shared DSP, native runtime, Python application code, and reusable UI.
This repository owns the Decky entrypoints, integration, and packaging.

The `shared/ear-tuner` Git submodule pins the shared source to a specific
commit. It is not a second independently maintained copy. After cloning, run:

```bash
git submodule update --init --recursive
```

The Decky Plugin Database's build workflow initializes submodules recursively.
The plugin build bundles the required Python modules and native executable; end
users do not need a separate Ear Tuner installation or source checkout.

## Updating the pinned source

1. Make and test shared changes in `ear-tuner`, and publish the intended commit.
2. In `shared/ear-tuner`, check out that specific commit. Review the resulting
   submodule pointer change in this repository.
3. Rebuild and validate the Linux backend from that exact commit, update the
   reviewed backend artifact used by the store build, and run the relevant
   plugin tests and packaging checks.
4. Build and inspect the actual Decky CLI archive and test it on SteamOS before
   considering an update to the existing store PR.

The currently pinned tracked backend predates the latest native source changes.
It is a development placeholder, not a validated release artifact. Matching
executable signatures or the control-protocol marker does not establish that it
was built from the pinned source.

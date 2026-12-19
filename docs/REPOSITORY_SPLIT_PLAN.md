# Repository split plan

## Goal

Maintain a cross-platform Ear Tuner project and a separate, self-contained Decky
plugin repository. Windows and macOS changes should not automatically become
Decky updates.

## Recommended repositories

- **`ear-tuner`**: the main source repository for shared code, Windows, macOS,
  Linux, and Decky integration.
- **`decky-ear-tuner-plugin`**: the existing repository, used for the Decky
  plugin and its releases. Keep its current URL to avoid changing the existing
  store submission.

The new cross-platform repository has been prepared locally at `../ear-tuner/`.
It has no GitHub remote yet. The existing repository keeps its Decky submission
URL.

## Phase 1: Finish existing work

1. Preserve the original uncommitted submission-feedback worktree. Its changes
   have been reconciled into the two local repositories.
2. Verify the actual Decky CLI archive and test the Linux backend, SteamOS Game
   Mode/audio, and Flatpak device behavior. Complete the applicable store
   checklist and third-party testing requirements.
3. Update the existing
   [Decky store PR](https://github.com/SteamDeckHomebrew/decky-plugin-database/pull/1175)
   to pin the validated plugin commit. Pushing the plugin repository alone does
   not update the PR's pinned commit. Respond to reviewer feedback and request
   review as appropriate.
4. Preserve the separate `mac-native-app` prototype. The earlier macOS and
   Windows desktop changes are already integrated into `main`.

The store PR is already open; a new submission is not normally needed. Store
acceptance depends on the maintainers and does not have to block the repository
split. Keep the store pinned to a Decky-tested commit while the desktop work
proceeds.

## Phase 2: Split the repositories

1. Prepare the main cross-platform repository from the integrated work while
   preserving history and the native macOS prototype branch. Decide how to
   transfer relevant issues, links, and releases before creating its GitHub
   repository or changing repository settings.
2. The Decky source subset excludes Windows and macOS implementations while
   retaining shared DSP and core, Linux and POSIX adapters, the Decky UI, tests,
   and development tooling.
3. Keep the Decky repository independently buildable. The staging script copies
   its Python modules into the store archive layout.
4. Verify the Decky store build and release artifact from the resulting
   repository, including runtime files, licenses, and the Linux executable.
   Validate on the target environment before updating the store PR or release.
5. Update documentation and links for each repository. If the Decky repository
   URL changes instead, update the existing store PR's submodule URL and pinned
   commit; confirm any maintainer requirements before doing so.

## Ongoing sync and releases

- Main is the source of truth for shared and platform code. Bring Decky fixes
  back to main so a later sync does not overwrite them.
- Manually select a tested main-repository commit for each Decky update. Copy
  the reviewed subset, record its source commit, inspect the diff, and run
  Decky-specific checks before release.
- Version and release the repositories independently. A change to main does not
  update the Decky repository or the store automatically.
- Keep the Decky repository self-contained rather than requiring users or the
  store builder to fetch the full cross-platform repository.

## Current state

The local `ear-tuner` repository contains the desktop platforms and the
reconciled shared changes at commit `7be6237`. It has no GitHub remote yet. The
existing Decky repository's local `main` has the Decky-only subset at commit
`f35f33b` and is ahead of its remote. The original submission worktree still has
uncommitted changes; do not overwrite them. The reconciliation worktree now
points to the committed Decky split.

A previous test package worked on the user's Steam Deck; the subsequent
ownership fix and the final split candidate need device validation, as does the
actual Decky CLI archive. The open store PR still pins `d9da97d`. No new GitHub
repository or store update has been created as part of this split.

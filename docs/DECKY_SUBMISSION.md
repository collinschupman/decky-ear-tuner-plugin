# Maintainer guide: Decky submission

This is a maintainer-facing release procedure, not an installation guide for
users or contributors. Track candidate readiness in
[RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md). Requirements can change; confirm
the current Decky Plugin Database rules and pull request template before
submission.

Use the Decky Plugin Database's **Plugin addition** pull request template. This
guide is not a guarantee of acceptance.

## Backend declarations

- Custom backend other than Python: **Yes**. The shipped
  `decky_ear_tuner_backend` executable is written in C++.
- Third-party FOSS software with non-statically-linked dependencies: **Yes**.
  The executable uses the system PipeWire libraries.
- Custom binary with all dependencies statically linked: **No**.

Because the plugin ships a custom binary with dynamically linked PipeWire
dependencies, Decky's review process requires third-party testing on the SteamOS
Preview channel before acceptance.

## Next steps

1. Verify CI passes for the candidate commit and perform a local Game Mode smoke
   test.
2. Confirm the repository and the preview URL in `plugin.json` are public.
3. Use the existing
   [store submission](https://github.com/SteamDeckHomebrew/decky-plugin-database/pull/1175).
   Pin the tested plugin commit, not the shared source commit.
4. Complete the backend declarations above. Leave Decky's third-party testing
   checkbox unchecked until a tester comments on the pull request.
5. During review, address reviewer feedback and any functionality-breaking
   issues reported by a SteamOS Preview tester.

Pushing this repository does not submit the plugin to Decky. Database submodule
and store actions are separate and must not be performed until explicitly
authorized.

## Pre-submission checks

```bash
corepack enable
pnpm install --frozen-lockfile
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
pnpm run format:check
PYTHONPATH=shared/ear-tuner/src .venv/bin/python -m unittest discover -s src/tests -t src -v
pnpm test
pnpm run build
pnpm run package:decky
```

Run `pnpm audit` for the candidate lockfile and review any findings. Record
whether affected dependencies ship in the archive or are build-only; do not
assume an earlier audit result or patch availability is still current.

Inspect the archive under `release/` before submitting. It must include the
Decky bundle, `package.json`, `main.py`, `py_modules/ear_tuner/`,
`bin/service.sh`, `bin/backend_process.py`, the BSD-3-Clause `LICENSE`, and
`bin/decky_ear_tuner_backend`.

The standard `pnpm run build` (and `build:decky`) stages Python modules from the
pinned `shared/ear-tuner` submodule into `py_modules/ear_tuner/` and stages the
service script and native executable in `bin/`, which are included in the Decky
CLI archive. It refuses an executable without the Unix-control protocol marker.
It uses the reviewed, tracked Linux executable without requiring PipeWire
development libraries in the store builder. `package:decky` additionally builds
and tests the native target on a Linux build host, then packages that freshly
built executable. Separately validate the tracked executable used by the store
build against the submitted source, and test the archive installation separately
from the linked development checkout. The script also produces `install-beta.sh`
and a SHA-256 checksum beside the archive. Never include runtime credentials.

## Rebuild the tracked Linux backend

Use an x86-64 Linux development host with CMake, a C++17 compiler, pkg-config,
PipeWire development headers, and binary inspection tools. Do not disable
SteamOS read-only protection to install build dependencies. Build from the
candidate source commit and run the complete native suite:

```bash
cmake -S native -B native/build-current/release -DCMAKE_BUILD_TYPE=Release
cmake --build native/build-current/release --parallel
ctest --test-dir native/build-current/release --output-on-failure
file native/build-current/release/decky_ear_tuner_backend
ldd native/build-current/release/decky_ear_tuner_backend
readelf -h -l -d -V native/build-current/release/decky_ear_tuner_backend
sha256sum native/build-current/release/decky_ear_tuner_backend
```

Record the source commit, compiler and system versions, build options,
dependencies, and checksum. Compare the ELF architecture, required glibc and C++
runtime versions, linked libraries, and security properties with the intended
SteamOS target. A different toolchain can change dependencies and license
obligations; update the third-party notices when needed.

Update the tracked backend in `ear-tuner` only after reviewing the build and its
compatibility, then update the plugin's submodule pin. Rebuild the Decky CLI
archive and confirm its `bin/decky_ear_tuner_backend` matches the reviewed
tracked executable. The separate release archive uses the executable built
during packaging, so validate that archive independently. Test the final
candidate on a Steam Deck before moving the store pull request's submodule.

## Release archive installation

With Decky Loader already installed, run from native Konsole:

```bash
bash release/install-beta.sh \
  /path/to/ear-tuner-0.1.0-beta.2.tar.gz \
  EXPECTED_SHA256
```

Replace the example archive path and checksum with the candidate release's
values. The installer accepts a local archive or HTTPS URL and refuses to
replace a development symlink. Use a separate test installation rather than
deleting a checkout or persisted settings to bypass that protection. Run the
installer as the user who owns the Decky installation, without `sudo`. Release
archives use neutral numeric ownership; the installer extracts files as the
invoking user rather than restoring ownership recorded in the archive.

## Submission materials

- Confirm the committed store preview image URL in `plugin.json` is publicly
  accessible at the submitted commit.
- Keep the required `LICENSE` in the submitted commit and production archive.
- Explain that DeckSP provides general-purpose JamesDSP effects and per-game
  profiles, while Ear Tuner is an accessibility-focused workflow with
  independent left/right hearing profiles, the option to leave either ear
  unprocessed, and presets that bring forward low frequencies, voices, high
  pitches, or quiet sounds. Volume Boost and Virtual Surround Sound address
  overall loudness and spatialization rather than per-ear hearing differences.
- Do not check Decky's third-party testing box yourself. A tester or reviewer
  completes that part of the pull request review.

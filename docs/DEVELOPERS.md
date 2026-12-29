# Developer guide

Want to help build Ear Tuner? You can work on the UI, settings, or audio
processing without setting up a Steam Deck first. Desktop development is useful,
but it doesn't replace testing audio on a supported device.

## Browser preview

The preview needs Node.js 22.22.2 or newer in the 22.x line, or 24.15.0 or newer
in the 24.x line, pnpm 9.15.9 through Corepack, and Python 3.10 or newer. Clone
the repository and install dependencies:

```bash
git clone --recurse-submodules https://github.com/collinschupman/decky-ear-tuner-plugin.git
cd decky-ear-tuner-plugin
corepack enable
pnpm install --frozen-lockfile
pnpm run hooks:install
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
```

Use `pnpm run typecheck` for TypeScript 7. The `typescript` alias keeps the
TypeScript 6 API available to tooling. The scoped CommonJS plugin override
removes the old `glob` dependency chain from Decky's Rollup preset. Recheck it
when updating `@decky/rollup`. Validate pnpm's generated lockfile with
`pnpm install --frozen-lockfile`, not Prettier.

Start the UI and its local Python API:

```bash
source .venv/bin/activate
pnpm run dev
```

Open the address printed by Vite, usually <http://127.0.0.1:5173/>. Stop both
processes with Ctrl+C.

**The preview uses the real backend, not a mock.** On Linux, it restores saved
settings and may start or restart the audio service. Don't run it alongside the
installed plugin or another Ear Tuner instance. On macOS, you can inspect the UI
through the preview command, but that command still uses the Linux service. The
optional preview API is a development interface, not an authenticated user
service. Run it only on a trusted local machine; do not expose it to a network.
The installed Decky plugin uses Decky's RPC instead.

## Project map

| Area                            | Source                                                         |
| ------------------------------- | -------------------------------------------------------------- |
| Decky UI entrypoint             | `src/frontend/decky/index.tsx`                                 |
| Shared application and UI       | `shared/ear-tuner/src/`                                        |
| Reusable DSP and native runtime | `shared/ear-tuner/src/dsp/` and `shared/ear-tuner/src/native/` |

Decky loads root `main.py` and `plugin.json`; the release service script is
packaged as `bin/service.sh`. Keep Decky RPC methods in `main.py` and
application behavior in the `ear-tuner` repository. WirePlumber owns audio
routing; `service.sh` manages the native backend lifecycle. See the
[architecture guide](ARCHITECTURE.md) for runtime details and the
[native backend guide](../native/README.md) for DSP, diagnostics, and advanced
native testing. See [shared code](SHARED_CODE.md) for the pinned source and how
updates reach this repository.

## Tests and contributions

Run the checks relevant to your changes and add regression tests where useful.
The [contributing guide](../.github/CONTRIBUTING.md) has the setup and canonical
pre-review checks. Desktop tests don't replace Steam Deck audio testing.

## Test on Steam Deck

From the checkout in Desktop Mode, open native Konsole and run:

```bash
./install-decky.sh
```

The installer builds and tests the native backend from the pinned shared source
before staging it with the frontend, then links the checkout into Decky.
`--link-only` skips rebuilding and requires an existing development backend; do
not use it to validate a new source revision. It never disables SteamOS
read-only protection or changes SteamOS/Arch system packages. If build
dependencies are missing, use a prepared development SDK/build host or the
[prebuilt release installer](../README.md) instead. On other supported Linux
distributions it can install dependencies with administrator permission. It can
also install missing Decky Loader through the official installer. Return to Game
Mode and reload Ear Tuner through Decky Settings.

Use `./update-decky.sh` to update and rebuild a clean checkout, or
`./uninstall-decky.sh` to stop processing and remove the development link.
Uninstall preserves settings unless you explicitly pass `--purge-settings`.

For service issues, use native Konsole:

```bash
bash service.sh status
tail -f ~/homebrew/logs/ear-tuner/plugin.log
tail -f "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/ear-tuner-backend.log"
```

Reload the plugin through Decky, not by restarting `plugin_loader.service`;
Decky's unload hook stops the backend and removes its audio nodes. For release
packaging and device validation, see the
[release checklist](RELEASE_CHECKLIST.md) and
[Decky submission guide](DECKY_SUBMISSION.md).

Backend process management requires Linux pidfd support. An older PID file
without a process start time cannot safely identify a still-running backend:
stop that earlier backend through its original plugin or reboot before retrying.
Do not delete the PID file to bypass a process-ownership error.

# Architecture

Ear Tuner is a Steam Deck Decky Loader plugin with a native PipeWire audio
runtime. The repository separates reusable audio processing from product
behavior, host integration, and user interfaces.

## Source modules

```text
shared/ear-tuner/src/dsp/
  Reusable DSP algorithms, policies, and DSP-focused tests.

shared/ear-tuner/src/native/core/ear_tuner/
  Platform-independent Ear Tuner behavior, control state, and DSP composition.

shared/ear-tuner/src/native/core/http/
  Platform-independent parsing of the versioned control request.

shared/ear-tuner/src/native/platform/posix/http/
  POSIX socket transport for the native control API.

shared/ear-tuner/src/native/platform/linux/pipewire/
  PipeWire smart-filter streams and real-time audio transfer.

shared/ear-tuner/src/native/platform/linux/main.cpp
  Linux/PipeWire runtime startup and shutdown.

shared/ear-tuner/src/ear_tuner/
  Python settings validation, application coordination, and external adapters.

main.py
  Root Decky entrypoint, Python import setup, lifecycle, and RPC.

service.sh
  Native runtime lifecycle and readiness checks.

src/frontend/decky/index.tsx
  Decky UI entrypoint.

shared/ear-tuner/src/frontend/
  Shared UI and browser adapters.
```

The intended dependency direction is:

```text
dsp
  ^
  |
ear_tuner_core
  ^
  |
native platform adapter
  ^
  |
Decky Python backend and service lifecycle
```

The shared DSP and native core modules must remain independent of PipeWire,
POSIX sockets, Decky APIs, filesystem state, and plugin persistence. Platform
adapters compose the portable core with each host's audio and transport APIs.

## Runtime flow

1. The Decky UI calls `main.py` through `@decky/api`.
2. `main.py` persists settings and starts or stops `service.sh`.
3. `service.sh` launches the native PipeWire runtime without changing the
   default sink or moving application streams.
4. The native runtime publishes a paired WirePlumber smart filter: an
   application-facing `Audio/Sink` stream and an automatically scheduled
   `Stream/Output/Audio` stream. A lock-free stereo buffer carries processed
   audio between them.
5. WirePlumber owns both external routes, so applications pass through Ear Tuner
   while the selected physical output remains visible and follows normal system
   policy. The plugin watches the effective default sink and restarts the filter
   when that output changes, then reapplies the persisted DSP state. The native
   runtime exposes the versioned local HTTP control API.
6. In the Decky lifecycle test build, disabling processing ramps to dry and
   keeps the filter warm for 60 seconds. The next two-second health tick stops
   it. Disabled edits save locally without extending that deadline. Re-enabling
   reuses a responsive warm engine or starts a new one. Disabled startup cleans
   up any owned leftover process without launching audio. Health checks only
   recover audio while enabled. Plugin unload and uninstall skip the grace
   period and stop the backend immediately.

The process helper waits up to two seconds after SIGTERM and one more after
SIGKILL. These waits leave room for cleanup but do not bound time spent waiting
for an in-flight startup. The plugin logs elapsed unload time.

Settings application, recovery, and explicit lifecycle operations are serialized
on the coordinator's event loop. Stop and uninstall prevent later health polls
from restarting the service. Failed control updates leave persisted settings
unchanged; the UI restores the last acknowledged settings and displays an
explicit failure message. Frontend writes are ordered so a delayed response
cannot overwrite a newer change. The desktop preview dispatches all plugin calls
to one shared event loop, including calls from separate HTTP threads.

## Build targets

- `ear_tuner_dsp`: header-only CMake interface target for reusable DSP.
- `test_dsp`: tests owned by the shared DSP module.
- `ear_tuner_core`: portable Ear Tuner control and DSP composition library.
- `test_core`: platform-agnostic control, parsing, and DSP composition tests.
- `ear_tuner_posix_http`: POSIX socket HTTP control transport.
- `ear_tuner_linux_pipewire`: Linux PipeWire smart-filter adapter.
- `decky_ear_tuner_backend`: Linux/PipeWire runtime executable.

The portable DSP/core targets and tests do not require PipeWire. The POSIX HTTP
transport is separate from the core, and the Linux runtime is only enabled when
the PipeWire development package is available.

## Production boundary

The Decky UI and compiled native runtime ship with the plugin. The reviewed
store-build backend is supplied by the pinned `ear-tuner` submodule because the
Deckbrew frontend builder does not provide PipeWire development libraries. See
the [release checklist](RELEASE_CHECKLIST.md) for build and verification
details. The Python application package ships with the plugin; frontend source,
C++ source, tests, and development tooling do not ship in the production
archive.

A production archive contains:

```text
LICENSE
package.json
plugin.json
main.py
bin/service.sh
bin/backend_process.py
py_modules/ear_tuner/
dist/index.js
dist/assets/
bin/decky_ear_tuner_backend
```

Decky reads `package.json` to classify `dist/index.js` as an ES module. Omitting
that file makes Loader evaluate the bundle as a legacy script.

C++ source, tests, and development tooling remain repository-only. Build a
production archive with `pnpm run package:decky`. Packaging requires the Linux
backend target to build successfully before it can use an executable; an
existing tracked binary is not a fallback for missing PipeWire build
dependencies.

The standard frontend/store build stages shared Python modules in
`py_modules/ear_tuner/`, and the service and executable in `bin/`, which the
Decky CLI includes in its archive. The separate release-archive script packages
its freshly built backend instead of the tracked executable. Cached bytecode and
runtime credentials are not staged. The development installer builds the native
backend before staging it. The root Python entrypoint supports both layouts. The
service prefers the development executable under `native/build-current/` when
present and otherwise uses the packaged or release executable.

The service records the backend PID and Linux process start time. Its process
helper verifies both the executable and start time and signals through a pidfd,
so PID reuse cannot redirect termination to a different process.

Decky settings travel through public Decky RPC methods, not direct browser
requests to the native service. The Python coordinator and service script
authenticate native requests over a Unix socket in a private per-login runtime
directory; every native endpoint checks the credential before reading or
mutating state. See the native guide for credential permissions and
authenticated diagnostic commands.

See [DEVELOPERS.md](DEVELOPERS.md) for setup and checks, and the
[native backend guide](../native/README.md) for the control API and DSP details.

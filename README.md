# Ear Tuner

[![CI](https://github.com/collinschupman/decky-ear-tuner-plugin/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/collinschupman/decky-ear-tuner-plugin/actions/workflows/ci.yml)
[![Beta 2](https://img.shields.io/badge/prerelease-v0.1.0--beta.2-blue)](https://github.com/collinschupman/decky-ear-tuner-plugin/releases/tag/v0.1.0-beta.2)

Ear Tuner is a Decky Loader plugin designed to make sounds easier to hear in
games, voice chat, and media. Choose an audio focus and adjustment strength,
using the same settings for both ears or tuning each ear separately.

The
[cross-platform Ear Tuner repository](https://github.com/collinschupman/ear-tuner)
contains the shared source and experimental desktop hosts.

**Ear Tuner is intended for use only with stereo headphones.**

Ear Tuner does not use an audiogram or calibrated sound levels. Its profiles are
user-controlled starting points, not clinical fittings.

## For Steam Deck and Steam Machine users

### Lifecycle test build (not a release)

For `0.1.0-beta.3-test.1`, use the inner `ear-tuner.zip` from the successful
Store build verification workflow on `deck-testing-lifecycle`. Install it via
Decky's Developer settings, not over a development symlink. Keep the beta 2 ZIP
below for rollback. Use stereo headphones at low volume.

1. Disable processing, reload the plugin, and check that the engine stays off.
   Change focus while off, then enable it and verify your settings.
2. With continuous game audio, toggle off and on within 60 seconds. Listen for
   clicks, gaps or volume jumps. The engine PID should stay the same.
3. Turn it off for 65 seconds. Check that audio continues normally and the PID
   file disappears. Enable again and check for a new PID and restored focus.
4. While enabled, reconnect headphones, suspend/resume and reboot. Check for
   restored audio, correct output and no duplicate filters. Repeat while off.
5. Reload during playback and check for delayed shutdown or forced termination.
   Note the time of any audible interruption. Reinstall beta 2 if needed.

Optional Konsole checks:

```bash
cat "$XDG_RUNTIME_DIR/ear-tuner-backend.pid" # absent when idle
tail -f ~/homebrew/logs/ear-tuner/plugin.log
```

### Published beta

[Download Ear Tuner 0.1.0 beta 2](https://github.com/collinschupman/decky-ear-tuner-plugin/releases/tag/v0.1.0-beta.2).
With Decky Loader installed, download `ear-tuner.zip` and leave it zipped. In
Decky Settings, enable **Developer mode** under **General**, then choose
**Developer → Install Plugin from ZIP File** and select the downloaded ZIP.

The release page also includes checksums and an alternative Desktop Mode
installer. If you need help, [email me](mailto:collinschupman@gmail.com).

Ear Tuner is not yet available in the Decky Plugin Store.

## Getting started

### 1. Enable Ear Tuner and start listening

Connect stereo headphones, open Ear Tuner from Decky's Quick Access menu, and
turn on **Enable Ear Tuner**. Play audio from a game, or select **Play** under
**Listening Sample** while you tune.

<img src="assets/usage-overview.jpg" alt="Ear Tuner enabled with the Listening Sample Play button visible" width="420">

### 2. Choose a focus mode

Select **Change**, then choose the area you want to make easier to hear. Select
**None** to leave that ear unprocessed.

<img src="assets/usage-focus-mode.jpg" alt="Ear Tuner focus mode menu showing Low Frequencies, Voices, High Frequencies, Quiet Sounds, and None" width="480">

### 3. Set the strength

Start with **Weak**, listen for a moment, and increase the adjustment only if
needed. Stronger is not always better.

<img src="assets/usage-strength.jpg" alt="Ear Tuner left-ear focus mode and adjustment strength slider" width="420">

By default, the same focus mode and strength apply to both ears. Turn on
**Adjust Ears Separately** only when your ears need different settings, then
configure the left and right ear sections independently.

### 4. Open the built-in guide when needed

Select **Ear Tuner Guide** at the bottom of the plugin for a quick reminder of
the controls and focus modes.

<img src="assets/usage-guide.jpg" alt="Ear Tuner built-in guide showing Quick Start instructions and focus modes" width="420">

### Focus modes

- **Low Frequencies:** emphasizes bass and lower-pitched sounds.
- **Voices:** brings speech and dialogue forward.
- **High Frequencies:** emphasizes higher-pitched sounds.
- **Quiet Sounds:** raises softer sounds while controlling louder peaks.
- **None:** leaves the selected ear unprocessed.

## Audio output selection

An `ear-tuner` entry may appear in SteamOS audio output settings while the
plugin is running. You don't need to select it; just select your preferred
output normally.

Turn Ear Tuner off when switching from stereo headphones to speakers or another
output.

## I'd love your feedback

Tell me how Ear Tuner works for you: what helps, what doesn't, what feels
confusing, and what you'd like to see next. No technical knowledge needed.

[Report a problem](https://github.com/collinschupman/decky-ear-tuner-plugin/issues/new?template=bug_report.yml)
or
[suggest an idea](https://github.com/collinschupman/decky-ear-tuner-plugin/issues/new?template=feature_request.yml)
through GitHub Issues. For general questions, use
[GitHub Discussions](https://github.com/collinschupman/decky-ear-tuner-plugin/discussions)
or [email me](mailto:collinschupman@gmail.com). For a problem, include your
headphones, settings, and what happened if you can.

## For developers

See the [developer guide](docs/DEVELOPERS.md) to build, test, and extend the
plugin.

Enjoy!

Collin Schupman ([collinschupman@gmail.com](mailto:collinschupman@gmail.com))

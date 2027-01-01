# Ear Tuner for Decky

Personalize headphone audio from Quick Access without leaving your game.
Emphasize bass, speech frequencies, treble, or quiet sounds. Adjust both ears
together or choose a different focus and strength for each ear.

**[Download ear-tuner.zip][plugin-zip]** | [Illustrated guide](docs/README.md) |
[Release notes and checksums](https://github.com/collinschupman/decky-ear-tuner-plugin/releases/tag/v0.1.0-beta.2)

The plugin has been tested on **Steam Deck and Steam Machine**. It's still in
beta and isn't in the Decky Plugin Store yet.

## Install in Decky

You'll need **Decky Loader** and **stereo headphones**.

1. [Download ear-tuner.zip][plugin-zip] and **leave it zipped**. Don't use
   GitHub's source code ZIP.
2. In **Decky Settings > General**, turn on **Developer mode**.
3. Choose **Developer > Install Plugin from ZIP File** and select
   `ear-tuner.zip`.
4. Open **Ear Tuner** in Quick Access. Start at low volume and turn on **Enable
   Ear Tuner**.

> **Keep your headphones selected in SteamOS.** Don't switch the output to
> `ear-tuner`. Turn processing off before switching to speakers.
> [Restore normal playback](docs/README.md#restore-normal-playback)

**Known issue:** On newer versions of Steam, some controls may not scroll into
view. The
[scrolling fix](https://github.com/collinschupman/decky-ear-tuner-plugin/commit/bd7f090c32f6b0c4ee66b294d82cfdd27226cc96)
is in the source code, not the downloadable ZIP.

[plugin-zip]:
  https://github.com/collinschupman/decky-ear-tuner-plugin/releases/download/v0.1.0-beta.2/ear-tuner.zip

## Getting started

Play a familiar scene or press **Play** under **Listening Sample**. The sample
loops while you adjust the sound. Press **Stop** when you're done.

Select **Change** and try **Voices** for dialogue or **Quiet Sounds** for softer
details. Start on **Weak**. Switch Ear Tuner off and on to compare at the same
volume.

<img src="assets/usage-strength.jpg" alt="Quiet Sounds selected for the left ear, with the strength slider set to Medium" width="300">

To adjust just one ear, turn on **Adjust Ears Separately** and choose **None**
for the other ear. For a reminder in Game Mode, open **Ear Tuner Guide** at the
bottom of the plugin.

The [focus modes](docs/README.md#focus-modes) adjust the whole mix. **Voices**
can't isolate dialogue from music. These are listening preferences, not clinical
fittings. Ear Tuner doesn't use an audiogram or calibrated sound levels.

## How did it sound?

[Share listening feedback](https://github.com/collinschupman/decky-ear-tuner-plugin/discussions/new?category=general).
What became easier to hear? What got in the way? Include your headphones,
settings, and a short description of the scene. Leave out recordings and
personal information.

[Ask a question](https://github.com/collinschupman/decky-ear-tuner-plugin/discussions/new?category=q-a)
|
[Report a problem](https://github.com/collinschupman/decky-ear-tuner-plugin/issues/new?template=bug_report.yml)
|
[Suggest an idea](https://github.com/collinschupman/decky-ear-tuner-plugin/discussions/new?category=ideas)
| [Email the maintainer](mailto:collinschupman@gmail.com)

## What's been tested

The [downloadable ZIP](docs/RELEASE_CHECKLIST.md#candidate-validation) was
tested in Game Mode on a Steam Machine with Decky Loader 4.0.0. Checks covered
game audio, the listening sample, per-ear controls, and saved settings. Steam
Deck testing included the newer scrolling fix.

The
[store submission](https://github.com/SteamDeckHomebrew/decky-plugin-database/pull/1175)
uses the same plugin revision as the ZIP.

## For developers

This repository handles Decky integration, packaging, and releases. The
[main Ear Tuner project](https://github.com/collinschupman/ear-tuner) contains
the shared C++ engine and
[experimental desktop apps for macOS, Windows, and Linux](https://collinschupman.com/ear-tuner#get).
The plugin [pins a specific engine revision](docs/SHARED_CODE.md), so new DSP
features don't automatically ship with Decky.

[Build the plugin](docs/DEVELOPERS.md) |
[Decky integration](docs/ARCHITECTURE.md) |
[Store review checklist](docs/RELEASE_CHECKLIST.md#plugin-database-submission)

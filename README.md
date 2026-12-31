# Ear Tuner for Decky

Adjust headphone audio from Quick Access on Steam Deck or Steam Machine. Choose
a focus and strength for both ears, or adjust each ear separately.

**[Download ear-tuner.zip (beta 2)](https://github.com/collinschupman/decky-ear-tuner-plugin/releases/download/v0.1.0-beta.2/ear-tuner.zip)**
| [Illustrated guide](docs/README.md) |
[Release notes and checksums](https://github.com/collinschupman/decky-ear-tuner-plugin/releases/tag/v0.1.0-beta.2)

**Beta 2 is a manual install from the ZIP, for testing in Game Mode.** The
[Decky Plugin Store submission](https://github.com/SteamDeckHomebrew/decky-plugin-database/pull/1175)
is open. The store hasn't accepted the plugin yet, so you won't find it in
Decky's catalog.

## What's been tested

The [packaged ZIP](docs/RELEASE_CHECKLIST.md#candidate-validation) was tested on
a Steam Machine with Decky Loader 4.0.0. Game audio and the listening sample
played correctly. Turning processing on and off, switching focus modes, and
adjusting strength separately for each ear all worked. The plugin also
remembered the settings. The ZIP hasn't been through the same test on a Steam
Deck yet.

**Known issue in beta 2:** on newer versions of Steam, controls may not scroll
into view correctly. The fix is [on `main`](#in-development), but not in the
ZIP.

## Install in Decky

You'll need **Decky Loader** and **stereo headphones**.

1. Save `ear-tuner.zip` from the link above and **leave it zipped**. Don't use
   GitHub's source code ZIP.
2. In **Decky Settings > General**, turn on **Developer mode**.
3. Choose **Developer > Install Plugin from ZIP File** and select
   `ear-tuner.zip`.
4. Open **Ear Tuner** in Quick Access. Start at low volume and turn on **Enable
   Ear Tuner**.

> **Keep your headphones selected in SteamOS.** Don't switch the output to
> `ear-tuner`. Turn processing off before switching to speakers.
> [Restore normal playback](docs/README.md#restore-normal-playback)

If you see an `ear-tuner` entry in the SteamOS output list while the plugin is
running, you can ignore it.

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

Tell me what became easier to hear and what got in the way. Include your
headphones, settings, and a short description of the scene. No recording needed.

[Ask a question](https://github.com/collinschupman/decky-ear-tuner-plugin/discussions)
|
[Report a problem](https://github.com/collinschupman/decky-ear-tuner-plugin/issues/new?template=bug_report.yml)
|
[Suggest an idea](https://github.com/collinschupman/decky-ear-tuner-plugin/issues/new?template=feature_request.yml)
| [Email me](mailto:collinschupman@gmail.com)

For Mac, Windows, or Linux without Decky, see
[Desktop Preview 1](https://github.com/collinschupman/ear-tuner/releases/tag/desktop-preview.1).

## In development

The store submission uses the same plugin revision as beta 2. Neither includes
these changes:

- **Shared audio engine:** independent-ear fades, non-finite sample handling,
  and SIMD are in the shared repository's source. They are not in the beta 2
  backend or the current store submission.
- **On `main`:** a
  [Decky UI 5 update](https://github.com/collinschupman/decky-ear-tuner-plugin/commit/bd7f090c32f6b0c4ee66b294d82cfdd27226cc96)
  fixes scrolling through the controls on newer versions of Steam. It has been
  tried on a Steam Deck.
- **Experimental:** the
  [on-demand audio branch](https://github.com/collinschupman/decky-ear-tuner-plugin/tree/deck-testing-lifecycle)
  starts the audio engine when needed and stops it after about a minute of
  bypass. Beta 2 keeps the engine running when processing is off.

See the
[store review checklist](docs/RELEASE_CHECKLIST.md#plugin-database-submission)
for outstanding testing and approval steps.

## For developers

[Build the plugin](docs/DEVELOPERS.md) |
[Decky integration](docs/ARCHITECTURE.md) |
[Shared C++ engine](https://github.com/collinschupman/ear-tuner) |
[Experimental DSP benchmarks](https://github.com/collinschupman/ear-tuner/blob/939c753023402bcbcde0e34ea86cacc39593b986/docs/RESEARCH.md#physical-hardware-benchmarks)

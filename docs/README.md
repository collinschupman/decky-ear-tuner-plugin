# Ear Tuner for Decky: illustrated guide

[Install the beta](../README.md#install-in-decky) | [Focus modes](#focus-modes)
| [Restore normal playback](#restore-normal-playback)

## Before you start

Use **stereo headphones**. If you're installing for the first time, use
`ear-tuner.zip`, not GitHub's source code ZIP. The
[beta 2 release](https://github.com/collinschupman/decky-ear-tuner-plugin/releases/tag/v0.1.0-beta.2)
also has checksums and an alternative Desktop Mode installer. Use one method
only. If you have a development link, follow the
[development uninstall instructions](DEVELOPERS.md#test-on-steam-deck) first.

The ZIP was [tested in Game Mode](RELEASE_CHECKLIST.md#candidate-validation) on
a Steam Machine with Decky Loader 4.0.0. The
[store submission](https://github.com/SteamDeckHomebrew/decky-plugin-database/pull/1175)
is open but not approved. This guide covers the manual beta install, not the
[changes in development](../README.md#in-development). See
[what's been tested](../README.md#whats-been-tested) for a known scrolling issue
on newer versions of Steam.

## 1. Pick something to listen to

Start at low volume. Open Ear Tuner in Quick Access, turn on **Enable Ear
Tuner**, and play a familiar scene. Or press **Play** under **Listening
Sample**. The stereo sample repeats while you make adjustments. Press **Stop**
when you're done.

<img src="../assets/usage-overview.jpg" alt="Ear Tuner enabled with Play under Listening Sample" width="360">

## 2. Choose what to bring forward

Select **Change** to open the focus menu.

<img src="../assets/usage-focus-mode.jpg" alt="The five focus choices, with High Frequencies highlighted" width="400">

### Focus modes

| Mode                 | What changes                                                                |
| -------------------- | --------------------------------------------------------------------------- |
| **Low Frequencies**  | Emphasizes bass and lower pitches.                                          |
| **Voices**           | Emphasizes the range used by speech. Other sounds in that range change too. |
| **High Frequencies** | Emphasizes higher pitches.                                                  |
| **Quiet Sounds**     | Raises softer sounds while controlling louder peaks.                        |
| **None**             | Leaves the selected ear unprocessed.                                        |

If the game has a dialogue slider, use that to adjust voices independently. Ear
Tuner receives the combined game audio.

## 3. Set the strength

Start with **Weak**. Try the same passage with processing off and on before
moving up to **Medium** or **Strong**. Listen for what became distracting as
well as what became clearer.

By default, both ears use the same settings. Turn on **Adjust Ears Separately**
to choose the focus and strength independently for each ear.

<img src="../assets/usage-strength.jpg" alt="Quiet Sounds on the left ear with Medium strength selected between Weak and Strong" width="360">

## 4. Find the guide in Game Mode

Open **Ear Tuner Guide** at the bottom of the plugin for a reminder of the
controls and focus modes.

<img src="../assets/usage-guide.jpg" alt="The built-in guide with Quick Start steps and focus mode descriptions" width="360">

## Restore normal playback

Stop the sample, turn off **Enable Ear Tuner**, and select your physical
headphones in SteamOS. Don't choose the `ear-tuner` output. If you're moving to
speakers, turn processing off first. To remove the packaged plugin, use Decky's
plugin settings to uninstall Ear Tuner.

If playback hasn't returned, check the game's output selection. If the problem
continues,
[report it](https://github.com/collinschupman/decky-ear-tuner-plugin/issues/new?template=bug_report.yml)
with your SteamOS and Decky versions, headphones, and the steps you tried.
Please don't include personal information or recordings.

## For contributors

- [Developer guide](DEVELOPERS.md): browser preview, project map, and Steam Deck
  setup.
- [Shared code](SHARED_CODE.md): how the plugin pins the audio engine and
  packages an update.
- [Steam Deck profiling](https://github.com/collinschupman/ear-tuner/blob/939c753023402bcbcde0e34ea86cacc39593b986/docs/RESEARCH.md#physical-hardware-benchmarks):
  the scalar and AVX2 timings come from offline research builds, not the
  installed plugin or a game session.
- [Plugin CI](https://github.com/collinschupman/decky-ear-tuner-plugin/actions/workflows/ci.yml):
  integration, tests, and packaging.
- [Contributing guide](../.github/CONTRIBUTING.md): branches, pull requests, and
  required checks.
- [Architecture](ARCHITECTURE.md): module boundaries and runtime flow.
- [Native backend guide](../native/README.md): DSP, diagnostics, and advanced
  native testing.
- [Third-party notices](THIRD_PARTY_NOTICES.md): bundled library and sample
  attributions.
- [Security policy](../SECURITY.md): supported versions and private reporting.

## Maintainer release documents

These are operational checklists and templates, not evidence that the current
`main` branch is release-ready:

- [Release checklist](RELEASE_CHECKLIST.md)
- [Decky submission guide](DECKY_SUBMISSION.md)

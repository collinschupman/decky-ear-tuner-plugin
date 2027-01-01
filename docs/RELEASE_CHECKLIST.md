# Maintainer release checklist

[Ear Tuner 0.1.0 beta 2](https://github.com/collinschupman/decky-ear-tuner-plugin/releases/tag/v0.1.0-beta.2)
uses plugin commit `ab18874` and shared revision `471ddff`. Repeat validation
before changing the store pin. A GitHub prerelease is not store approval.

## Candidate validation

- [x] Verify metadata, license, third-party notices and public preview image.
- [x] [CI](https://github.com/collinschupman/decky-ear-tuner-plugin/actions/runs/50693838250)
      passed formatting, Python (142 tests), frontend tests, type checking,
      native tests (86), realtime checks, packaging and the glibc baseline.
- [x] [CodeQL](https://github.com/collinschupman/decky-ear-tuner-plugin/actions/runs/50693842107)
      completed for C++, JavaScript/TypeScript and Python.
- [x] Verify the
      [Decky CLI archive](https://github.com/collinschupman/decky-ear-tuner-plugin/actions/runs/50693864130)
      contains the Python runtime, service, sample and tracked executable.
      [Linux CI](https://github.com/collinschupman/decky-ear-tuner-plugin/actions/runs/50545438631)
      built the executable from shared source `62fb896` with Clang. The pinned
      revision `471ddff` updated the tracked binary and documentation without
      changing the DSP or native source. Both published archives contain the
      same executable, SHA-256
      `4d53108198817b854c9d724b0f659ce72561323fd61c4bf72945de5a59027acf`.
- [x] Test the ZIP in Game Mode on a Steam Machine with Decky Loader 4.0.0. The
      listening sample, enable/disable, focus modes, strength, separate-ear
      controls, game audio and settings persistence were reported working.
- [ ] Follow up if the five-second shutdown timeout observed during development
      recurs. It was not confirmed on the packaged ZIP.

The previous dependency audit reported no known vulnerabilities in the Python
development requirements and eight build-only npm advisories in `cross-spawn`,
`glob` and `minimatch` (one critical, two high, five moderate). Recheck the
lockfile and review findings before each release.

## Published SHA-256 checksums

- `ear-tuner.zip`:
  `b245af42e8946b9730e222ee68b91c8fd335d1214aedf0b0cd8a53861dfe1165`
- `ear-tuner-0.1.0-beta.2.tar.gz`:
  `18db7cd4a69331f859c796f61be0b04d1ab1604e584ab18a22ef728b5e485386`

An `ear-tuner` entry may appear in the SteamOS audio output selector while the
plugin is running.

## Plugin Database submission

As of December 30, 2026, the submission is open and **not approved**. The author
[responded to the initial review](https://github.com/SteamDeckHomebrew/decky-plugin-database/pull/1175#issuecomment-7897392769),
and it's back in the **Ready for review** queue. The reviewer's change request
still blocks merging until it's cleared. The
[store build](https://github.com/SteamDeckHomebrew/decky-plugin-database/actions/runs/50699531893/job/156445684795)
is waiting. The successful project CI and manual ZIP test above are separate
from the store's build and third-party testing.

- [x] Open the
      [plugin addition PR](https://github.com/SteamDeckHomebrew/decky-plugin-database/pull/1175)
      and pin the tested plugin commit `ab18874`.
- [x] Declare a custom backend other than Python and dynamically linked
      third-party FOSS dependencies. The binary is not fully statically linked.
- [x] Respond to the initial review feedback.
- [ ] Confirm the official store build passes.
- [ ] Obtain third-party SteamOS Preview testing. Leave the testing box
      unchecked until a tester posts a report.
- [ ] Address further feedback and obtain maintainer approval.

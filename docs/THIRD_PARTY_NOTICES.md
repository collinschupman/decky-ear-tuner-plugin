# Third-party notices

The Decky frontend built from this repository uses the following versions:

- `@decky/api` 1.2.0, Copyright SteamDeckHomebrew Team, licensed under the GNU
  Lesser General Public License version 2.1.
- `@decky/ui` 5.0.4, Copyright SteamDeckHomebrew Team, licensed under the GNU
  Lesser General Public License version 2.1.

The
[published Decky plugin](https://github.com/collinschupman/decky-ear-tuner-plugin/releases/tag/v0.1.0-beta.2)
used `@decky/api` 1.1.3 and `@decky/ui` 4.12.1 under the same license.

The store package includes the applicable license text at
`dist/licenses/LGPL-2.1.txt`. The release archive also includes it at
`licenses/LGPL-2.1.txt`. Source for these libraries is available from the
[Decky Loader API](https://github.com/SteamDeckHomebrew/loader-api) and
[Decky Frontend Library](https://github.com/SteamDeckHomebrew/decky-frontend-lib)
repositories.

The bundled `deckySounds.wav` listening sample is an original recording created
by project author Collin Schupman. The author owns the recording and permits its
redistribution as part of Ear Tuner under the project's BSD-3-Clause license. It
is a 24-bit, 48 kHz stereo WAV file.

The tracked Linux native backend is built with Clang and dynamically links
system-provided PipeWire, C, C++, math, and compiler runtime libraries. Those
shared libraries are not copied into the archive. Other build toolchains may
change which runtime libraries are linked.

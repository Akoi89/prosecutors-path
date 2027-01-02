# Prosecutor's Path

### *Ace Attorney Investigations 2: Prosecutor's Gambit* for Nintendo DS

Prosecutor's Path brings Capcom's official English localization from the 2024 *Ace Attorney Investigations Collection* to the original Nintendo DS version of *Gyakuten Kenji 2*.

Play all five episodes with the official English script, character names and voice clips, and keep the DS sprites, touchscreen controls and dual-screen layout. The patch is applied on top of the AAI2 team's English fan translation.

**[Download v1.11.8](https://github.com/Akoi89/prosecutors-path/releases/latest)** · [Installation](#usage) · [Changelog](RELEASE_NOTES.md) · [Report a bug](https://github.com/Akoi89/prosecutors-path/issues/1)

<p>
  <img src="images/title.png" width="400" alt="The title screen with Capcom's Prosecutor's Gambit logo and v1.11.8 in the corner">
  <img src="images/dialogue.png" width="400" alt="Edgeworth to Gumshoe: Then I suppose you'd better show me the scene of the crime instead.">
</p>
<p>
  <img src="images/investigation.png" width="400" alt="The bottom screen during an investigation, with Gumshoe as partner and a map of the Lakeside Stage">
  <img src="images/logic.png" width="400" alt="A Logic card reading Assassination attempt">
</p>

## Features

- Capcom's English script across all five episodes
- Official character names in dialogue, on nameplates and in the Organizer
- Evidence, profiles, Logic cards, episode titles, answer buttons and map labels updated to match
- Capcom's English voice clips, including "Objection!", "Hold it!" and "Take that!"
- The *Prosecutor's Gambit* title logo
- The original DS sprites, controls and use of both screens

Based on the game's code, I estimate that about 99.8% of the text that can appear during play comes from Capcom's localization. Most of the rest consists of DS-specific save and menu messages, and 29 short lines were written for this port. [DETAILS.md](DETAILS.md#coverage) explains how the figure is calculated.

## Adapting the official localization

The DS version stores much of its text as graphics. Nameplates, evidence titles, Logic cards and answer buttons are all small images, so changing the script alone would leave two sets of names on screen. The character Capcom calls Eddie Fender, for example, would be "Fender" in the dialogue, "Ray" on his nameplate and "Raymond Shields" in the Organizer.

Prosecutor's Path redraws those graphics so that the names match. Nameplates, evidence titles and Logic cards use the fan translation's own pixel lettering, which was made for the DS screen.

| AAI2 fan translation | This port |
|---|---|
| <img src="images/compare/nameplate_fan.png" width="256" alt="A nameplate reading Nicole, and the line: The name's Nicole Swift!"> | <img src="images/compare/nameplate_port.png" width="256" alt="The same moment with the nameplate Lloyd, and the line: Tabby Lloyd, at your service!"> |
| <img src="images/compare/profile_fan.png" width="256" alt="The Organizer profile of Nicole Swift"> | <img src="images/compare/profile_port.png" width="256" alt="The same profile under the name Tabby Lloyd"> |
| <img src="images/compare/evidence_fan.png" width="256" alt="An evidence page titled Newspaper Article"> | <img src="images/compare/evidence_port.png" width="256" alt="The same page titled Newspaper Clipping"> |
| <img src="images/compare/mindchess_fan.png" width="256" alt="A Mind Chess choice: You look suspicious to me! or Wait and see."> | <img src="images/compare/mindchess_port.png" width="256" alt="The same choice: You're clearly hiding something! or Bide my time"> |

Capcom's dialogue was written for a much wider text box. The port breaks the lines again for the DS screen and shortens a small number of passages to fit. [DETAILS.md](DETAILS.md) covers the process in full.

## <a name="install"></a><a name="usage"></a>Installation

You need:

- A `.nds` ROM of *Gyakuten Kenji 2* with the **AAI2 Final v2** fan translation already applied. The fan patch is on [romhacking.net](https://www.romhacking.net/translations/2260/) and goes on your own dump of the Japanese game.
- A DS flashcart, a modded DSi or 3DS with TWiLight Menu++, or an emulator such as melonDS.
- A Windows PC for the steps below. On Linux, follow [Patching by hand](INSTALL.md#patching-by-hand) with xdelta3.

You don't need to own the Collection to use the patch. If you're already playing an older version, read [Updating](#updating-from-an-older-version) first.

> [!IMPORTANT]
> The patch only works on the AAI2 Final v2 ROM, which is **45,165,392 bytes**. It won't apply to the original Japanese ROM, another version of the fan translation or a ROM that already has Prosecutor's Path on it.

1. Check the size of your AAI2 Final v2 `.nds`: right-click it, choose Properties and read the Size line (not Size on disk). If it isn't 45,165,392 bytes, see [Getting the right ROM](INSTALL.md#getting-the-right-rom).
2. Download `GK2-v1.11.8.zip` from the Assets list of the [latest release](https://github.com/Akoi89/prosecutors-path/releases/latest) and extract it to a new folder. You don't need to download the other files on that page.
3. Drag your `.nds` onto `apply_patch.bat` in that folder. Windows may hide the `.bat` ending, or ask for confirmation before it runs a downloaded file. The script creates `GK2 (Official English, DS port).nds` in the same folder, leaves your ROM unchanged and reports whether the hash matches. If it doesn't match, don't use the file; see [More fixes](INSTALL.md#more-fixes).
4. Copy the new `.nds` to your flashcart's or console's SD card, or open it in your emulator.
5. Start the game and check that the top right of the title screen says **v1.11.8**.

### Updating from an older version

If you started your current chapter on 1.11.2 or older, or on the fan translation, you can [finish it before updating](INSTALL.md#your-save) to avoid replaying it.

Back up your save, then apply the new patch to your AAI2 Final v2 ROM. Replace your old copy of Prosecutor's Path with the newly patched ROM and keep the same file name, because flashcarts and emulators use it to find the save.

Then choose Continue. The right option depends on the version you were using when you started or last restarted the current chapter, even if you've saved on a newer one since:

- **1.11.3 or newer:** select "From save point" to resume.
- **1.11.2 or older, or the fan translation:** select "From chapter start", which restarts the chapter. Saves made partway through a chapter on those versions can freeze.

If 1.11.8 freezes on an empty message box or a black top screen, restart the game and choose Continue, then "From chapter start".

### <a name="the-patch-file"></a><a name="how-this-was-built"></a>Other installation methods

The `.xdelta` file is available separately for xdelta3 or DeltaPatcher; see [Patching by hand](INSTALL.md#patching-by-hand).

Owners of the PC Collection can also use `gk2port`, on Windows or Linux, to [build the ROM from their own files](INSTALL.md#building-it-yourself). That version keeps the fan translation's graphics for two newspapers in Episode 1, so its hash is different.

## Troubleshooting

| Problem | Solution |
|---|---|
| Incorrect ROM size, or "target window checksum mismatch" | The source ROM isn't AAI2 Final v2. See [Getting the right ROM](INSTALL.md#getting-the-right-rom). |
| The patched game only shows a black screen | Compare your source ROM and the patched game with the [hashes](#file-sizes-and-hashes). If it only freezes after loading a save, see [Updating](#updating-from-an-older-version). |
| Dialogue appears as strings of accented letters on a flashcart | This is the game's anti-piracy check. Update your loader; current versions of TWiLight Menu++ and the DSPico's Pico Loader handle it. |
| The save file isn't recognized | Give the new ROM the same file name as the old one. |

[INSTALL.md](INSTALL.md#more-fixes) has more.

## <a name="known-problems"></a><a name="already-known"></a>Known issues

- One player reported three crashes in Episode 2 on an Old 3DS, using v1.11.3 ([issue 4](https://github.com/Akoi89/prosecutors-path/issues/4)). I haven't been able to reproduce them in an emulator, and the cause is unknown.
- At least one sign still has the fan translation's wording, because the source image was too faint to read. There may be others.
- "Gavèlle" appears as "Gavelle" in Organizer descriptions and Mind Chess, because the font used there doesn't support accented characters.

## <a name="playtesters"></a><a name="playtesters-wanted"></a>Testing

JPScaravino and JuanCraft_yt completed all five episodes between them on earlier versions. I've tested the openings of Episodes 2 and 3 on v1.11.8 with a DSPico flashcart.

A full playthrough of v1.11.8 is still pending, and much of the optional dialogue, such as wrong answers and side conversations, is untested. Reports from an original DS would be especially useful, since the patch hasn't been tested on one yet.

If something looks wrong, post it in [issue 1](https://github.com/Akoi89/prosecutors-path/issues/1) with the episode and a screenshot or photo. [TESTING.md](TESTING.md) lists what has been checked in each version.

## <a name="sizes-and-hashes"></a>File sizes and hashes

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| Your AAI2 Final v2 `.nds` | 45,165,392 | 08e1f7afbbd99731d7d63f0fdf4b0dcaace590d14e1b1247cb4c105534c366de |
| `GK2-v1.11.8.zip` | 6,588,512 | aa4c03c06d2e1ee0d273f133ba4081313fe8319df53cdeb8406fdd6dd30a6a54 |
| `Prosecutors-Path-1.11.8-fan-base.xdelta` | 6,428,438 | 795da31611ef7319b5e699baddf9135fd93e4104a67137261b757ced413ba107 |
| The patched game | 49,031,524 | 1847b58bcc90b5dfce24d41da6481b835db77030e6eb791e6bbc16474732e247 |
| A game you build with `gk2port` | 49,032,060 | eea3624b4e36ee2a5c9919dc2b10f81354db4748e8a2b0f8c3a33bef71e5ed69 |

[How to check a hash](INSTALL.md#checking-the-result)

## Documentation

- [INSTALL.md](INSTALL.md): full installation guide, saves and further fixes
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md): help with the build program and stuck saves
- [RELEASE_NOTES.md](RELEASE_NOTES.md): changes in each version
- [TESTING.md](TESTING.md): test coverage by version
- [DETAILS.md](DETAILS.md): how the port works
- [BUILD_NOTES.md](BUILD_NOTES.md): technical log
- [BUILDING.md](BUILDING.md): compiling the programs and preparing a release

## Credits

Prosecutor's Path depends on the work of the AAI2 fan translation team. They built the English font engine, menus and most of the English graphics used here, and they gave English-speaking players a way to experience this game years before an official release. I recommend playing [their translation](https://www.romhacking.net/translations/2260/) too.

- Capcom: the original game, and the English script, voice clips and logo from the Collection
- JPScaravino: playthroughs of nearly the whole game over several versions, and the save state and screenshots that led to fixes for some of the most serious bugs
- JuanCraft_yt, meowcitycentral and briskydisky: playtesting and bug reports
- melonDS, UnityPy and xdelta3 (by Joshua MacDonald)

If you'd like to play Capcom's own release, the *Ace Attorney Investigations Collection* is available on modern platforms and is well worth buying.

### AI assistance

Claude Code was used to develop the porting tools, to shorten some of Capcom's text for the DS and to write the 29 short lines that have no equivalent in the Collection. I directed the work and decided which changes to include.

## <a name="legal"></a>License

The tools and documents here are MIT licensed; see [LICENSE](LICENSE) and [NOTICE](NOTICE). That doesn't cover Capcom's game content or the fan translation.

The repository contains neither a game ROM nor Capcom's script. It does include the screenshots on this page and, in `tools/cg_art_final/`, six close-ups redrawn from Capcom's artwork; 1.7.0 was the last version without them. `tools/art_touch.npz` stores the pixels changed when the lettering was redrawn for 1.11.8. The `.xdelta` on the release page contains Capcom's script and only works with the AAI2 Final v2 ROM. Please don't share the patched ROM.

*Ace Attorney* is © Capcom. This is an unofficial fan project and isn't affiliated with or endorsed by Capcom.

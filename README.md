# Prosecutor's Path

Capcom's official English translation of *Ace Attorney Investigations 2: Prosecutor's Gambit* (*Gyakuten Kenji 2*), from the 2024 *Ace Attorney Investigations Collection*, carried onto the Nintendo DS game. It goes on top of the AAI2 fan translation and runs on a DS flashcart or in an emulator. You need your own copy of the game.

### [⬇ Download v1.11.7](https://github.com/Akoi89/prosecutors-path/releases/latest)

<p>
  <img src="images/title.png" width="400" alt="The title screen with Capcom's Prosecutor's Gambit logo and v1.11.7 in the corner">
  <img src="images/dialogue.png" width="400" alt="Edgeworth to Gumshoe: Then I suppose you'd better show me the scene of the crime instead.">
</p>
<p>
  <img src="images/investigation.png" width="400" alt="The bottom screen during an investigation, with Gumshoe as partner and a map of the Lakeside Stage">
  <img src="images/logic.png" width="400" alt="A Logic card reading Assassination attempt">
</p>

## What you get

- **Capcom's script.** 99.4% of the text in the game's files is Capcom's, and going by an analysis of the game's code, it's about 99.8% of what you can actually see. The rest is mostly save and menu messages the Collection has nothing for, plus 29 short lines written for this port. [How that's counted](DETAILS.md#coverage).
- **Capcom's names, in the pictures too.** The nameplates, evidence and profile cards, episode titles, Logic cards and map labels are redrawn to match.
- **The official title logo and English voice clips,** the shouts included.
- **The DS game itself,** with its own sprites and controls, not the Collection's redrawn graphics.

New in 1.11.7: early Episode 1 saves that got stuck on 1.11.6 work again, some wrong answer buttons in Episodes 2 and 5 are fixed, some characters no longer walk or stand in the wrong place, and more names, signs and labels match Capcom's. The [release notes](RELEASE_NOTES.md) have the full list.

## What you need

- *Gyakuten Kenji 2* with the fan translation **AAI2 Final v2** already on it. The fan patch is on [romhacking.net](https://www.romhacking.net/translations/2260/), and you apply it to your own dump of the Japanese DS game first, which gives you a `.nds` file.
- A DS flashcart, a modded DSi or 3DS with TWiLight Menu++, or an emulator such as melonDS.
- A Windows PC for the steps below. [Linux works too](INSTALL.md#patching-by-hand).

You don't need the Collection to use the patch.

> [!IMPORTANT]
> **It has to be exactly the AAI2 Final v2 ROM, 45,165,392 bytes.** The plain Japanese game, another version of the fan patch or a ROM that already has Prosecutor's Path on it will be refused.

## <a name="usage"></a>Install

Already playing an older version? Read [Updating](#updating-from-an-older-version) first.

1. Check the size of your AAI2 Final v2 `.nds` (right click, Properties, the Size line, not Size on disk). It must be 45,165,392 bytes. If it isn't, see [Getting the right ROM](INSTALL.md#getting-the-right-rom).
2. Download `GK2-v1.11.7.zip`, listed under Assets on the [latest release](https://github.com/Akoi89/prosecutors-path/releases/latest), and extract it to a new folder. It's the only file you need from that page.
3. Drag your `.nds` onto `apply_patch.bat` in that folder. Windows may hide the `.bat` part of the name, and may ask before running a downloaded file. It makes `GK2 (Official English, DS port).nds` in the same folder and says whether the hash matches. Your own ROM isn't changed. If the hash doesn't match, don't use the file, and see [More fixes](INSTALL.md#more-fixes).
4. Copy the new `.nds` to the SD card your flashcart or console uses, or open it in your emulator.
5. Start the game. The top right of the title screen should say **v1.11.7**.

## If something goes wrong

- **The size is refused, or "target window checksum mismatch":** the ROM you started from isn't AAI2 Final v2. See [Getting the right ROM](INSTALL.md#getting-the-right-rom).
- **The patched game boots to a black screen:** it was most likely made from the wrong ROM. Check the hashes [below](#file-sizes-and-hashes).
- **The dialogue is strings of accented letters on a flashcart:** that's the game's own anti-piracy check. Update your loader. Current TWiLight Menu++ and the DSPico's Pico Loader both handle it.
- **Your save is gone:** give the new ROM the same name the old one had.

[More fixes are here](INSTALL.md#more-fixes).

## Updating from an older version

Keep a copy of your save, patch the same AAI2 Final v2 ROM again, then put the new file where the old one was, under the same name. That's how your flashcart or emulator finds the save.

Then choose Continue. What to pick depends on the version you started or restarted your current chapter on, even if you've saved again on a newer one since:

- **1.11.3 or newer:** "From save point" should carry on.
- **1.11.2 or older, or the fan translation:** "From chapter start". It restarts the chapter, because an older mid-chapter save can freeze. In some cases you can [finish the chapter first](INSTALL.md#your-save) instead.

If 1.11.7 ever gets stuck on an empty message box or a black top screen that no button clears, "From chapter start" gets you out.

## Other ways to install and play

- <a name="the-patch-file"></a>**Patching by hand:** the plain `.xdelta` is on the release page too. It works with xdelta3 or DeltaPatcher, and the steps are in [Patching by hand](INSTALL.md#patching-by-hand).
- <a name="how-this-was-built"></a>**Building it yourself:** if you own the Collection on PC, `gk2port` makes the ROM from your own files, on Windows or Linux. [Steps are here](INSTALL.md#building-it-yourself). Two newspaper pictures in Episode 1 stay the fan translation's that way, so the finished file has a different hash.

## <a name="already-known"></a>Known problems

- **Three crashes in Episode 2 on an Old 3DS** were reported by one player on 1.11.3 ([issue 4](https://github.com/Akoi89/prosecutors-path/issues/4)). I haven't been able to make them happen in an emulator and don't know the cause.
- **A picture or two may still have the fan translation's wording,** where it was too faint for me to read. One sign about garbage still does for certain.
- **"Gavelle" has no accent** in Organizer descriptions and in Mind Chess, because the lettering there has no accented letters.

[The testing page](TESTING.md) has more on what's been checked and what hasn't.

## <a name="playtesters"></a><a name="playtesters-wanted"></a>Testing and reports

- **From players:** JPScaravino finished Episodes 1, 3, 4 and 5 and the second half of Episode 2, on versions from 1.8.5 to 1.11.1. JuanCraft_yt played all of Episode 2 on 1.11.4, and also reported finishing Episode 3.
- **On hardware:** I ran a late 1.11.7 test build in Episode 1 on a DSPico, and 1.11.3 in Episode 1 on a DSi. The patch hasn't been tried on an original DS.
- **In an emulator:** I loaded older saves and looked at the changed scenes and many of the changed pictures on late test builds of 1.11.7. Most of the small map labels I changed haven't been seen in the game.
- **Not played yet:** nobody has played 1.11.7 from start to finish, and a lot of optional dialogue (wrong answers, side conversations) hasn't been seen by anyone.

If you play it, I'd like to hear how it goes. Odd wording, text that runs past its box or a name that changes between screens is all worth sending, and a photo and the episode are plenty. Post it in [issue 1](https://github.com/Akoi89/prosecutors-path/issues/1), and don't worry about whether I already know.

## <a name="sizes-and-hashes"></a>File sizes and hashes

| File | Size | SHA-256 |
|---|---:|---|
| Your AAI2 Final v2 `.nds` | 45,165,392 | 08e1f7afbbd99731d7d63f0fdf4b0dcaace590d14e1b1247cb4c105534c366de |
| `GK2-v1.11.7.zip` | 5,833,289 | c7805d2e04672968a42d21057e07e95f1ae4c644c01c322b1bdd104c0606d14c |
| `Prosecutors-Path-1.11.7-fan-base.xdelta` | 5,673,758 | 82dae7edfef28774fca6e7cd5509a98da0925cf95f6dae641c005f2d20d8af61 |
| The patched game | 50,545,380 | 178afaa5d6925808436067dd44753c6ad7035b1be58425ed3a00f017bed56c96 |
| A game you build with `gk2port` | 50,545,916 | 04d73a0a9fcfe305cb344ca036852ba78185a3bf5644be9f83b2518389f06c77 |

[How to check a hash](INSTALL.md#checking-the-result).

## All the documents

- [INSTALL.md](INSTALL.md): the longer install guide, saves and more fixes
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md): longer answers, mostly about the build program
- [RELEASE_NOTES.md](RELEASE_NOTES.md): what's new, and what each version changed
- [TESTING.md](TESTING.md): what's been played and checked, and what hasn't
- [DETAILS.md](DETAILS.md): what's in the port and how it was made
- [BUILD_NOTES.md](BUILD_NOTES.md): the technical log for each version
- [BUILDING.md](BUILDING.md): building the programs and making a release

## Credits

- **Capcom:** the game, and the English script, voices and logo from the Collection.
- **The AAI2 fan translation team,** whose patch this is built on: the English font engine, the menus and most of the English graphics. Their [translation](https://www.romhacking.net/translations/2260/) is well worth playing in its own right. This is a different thing, not a better one.
- **JPScaravino,** for playing through nearly the whole game across several builds, and for the save state and screenshots that found some of the worst bugs.
- **JuanCraft_yt, meowcitycentral and briskydisky,** for playing it and reporting what they saw.
- xdelta3 (Joshua MacDonald), melonDS and UnityPy.

The tooling was written with LLM assistance (Claude, through Claude Code). Some of Capcom's lines are shortened to fit the DS, and that and the 29 short lines Capcom had nothing for were done with it too. I directed the work and decided what went in.

If you want Capcom's translation as Capcom made it, buy the *Ace Attorney Investigations Collection*. It's very good, and it's the reason there's anything to port.

## <a name="legal"></a>License

The tools and documents here are MIT licensed; see [LICENSE](LICENSE) and [NOTICE](NOTICE). That doesn't cover Capcom's game content or the fan translation.

There's no ROM or script in this repository. The game pictures in it are the screenshots on this page and six redrawn close-ups in `tools/cg_art_final/`, which come from Capcom's artwork (1.7.0 is the last version without those). The `.xdelta` on the release page does carry Capcom's script, and it's no use without the AAI2 Final v2 ROM. Please don't share the finished game.

*Ace Attorney* is © Capcom. This is an unofficial fan project and isn't affiliated with or endorsed by Capcom.

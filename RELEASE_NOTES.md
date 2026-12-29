Version 1.11.7 gets stuck saves moving again, and fixes wrong answer buttons, leftover fan wording in pictures and some characters' movements. Redo the patch on a clean fan-translated ROM; the game's program code didn't change.

## What this build fixes

- **Stuck saves.** A save from 1.11.3 to 1.11.5 made during Episode 1's first investigation got stuck on 1.11.6, with an empty message box or a black top screen.
- **Wrong answer buttons.** In Episodes 2 and 5 a few choices offered something unrelated, or a yes or no that didn't fit.
- **Old fan wording.** Some maps, plans and other pictures still had it, and the prison yard lit up as jumbled letters.
- **Scenes.** Some characters walked or stood differently from the original, two vanished while still on screen, and the credits pages were out of order.
- **Profiles.** A few showed an odd age, or one meant to stay hidden.
- **Build program.** It stops when a Collection file is missing or empty, and stops or warns when one is damaged. A build from source on Linux now gives the same ROM as one on Windows.
- **Small text faults.** The "Commence" banner no longer slides in with a letter cut in half, and some lines that started with a stray full stop or quote are fixed.

## Version history

- **v1.11.7** - stuck saves from 1.11.3 to 1.11.5, wrong answer buttons, leftover fan wording, character positions.
- **v1.11.6** - the Begin Investigation banner no longer stops halfway after the first Logic connection in Episode 1.
- **v1.11.5** - the DS menu title reads "Prosecutor's Gambit", and the Newspaper Clipping, its icon and two more Episode 1 newspapers carry Capcom's paper name.
- **v1.11.4** - 17 long topic buttons no longer look bold.
- **v1.11.3** - two testimony titles (Episode 5 and the last chapter of Episode 3) centred, and the Episode 3 cooking-show line that never appeared.
- **v1.11.2** - the Case 3 freeze fixed, Bigg Building, Capcom's wording on maps, plans, signs, item pictures and nameplates.
- **v1.11.1** - screams without gaps, Rook and Knight on the purse's security plan, Capcom's names on more pictures and Logic cards.
- **v1.11.0** - Case 4 crash after Lotta fixed, Mind Chess banner redrawn, touch-tap switches, coverage 99.4%.
- **v1.10.0** - two rebuttal freezes, cut-off text, DS staging, accents.
- **v1.9.1** - menu button lettering.
- **v1.9.0** - every line re-measured.
- **v1.8.6** - answer menus that froze.
- **v1.8.5** - Logic keyword cards relettered.
- **v1.8.4** - Ms. Bound's talk opens hers, not Larry's.
- **v1.8.3** - location cards laid out the DS way.
- **v1.8.2** - "John Doe" is John Doe again.
- **v1.8.1** - silent boxes stop moving mouths.
- **v1.8.0** - six pictures carry Capcom's names.
- **v1.7.0** - close-up documents use Capcom's wording.
- **v1.6.4** - highlighted terms keep color across boxes.
- **v1.6.3** - long titles no longer squashed.
- **v1.6.2** - closing quotes no longer look like apostrophes.
- **v1.6.1** - the 1.6.0 downloads were missing files.
- **v1.6.0** - Capcom's choice buttons; descriptions keep their last letter.
- **v1.5.2** - an Episode 1 hang.
- **v1.5.1** - last five fan character names.
- **v1.5.0** - official titles, Capcom's shouts, stricter coverage count.
- **v1.4.4** - ten lines that shipped cut off.
- **v1.4.3** - Episode 1 freezes at the Gourd Lake scene. Update before playing.
- **v1.4.2** - an Episode 1 freeze.
- **v1.4.1** - one line too wide for its menu.
- **v1.4.0** - Capcom's character names, everywhere.
- **v1.3.4** - a description contradicted a room's name.
- **v1.3.3** - a freeze in the Little Thief scenes.
- **v1.3.2** - setup help, no game changes.
- **v1.3.1** - three autopsy descriptions fixed.
- **v1.3.0** - last big chunks of missing text.
- **v1.2.1** - one missing line restored.
- **v1.2.0** - most missing text recovered.

## Known problems

- **Older saves.** Which choice to pick depends on the version you started or restarted your current chapter on, even if you've saved again on a newer one since. **1.11.3 or newer:** "From save point" should carry on. **1.11.2 or older, or the fan translation:** update, then choose "From chapter start", which restarts the chapter. You can finish the chapter before you update instead, but only if you started it on 1.11.2 or the fan translation. Older versions always freeze in some chapters. If 1.11.7 ever gets stuck (an empty message box or a black top screen that no button clears), "From chapter start" gets you out. Keep a copy of your save file before you update. I played 1.11.5 and 1.11.6 saves and a few older ones in an emulator; the rest comes from reading the script.
- JPScaravino has finished Episodes 1, 3, 4 and 5 (Episode 5 on 1.11.1) and the second half of Episode 2. JuanCraft_yt played all of Episode 2 on 1.11.4 and reported that everything works and looks good. They also said Episode 3 worked from start to finish, without saying which build. A lot of optional dialogue hasn't been played by anyone.
- What I checked for 1.11.2 to 1.11.6, and what nobody has seen in a running game yet, is in [TESTING.md](TESTING.md). On hardware I've gone as far as Episode 1 on 1.11.3, on a DSi and a DSPico. A late 1.11.7 test build also ran in Episode 1 on the DSPico. I haven't booted 1.11.4 to 1.11.6 there, and no original DS has been tried. One player had three crashes in Episode 2 on 1.11.3 on an Old 3DS (issue 4); I haven't seen those crashes in an emulator, and I don't know the cause.
- For 1.11.7, in an emulator: on late test builds, nearly the same as the release, I loaded old saves, played the scenes where characters' movements changed, and saw the "Commence" banner, the new answer buttons, the changed profiles, the changed close-up pictures and plans, and part of the credits. I got to most of that with test copies that jump straight there, not by playing up to it. Most of the small map labels I changed haven't been seen in the game. The sounds are the same as in 1.11.6, and I haven't listened to them on this build.
- A few pictures were too faint for me to read with confidence, so a picture or two may still carry the fan's wording. If you spot one, send it.
- "Gavelle" has no accent in Organizer descriptions and in Mind Chess, where the lettering has no accented letters.
- The fan translation remains only where Capcom's Collection has no matching text (mostly DS-only save and menu messages) or its wording doesn't fit a Mind Chess row's bar. The 29 short lines written for this port are counted separately.

**How the figure is counted.** 99.4% is the share of the script's characters that are Capcom's, measured by a tool in the repository. Based on an analysis of the game's code rather than a full playthrough, about 99.8% of the text you can actually see is Capcom's official wording. The counting changed slightly: a fan row already matching Capcom's wording now counts as Capcom's, and those 29 lines are reported separately. 1.10.0 said 98.8%; before the 1.5.0 correction it was 96.5%.

## Files

- `gk2port-windows-x64.exe` and `gk2port-linux-x64`: the build tool, with `SHA256SUMS` alongside them. `gk2port --verify` checks a finished ROM against this version's two published references: sha256 178afaa5d6925808436067dd44753c6ad7035b1be58425ed3a00f017bed56c96 (50,545,380 bytes) for the patched ROM, and 04d73a0a9fcfe305cb344ca036852ba78185a3bf5644be9f83b2518389f06c77 (50,545,916 bytes) for one the program builds, which keeps the fan's version of two newspaper pictures.
- `Prosecutors-Path-1.11.7-fan-base.xdelta` (5,673,758 bytes, sha256 82dae7edfef28774fca6e7cd5509a98da0925cf95f6dae641c005f2d20d8af61): the patch, uploaded separately and left out of `SHA256SUMS` because it carries Capcom's script.
- `GK2-v1.11.7.zip` (5,833,289 bytes, sha256 c7805d2e04672968a42d21057e07e95f1ae4c644c01c322b1bdd104c0606d14c): the same patch bundled with `xdelta3.exe`, `apply_patch.bat` (drag your ROM onto it) and a short README.txt.
- The install steps and the hashes are in [README.md](README.md), and more fixes are in [INSTALL.md](INSTALL.md).

## Credits

Thanks to **briskydisky** for reporting the stuck banner in issue 6, with a screenshot. Thanks to **JuanCraft_yt** for pointing out the bold-looking topic buttons with a screenshot, for checking renders of the new ones, and for playing all of Episode 2 on 1.11.4. Thanks to **meowcitycentral** for reporting the Case 3 freeze in issue 3 and for checking the same save on 1.9.1, which narrowed it down. Thanks to **JPScaravino** for the playtesting across several builds: their save state found the Lotta crash, their screenshot the stray Logic banner letters, and their Episode 5 reports on 1.11.1 the "Grand Tower" on the city map, the red B on a floor plan where Capcom has a W, the run-together "Man in Black" nameplate and the testimony title whose second line sat against the left edge. They also played Episode 5 start to finish on 1.11.1. Thanks also to the player on Reddit whose report started 1.11.1. The AAI2 Final v2 fan translation team did the hard part: without their patch there is nothing to inject into. This project is built on their work and keeps their ATTENTION notice in every build. The tooling was written with LLM assistance, Claude, driven through Claude Code; what ships in the ROM is Capcom's script, art and recordings plus the fan team's assets, with some lines shortened and a few short ones written for this port with the same assistance.

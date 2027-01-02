Version 1.11.8 redraws several pictures that were hard to read, and makes the game safer against a picture that loads badly. Redo the patch on a clean fan-translated ROM; this time a small part of the game's program code changed too.

## What this build fixes

- **The cake show's sign and title card.** In Episode 3, "Your 3 PM Cakestravaganza" was so blurry that the 3 PM looked like "3 DM". It's redrawn on the card and on the TV, in one of Capcom's own fonts.
- **The Breaking News banner.** It was a dark strip with tiny capitals. It's a red bar with a headline you can read.
- **The Viewing Platform ticket.** The three small lines are redrawn and easier to read.
- **The Cameraman's name.** The C on the name label is no longer squeezed.
- **One Logic card.** Capcom's card says "Brick from by snowman", which looks like a slip, so mine says "Brick near the snowman".
- **Episode title cards.** The band behind the title was see-through. It looked black anyway in the emulator, and now it really is.
- **Pictures that load badly.** If a picture comes off the card damaged, the game could keep unpacking it past the end of its space and overwrite other things in memory. In most cases it now stops at the end, but some kinds of damage aren't covered. I added this after the crashes in issue 4, but I don't know what caused those, so I can't say it fixes them.

## Version history

- **v1.11.8** - the cake show sign, Breaking News banner and ticket redrawn, a safeguard for pictures that load badly.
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

- **Older saves.** Which choice to pick depends on the version you started or restarted your current chapter on, even if you've saved again on a newer one since. **1.11.3 or newer:** "From save point" should carry on. **1.11.2 or older, or the fan translation:** update, then choose "From chapter start", which restarts the chapter. You can finish the chapter before you update instead, but only if you started it on 1.11.2 or the fan translation. Older versions always freeze in some chapters. If 1.11.8 ever gets stuck (an empty message box or a black top screen that no button clears), "From chapter start" gets you out. Keep a copy of your save file before you update. I played 1.11.5 and 1.11.6 saves and a few older ones in an emulator; the rest comes from reading the script.
- JPScaravino has finished Episodes 1, 3, 4 and 5 (Episode 5 on 1.11.1) and the second half of Episode 2. JuanCraft_yt played all of Episode 2 on 1.11.4 and reported that everything works and looks good. They also said Episode 3 worked from start to finish, without saying which build. A lot of optional dialogue hasn't been played by anyone.
- What I checked for 1.11.2 to 1.11.6, and what nobody has seen in a running game yet, is in [TESTING.md](TESTING.md). On hardware I've played the openings of Episodes 2 and 3 on 1.11.8 on a DSPico, up to where the first investigation starts. Before that I ran Episode 1 on 1.11.3, on a DSi and the DSPico, and a late 1.11.7 test build in Episode 1 on the DSPico. I haven't booted 1.11.4 to 1.11.6 there, and no original DS has been tried. One player had three crashes in Episode 2 on 1.11.3 on an Old 3DS (issue 4); I haven't seen those crashes in an emulator, and I don't know the cause. 1.11.8 has a safeguard against one thing that could cause crashes like that, but I have no proof that it was the cause.
- For 1.11.8, in an emulator: I looked at the redrawn sign, the cake show's title card, the news banner, ticket, name label and Logic card, and loaded two saves. I got to most of the pictures with test copies, not by playing up to them. I didn't play further, and nobody has played 1.11.8 through.
- For 1.11.7, in an emulator: on late test builds, nearly the same as the release, I loaded old saves, played the scenes where characters' movements changed, and saw the "Commence" banner, the new answer buttons, the changed profiles, the changed close-up pictures and plans, and part of the credits. I got to most of that with test copies that jump straight there, not by playing up to it. Most of the small map labels I changed haven't been seen in the game. The sounds are the same as in 1.11.6, and I haven't listened to them on this build.
- A few pictures were too faint for me to read with confidence, so a picture or two may still carry the fan's wording. If you spot one, send it.
- "Gavelle" has no accent in Organizer descriptions and in Mind Chess, where the lettering has no accented letters.
- The fan translation remains only where Capcom's Collection has no matching text (mostly DS-only save and menu messages) or its wording doesn't fit a Mind Chess row's bar. The 29 short lines written for this port are counted separately.

**How the figure is counted.** 99.4% is the share of the script's characters that are Capcom's, measured by a tool in the repository. Based on an analysis of the game's code rather than a full playthrough, about 99.8% of the text you can actually see is Capcom's official wording. The counting changed slightly: a fan row already matching Capcom's wording now counts as Capcom's, and those 29 lines are reported separately. 1.10.0 said 98.8%; before the 1.5.0 correction it was 96.5%.

## Files

- `gk2port-windows-x64.exe` and `gk2port-linux-x64`: the build tool, with `SHA256SUMS` alongside them. `gk2port --verify` checks a finished ROM against this version's two published references: sha256 1847b58bcc90b5dfce24d41da6481b835db77030e6eb791e6bbc16474732e247 (49,031,524 bytes) for the patched ROM, and eea3624b4e36ee2a5c9919dc2b10f81354db4748e8a2b0f8c3a33bef71e5ed69 (49,032,060 bytes) for one the program builds, which keeps the fan's version of two newspaper pictures.
- `Prosecutors-Path-1.11.8-fan-base.xdelta` (6,428,438 bytes, sha256 795da31611ef7319b5e699baddf9135fd93e4104a67137261b757ced413ba107): the patch, uploaded separately and left out of `SHA256SUMS` because it carries Capcom's script.
- `GK2-v1.11.8.zip` (6,588,512 bytes, sha256 aa4c03c06d2e1ee0d273f133ba4081313fe8319df53cdeb8406fdd6dd30a6a54): the same patch bundled with `xdelta3.exe`, `apply_patch.bat` (drag your ROM onto it) and a short README.txt.
- The install steps and the hashes are in [README.md](README.md), and more fixes are in [INSTALL.md](INSTALL.md).

## Credits

Thanks to **briskydisky** for reporting the stuck banner in issue 6, with a screenshot. Thanks to **JuanCraft_yt** for pointing out the bold-looking topic buttons with a screenshot, for checking renders of the new ones, and for playing all of Episode 2 on 1.11.4. Thanks to **meowcitycentral** for reporting the Case 3 freeze in issue 3 and for checking the same save on 1.9.1, which narrowed it down. Thanks to **JPScaravino** for the playtesting across several builds: their save state found the Lotta crash, their screenshot the stray Logic banner letters, and their Episode 5 reports on 1.11.1 the "Grand Tower" on the city map, the red B on a floor plan where Capcom has a W, the run-together "Man in Black" nameplate and the testimony title whose second line sat against the left edge. They also played Episode 5 start to finish on 1.11.1. Thanks also to the player on Reddit whose report started 1.11.1. The AAI2 Final v2 fan translation team did the hard part: without their patch there is nothing to inject into. This project is built on their work and keeps their ATTENTION notice in every build. The tooling was written with LLM assistance, Claude, driven through Claude Code; what ships in the ROM is Capcom's script, art and recordings plus the fan team's assets, with some lines shortened and a few short ones written for this port with the same assistance.

# Changelog

Version 1.11.8 improves the readability of several graphics and adds a safeguard against corrupted graphics data. Apply the patch to a clean AAI2 Final v2 ROM, not to an older version of this port.

## What's new in v1.11.8

- Redrew the "Your 3 PM Cakestravaganza" sign and title card in Episode 3, where "3 PM" looked like "3 DM"
- Redrew the Breaking News banner as a red bar with a readable headline
- Redrew the three small lines on the Viewing Platform ticket
- Fixed the squeezed C on the Cameraman's nameplate
- Changed one Logic card from "Brick from by snowman", an apparent typo in the Collection, to "Brick near the snowman"
- Made the black band behind the episode titles solid
- Added a check that stops most graphics from being unpacked past the end of their memory when the data is corrupted

The last change might help with the crashes in [issue 4](https://github.com/Akoi89/prosecutors-path/issues/4), but their cause is still unknown. It also means that a small part of the game's program code has changed.

## Version history

- **v1.11.8** - redrawn cake show sign, news banner and ticket, and a safeguard against corrupted graphics data.
- **v1.11.7** - stuck saves from 1.11.3 to 1.11.5, wrong answer buttons, leftover fan wording, character positions.
- **v1.11.6** - the Begin Investigation banner no longer stops halfway after the first Logic connection in Episode 1.
- **v1.11.5** - the DS menu title reads "Prosecutor's Gambit", and the Newspaper Clipping, its icon and two more Episode 1 newspapers carry Capcom's paper name.
- **v1.11.4** - 17 long topic buttons no longer look bold.
- **v1.11.3** - two testimony titles (Episode 5 and the last chapter of Episode 3) centered, and the Episode 3 cooking-show line that never appeared.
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

## Known issues

- Saves made partway through a chapter on 1.11.2 or older, or on the fan translation, can freeze after updating. Select "From chapter start" for those, and "From save point" if the chapter was started or last restarted on 1.11.3 or newer. [INSTALL.md](INSTALL.md#your-save) has the details, and what to do if 1.11.8 itself gets stuck. Back up your save first.
- One player reported three crashes in Episode 2 on an Old 3DS, using 1.11.3 (issue 4). I haven't been able to reproduce them.
- Some graphics may still contain fan translation text where the source image was too faint to read.
- "Gavèlle" appears as "Gavelle" in Organizer descriptions and Mind Chess, because the font used there doesn't support accented characters.
- The fan translation's text remains where the Collection has nothing to match it, mostly in save and menu messages that only the DS version has, and where Capcom's wording doesn't fit a Mind Chess row.

## Testing

All five episodes have been finished across earlier versions, by JPScaravino and JuanCraft_yt. For v1.11.8, I checked the redrawn graphics in an emulator, mostly with test copies that jump straight to them, and played the openings of Episodes 2 and 3 on a DSPico. A full playthrough is still pending. [TESTING.md](TESTING.md) covers each version since 1.11.1 in detail.

## How the coverage figure is counted

Capcom's text makes up 99.4% of the characters in the game's script files, measured by a tool in this repository. Much of the rest is never displayed, so about 99.8% of the text that can appear during play is Capcom's, estimated from the game's code rather than from a full playthrough. The 29 short lines written for this port are counted separately.

The counting changed slightly in 1.11.0, when fan translation lines that already matched Capcom's wording began to count as Capcom's. 1.10.0 reported 98.8%, and 1.4.0 to 1.4.4 reported 96.5%, before the counting was corrected in 1.5.0. [DETAILS.md](DETAILS.md#coverage) has the figures for each episode.

## Files

- `gk2port-windows-x64.exe` and `gk2port-linux-x64`: the build tool, with `SHA256SUMS` alongside them. `gk2port --verify` checks a finished ROM against this version's two published references: sha256 1847b58bcc90b5dfce24d41da6481b835db77030e6eb791e6bbc16474732e247 (49,031,524 bytes) for the patched ROM, and eea3624b4e36ee2a5c9919dc2b10f81354db4748e8a2b0f8c3a33bef71e5ed69 (49,032,060 bytes) for one the program builds, which keeps the fan translation's graphics for two newspapers.
- `Prosecutors-Path-1.11.8-fan-base.xdelta` (6,428,438 bytes, sha256 795da31611ef7319b5e699baddf9135fd93e4104a67137261b757ced413ba107): the patch, uploaded separately and left out of `SHA256SUMS` because it carries Capcom's script.
- `GK2-v1.11.8.zip` (6,588,512 bytes, sha256 aa4c03c06d2e1ee0d273f133ba4081313fe8319df53cdeb8406fdd6dd30a6a54): the same patch bundled with `xdelta3.exe`, `apply_patch.bat` (drag your ROM onto it) and a short README.txt.
- The install steps and the hashes are in [README.md](README.md), and more fixes are in [INSTALL.md](INSTALL.md).

## Credits

The AAI2 fan translation team made the patch this project is built on, and their ATTENTION notice is kept in every build.

Thanks to everyone whose reports led to fixes in the 1.11 versions:

- JPScaravino: playtesting across several versions, the save state that found the crash after talking to Lotta in Case 4, a screenshot of stray letters on the Logic banner, and the Episode 5 reports that led to fixes on the city map, a floor plan, a nameplate and a testimony title
- meowcitycentral: the Case 3 freeze (issue 3), and testing the same save on 1.9.1 to narrow it down
- JuanCraft_yt: the topic buttons that looked bold, checking the new ones, and a full playthrough of Episode 2 on 1.11.4
- briskydisky: the stuck banner in Episode 1 (issue 6)
- The Reddit player whose report started 1.11.1

Claude Code was used to develop the porting tools, to shorten some of Capcom's text for the DS and to write the 29 short lines that have no equivalent in the Collection.

# Build Notes

This file is the full technical record of every release: the exact defects found, how they
were measured, what changed byte for byte, and the coverage figures behind each version. It
exists because RELEASE_NOTES.md is now written for players, in short entries. Everything that
used to live there is kept here in full.

Port Capcom's official English localization of *Gyakuten Kenji 2* into the Nintendo DS ROM.

**99.4% of the script's text is Capcom's writing** (measured by `tools/coverage.py`;
the exact unit count is in the v1.11.0 entry below). 1.10.0 said 98.8%, 1.5.2 said 93.9%, 1.5.1 said 94.3%: four tutorial
lines went back to the fan text in 1.5.2 and twelve description rows in 1.6.0, see below. Earlier notes said 96.5% and, before that,
98.4%; see the 1.5.0 entry for why the counting changed. The remainder stays in the AAI2
fan translation; DETAILS.md says exactly why, and which parts.

## v1.11.8: redrawn pictures, picture decoder guard

Changes against 1.11.7. The patched ROM is 49,031,524 bytes, sha256 1847b58bcc90b5dfce24d41da6481b835db77030e6eb791e6bbc16474732e247; one the program builds is 49,032,060 bytes, sha256 eea3624b4e36ee2a5c9919dc2b10f81354db4748e8a2b0f8c3a33bef71e5ed69. Both were built on Windows from files extracted earlier, and `--verify` prints MATCH for each. The patch was applied to the real fan ROM with the bundled `xdelta3.exe`, by hand and with `apply_patch.bat`, and gave the first of those.

Files that differ: `jpn/idlocal.bin` 74; `jpn/logic_keyword_local.bin` 132 and 266; `jpn/opening_local.bin` 0 and 13; `jpn/title_local.bin` (version text); `jpn/upcut_local.bin` 96, 134, 136, 138, 140 to 200, 216 and 217; and arm9. arm7, the overlays and every other file are identical. The ROM is 1,513,856 bytes smaller, nearly all of it because the 60 zoom frames 140 to 199 compress better now.

**Redrawn pictures** (`tools/art_touch.py`, data in `tools/art_touch.npz`, step 7m). The lettering is set in the Collection's own fonts at native size and placed as finished pixels; nothing is scaled. Each source picture and palette is checked before it is replaced, and a damaged data file stops the build.
- The line "Your 3 PM Cakestravaganza" on the Episode 3 card (`opening_local` 13) and on the TV frames (`upcut_local` 96, 134, 136, 138, 140 to 199), in Mode Mina Large B. 1.11.7 had Capcom's high resolution logo scaled down. Pixels outside the title line are 1.11.7's.
- The news banner (`upcut_local` 216): a red bar with the headline in two lines, in UD Kakugo M. It uses 21 colours of palette 217 that were unused; `bufcheck.py` allows those and no others.
- The ticket (`upcut_local` 200): three small lines in UD Kakugo M.
- The "Cameraman" nameplate (`idlocal` 74, `tools/plates.py`): the fan font's full C.

**Logic card** (`tools/logic_names.py`, `logic_keyword_local` 132 and 266). Capcom's text is "Brick from by snowman" (Japanese: 雪だるまの近くのレンガ, "the brick near the snowman"). The port now says "Brick near the snowman". This one is my wording, not Capcom's.

**Title band** (`tools/title_text.py`, `opening_local` 0). The band behind the episode title was filled with the transparent index; it is now filled with the picture's black, index 15.

**Picture decoder guard** (`tools/arm9_guard.py`). 18 words of the arm9. The two LZ11 decoders stop when the declared size is reached, where the originals could run past it on damaged data and write over the next heap block, and the loaders take that size from the archive table instead of from the packed data. The arm9 is packed again into the same 327,764 bytes. `bufcheck.py` check y compares it with the fan's arm9 plus those 18 words, and `tools/check_packed.py` checks that all 3,743 packed entries in the 34 archives are LZ11 and carry the size in their table. `--any-rom` leaves the guard out when the ROM's code isn't the expected one.
Tried by running the game's loader in a CPU emulator: 19,220 clean loads gave the same result before and after. With a 16 KB block swapped, the old code damaged the heap or crashed in 3,523 of 3,693 loads (95 percent). The new code, in a separate longer run, did so in 0 of 6,532 and 0 of 4,172 (`com/bustup.bin` 149 to 160 and 179 to 194) and 0 of 2,560 (`com/mapchar.bin`). In 29 of those 2,560 the table itself was damaged and the game got no memory block for the picture; the old code has the same failure. Not covered: a damaged archive table, the decoders that write to video memory, and other kinds of bad reads. This was added after issue 4, whose cause is still unknown.

**Checks.** `audit_item_pics.py` now compares 118 pictures, up from 50. The 68 new ones (66 in `upcut_local`, the Episode 3 card and the episode title band) have to match the approved pictures (`audits/art_touch_approved.json`). `romdiff.py` accepts an arm9 that differs by the guard and nothing else. `test_bufcheck.py` has new cases for damaged arm9 bytes, a cut ROM and damaged tables.

## v1.11.7: saved places, answer buttons, leftover pictures, scene values, checks

Changes against 1.11.6. The patched ROM is 50,545,380 bytes, sha256 178afaa5d6925808436067dd44753c6ad7035b1be58425ed3a00f017bed56c96; one the program builds is 50,545,916 bytes, sha256 04d73a0a9fcfe305cb344ca036852ba78185a3bf5644be9f83b2518389f06c77. The patched one was built with a full extraction on Windows and on Linux; the other from the same extracted files on both, and by the finished program with a full extraction on Windows; and `--verify` prints MATCH for each. The patch was applied to the real fan ROM with the bundled `xdelta3.exe` and gave the first of those.

**Saved places (Episode 1, first investigation).** A save stores entry, string and unit offset, and nothing checks the version. 1.11.6 took three units out of spt entry 4 string 4, so 1.11.3 to 1.11.5 saves made after that point resumed three units off and the thread ended or lost commands. `inject.SAVE_PADS` puts three units back, `{E041}{E107}<3>`, in front of the `{E20D}` that was already there: `{E041}` is the orange the card turns on anyway, and no box opens. An earlier test build used `{E20D}{E107}<3>`; the engine moves a row once for every `{E20D}` in it, so "Gourd Lake" ended up against the right edge. I saw that on a console, and the build and `audits/audit_centring.py` now stop on a second `{E20D}` in one row. `SAVE_PADS` also stops the build unless exactly one place matches. On an earlier test ROM (sha256 74c4ef1f..., the same as the final one except for one unit of that pad and the cooking show line below) in melonDS two 1.11.5 saves played past both spots where 1.11.6 sticks and into Mind Chess, one of them saved again on 1.11.6 in free roam got past both spots too, two 1.11.6 saves (free roam and mid-talk) loaded clean and played on, and "From chapter start" got out from the stuck save. START does nothing while 1.11.6 is stuck, so no save can be made there. 1.11.3 and 1.11.4 saves are from the script only, and so is most of what is said about 1.11.2 and older.

**Answer buttons.** The four strips are described under Leftover pictures below. `audit_choicearg.py` now compares a strip whose operand differs from the Japanese row with the Japanese row's strip.

**Screen values and waits** (`tools/inject.py`). `DS_VALUE_ARGS` takes the walk, camera, position and portrait operands (`E111 E133 E13C E13D E13F E140 E142`) and the staff roll page (`E254`) from the fan script where the command counts match; the Collection's values are for a wider screen. No length changes. `WAIT_FIXES` lengthens two waits without changing the rows' length: entry 276 (a character was deleted while half on screen) and entry 356 (another was hidden too early).

**Profiles.** Four profile headers: "Age: dead" reads "Deceased", and one hidden age reads "Age: ??".

**Linux build.** `title_text.py` and `choice_strips.py` load their fonts with `ImageFont.Layout.BASIC` (Linux picked raqm and placed titles and buttons differently). The same FMOD version decodes 20 voice clips one step apart on Linux, so `voices.DECODE_ROUNDING` brings that decode to the Windows one, and CI pins the decoder. A full Linux build from source gave the same ROM as Windows.

**Build program.** `collection_check.py` and `collection_hashes.py` hold the names and sha256 of the files extraction writes. A missing, empty or cut file stops the build by name; a changed one is a warning at the end. `-o` without `.nds` gets it added, and a full disk or no permission gives a plain message. After an extraction change run `collection_check.py --write`.

**Checks.** The audits were rewritten so that a missing scene, wrong evidence id, wrong answer or wrong jump fails them and comparing nothing is not a pass (`audits/auditlib.py`, `accepted_cmdloss.py`, `audit_old_words.py`). CI now also runs the tests that need no ROM.

**"Commence" banner** (`tools/mindchess.py` `commence_chunks`, `jpn/idlocal.bin` 25). Tile column 128 cut through the second m while the halves flew in. The word moves 13 px left so the cut falls on outline only, and the objects move back by the same amount, so the banner at rest is unchanged. New `bufcheck` check z (no letter fill on the cut columns) has a planted fault in `test_bufcheck.py`.

**One line in the Episode 3 cooking show** (`tools/linefix.py`, entry 206 string 8). The wrapper left one short word alone on the middle row. The first break moves up to the end of the first sentence; only breaks, a centring code and a space change places, and the row keeps its unit count. `linefix.py` rows can now be given as slices of the row's own units, and `inject.py` prints a warning when a listed row does not apply. The build log reads "dialogue lines re-broken to fit the proven budget: 2  (fallback: 0)".

**Lines starting with punctuation** (`tools/dstext.py` `keep_marks`, run from `inject.py` on non-fan rows). The wrapper split a word at a colour code, so 16 rows had a mark cut from its coloured word: a line or box text starting with a full stop, question mark, closing quote or ellipsis, or, in two rows (95/13, 111/0), an opening quote left at the end of a line. The line break now moves to the space before the coloured word; unit counts and command offsets are the same (313/6 goes from 2 lines to 3). `audit_typography.py` has two new classes that are never allowed: a mark, and a quote, cut from its coloured word.

### Leftover pictures

Leftovers found by comparing the 1.11.6 pictures with Capcom's, in two batches. Against 1.11.6 these entries change: `jpn/upcut_local.bin` 8, 9, 18, 19, 60, 100, 210, 238, 242 and 276 (9 and 19 are palettes, their colours only reordered); `jpn/idlocal.bin` 282, 288, 328, 337, 340, 343, 346, 352, 373, 374, 402 and 403; `jpn/cutobj_local.bin` 4, 8, 10 and 16; `com/upcut.bin` 318; `jpn/logic_keyword_local.bin` 190 and 231; `jpn/modelitemlocal.bin` 1. The first batch is the four below.

- **The Yard highlight on the prison plan** (`jpn/cutobj_local.bin` 4, cell 55; `plan_labels.HIGHLIGHT4`). The game lays a pale blue patch over the yard of `upcut_local` 40, with holes in it where the label is. The holes still had the shape of the fan's "Courtyard", so 32 pixels of "Yard" were covered and 209 holes showed beside it. The patch is now cut to the label the build draws.
- **"Lift" is "Elevator"** on the statue room plan (`upcut_local` 238; `plan_labels.PLAN_EDITS`).
- **The contest venue plan** (`upcut_local` 100; `cg_names.py`) had kept "Gardens", "Patio" and "EV". It now reads "Garden", "Hall" and "EL", placed as on its twin 102. Its stored stream is literal only, so 100 is in `ITEM_UPCUT_BIG` with 210 and 242.
- **The keycard log** (`upcut_local` 242; `cg_names.py`). "Gavèlle, Verity" sat two rows low: the working notes gave the baseline as 64, but the code said 66. The column line now also runs through the last row, 191, on 210 and 242.

`plan_detect.py` now reads entry 100 and the highlight as well, and knows "Lift" as an old word. On 1.11.6 it reports all of the old labels; on the new pictures it reports nothing to fix.

`cg_names.py` now checks that 100, 210 and 242 and their palettes are the fan's before it draws (`FAN_SHA256`), because it erases its boxes without looking at what is in them. Anything else stops the build; with `--any-rom` the picture is left alone and the log says so. `audit_item_pics.py` covers 100 as well.

A second batch, on top of those four, redraws names that still had the fan's wording: eight map pieces and title strips in `jpn/idlocal.bin` (282, 288, 328, 337, 340, 343, 346 and 352; `plan_labels.py`, classes `names` and `gourd`), the box sprite's label in `jpn/cutobj_local.bin` 16 ("Clothes Box") and the green marker in `cutobj_local` 10, which now reads T like Capcom's (`marker_letters.py`). Among others I changed "Meeting Room" to "Committee Chamber", "Tower Plaza" to "Plaza", "President's Plane" to "Presidential Plane" and "Hallway" to "Corridor". `bigg_detect.py` now reports a lone "Tower" too. The same batch puts "Orphanage" on `com/upcut.bin` 318 where it said "Main Hall", and draws the weight plate in `cutobj_local` 8 blank like the Japanese one, from a small shape in the code, so the build needs no Japanese files. To fit the fan's slots, 318 and map 328 go through a new exact compressor (`lz11.compress_exact`); the ordinary one came out 32 bytes over on 318. The small map font's p had no tail, so I gave it one the depth of the g's. The tests are in `tools/test_picture_names.py`. One thing I left alone: the garbage sign on `com/upcut.bin` 276 and 284. Of these pictures I have since seen the Yard highlight, both plans, both keycard logs, the "Orphanage" picture and the plane label in an emulator, most of them on a test copy that puts the pictures up one after another. The other map pieces and title strips, the box and the marker haven't been seen in a running game.

A few smaller picture faults are fixed the same way. The grey smudge after "Rook" on `upcut_local` 8 and 18 is gone (`cg_art_final`). The plan printed on the bag is made from the same picture, so five of its pixels in `jpn/modelitemlocal.bin` 1 change too. The breaker panel (`upcut_local` 60) now says "YARD", "CAMERAS" and "HIGH VOLTAGE", lettered with the fan's own plate letters (`item_pics.py`). Under the chess board on 276 I put the fan's row of letters back, because Capcom's lost its g and d when shrunk. "Keycard" no longer reads as two words: the wide gap after a y came from the one place the fan set it before an apostrophe (`logic_font.py`), and "Rock crystal stands" tightens up with it. I also closed some holes in the checks: the script buffer check now refuses a missing script entry, the old wording detector counts pictures the build left alone and stops on one it can't read, and the item picture audit fails on a box that came out one flat colour.

Four choice strips in `jpn/idlocal.bin` also take other wording (`select_strips.json`): 373 "There is a problem" (was "Yes, it does."), 374 "There are no problems" (was "No, it doesn't."), 402 "Blood" (was "The location of the murder") and 403 "Metal detector" (was "The time of the murder"). The fan patch reuses 402 and 403 for questions whose retail strips say something else.

## The 1.11.6 programs, rebuilt (2026-12-23)

The 1.11.5 and 1.11.6 programs could not finish a normal build. Step 7i stopped with `patch newspaper_patch_2 is not available`, because `tools/newspaper_patch_2.py` and `newspaper_patch_20.py` are kept out of the repository and CI builds from the repository. `--selftest` passed all the same. The xdelta was made from a tree that has the files, so it was never affected.

Now a page whose patch file is missing keeps the fan's picture, whole (`item_pics.skipped_newspapers`): `jpn/upcut_local.bin` entries 2 and 20. The build says so at the end, `--selftest` says so too, and `--verify` knows a second reference for that ROM: 50547616 bytes, sha256 08ccb5dcf0c9a706f7f414d8406a856c205c44105d822e743d3d4ba2e13f6025. With the files present the output is still 14d2fe82645442bab8e013fe863381e3affd1acb4c4d90158fec886d64f77aed.

Also fixed: the build works in a `.building.nds` file and renames it at the end, so a failed build leaves no half-built ROM; the check that the output isn't the fan ROM compares the files instead of the spelling of their names (`base.nds` and `BASE.nds` are one file on Windows); and a folder name with square brackets no longer hides the Collection or the fan ROM.

## v1.11.6: the Gourd Lake location card no longer opens an empty box (issue 6)

Reported by briskydisky on GitHub issue 6: in Episode 1, after the first Logic connection, the "Begin Investigation" banner on the top screen stopped halfway, two pieces of lettering stuck at the edges, until A was pressed. Cause: spt entry 4, string 4 (the Gourd Lake / Lakeside Stage card) carried an extra `{E102}{E107 3}` straight after the card's own `{E101 FFFF}` opener, which is an empty message box waiting for A. The raw Capcom string has no `{E102}` there: `{E101<FFFF><3F>}{E20D}{E107<2>}{E041}Gourd Lake - Lakeside Stage{E040}{E107<2>}{E229}{E102}`.

Where it came from: `tools/dstext.py` `convert()`, the `LAYOUT_ROW` branch ("a {E20D} card row starting a new box-run"). The card follows prose that ends in a non-clearing `{E106}`, so the buffer holds the prose, the `{E1E0}` staging and the card's own `{E101 FFFF}`. The branch flushed the buffer and then always appended `WAIT_BREAK` + `{E107 3}`, which landed right behind the card's opener. A first attempt that skipped the split altogether re-wrapped the prose into two boxes and was dropped. The fix is a helper, `_card_box_open_after_text(buf)`, true when an `{E101 FFFF}` is buffered after the last word; the branch still flushes the prose exactly as before and only skips its own `{E102}{E107 3}` in that case.

New `bufcheck` check t (`check_card_boxes`, called from `check_blobs`, printed as "(t) 1515 {E101}<FFFF> card boxes, 0 closed straight away by {E102}"), with a negative test in `tools/test_bufcheck.py`. The letter is t because there is no check r. It raises on the 1.11.5 script (first hit entry 4 row 4) and passes on 1.11.6. It only looks for an `{E102}` directly behind the opener, which is the shape of this bug. Counted separately with a scan over three scripts: the fan's 1,515 cards have 0 such boxes, the Japanese 1,561 have 0, 1.11.5 had 1.

The ROM differs from 1.11.5 in `jpn/title_local.bin` (one byte, the version character), in spt entry 4 string 4 (2,072 to 2,069 units: `{E101}<FFFF><3F>{E102}{E107}<3>{E20D}` became `{E101}<FFFF><3F>{E20D}`), in the ROM size field at 0x80 and the header CRC at 0x15e. All 465 spt entries were compared; arm9, arm7 and the overlay tables are identical. Output ROM 50,547,080 bytes, sha256 14d2fe82645442bab8e013fe863381e3affd1acb4c4d90158fec886d64f77aed. Patch `Prosecutors-Path-1.11.6-fan-base.xdelta` 5,636,938 bytes, sha256 1f71bd05dd4a9c9c5c01fb9d9f7d55588363b3fc91c2a625b5f8f4e1085ba668 (`xdelta3 -e -9 -A -f -s <fan> <rom>`); bundle `GK2-v1.11.6.zip` 5,794,700 bytes, sha256 c378c9ea9b762a4eabf2afa7c942e82cfef43c390c7db224554140420b455a98. The fan base ROM hash is unchanged (08e1f7af...). Coverage re-measured with `python tools/coverage.py out/GK2-v1.11.6-official-english.nds`: 1,822,768 of 1,832,983 character units, 99.4%, the same as 1.11.5.

Checked: `build.py --skip-extract` and `--verify` (MATCH), `--selftest`, `test_bufcheck.py` (548 negative tests raised), the xdelta decoded on the real fan base and from the zip with the bundled xdelta3.exe. In melonDS, from a save at that scene, after the fade with no button pressed: banner gone, the orange "Gourd Lake / Lakeside Stage" card in its box for 16 identical frames over six seconds, then one A types Gumshoe's next line; 1.11.5 on the same save shows the banner stuck over an empty box. One run each. Not checked: the banner sliding in and out on camera, a run on hardware, an old save loaded on 1.11.6, the 1.11.5 audits beyond bufcheck, selftest and verify, and the frozen exe build of this version. As with 1.11.5's patch, a header-scrambled copy of the fan ROM is not accepted by the xdelta (the README names the exact source hash).

## v1.11.4: choice strips no longer double drawn

Reported by JuanCraft_yt with a screenshot: long topic buttons in the conversation and decision menus read bold beside the lighter Present / Court Record / Back buttons. Cause: `tools/choice_strips.py` fits a strip by trying 14, 13, 12, 11 and 10 px and condensing the rendered text down to `CONDENSE` of its width before stepping down a size, and it drew every glyph twice, a pixel apart, below `BOLD_BELOW` px. With `CONDENSE` 0.88 and `BOLD_BELOW` 14, 17 strips were too long for 14 px and came out double drawn.

The fix is two constants: `CONDENSE` 0.88 to 0.80, and `BOLD_BELOW` 14 to 0 (never double draw). 17 of 297 strips change, ids 443 445 495 496 540 543 557 577 578 585 598 599 645 647 652 657 659 in `jpn/idlocal.bin`. 13 of the 17 now fit at 14 px, condensed and single drawn. 495, 557, 578 and 647 still step down, to sizes 13, 13, 13 and 11, and are single drawn too. The other 280 strips are unchanged from 1.11.3.

The ROM differs from 1.11.3 only in `jpn/idlocal.bin` and `jpn/title_local.bin` (the version text, v1.11.4), both the same size as before. Output ROM 50,548,652 bytes, sha256 9976557066054cb3267699f2d0a6adf882814bb4686be229d82bd1af204854d4. Patch `Prosecutors-Path-1.11.4-fan-base.xdelta` 5,547,393 bytes, sha256 6f7a7bbb6e9222fee205587e5faa7ae78eabbaf50d7c370ba6fdc9080219e209; bundle `GK2-v1.11.4.zip` 5,705,133 bytes, sha256 e6b3fb43e313694790e1f763fb7f7f445a135940e0d10788a7354d729da43113. The fan base ROM hash is unchanged (08e1f7af...). The build tool changed only in its version number and reference hash.

Checked: every button as a rendered picture, and all 297 measured to fit their box. JuanCraft_yt looked at renders of the 17 new strips ("significantly better") and played all of Episode 2 on 1.11.4 with no problem. Not checked: each button in a running game, and no boot of 1.11.4 on a DSi or a DSPico. The Episode 2 crash report (GitHub issue 4) is not addressed by this release.

## v1.11.3: centred lines at two widths (a title row that printed flush left, and a cooking-show row that ended its box)

This release is the `next` branch of `port`: four fix commits on top of 24b60a5 (the 1.11.2 docs commit), in tree order 1a0b70c (engine offset 10), 60293cb (review fixes, build output unchanged), 1a3a0b7 (engine offset 0) and 0b37856 (the refusal message names the real offset, build output unchanged), plus the version and reference-hash commit 2e92cef. Text only. Exactly five strings of `jpn/spt.bin` change, none in wording, no picture changes, and the coverage figure is the one of 1.11.2 (99.4%, 1,822,768 of 1,832,983 character units, `tools/coverage.py`). The executable changed because the converter did, so every patch made from an older release has to be redone.

### What it looked like

**Episode 5 testimony title** (DS entry 327, strings 0 and 1; the title appears twice). Reported by JPScaravino on Discord on 2026-10-10, on 1.11.1, with a screenshot: in "-- The Murder" / "of the So-Called "President" --" line 1 was centred and line 2 sat against the left edge. Measured on the rig from his own save: line 1 spans x80 to x175 (margins 78 and 78), line 2 spans x9 to x224 (216 px of ink, margins 7 and 29, about 11 px left of centre).

**Episode 3 last-chapter testimony title** "-- Why You Can't Arrest Me --" (DS entry 199, strings 1 and 3; Collection `sce2_c8_0b`). A single row 220 px wide, the same fault: it sat at the left edge instead of centred, about 10 px left of centre by the offset arithmetic below (measured on test rows of 219 and 220 px: flush rows start at x9, centred ones at x18 to x20). Nobody reported it. It was found by scanning every centred row of the game after the first report.

**Episode 3 opening, the TV cooking show** (DS entry 206, string 8; the show that follows the "Turnabout Legacy" episode card, Collection `sce2_opening`). The host's box reads "Iiit's cooking time! Are you ready" / "to" / "make something special together?". On 1.11.2 the first two rows print and the third never does: the box stays at two rows for about 2.5 s and the scene moves on. This is a second, worse form of the same fault, found while checking the first (the rig showed that a box whose first row was affected printed completely empty).

### Cause

Centred text is written with the code `{E20D}`. At runtime the engine replaces it with `{E050 n}` in its laid-out text buffer, with n = (240 - width) // 2 and width the row's width in pixels in the dialogue font (the fan font's real glyph advances, `fontwidths.widths`). Two values of n collide with control units the engine reads in the same stream: n = 10 is 0x000A, the newline unit, and the row is drawn flush left; n = 0 is 0x0000, the end-of-text unit, and the row and everything after it in that string never print. n = 10 is a row 219 or 220 px wide; n = 0 is a row 239 or 240 px wide. Entry 327 line 1 is 99 px (n = 70, fine), line 2 is 219 px (n = 10); entry 199 is 220 px (n = 10); the cooking-show third row is 239 px (n = 0). The fan ROM has no row at n = 10.

The save file hid it for a while. Resuming a game with a box open ("From save point") restores that box from the save's laid-out text buffer (save offsets 0x290C and 0x978C, fullwidth UTF-16, two copies), so no ROM edit changes the box that is open when the save was made. The tester's save had the Episode 5 title open, and the first three rig rounds (variant ROMs V0, V1, V2, then the in-place variant V1i) all showed the old layout, pixel for pixel. Reading the buffer in the save is what showed `{E050 70}` for line 1 and `{E050 10}` for line 2. The following rounds put the test rows in the boxes after the restored one.

### Rig evidence (melonDS, title stamp checked on every run)

- Round 4 (rows at known widths in the statement boxes after the title): A219 n10 and A220 n10 flush at x9; B217 n11 (x20 to x234) and B221 n9 (x18 to x236) centred; static `{E050 11}` (219 px) and `{E050 9}` (220 px) centred, x20 to x236 and x18 to x235.
- Round 5: n12, n13, n14 and a static `{E050 13}` all centred (x21 to x23 starts, centre 127.0 to 127.5).
- Round 6: n = 0 rows (239 and 240 px) printed an EMPTY box, and a static `{E050 1}` row after one in the same string vanished too; rows at n = 1 and n = 2 printed and centred (x10 to x245 and x11 to x244). No hang or crash.
- Round 9 (cooking show): the box's text was transplanted into the first box of entry 258 from an Episode 4 chapter-start save (chapter start), because swapping a whole cutscene entry does not work (the scene's own sequence drives the boxes). 1.11.2: rows 1 and 2 print, row 3 never appears, the box stays at two rows from about 5.7 s to 8.2 s after load and the next box follows. Fix: all three rows print, row 3 first appears at about 5.7 s and spans x9 to x245 (margins 7 and 8). Rows 1 and 2 are identical on both ROMs.
- Round 10 (a test ROM with two real rows and three synthetic ones): "-- President Wang's Testimony --" (n = 1) and "What shall we make today, kids?" (n = 1) print and centre; synthetic rows at n19 and n30 centre; n25 starts at the right x (34) but was still printing when the borrowed cutscene's timer replaced the box, a test artefact and not a defect.
- Proven fine on the rig: n = 1, 2, 9, 11, 12, 13, 14, 19, 25, 30 and 70 (70 is the first line of the Episode 5 title). Proven broken: 0 and 10. Not rig-tested but used by the fan's own shipped rows on the same engine: 4, 5, 8, 20, 21, 22, 24, 28 and 32 (a row of the High Prosecutors' Offices card).

### The fix (commits 1a0b70c, 60293cb, 1a3a0b7, 0b37856)

`tools/dstext.py`: `BAD_CENTRE_OFFSETS = {0, 10}`; `centre_rows`, `static_bad_offsets` and `fix_centre_offsets`. A row at n = 10 gets a static `{E050 11}` in place of its `{E20D}` (the engine draws a static `{E050 11}` centred: round 4). A row at n = 0 loses its `{E20D}` and starts at the margin, which is where n = 0 would have put it (the row is plain text at the left margin, 239 px of a 240 px line). A row wider than the line (n below 0) raises. `convert()` refuses a static `{E050 0}` or `{E050 10}` and names the actual offset in the message (0b37856).

`tools/inject.py`: the pass runs after the hash-guarded passes (`sentence_breaks`, `e11c`, which key on the `{E20D}` row) and before `rowsplit`, which sizes rows against a fixed slot buffer and so has to see the one extra unit. `check_centring_container` is the build gate: called right after the container is built, it re-measures every `{E20D}` row of the final container, continuation strings included, and fails the build on any row at n = 0 or 10 or below, and on any static `{E050 0}` or `{E050 10}`. Both the pass and the gate raise if the dialogue font's real advances are not loaded, instead of skipping (60293cb). Build log: "centred rows moved off an unusable offset: 5" and "centring gate: 409 {E20D} rows measured, none at an unusable offset". `tools/rowsplit.py` has a docstring note on where the pass runs.

`audits/audit_centring.py` (new, 18th audit) measures the same thing on a finished ROM: on 1.11.2 it reports 414 centred rows and 5 BAD (the four n = 10 rows and the 239 px n = 0 row), on the new build 409 rows, none BAD, none static BAD, 17 row-start static `{E050 n}` rows (13 on 1.11.2). `audits/audit_fixtures.py` gains three fixtures (the title row turned back into `{E20D}` at n = 10, the static 11 changed to 10, a planted 239 px `{E20D}` row in entry 206 string 8): 23 of 23 detected, each with a clean exit 0 and a dirty exit 1. `audits/audit_cmdloss.py` counts a row-start `{E050 11}` in the strings the port writes as the `{E20D}` it replaced, so its `{E20D}` line stays at 387 with 5 lost, as on 1.11.2; the removed `{E20D}` of entry 206 string 8 does not show because the fan's string already had no more `{E20D}` than the port keeps.

### The five strings

Against the 1.11.2 release, a string-level diff over 10,738 strings (the refuter's, round 2) gives exactly these, each one unit changed:

- DS 199 string 1 and string 3: `e101 ffff 003f [e20d] e107 0001 e041` becomes `... [e050 000b] ...`.
- DS 327 string 0 and string 1: `ff45 ff52 000a [e20d] ff4f ff46 ff3f` becomes `... [e050 000b] ...`.
- DS 206 string 8: `ff54 ff4f 000a [e20d] ff4d ff41 ff4b` becomes `ff54 ff4f 000a ff4d ff41 ff4b` (93 to 92 units; the third row, "make something special together?", is 239 px).

The ROM differs from the release only in `jpn/spt.bin` (5,640,986 to 5,640,992 bytes), plus the header's ROM size (0x80) and header CRC (0x15E and 0x15F); arm9 and arm7 are identical. The build with these commits is `b48410a640b955195495aa263412a57e1f9fa65850eb3320ad5e067db0df31ca` before the version bump (built twice by the builder and twice by the refuter, identical each time). The ROM in the release carries the 1.11.3 version string and its own reference hash: f75be832ad759472f909f4e9f9881cb02ef441cf653556178140cca471e16ede, 50,548,652 bytes (built twice, identical; the frozen exe from the CI PyInstaller command reproduces it by full extraction from the Collection).

### Scan of every file

A scan searched every file of the 1.11.2 filesystem plus `dump/external/arm9_dec.bin` for the unit `0xE20D` and for a static `{E050 n}`, as little-endian UTF-16, raw and XOR 0x55AA, at both byte alignments. Centred text exists only in `jpn/spt.bin`: 414 rows. The rows at n = 10 are exactly the four above and the fan ROM has none; a row at n = 13 (0x0D) exists in 1.11.2 (entry 74, strings 0 and 1, "-- Finding the Corpse, Pt. 2 --", 214 px) and was checked on the rig (round 5, n = 13 centres). The static `{E050 n}` arguments in both ROMs are 3, 5, 6, 7, 9, 22, 28, 36 and 42 (none at 10 or 13). The single 1.11.2 row at n = 0 is the cooking-show one; it was found after that scan, from round 6 and `audit_centring`. Re-measured on the final build: no row at 219, 220, 239 or 240 px.

### Checks run

Builds twice, byte-identical, split manifests identical. `--selftest` passed. Coverage unchanged. The other 17 audits give logs identical to 1.11.2's apart from the ROM name; `tools/test_dstext_scream.py`, `test_lz11.py`, `bufcheck`, `plan_art` and `props` pass; `test_bigg_ground`, `test_marker_letters` and `test_city_labels` pass with the fan ROM. Two reviews by the Opus refuter: both ACCEPT, no must-fix; round 1's should-fixes are 60293cb, round 2's is 0b37856. All commits are by Akoi89 with the noreply address and no trailer.

### Not seen on screen

The fixed Episode 5 title and the fixed Episode 3 title in their own scenes. The tester's save restores the old Episode 5 box from the save file (above), and reaching entry 327 from a chapter start is about 1,200 boxes of play. What was seen: the same fixed-position form (`{E050 11}`, `{E050 9}`, `{E050 13}`) on test rows at several widths, the real "-- President Wang's Testimony --" row (n = 1), and the cooking-show box on 1.11.2 and on the fix. Hardware: I booted the release ROM on a DSi (TWiLight Menu++) and a DSPico, past the opening movie and into play in Episode 1 on both.

## Unreleased: nameplate spacing, faces and margins (tools/plates.py, check k, audits/audit_plates.py)

A tester saw the Man in Black plate read "ManinBlack" in a narrow face. Cause: `Plates.compose()` took the first of four layouts that fit 43 px, and the condensed layout also cut the word space to 1 px (a 2 px word gap beside 1 px between letters, with the 1 px "i" in the middle). The text was also centred on columns 52-94 while the visible bar is the fill at columns 51-92 (columns 50 and 93 are its darker border), so all 28 redrawn plates sat about 1.5 px right of the fan's centring, Stand Owner (43 px) ended on the border and Excelsius touched it. The 1.11.1 condensed capitals (B C L O S T) were also six rows tall against the fan's seven, so they floated one row above the baseline.

What changed. Three tiers, all in the fan's own letters, each used only where the name does not fit the one before: the normal face (1 px between letters, the fan's wider 2-3 px tracking on short names, as its own plates have: 3 px up to 30 px of ink, 2 px up to 37), the fan's long-name face cut from its Announcer and Bodyguard plates (Carcerato, Laguarde, Tangaroa, 38-41 px), and a thin 3 px face for Cameraman, Man in Black and Stand Owner. Word gap 3 (the fan's, seen on von Karma, de Killer and TV Crew). Text is centred on columns 51-92 with the odd pixel on the left, as the fan does. The thin letters are cut from the fan (e, r from Announcer, n from von Karma, k from Shopkeeper, t from Courtney, w from Sahwit; i, l, m shared), or the fan's 4 px letter with one repeated column dropped (B and d from Bodyguard, C from Courtney); only M (5 px), O (3 px), S (3 px), a and c are drawn, at native size, capitals seven rows (the fan's S with a column dropped wobbles, so S is drawn with flat strokes). The narrow face uses the fan's 7 px T with one outer column off each end (a 5 px bar), because the 7 px bar was visibly heavier than the 4 px letters of Tangaroa. Man in Black keeps 1 px of margin on each side with word gaps 3 and 2 (ink 40); Stand Owner needs word gap 2 and a 3 px O to fit at all (ink 42, margin 0/0, like the fan's Edgeworth). Both are listed in `plates.THIN_EXCEPTIONS`.

Storage. The 28 plates are stored as real LZ11 instead of literal-only (708 bytes each): 23 fit inside the fan's slot, 5 exceed it by 4 to 8 bytes (Carcerato 232 of 224, Laguarde 228 of 224, Shaun 200 of 192, Excelsius 228 of 224, Ringer 200 of 192), so the rule "stored no larger than the fan's" cannot hold for all; `bufcheck.PLATE_STORED_OVER` lists those five with their limits, each far inside the 708-byte form that ran in 1.11.1. Decoded sizes are the fan's and only tile data differs. Check k also requires every other plate slot (27-86) to be the fan's bytes, and `tools/test_bufcheck.py` section k has 15 negative tests that raise and one boundary case that passes. `audits/audit_plates.py` (with `--selftest`) reads the plates back out of a ROM and fails on ink on the border, a margin below the fan's smallest (0) or a left/right difference above the fan's (1), letters that touch or split, a word gap below 3 without a listed exception, a listed plate whose word gaps are not exactly the listed ones (Man in Black at 2 and 2 fails), a stale exception, and any pixel a redraw may not change. Run on the 1.11.1 build it reports 34 failures; on this build none.

## Unreleased: the 1.11.2 branch, tool by tool (maintainer reference)

This is the `next` branch from df00144 (the 1.11.1 docs commit) to e4bff48: ten commits, in tree order 0dc1fa6 (Case 3 freeze), a990af6 (nameplates), d30739e (Bigg Building, city labels, marker letters), c263d62 (item pictures), 6971624 (merge fix-ups: reason-checking tests, selftest imports, pinned CI decoders), ec585dc and baca29c (map pieces and plans), a83f778 (signs and the nurse's cap), d4dd130 (the cookbook frame plaque in two lines) and e4bff48 (review fixes). A `--skip-extract` build of e4bff48 (`python tools/build.py --skip-extract --no-pause --fan-rom <fan ROM> -o out/docs_check.nds`) gives sha256 6e27fa69c534e3188ee96940aca366b2437a9a0c3c23e96b75af45861ffe9b6c, 50,548,464 bytes, and a full-extraction build of the same tree (run by the maintainer before this docs pass) gave the same hash. `python tools/coverage.py` on it gives TOTAL 99.4%, 1,822,768 / 1,832,983 (1,822,573 without the identical-wording counter fix), the same as 1.11.1.

The detailed paragraphs on Bigg Building, marker letters and city labels follow the compact entry for those steps, and the buffer-check paragraph as it read at the merge follows the current one. The figures that hold for e4bff48 are in "Build-time checks, current state". The rules every track below lives under (the Case 4 buffer rule): a changed container entry keeps the fan's decoded size, is stored as real LZ11 (`tools/lz11.py`) in no more bytes than the fan's entry held unless a check lists it as an exception, and is guarded by the sha256 of the fan's decoded entry, so a different base ROM raises (and `--any-rom` logs "NOT redrawn" and leaves the bytes alone). Collection textures are read from PNG windows the build's extraction step saves under `dump/title/`, each guarded by a sha256 of its decoded pixels, so a different Collection build or a different decoder raises instead of drawing other pixels; the CI workflow pins the decoders for that reason (below). Nothing derived from the game is committed. Where a step has a name, its step id is the number in `title_assets.apply`.

**Case 3 freeze, issue 3** (`tools/inject.py` `STAGING_CODES`, `audits/audit_dangling_wait.py`; commit 0dc1fa6). `STAGING_CODES` had six camera, position and pose commands whose arguments are restored from the fan's script after the Collection's are converted. It now has eight: {E14A} (start an action on a character) and {E14B} (wait for it) join, so a companion of a walk-in goes with the walk-in. Cause, measured from the data: the 1.10.0 restore removed the two {E114} walk-ins for characters 11 and 65 from spt entry 185 string 1 (the fan and the retail Japanese have neither) but kept their {E14A}/{E14B} companions, and {E14B}(65) waits on a character that is never placed in Episode 3, so the start of Edgeworth's ice-block memory never ended. The same rule drops a stray {E14A}(46) the Collection added to entry 183 string 11 (the fan carries only 31 and 29 there). The wait semantics are inferred from the data, not disassembled. `audits/audit_dangling_wait.py [built.nds [fan_spt.bin]]` lists every {E14B}(c) whose character has no {E114}, {E16F}, {E13A} or {E13B} earlier in the SAME string and fails on any that the fan's own spt does not also have; on e4bff48 it reports 9 {E14B} waits in each, 3 unplaced in each (entry 314 string 3, characters 0, 2 and 44, the fan's own), BAD 0. It does not look at earlier strings of the entry or at {E14A} (printed as information only: 0). It has a fixture in `audits/audit_fixtures.py`, which now breaks a build twenty ways across fifteen scripts.

**Nameplates.** Documented in the Unreleased nameplate section above (`tools/plates.py`, called from the nameplate step of `tools/inject.py`; bufcheck check k; `audits/audit_plates.py`). On e4bff48 the audit reports 59 plates, 28 redrawn, passed.

**Bigg Building, marker letters, city labels** (steps 7d, 7e, 7f; bufcheck checks o and l). Inputs: the fan ROM's `jpn/idlocal.bin`, `jpn/upcut_local.bin` and `jpn/cutobj_local.bin`, and three groups of Collection windows that `build.py` extracts and `--skip-extract` requires: `dump/title/bigg_map/` (14 PNG: the city maps `cut04_010` and `cut04_03e`, each in seven languages, from the `gk2_upcutlocal` bundle), `dump/title/bigg_markers/` (26 files: for 13 `cutObj*` marker pictures from the `gk2_cutobjlocal` bundle, the upright English atlas as `_eng.png` and its cell list as `_cells.json`). Guards live in `tools/input_hashes.py` (hashes only; its `GUARD_INPUTS` flag is switched off by the tests that need to reach the older geometry guards): `MARKER_INPUT_SHA256` (decoded `cutobj_local` entries), `CITY_UPCUT_SHA256` and `CITY_IDLOCAL_SHA256` (the fan's entry first, then what the earlier step leaves), `CUTOBJ_18_SHA256`, `MARKER_TEXTURE_SHA256` (decoded RGBA and the sorted cell json) and `MAP_TEXTURE_SHA256` (int16 RGB of the map textures). `tools/bigg_building.py` has its own `IDLOCAL_SHA256` (fan entries 293, 294, 326, 328, 330, 331, 333, 334, 336, 337, 339, 340, 342, 343, each also required to be the fan's bytes in the ROM being built). `tools/bigg_ground.py` derives the ground under a label from the seven languages, `tools/gfx_views.py` gives every graphic entry as a grid of raw palette indices (so the detector and the writer see the same pixels), `tools/city_patches.py` redraws the highlight patches in `cutobj_local` 18, `tools/bigg_render.py` writes before and after renders (development only, not imported by the build). Why the order matters: 7d (Bigg Building) needs the fan's idlocal 293, 294 and 326 unchanged in the ROM being built, because it cuts its B from 294; 7g re-letters 294 (prison class), so 7g must run after 7d. 7d also runs after 4d (room names), which cuts letters from idlocal 340 that 7d changes, and after the last step that writes `upcut_local`. 7e (marker letters) runs after 7d because 7d changes `cutobj_local` 26 (entry 26 has two accepted hashes, the fan's and what 7d leaves; entry 10 likewise for 4d). 7f (city labels) runs after 7d and 7e: `CITY_UPCUT_SHA256` and `CITY_IDLOCAL_SHA256` accept the fan's entry or what 7d leaves, and `cutobj_local` 18 must still be the fan's. Checks: o covers idlocal 328, 331, 334, 337, 340, 343, upcut_local 208, 244, 246, 264, 278, 280, 282 and cutobj_local 26 and 18; l covers `cutobj_local` 2, 4, 6, 8, 10, 16, 20, 22, 24, 26. Tests: `python tools/test_bigg_ground.py <fan ROM> [dump]`, `python tools/test_marker_letters.py <fan ROM> [dump]`, `python tools/test_city_labels.py <fan ROM> [dump]` (each builds its own input from the fan ROM, none needs a built ROM; each requires the reason a refusal gives to be the one it expects). Detector: `python tools/bigg_detect.py --rom out/x.nds --fan-rom <fan ROM> --out DIR [--prove]` cuts the letters of "Grand Tower" out of the fan's labels in four faces and reports any picture of the built ROM where they still chain into the word; on e4bff48 it finds none (its DETECT.tsv holds only the header row). `audits/audit_hotspots.py` lists upcut_local 280 among the re-lettered pictures (below).

**Bigg Building** (`tools/bigg_building.py`, step 7d of `title_assets.apply`, after the room names and after the last step that writes `upcut_local`). The 1.11.1 name sweep looked for person names only, so the fan's "Grand Tower" stayed in 16 pictures: the city map (`jpn/upcut_local.bin` 264 and 280), the cross-section title (`upcut_local` 208, 244, 246, 278, 282 and the sprite picture `jpn/cutobj_local.bin` 26), and the place cards `jpn/idlocal.bin` 328, 331, 334, 337, 340 (strips), 337 and 340 (lit wedge label) and 343 (label). `tools/bigg_detect.py` finds them: it cuts the letters G r a n d T o w e r out of the fan's own labels in four faces (strip, wedge, big, city map) and matches them on raw palette indices, so it does not depend on a palette; a word is a chain of letters in order on one baseline, because the fan set the gap of each letter pair by hand and a whole-word template matches only once. The re-lettering uses only letters cut from the fan's own labels at build time, and each old label is first redrawn from its own letters and compared with the fan's pixels (one differing pixel stops the build). Borrowed letters: the strip face has no capital B, so B is built from its own P (the bowl, then P's side rows and bar again); the wedge face has none either (top of R, bottom of D); the big face's B is cut from "Block" of idlocal 294; the city-map face has B but no hyphen, so the hyphen in Capcom's "Bigg Building: Cross-Section" is a three pixel bar on the crossbar row of the e, the one glyph not cut from a label. The city map's roads, blocks and the small arched driveway run under the old label, so it cannot be erased to a flat colour. The ground comes from Capcom's own city map: the Collection holds it as a 1920x1080 picture in seven language versions (`cut04_010`, `_eng`, `_fre`, `_ger`, `_kor`, `_sim`, `_tra`, bundle `gk2_upcutlocal`) whose background is identical and whose lettering differs. The build's extraction step saves them under `dump/title/bigg_map/` and `tools/bigg_ground.py` does the rest from the user's own files: the DS map is the central 1440x1080 of that picture at 256x192 (scale 5.625, measured again on every build with a fit on the pixels around the label; the build stops if it does not register), each language's lettering and halo is cut out and a background pixel is the colour most of the languages agree on, the pixels all seven hide are filled from their neighbours or drawn from the driveway arch (two concentric half rings fitted to the visible road edge lines), the window is scaled to DS size and each masked pixel takes the palette index the DS picture itself uses nearby for pixels that Capcom's picture shows in the same colour. Nothing derived from the game is stored in the repository (round 1 stored 836 indices per map in a json made with big-lama; that file and its tool are gone). The build stops if a pixel the new label leaves visible depends on a Capcom pixel that was grown from the nearest known one. Pixels outside the mask and the new label are not touched (the code raises otherwise). The default layout is two lines, "Bigg" over "Building", centred where "Grand" and "Tower" sat (35 px of ink, 13 px from the yellow road); `MAP_LAYOUT` switches to one line (59 px, 1 px from the yellow road). `bufcheck` check (o): decoded sizes identical, every stream real LZ11, stored no larger than the fan's, measured on the final build (idlocal 328 2,136 of 2,176, 331 1,972 of 2,016, 334 1,112 of 1,152, 337 2,140 of 2,240, 340 2,392 of 2,496, 343 1,776 of 1,824; upcut_local 208 2,188 of 2,336, 244 2,616 of 2,784, 246 2,840 of 3,008, 264 15,520 of 15,968, 278 2,696 of 2,816, 280 17,800 of 18,208, 282 2,144 of 2,272; cutobj_local 18 1,720 of 2,016, 26 5,112 of 5,312); the city map entries 264 and 280, 244, 246, 278, idlocal 328 and cutobj_local 18 are final only after the city labels step below. audits/audit_hotspots.py lists upcut_local 280 as a re-lettered picture (its point-at hit boxes are unchanged and the image may differ only inside the label's box).

**Marker letters** (`tools/marker_letters.py`, step 7e of `title_assets.apply`, after Bigg Building because that step changes `jpn/cutobj_local.bin` 26 too; `bufcheck` check l). The floor plans and maps mark where people stand with round markers, a coloured circle with one letter, drawn by the sprites of `jpn/cutobj_local.bin`. The fan's markers carry the initial of the fan's own name for the person (a red B where Capcom's English has Chairman Winner, so a red W); Capcom's pictures of the same markers, the textures `cutObj*_eng` of the bundle `gk2_cutobjlocal` with their cell lists (13 of them; the build extracts them to `dump/title/bigg_markers/`), carry Capcom's. A Capcom circle and a DS marker are matched by geometry, not by guessing: Capcom's cell list gives for every sprite part the rectangle of the atlas it draws (the atlas is the DS sprite sheet at 5.625 times) at the same place and size as the DS cell's OBJ, so every OBJ of every cell finds its Capcom rectangle; the build stops if an OBJ that draws a tile it would change has none, or if the tile is drawn for two rectangles. Where Capcom's letter and the DS letter differ (normalised correlation of the two, blurred, under 0.85) the DS letter is replaced in the tile data, once, so every cell that uses the sprite changes together (28 markers in 10 entries; the B of entry 22 is drawn in 36 of its 41 cells). The new letter is, in this order: for three markers a letter built from the fan's face by hand-set rules (`ADAPT`): the A of entry 24 marker 4 is the fan's own A of entry 6 with its three foot rows cut to two for the 18 px circle, and the two W, entry 22 marker 0 (13 x 11) and entry 24 marker 3 (11 x 10), are drawn symmetric from a left half in the construction of the fan's own red W of entry 4 (outer legs, flat feet, the middle peak one row below the top), because a W drawn from Capcom's outline broke into disconnected steps; otherwise the fan's own glyph of that letter if the fan's face has one in a circle of the same size on the same baseline and it matches Capcom's letter as a same letter does (15 markers: C, K, B, S, A, P); that glyph's top rows with Capcom's strokes below where the fan has a letter with another tail (R from the fan's P, G from the fan's B; 2 markers); otherwise Capcom's letter thinned to its skeleton, reduced to its corners, snapped to the cap line and the baseline, drawn symmetric when Capcom's letter is, and joined with straight pixel lines, the figure with the fewest 2x2 blocks that still covers the Capcom letter nearly as well as the best (8 markers: L, K, H, N). The circle, rim, shading and palette of the sprite are not touched. The seven markers that show a chess piece where Capcom has a letter (entry 4 marker 1, 6 marker 2 and 8 marker 1 K; 20 marker 0, 24 marker 5 and 26 marker 0 P; 24 marker 0 B) are among the 28: the retail Japanese sprite (`dump/ds_jp`) has a kanji in each of those circles, so the pieces are the fan's own addition and not the game's symbols, and they take Capcom's letter like the others (the piece is found as the white pixels that are not the rim's outline, erased to the circle's fill, and the letter drawn). Markers that already show the same letter (6) and markers Capcom draws blank (4) are left as they are; the build stops if the list of changed markers is not the one in `EXPECTED` (a different base ROM). Check l: each of the ten entries (2, 4, 6, 8, 10, 16, 20, 22, 24, 26) keeps the fan's table field, is a real LZ11 stream of the fan's decoded size stored in no more bytes than the fan's (entry 2 has the least room, 1,628 of 1,632), and the entries no other step touches differ from the fan's only inside the 4bpp tile data.

**City labels** (`tools/city_labels.py` and `tools/city_patches.py`, step 7f of `title_assets.apply`, after Bigg Building and the marker letters). The city map (`jpn/upcut_local.bin` 264 and 280) still carried eight of the fan's place names that Capcom's own map spells differently: Earl Bright City Hall (Capcom: Sunrise Hall), Dawn Waste Center (Daybreak Dump), Twilight Station (Sunset Station), Sunset Ave (Dusk Street), Dawning St (Dawn Street), Dusk Waste Management (Sundown Sanitation Plant, the name Capcom's script uses: "The Sundown Sanitation Plant."), Prime Mall (Day's End Mall) and Rising Sun Park (Mornington Park); map 280 also has Sunshine Warehouse (Capcom's second map `cut04_03e_eng`: Sunshine Depot). Each old label is counted and measured (ink pixels and box) and its halo checked, erased with one pass of 3x3 growth, and the ground under it comes from Capcom's own map the way the tower's did (`tools/bigg_ground.py`; map 264 reads `cut04_010`, map 280 `cut04_03e`, seven languages each, extracted by the build to `dump/title/bigg_map/` and required by `--skip-extract`). One call covers every label of a map, so the registration of Capcom's picture onto the DS map is proved on the whole picture (mean error about 8 colour units against about 10 for any one-pixel shift); a visible pixel that depends on a Capcom pixel no language shows takes the value the DS picture itself has on both sides of it in its row or column, if it has one, and the build stops if more than 60 such pixels remain or any takes more than half its footprint from them (measured: 27 and 32 pixels, at most 0.38). The new text is set in the fan's own map face, centred on the old label's ink and on its baselines (one line for two, three lines for two where the name does not fit in two: "Sundown / Sanitation / Plant", since "Sanitation Plant" is 78 px against a label space of 58); the vertical road name is the face turned a quarter clockwise. The cross-section pictures (`upcut_local` 244, 246, 278) name the room on the 50th floor "P.I.C. Meeting Room"; Capcom's picture (`cut04_03a_eng`) calls it "Committee Chamber" ("50th FL - Committee Chamber"), which fits the same band (92 px against 90) on its flat ground; the "50F" tag stays (its big face has no t, h or L). The place strip `jpn/idlocal.bin` 328 becomes "Bigg Building: Committee Chamber" in the strip face, whose b and h are the face's own letters rearranged (p turned upside down, which is also its d turned round; n with the stem of l carried up two rows). The highlight patches the game lays over the map when the player points at a place (`jpn/cutobj_local.bin` 18: Dawn Waste Center, Dusk Waste Management and Sunshine Warehouse twice) carry the same labels, so that the label seen through a patch is the map's, pixel for pixel (checked: 1,111 and 1,999 label pixels). A patch is the block's footprint recoloured and transparent elsewhere, and Capcom's patch is another drawing, so the shape under the old label is inferred: which hidden pixels are block (the visible patch pixels that look most like the hidden one on the map vote, then only the largest block stays), and which index each takes (the nearest visible pixel whose 5x5 block / transparent neighbourhood differs least from its own). `bufcheck` check o covers the entries (the stored size of each stays under the fan's); `tools/test_city_labels.py` checks that only the intended entries and pixels change and that a picture that is not the fan's, textures that do not register, a band that is not flat and a face without a letter are refused.

**Item pictures** (`tools/item_pics.py`, `tools/item_pics_reg.json`, `tools/icon_labels.py`, `tools/plaque_face.py`; step 7i; bufcheck check m). In-place re-letterings where the fan's wording differs from Capcom's, in `jpn/upcut_local.bin` (2, 54, 58, 66, 84, 86, 96, 104, 106, 134, 136, 200, 216, 224, 226, 274, 276; palette entry + 1 untouched), `com/idcom.bin` 327 and `com/logic_keyword.bin` 82, 92 and 192, by class: weights (the "30 lb" marking, 54 58 84 86, icons 327 82 92), bigg (the ticket 200), keycard (192, from its bigger twin idcom 555 through the registered `SIBLING_PICS` fit), notebook (224, 226), tvsign (96, 134, 136), cookbook (104 and 106: the painting title and the three brass plaques), berry (the speech bubble in 274), chess (66 and 276, redrawn whole from the Collection's picture, with a `paper` colour for the ground; 276 through a homography), news (the banner headline in 216) and newspaper (the front pages in 2, 6 and 20, below) and newsicon (the newspaper icon, com/idcom.bin 137, below). Inputs: the Collection close-ups from the `gk2_upcutlocal_assets_all` bundle, the English texture and its Japanese twin, saved to `dump/title/items/` (26 files, 22 of them required: every English texture and the Japanese twin of the lettering swaps and the newspaper; `TEXTURE_SHA` guards the decoded pixels of each), plus `itm01_029_00_l_eng` from `dump/title/idcom/` for the weight. The newspaper textures (Episode 1: `cut00_003`, `cut00_005` and their `_eng` twins) are in the TRIAL bundle `gk2_upcutlocal_trial_assets_all`, not the main one: a spec's `bundle` key (`'trial'`) says so and `extract` reads each bundle once. The registration of each texture onto its DS picture is in `item_pics_reg.json` (fitted offline by `item_pics_register.py`, development only, needs scipy, not imported by the build). Plaques, the bubble and the banner are painted in the face of `plaque_face.py` (one pixel strokes, capitals five rows, a three pixel gap between words), because Capcom's hairline lettering at DS scale turns into a smear when area-averaged. The frame plaque "Angel Beset by Thorns" (d4dd130) is set in two lines, "Angel Beset" (38 px) and "by Thorns" (32 px), with the face's own three pixel word space, on a plaque 44 px wide and 14 rows tall (x 48 to 91, centred on Capcom's 49 px plaque; bevel, the 12 row text block, bottom edge, no spare row) grown upward from Capcom's bottom edge to cover rows 117 to 130 (the moulding rail's lower part and Capcom's old rows 121 to 130). Only the fan's plaque and that box are redrawn from Capcom's texture (`redraw`), the colours are still fitted to Capcom's plaque (`rects`); nothing outside the box and the feather band changes. The bottle labels and some icons also take small words (Norm, Fatal, Toxin and so on) from `icon_labels.py`, whose five letters N o r F a are harvested from the fan's own icons 487 and 489 at build time and the rest are built from their strokes, called from `idcom_icons.py`. The newspaper class (`tools/newspaper.py`, spec table `NEWSPAPERS`, tests `tools/test_newspaper.py`) replaces the lettering of a page of the fan's scan with Capcom's, in place. Entry 2 (the Mercurial News front page, issue 5): the masthead, the green tag, the headline and the greeked lines under it. Per piece (`pieces` rows): the old ink is found in the fan's own pixels, the paper under it is rebuilt per column from the clean rows above and below (the paper is vertical page-curl stripes, so this is exact), Capcom's lettering is cut from the HD texture as an ink coverage, area-averaged down at the placement the row gives and snapped to the picture's own palette. No inpainting model runs at build time (LaMa was tried on the pilot and rejected); the code is numpy and PIL only, with its own grey dilation and closing (checked equal to OpenCV's on the real inputs). The greeked column lines are a baked patch, `tools/newspaper_patch_2.py` (box, the sha256 of its own indices, the sha256 of the fan's pixels it replaces, zlib+base64 data), written last over the result; to replace it, `python tools/newspaper.py pack <indexed.png> 2` rewrites that one file from the box of a new picture. Another page is one more `NEWSPAPERS` row (and, for a baked patch, one more static import in `newspaper.py`, which is what puts the patch module into the frozen exe; a patch file that is missing is an `ItemError`). The two patch files are derived from Capcom's art, so they are gitignored and stay local; a source build without them stops with that error unless `--any-rom` is given (then the whole item-pictures step is skipped and every item picture stays the fan's), and its ROM will not match the 1.11.5 reference hash. Entry 6 (masthead only, Capcom's lettering at its own scale; the paper under the old letters is the `median` paper kind: per column the median of clean rows 10..13 plus a vertical gradient) is drawn from `cut00_005_eng` like entry 2. Entry 20 (masthead only) cannot be drawn at build time: its letters are warped through a registration homography and the paper under the old ones was inpainted (LaMa), so the whole masthead box (34,6,184,60) is one baked block, `tools/newspaper_patch_20.py` (sha256-guarded, only applies to the fan's picture; repack with `python tools/newspaper.py pack <indexed png> 20 --box 34,6,184,60`), and reads no texture (`texture=None`). The newspaper icon (idcom 137, 64x64, palette 136) is `newspaper.paint_icon` from the 300x300 texture `itm00_002_00_l_eng` in the idcom TRIAL bundle `gk2_idcom_trial_assets_all` (`idcom_icons.TRIAL_TEXTURES`, saved under `dump/title/idcom/` like the others): masthead box (3,11,51,17) and headline box (3,20,63,26), 341 pixels, snapped to the icon's own 16 colours, stored 1373 of the fan's 1408. Entries 6, 20 and the icon were accepted by eye as scratch candidates and the build reproduces them pixel for pixel. The palette entries are untouched and every entry keeps the fan's decoded size and no more stored bytes (entry 2 24,573 against 24,768, entry 6 36,056 against 37,088, entry 20 43,623 against 43,968, icon 137 1,373 against 1,408). Order: after step 7c (the icon swaps), after 7d to 7h, and after the last step that writes `upcut_local`; no step reads an entry another one writes. Stored size: real LZ11, never above the fan's, with the contest venue plan 100 and the two keycard log pictures 210 and 242 (written by `tools/cg_names.py`, literal-only, decoded size the fan's) exempt from the stored-size rule only. The `UPCUT_FIXED_CAP` of check m is 0x2F000, the picture block the cut table's pictures stream into. Test and detector: `python audits/audit_item_pics.py [rom] [fan ROM]` fails on any changed pixel outside the box a picture declares, on a box in which the fan's luminance pattern survives, and on a palette that is not the fan's, then runs the same check on the fan ROM and requires it to fail for every picture; on the 1.11.5 tree: 48 pictures re-lettered, the fan ROM flagged for 48 of 48. The tests of the item pictures are the m sections of `tools/test_bufcheck.py`.

**Evidence icons: local swaps and the container laid out again** (`tools/idcom_icons.py`, `tools/icon_labels.py`, `tools/idcom_icons_reg.json`, `bufcheck.ICON_ENTRIES` and `IDCOM_GROW`; step 7c, as in 1.11.1). Besides the three whole-picture swaps of 1.11.1 (281, 573, 575), `ICONS` now holds 24 icons in `com/idcom.bin` (`bufcheck.ICON_ENTRIES` lists them with their palette entries). A local swap keeps every pixel of the fan's icon except inside a named box, where the pixels the English texture changes from its Japanese twin are redrawn and snapped to the fan's own palette (so the palette entry stays the fan's bytes); a sibling icon takes the lettering of its bigger twin; a word list sets label words through `icon_labels.py`; a title entry re-lays a thin pale title on a cover (the Zodiac brochure). The textures (English and Japanese twin of each) are saved under `dump/title/idcom/` (31 files) and each is checked against `TEXTURE_SHA` (the sha256 of its decoded RGB) before it is used; a mismatch raises, and `--any-rom` logs "NOT redrawn". Registration of each texture onto its icon is in `idcom_icons_reg.json`, fitted offline by `idcom_icons_register.py` (development only). Three icons, 483 (the law-office card), 519 (the licence) and 563 (the notebook), cannot be stored inside the fan's slot. They may be stored larger, up to a decoded size of 2,320 bytes (`GROW_CAP`: the column +8 icons of the arm9 record table are read into a block sized from idcom entry 129, from a static trace), and then the whole of `com/idcom.bin` is laid out again: every extent keeps its bytes and its order, a grown stream is padded so its extent is a multiple of four longer, every later offset moves by the growth so far, and the table keeps its slot count, its sizes and its terminator slot (the new file length, size 0). The file is read only through its offset table. Check j therefore proves the table (slot count, sizes, order, alignment) instead of the byte offsets whenever an icon is stored larger. Step 7l writes 951 and 953 after this has happened (below).

**The partner card button** (`tools/menu_button.py`; step 7j; bufcheck check n). `jpn/idlocal.bin` 357 (tiles; 356 cells and 358 palette stay the fan's bytes) draws the "Change / Re-creation" button of the partner card in two lines; Capcom's string `gk2_select_short_en` says "Switch re-creations". The old words are redrawn from letters cut out of the button itself and compared with the fan's pixels first (one differing pixel stops the build); S, w and s are built from strokes of the face (`BUILT`). Input: `dump/loc_en.json` only (no texture). It runs after every other idlocal writer. 310 pixels change; a halo pixel that would fall where the card has no OBJ is dropped, no ink is. No dedicated test script: the n section of `tools/test_bufcheck.py` and the item pictures audit are what cover it.

**Map pieces and plans** (`tools/plan_labels.py`, `tools/gallery_art.py`, `tools/board_temps.py`; steps 7g and 7h; bufcheck check p). 7g re-letters, in the fan's own faces cut from its labels, `jpn/idlocal.bin` 349 (the office of room 1202, retail Japanese the fan never translated), the prison and detention center pieces 291 to 312, the Zodiac Hall pieces 315 to 327 (321, 324 and 327 are lettered over what `room_names.py` wrote, so 7g runs after 4d and checks them against `ROOM_NAMES_SHA256`), the Gourd Lake pieces 282 and 285 (classes `1202`, `prison`, `zodiac`, `gourd` in `plan_labels.ACTIVE`), and `jpn/cutobj_local.bin` 12 (class `sprite`: "Autumn Palace" becomes "Autumn Wing"). 7h writes `jpn/cutobj_local.bin` 4 (the yard highlight laid over plan 40) and `jpn/upcut_local.bin` 36, 40, 48, 52, 78, 80, 82 (the prison and detention center plans), 102 (the Zodiac Hall plan), 238 (the statue room plan), 114 (the leaflet map, swapped whole by `gallery_art.py`: Capcom's `cut02_010_eng`, columns 240 to 1679 of 1920, Lanczos to 256 x 192, sharpened, quantised without dithering into the entry's own palette; saved to `dump/title/gallery/`, `TEXTURE_SHA256` over the decoded RGBA, `GALLERY_SHA256` over the fan's 114 and 115) and 116 (the information board: `board_temps.py` removes the eight temperature lines, changes the 9 of 79 to 8 and the 4 of 54 to 3 with the fan's own digits and puts the four Fahrenheit lines back, 6 rows lower; no Collection input, `BOARD_SHA256` over the fan's 116 and 117). Every label is erased only where the picture holds nothing but the label's colours and the flat ground, and a new label is painted only on ground; anything else stops the build. Stored size: idlocal 282, 285, 303 and 309 (`LARGER`) and upcut_local 36, 48 and 78 (`UP_LARGER`) may be stored larger than the fan's, up to the literal-only form of their decoded size (+3 alignment bytes), because the loaders read the stored bytes through a temporary buffer and decode into the exact decoded size (upcut_local through a fixed 0x2F000 block, `bufcheck.UPCUT_BLOCK`); `bufcheck.PLAN_LARGER` and `PLAN_UP_LARGER` mirror the lists, and a raw palette entry after a plan picture must be the fan's bytes. Words that would not fit are kept as the fan's (`PLAN_FIT`, `KNOWN_LEFT`). Entry 349, which the 1.11.1 notes list under "What it did not settle" as left in Japanese, is class `1202` above (the office label and the corridor label); that class writes only 349. Entry 348, named beside it there, is the cell bank (RECN, 192 bytes) of the Front Yard piece 346: it holds no lettering and is the fan's bytes in the build. Detector: `python tools/plan_detect.py --rom out/x.nds --fan-dir dump/ds_fan --jp-dir dump/ds_jp [--expect-none]` slides the old labels' letters over every touched picture on raw palette indices; on e4bff48 it reports 3 old-wording hits, all known and left on purpose, 0 to fix, exit 0. Tests: `python tools/test_plan_art.py <built ROM> [dump]` plants a fault in each routine (a texture with one channel value changed, a missing texture, a board with no temperature lines, and so on) and requires a refusal that names the expected reason. `audits/audit_hotspots.py` has a `RELETTERED` table of boxes for the pictures a tool re-letters on purpose; a point-at prompt's picture may differ from the fan's only inside its boxes (`upcut_local` 104, 280, 36, 40, 78, 82 and 234), and its palette entry and cutdata slot not at all. The table is fixed in the audit, not read from the tools, so an oversized patch cannot widen it.

**Signs and the nurse's cap** (`tools/props.py`, `tools/props_core.py`, `tools/props_bust.py`; steps 7k and 7l; bufcheck checks s and q). 7k redraws the fan's lettering on signs painted into backgrounds with Capcom's: the prison motto sign (class A), the Maximum Security door plate (B), the circus banner (C), the cotton candy stand (D), the permit on the site fence (E) and the ship model plaque (F), 19 pictures in `com/mapbg.bin` (10, 20, 22, 30, 54, 56, 60), `com/logicbg.bin` (14, 34), `com/upcut.bin` (128, 388, 392, 400, 406, 408) and `jpn/upcut_local.bin` (42, 206, 234); `bufcheck.SIGN_ENTRIES` lists the entries and their palettes. Inputs: windows round each sign in every language (Japanese, English, French, German, Korean, simplified and traditional Chinese) from the `gk2_mapbg`, `gk2_upcut` and `gk2_upcutlocal` bundles, saved under `dump/title/props/` (140 required, guarded by `CROP_SHA`; the fan's decoded entries by `FAN_SHA`). `props_core.py` makes the sign without lettering (the colour the languages that show none agree on) and votes each pixel onto the DS picture's own palette; the registration of every window is proved on every build. Capcom's lettering is used as it is (`native`) or cut out at the word gaps and set at the height of the fan's lettering (`relaid`). The containers are written in place (file as long as the fan's, the table and every other entry the fan's bytes, palettes included), a changed entry keeps its RGCN header and decoded size and fits the bytes the fan's entry held. Its entries are its own (upcut_local 42, 206, 234: no other step writes or reads them). 7l redraws the nurse's cap, SAFETY [pill] FIRST: `com/bustup.bin` 252 to 255 and 264 (OAM sprite banks, palettes 251 and 263) in every cell, and her portrait icons `com/idcom.bin` 951 and 953 (palettes 950 and 952), from the atlases `chrBust21b_000`, `_001`, `_008`, `_009` and `chrBust21d_000` (bundle `gk2_bustup_assets_all`) and the icon texture `cast21d_00_l_eng` (bundle `gk2_idcom_assets_all`), saved to `dump/title/props/bust/`; `FAN_SHA`, `ICON_SHA` and `CROP_SHA` guard the inputs. 7l runs after every step that writes `com/idcom.bin` (7c, and 7i, whose icons may lay the file out again) because it writes 951 and 953 in place through the file's own table; check j exempts those two and check q covers them. Neither container's loader was traced for these entries, so the stored size stays at or under the fan's. Tests: `python tools/test_props.py <built ROM> [dump]` shows the redraw is deterministic, requires a refusal for each broken input (a picture that is not the fan's, a missing window, a window moved by two pixels or blank, lettering whose words are not where the table says), restores the fan's pixels over every band, strip and single changed pixel of every old word and requires the detector to flag each, and runs the detector on the fan's own containers, which it must flag everywhere. Detector: `python tools/props_detect.py BUILT.nds [DUMPDIR]` locates the fan's lettering from the fan's and the retail Japanese ROM's pictures (`dump/ds_fan`, `dump/ds_jp`) and fails when more of it survives than the build's own score allows (`LIMITS`, `EXACT`, with a minimum mask `MIN_MASK`); it passes on e4bff48.

**The keycard log pictures** (`tools/cg_names.py`, commit c263d62). Upcut_local 210 and 242, the keycard log tables, are laid out as Capcom's picture (Collection `cut03_026_eng`): heading "Keycard Log" at the left, "April 4" over an underline at the right, the column heads "User ID", "Time of Use" and "User Name", and the rows "Gav" plus an e with a grave accent plus "lle, Verity" and "Ringer, Rosie". The accent is built from the face's own e (`grave_e`: two rows of a diagonal stroke, a blank row, then the e), so it supersedes "Known limit: Gavelle without its accent" in the v1.11.0 section for this picture: the visitor log in entry 242 now shows the grave accent; this track does not touch the Organizer descriptions and Mind Chess, which that section says use the small font with no accent. The column line between the time and name columns moves from x 136 to 156 and the long words are set one pixel tighter per letter. Both entries are stored literal-only, larger than the fan's stream, with the fan's decoded size; check m exempts only that stored-size rule (`ITEM_UPCUT_BIG`, which also lists the contest venue's plan, 100).

**Build-time checks, current state** (`tools/bufcheck.py`, `tools/test_bufcheck.py`). `bufcheck.run` now runs a, b, c, d (with d2), e, f, g, h, i, j, k, l, m, n, o, p, q and s; there is no check r. a to e are the original script and cutdata checks; f Logic cards, g bag model texture, h room names, i opening card, j evidence icons (and the `logic_keyword.bin` icons), k nameplates, l marker letters, m item pictures, n menu button, o Bigg Building and city labels, p map pieces and plans, q the nurse's cap, s background signs. Every check raises `BufCheckError` (so it also runs under `python -O`) and names the entry and the numbers. The docstring of `bufcheck.py` is the description of each, and the build prints one line with the measured margins of all of them. `python tools/test_bufcheck.py out/docs_check.nds dump` prints 547 `RAISED` lines on e4bff48 (`... | grep -c "^  RAISED"`) and ends "all negative tests raised, boundary cases passed"; `must_raise` and `must_raise_for` require the message to name the entry or reason the test expects, so a test cannot pass because another check fired first (6971624).

**Buffer checks at the merge.** At the merge `tools/bufcheck.py` ran checks a to l, and `tools/test_bufcheck.py` raised 136 negative tests (counted on the final build) in sections a, b, c, d, d2, e, f, g, h (rooms), i (opening card), j (icons), o (Bigg Building and the city labels) and l (marker letters), each of which raises, ending "all negative tests raised, boundary cases passed". The build line reads (f) 266 logic cards checked and 12 punctuation-matched name cards rewritten; (h) room names as above; (i) `opening_local` 13 decodes to 52,912 bytes, stored 21,928 of 23,936; (j) `idcom.bin` in place, 281 stream 997 of 1,024, 573 1,004 of 1,056, 575 629 of 672; (o) and (l) as in the paragraphs above (the `cutobj_local` entries outside 2 4 6 8 10 16 18 20 22 24 26 are the fan's bytes); and for (d) 676 entries the same size as the fan's except 25 (35,896 to 40,052, stored 9,008). The first two commit messages of the opening card and the icons still say "(h)"; the merge re-lettered them to i and j, and the history was not rewritten.

**Tooling and CI** (`tools/build.py`, `.github/workflows/build.yml`; commit 6971624). `build.py --selftest` imports every module the build needs, now including `item_pics`, `plaque_face`, `icon_labels`, `menu_button`, `plan_labels`, `gallery_art`, `board_temps`, `props_core`, `props`, `props_bust`, `marker_letters`, `bigg_building`, `bigg_ground`, `city_labels`, `city_patches`, `gfx_views` and `input_hashes`. The list deliberately leaves out `props_detect`, `bigg_detect` and `plan_detect` (and `bigg_render`, the two `*_register` tools and the test scripts): none is on the build path, so PyInstaller does not bundle them and the frozen exe's selftest would fail on the import. `TOOLS_DATA` is now one tuple of the data files that sit beside the tool modules (it gained `item_pics_reg.json`); from source the selftest also fails on any `tools/*.json` that is not in `TOOLS_DATA` and on any entry the workflow does not bundle with `--add-data`, which is the v1.6.0 crash (the exe passes the selftest, then fails mid-build) made impossible to repeat for a json. The workflow runs on Python 3.13 (numpy 2.5.2 needs 3.12 or newer), pins UnityPy 1.25.3, texture2ddecoder 1.0.6, Pillow 12.2.0 and numpy 2.5.2 (the build checks the sha256 of every Collection texture it decodes, so a decoder that decodes differently stops the build), and runs the source selftest before PyInstaller. `tools/coverage.py` now runs in a private temporary folder per run, removed at exit even when the count crashes, and prints a warning when it fell back to the width estimate because it could not read the fan ROM's font advances.

## v1.11.1: no gaps inside long screams, no space after a hyphen at a line break, and Capcom's names on the security plan paper in the purse and on the pictures the fan had lettered

This release is the `next` branch of `port`. After c544530 (the README credits commit that followed 1.11.0) the first round was nine code commits, ending at 5678798, plus the version and reference-hash commits: four on the scream work (81e772a, 9f2469a, 781c021, caeb2e3), two on the hyphen breaks (d14c498, c2dd2c8) and three on the paper texture (20b1fc8, e06e801, eb9fb1f). A player's report on Reddit prompted it. The check of every fan-lettered picture that followed added eleven code commits on top of 5678798, in tree order: the Logic names (8359b2c), the room names (7c1b9ab, 68ba335, 00af431), the opening card (3361c60), the evidence icons (1452088), the Promise Notebook strip (b8bef62), a BUILDING.md line (7e96977), comments naming the checks (fa75775), scream round 5 (d1db92c) and two clean-ups after review (4af3f2c); the reference hash for the final ROM is deb5f7f. Each picture fix was built and checked in its own clone from 5678798 and then cherry-picked, so these are the merged tree's hashes; the clones' originals were f5dcdc8 (Logic names), 35d5b0d, f098e69 and fdb0608 (rooms), e88e4cc (opening card) and 326b614 and e3282a4 (icons and the strip). The DS program code (arm9, arm7 and all 46 overlays) is byte-identical to 1.11.0. Eight files in the ROM differ from 1.11.0: the five picture files `com/idcom.bin`, `jpn/cutobj_local.bin`, `jpn/idlocal.bin`, `jpn/logic_keyword_local.bin` and `jpn/opening_local.bin`, then `jpn/spt.bin` (the scream text), `jpn/modelitemlocal.bin` (the paper texture) and `jpn/title_local.bin` (the version number painted on the title screen). That comes from extracting the release ROM and the 1.11.0 ROM (sha256 fccfb88e...) with `tools/ndsx.py` and hashing all 51 files; the ROM header differs only in its used-size field (0x80-0x81) and its CRC (0x15E-0x15F), and the FAT entries after a resized entry move. The release ROM is sha256 a411e3f08019e6227aa30fd4188f3ab26f9b67aebea24f001965bb7f1875d35a, 50,609,764 bytes. Coverage did not move: `python tools/coverage.py` on the release ROM gives TOTAL 99.4%, 1,822,768 / 1,832,983, the same figures as 1.11.0 (and 1,822,573 without the identical-wording counter fix, also the same).

### Gaps inside long screams (commits 81e772a, 9f2469a, 781c021, caeb2e3)

**What it looked like.** A long scream, such as the two breakdowns at the end of Episode 1 (Wang's and Knight's), showed a small gap in the middle of a row: "AAAAAAA AAAAAAA".

**Cause.** Capcom's script holds hard newlines (0x0A) inside long screams, put there to suit the Switch's wider text box. `dstext.convert` turned each into a space token, and the layout set that space inline whenever the next piece still fit on the row, so a 6 px space glyph sat between two letters of one scream. Converting Capcom's raw string reproduces the shipped boxes exactly. A scan of every box of every string in the 1.11.0 ROM for "word with a run of three identical letters, space glyph, word with a run of three" found 17 hits: 14 scream gaps and three real pairs of words in Capcom's own text (322/15 box 4 "Ohhh nooo! Nononono!", 89/1 box 0 "sooo happyyy", 278/9 box 10 "mmm mmm"), which are unchanged. The first 13 gap boxes sat in nine strings (27/2, 32/0, 74/39, 191/34, 201/1, 253/7, 254/2, 289/0, 328/4). The widened rule below found a fourteenth, 290/49 box 11 ("HHHH_GGG", a growl).

**The rule** (`tools/dstext.py`, `SCREAM_NL_FIX`, `SCREAM_RUN_MIN = 3`, `_scream_newlines()`). A text 0x0A (control-code arguments excluded) is dropped, joining both sides with nothing and no space token, when the letters-only word on each side of it (control codes skipped, ASCII letters of either case) contains a run of three identical letters. It applies only where the newline would otherwise have become a space: not where the break is forced (`hard_nl`) and not before `{E20D}`. The first version required the same letter to run three times on both sides; it missed the mixed-letter growl in 290/49 ("RRRRGGGGHHHH" then "GGGHRHRRRR"), so the predicate was widened to "a run of three on each side".

**Enumeration.** An instrumented build that logged every `convert` call (12,106 of them) and reproduced the 1.11.0 ROM gives 20,230 text newlines over 6,109 distinct inputs (the review's count; the builder's own walk of the text, over a slightly different scope, gave 20,218). The rule hits 31 of them, in 15 strings (DS numbering: 328/4 and its continuation 328/12 count separately). Two separately written predicates agree with `dstext` on every distinct input (0 mismatches). Same-letter breaks that are not screams top out at a run of two ("chess" and "set", "too" and "often"), and the shortest scream side is three, so any threshold from 3 to 12 gives the same set. Not hit, deliberately: "HHHHHHH" then "HEH" (a scream glued to a laugh, 199/34) and "HEH" then "HEH" (an ordinary word break, laughs are space separated, 196/0). Hit but harmless: a long shrieking laugh in 328/4, which already broke at a row edge. The 102 newlines with a dot on both sides ("......" then "......") are untouched: in the 1.11.0 ROM 20 of them show a space glyph between two ellipsis glyphs inside a row, and I left them, since that is ordinary ellipsis typography.

**Segment-local relayout.** A mid-scream newline now leaves a scream-marked token (`('s', _SCREAM)`). The whole message is first laid out and paginated exactly as 1.11.0 did it. Then only the boxes that contain such a token are laid out again with the newline gone (consecutive ones are re-split together, with the same `split_tokens` and three-line rule). Messages with no such newline take the old path untouched, so every box without scream letters is byte-identical to 1.11.0: 27/2 29 of 29 boxes, 32/0 31 of 31, 254/2 39 of 39, 328/4 61 of 61. The first version laid out the whole message again and moved three non-scream boxes (32/0 "Officer!", 328/4 an orphan row, 254/2 "G..."); that was rejected and the layout made local.

**Filled rows, then balanced rows.** Inside a re-laid box `_fill_screams()` and `_fill_run()` turn the scream (the words that met a mid-scream newline plus letters-only words joined to them through control codes with no space) into one run of letters. It starts on the row the preceding words left off, is cut at 240 px with the font's real advances, keeps every control code in front of the letter it preceded and in the same order, and never ends a row between a letter and a following "!" or "?". Greedy filling alone left rows of one or two letters ("OO" tails, a lone "O"), so `_balance_cuts()` then spreads the same letters over the same number of rows R (the fewest that hold the run) at the smallest row capacity that fits, counting the words already on the first row; a row holding a "!" or "?" run starts with at least two letters ahead of it. The rows are fixed with a break token, which `_split_rows()` drops where a box boundary replaces it. Where balancing would need an extra row it falls back to greedy; over the whole build 32 runs balanced and none fell back. Example rows, px, 1.11.0 then now: Knight box 26 240, 187, 55 then 163, 165, 154; Wang box 18 231, 237, 150 then 209, 209, 194; 289/0 115, 236, 216 then 185, 190, 186.

**Result.** 14 strings change: 27/2, 32/0, 74/39, 191/34, 201/1, 249/8, 253/7, 254/2, 258/6, 289/0, 290/49, 328/4, 328/9 and 328/12 (box 3, the long laugh: its letters are identical and only one `{E281}` moves from the end of row 0 to the start of row 1). 118/13 is also hit, but its rows were already even and it comes out identical to 1.11.0. Box counts are unchanged in all 14, no control code is inserted or deleted, and every code keeps its place among the letters. The only content edits are the 14 deleted spaces, one per gap. The build's split manifest changes in one place (entry 328 row 4 `cut_unit` 2635 to 2634); `coverage.py` and `rowfold` read the candidate's own copy and raise on a mismatch. The changed boxes hold 71 rows, the widest 226 px, none over 240, none of one or two letters. A scan of the whole ROM for the gap pattern gives 17 in 1.11.0 and 3 now (the three real pairs of words above). What stays short: the last row of each of Capcom's messages, because Capcom ends every scream box with its own message-ending code, so a long scream is several messages and joining them would lose the box-end timing. A scream message with no mid-scream newline is not touched, for example the lone "M" on 249/8 box 24, which is exactly as it was.

**sentence_breaks re-keying.** `tools/sentence_breaks.py` holds hash-keyed rows for (32,0), (254,2) and (328,4), keyed to the string's unit stream, which the rule changes. In the first round they no longer matched and fell back (297 moved breaks became 294), which is what had moved those three strings' non-scream boxes. Their hash, 'want' and tail-slice end were re-keyed to the new stream with the font's real widths (a first attempt using the width estimate fell back again), and the moved breaks themselves are unchanged. In (254,2) the literal space unit between the two halves of the scream was removed, and the row uses a new segment type, `{'refill': [slices]}`, that calls `dstext.refill_units()` to lay those units out again from the top of a row, since the old table would have glued a leftover row onto the next box's full one. The build log reads "box breaks moved to sentence ends: 297 (fallback: 0)", as in 1.11.0.

**Checks.** `build.py --selftest` prints "dstext scream newlines ok", and `tools/test_dstext_scream.py` runs the same tests: a boundary of 3 and 3 joins, 2 and 3 or 3 and 2 does not, "Hmmm" then "That", "too" then "often" and "chess" then "set" stay, a scream with a control code inside keeps its rows within 240 and its code after the right letter, and each fails with the rule or the fill switched off. All 18 audit scripts exit 0 with logs identical to 1.11.0 apart from the ROM name (the changed strings use as many rows as before, so even `measure_linewidth` is unchanged: 76,275 lines, 0 over 240). The build-time buffer checks are unchanged: `jpn/spt.bin` needs at most 0x1fd4 of the 0x2000 load buffer (44 bytes spare, entry 334), the longest text box is 110 of 200 units, the longest examine row 55 of 63.

### Screams with no newline in them: round 5 (commit d1db92c)

**What it looked like.** The first rounds fixed screams that Capcom's script breaks with a newline. A scream box with no newline in it kept the force-break layout, which fills each row to the edge and leaves the rest on the last row. Wang's 27/2 box 16 showed 21 letters on one row (231 px) and 7 on the next (77 px); it now shows 14 and 14 (154 px each).

**The rule** (`tools/dstext.py`, `SCREAM_AUTO_FIX`, `_balance_unmarked()`). Every box the relay did not re-lay is checked for a scream: a letters-only word holding three identical letters in a row, plus the letters-only words joined to it through control codes with no space, kept only when wider than a row (so "Whaaat" or "Hmmm" never qualify). The scream then gets the round 4 treatment (`_fill_run`: fewest rows, rows balanced by rendered pixel width within one letter, codes in front of their letter, "!!!" with at least two letters, start on the row the words before it leave off on). Two additions were needed for boxes the relay never sees. The words that follow a scream on its last row (328/4 box 10, "...Or should I say") take part of that row, so the balance counts them and is repeated on the new layout, at most four rounds; without it the pure-scream first row came out 26 px short. And a box never gets more rows than it has now (none needed more); fewer is accepted, because the lone row was the widow. Boxes without such a scream, and relay-laid boxes (they carry forced breaks), are not touched.

**Result.** 12 strings and 17 boxes change: 24/22, 27/2, 74/39, 169/8, 199/36, 201/1, 249/8, 254/2, 258/6, 279/19, 279/25 and 328/4. Fourteen boxes change their row widths; 24/22 box 5 and 201/1 boxes 28 and 31 keep theirs and only move a line break past the control codes in front of the next letter. Two boxes lose a row: 249/8 box 24 (3 rows to 2, "Gr... Gra... GRAMMM / MMMM", the lone "M" is gone) and 279/19 box 3 (3 to 2, "You... *sniffle* Wh...? WAAA / AAAA...HHHH!!!", where the scream now starts on the row after the words instead of on its own row, which the rule allows when the first row holds words). Box counts are unchanged, no control code is inserted or deleted, the widest row is 226 px, none is over 240, and a scan of the whole ROM for a scream box whose last row is under 40 percent of the widest, or 60 px shorter than the first, finds none. Every box without scream letters is identical to before (27/2 29 of 29, 328/4 61 of 61). The rows of the 12 strings go from 689 to 687, which is exactly the two lost rows, and `measure_linewidth` goes from 76,275 lines to 76,273, still 0 over 240.

**sentence_breaks re-keying.** Rows (254, 2) and (328, 4) of `tools/sentence_breaks.py` were keyed to unit streams this change alters, so both fell back. (254, 2) now lays "G... _GRAAAA" on one row, so its refill segment starts after the space unit and its first slice ends at the synthetic break found by search; both rows are guarded by the input hash and the wanted hash. Their break boxes (31 and 4) are byte-identical to before, and the build log still reads "box breaks moved to sentence ends: 297 (fallback: 0)".

**Checks.** `tools/test_dstext_scream.py` prints "all passed"; the self-check balances "Hrngh... " plus 43 O within one letter over two rows and fails with `SCREAM_AUTO_FIX` off, and with `_balance_unmarked` made the identity the self-check reports the no-newline scream as not balanced. Only `jpn/spt.bin` differs from the build before this change; `jpn/spt.bin` still needs at most 0x1fd4 of the 0x2000 load buffer (44 bytes spare), and the longest text box is 110 of 200 units.

### No space after a hyphen at Capcom's line breaks (commits d14c498, c2dd2c8)

**What it looked like.** "long- standing" (64/0), "muddle- headed" (135/7), "evidence- tamperer" (322/14): Capcom's script breaks some hyphenated compounds across lines for the Switch box, and the same newline-to-space conversion behind the scream gaps put a space after the hyphen. Found while checking for more of the scream class before release, not reported. Also "keep-the-incriminating-evidence-cl" / "ose routine!" (94/11): a hyphenated word wider than a row was force-broken mid-letter.

**The rule** (`tools/dstext.py`, `_hyphen_newlines`, `_joined_px`). A Capcom 0x0A whose left neighbour (codes skipped) is a single "-" right after a letter, and whose right neighbour is a letter, is dropped, so the compound is one word, unless the joined word would be wider than a 240 px row (225/1, "Soon-to-Be-Ex-Prosecutor-Turned-Ex-Prosecutor", 347 px, keeps Capcom's break and is byte-identical to before). "--" newlines are left alone: inline, Capcom writes "-- word" with a space in 773 of 777 cases (99.5%, codes skipped). A word wider than a row now breaks after a hyphen, the last one that fits, before falling back to the force-break; a stutter such as "B-But" is never a break point. Only boxes holding an affected newline or word are laid out again, with the scream fix's segment-local relayout; every other box is byte-identical.

**Result.** Of 87 newlines with a hyphen on their left (5 single, 82 "--"), four strings change: 64/0, 94/11, 135/7, 322/14 (243/0 is hit but its compound already sat at a box edge, so its output is identical). Box counts are unchanged, codes and visible text identical, rows at most 240 px, no widow rows; a scan for a space after a hyphen goes from three to none. `tools/sentence_breaks.py` rows (135,7) and (322,14) were re-keyed; the log still reads 297 moved, 0 fallback. The build's split manifest changes for entry 64 row 0 (`cut_unit` 2421 to 2420). Coverage, audits and buffer margins are unchanged. The changed boxes were rendered with the game's font and checked by eye.

### The security plan paper in the purse (commits 20b1fc8, e06e801, eb9fb1f)

**What it looked like.** Pulling the security plan out of the purse in the Episode 1 trash can shows a 3D paper in the examine view (script 18, `{E1A3 1,215}`), and its legend and handwriting still read the fan's Rooke and Knightley, though the dialogue and the flat Security Plan picture (fixed in 1.8.0) said Rook and Knight.

**Cause.** The paper in `jpn/modelitemlocal.bin` entry 0 (node `paper`) is textured by `bag_01`, in entry 1, a BTX0: 256x256, 8 bits per pixel, palette `bag_01_pl`. The texture is the plan picture of `jpn/upcut_local.bin` entry 8 squashed to about 188x126 texels, so the 1.8.0 close-up fix never reached it, and it was byte-identical in the fan ROM and in 1.11.0. A scan of 5,390 flat images and all 75 model textures found no other names on any texture (the lettering seen elsewhere is "Court Records 21326" on a badge, "PIPE", "FOR INMATE USE", DEATH on a fingertip, and greeked newspaper columns).

**Method** (`tools/bag_tex.py`, called as step 7b of `title_assets.apply`, after the close-up pictures).

- Registration. `tools/bag_tex_reg.json` holds the fit from the close-up picture's pixels to the texture's texels: texel = offset + scale x pixel, with [sx, sy, ox, oy] = [0.73225, 0.68806, 4.27793, -4.30782], NCC 0.9200 over 23,000 texels. oy is negative because the top six picture rows are cut off by the texture. Checked locally with 28x28 patches on a 6x3 grid, every shift within 0.25 texel, so there is no rotation. `tools/bag_tex_register.py` (needs scipy, not imported by the build) is what measured it.
- Change mask. The fan's picture 8 and `tools/cg_art_final/008.png` are identical apart from the names: 496 pixels differ at any threshold. The mask is every difference over 10 (sum of channels) grown by 2 pixels: 1,350 picture pixels, 814 texels. Nothing outside it is touched.
- Fixed palette. Redrawn texels snap to the texture's own palette (nearest colour in CIELAB, no dithering) and the palette bytes are not written. The compared alternative, a re-quantised 256-colour palette, had a slightly higher mean error (1.87 against 1.34) and rewrote all 256 entries, moving 54 texels outside the mask. `bag_01` only uses 136 of its 256 entries, so the fixed palette costs nothing visible.
- Local tone and grain. The texture is about 22 levels darker than the picture it was made from and unevenly shaded, so pasting the picture's colours in gave pale boxes. The offset is measured outside the mask and blurred across it (Gaussian, 6 texels, `TONE_SIGMA`), then added to the resampled new picture before snapping. Masked texels whose picture colour moved by under 12 keep the fan's index (474 of the 814). An erased patch (the new picture is bare paper where the fan's had ink; 9 patches of six texels or more, 202 texels) takes the local tone of the untouched paper around it (blur of 3 texels over paper texels only) plus the grain of the nearest paper within 24 texels, with the copied grain's mean removed. A final pass (commit eb9fb1f) closed a remnant the release-ROM rig capture showed, a one-texel grey dash after the legend "Knight": the grain donor had copied the legend box's edge line. Donor paper may now be no darker than the local paper by more than two grain deviations (10.45 luma each), every mask texel where the new picture is paper but the fan's had ink (6 luma or darker) gets the paper treatment, and `compose` raises if any such texel is still more than 2.5 deviations darker than the paper around it. 352 texels differ from the fan's in all, every one inside the mask. The erased "ley" patch went from +13.9 to +0.4 levels of luma against the paper beside it. Three patches of six texels squeezed between new letters still miss by 6 to 10 levels, and I did not special-case them.
- LZ11 size guard. The BTX0's decompressed size stays 222,760 and the entry is stored as a real LZ11 stream (`lz11.compress`) of 37,988 bytes against the fan's 39,264, so no buffer sized for the fan's entry can be outgrown. The file-system layer sizes its buffers from the archive table and reads the stored extent into a temporary, but how the 3D loader uses the decoded bytes was not traced, so equal decoded size and a smaller stored size is the rule, and `bufcheck` enforces it.
- `bufcheck` check (g). `modelitemlocal` entry 1 must decode to 222,760 bytes like the fan's, stored no larger than the fan's 39,264, and the other four entries must be the fan's bytes. `tools/test_bufcheck.py` has six negative tests for it (storage with literals only, 250,612 bytes; decoded size +1; not a BTX0; another entry changed; table size +4; one entry short), and all raise.
- Raise against `--any-rom`. The step reads the fan's data from `dump/ds_fan` and guards it by the sha256 of the decoded BTX0 and of fan picture 8. On a mismatch, or an entry that does not read as the fan's, `bag_tex.patch` raises `BagTexError` naming the file and "pass --any-rom". Under `--any-rom` it logs "bag texture: NOT redrawn, --any-rom given" and leaves the container alone, so a build from a different base ROM still completes. The flag runs from `build.py` through `title_assets.apply(any_rom)` to `bag_tex.apply_to_rom`. `--skip-extract` now also requires `ds_fan/jpn/upcut_local.bin` and `ds_fan/jpn/modelitemlocal.bin`, and the CI bundle and `BUILDING.md` list `bag_tex_reg.json`.

**Proof.** An extraction of the built ROM against the 1.11.0 ROM, hashed file by file over 51 files: only `jpn/modelitemlocal.bin` differs, in entry 1 only (entries 0, 2, 3 and 4 have identical stored bytes). In entry 1, 352 decoded bytes differ, all inside `bag_01`'s texel data, none outside the mask, the palette identical and every other BTX0 byte identical. In the game, the rig played a new game to the Episode 1 trash can, opened the purse and looked at the paper in the 3D view: it reads Rook and Knight in the legend, "Rook takes Knight's place" in the handwriting upper right and "...Knight will lead the president" in the middle, with no Rooke, no Knightley and no stray "ley". The handwriting is soft at DS size, so a few words were settled by length against the 1.11.0 texture side by side. The run was repeated on the final release ROM (title stamp v1.11.1) after the remnant fix: the dash after the legend "Knight" is gone and the patch reads as paper, its spread close to the paper's own grain.

### Capcom's names on the pictures the fan had lettered (commits 8359b2c to 4af3f2c)

**Why.** The purse paper report raised the question of what else still carried fan lettering. The retail Japanese ROM and the fan ROM were compared for every file and every table entry on decompressed bytes. The entries that differ are exactly the fan-edited set, 1,091 entries outside the close-up screens in `jpn/upcut_local.bin` (whose 236 entries were enumerated by the earlier close-up work, 101 confirmed changed again). All of them were rendered and read by eye against the 7a13e4b7 candidate, and the 612 that the port changes were read again in the built ROM. No OCR was available. Every fan form in `names.py`'s PAIRS was searched for. What it found:

- `jpn/opening_local.bin` 12 to 14, the Episode 3 opening card: the TV logo read "Katherine Hall and Jeff Master's / Piece of Cake! / 3pm Decoration Special". Capcom's own logo reads "Samson & Judy's / Bake 'n' Bop! / Your 3 PM Cakestravaganza".
- `jpn/cutobj_local.bin` 10 and `jpn/idlocal.bin` 321, 324 and 327, the cake-contest map pieces and the title strips under them: Gustavia's, Delicia's, Master's and Dover's Room. Capcom's map (`cut02_003_eng`) has Gusto's top left, Scone's top right, Tangaroa's bottom left and Frost's bottom right, the same places.
- `com/idcom.bin` 281, the business card icon: "Raymond Shields" (about 6 px letters, read at 8x, medium confidence), now Eddie Fender. 573 and 575, the victim's letter: a name beginning "J", probably "Jill Crane" (a guess, 2 px strokes), now Ms. Rosie Ringer.
- `jpn/logic_keyword_local.bin` 41 and 175, "Simon's stunt", now "Mr. Saint's big moment", and five cards the matching had skipped (below).
- `jpn/idlocal.bin` 172, a Court Record title strip that was still the retail Japanese for "Promise Notebook" (below).

**What it did not settle.** Some small pictures cannot be read at their native size, so a fan name could hide in them: `com/idcom.bin` 455, 535, 537, 519, 251, 161, 163, 641 and 643 (photo captions, a printed name line, map notes, a poster) and the props and jackets in `com/bustup.bin` (a box that reads "SAMURAI DRUGS", brand jokes, a collar word); none shows a person's name at any size I could read. Two Japanese map pieces are left: `jpn/idlocal.bin` 348 and 349, a map piece showing office no. 1202 and a corridor label. The fan only appended tiles for the English strip beside it and left the piece itself as retail Japanese. The Collection's `gk2_upcutlocal` has 69 `_eng` textures and none is this map, no script text refers to it (the piece is chosen by a location id, which I did not trace), and where it shows was not determined. Not changed.

**Logic keyword names** (`tools/logic_names.py`, `tools/logic_font.py`, `tools/bufcheck.py` check f). `_norm` ignored whitespace only. The DS description and Capcom's differ by one comma after the topic of the sentence in six places, so those six never matched and kept the fan's card. `_norm` now ignores Unicode punctuation as well, and the pairs go from 97 to 103 (the diff adds slots 40, 56, 59, 60, 117 and 120 and removes or changes none; a narrower set of just the Japanese and ASCII commas and full stops gives the same). The six: slot 40 "Simon's stunt" is now "Mr. Saint's big moment" (the one fan name), 56 "Bloodstained rock salt lamp" now "Bloody lamp", 59 "Knowledge was lacking" now "Lack of knowledge", 60 "Delicia broke the rules" now "Scone's rulebreaking", 117 "Cars that came through" now "Vehicle activity" and 120 "John wasn't with them" now "No Shaun". "Mr." needs a period neither fan face has, so `logic_font._derive` builds it as one pixel on the baseline, taken from the fan's own `?` dot in each face (it raises unless the `?` ends in a lone baseline dot), with the card outline added like any ink; it is 1x1 in both faces. The card reads "Mr. Saint's / big moment" on two lines; its banner is one line, 139 of 160 px. Twelve entries of `jpn/logic_keyword_local.bin` change (41, 57, 60, 61, 118, 121, 175, 191, 194, 195, 252, 255); the other 257 are byte-identical. That makes 103 of the 133 slots with an official name and 206 images redrawn, 171 of them different from the fan's (35 come out identical); the 30 left are the unused dummy slots, and the six "real keywords with no Collection counterpart" that earlier notes listed were these six, which did have counterparts all along. Stored size: the shipped build already stores all 194 rewritten cards literal-only (`title_text.repack`, e.g. entry 41 at 2,212 bytes against the fan's 864), and the twelve new ones follow it (2,212, 1,780 and 2,072 bytes, decoded size identical to the fan's). Real LZ11 would fit 10 of the 12 but not 41 (920 against 864) or 175 (485 against 384), so the rule "stored no larger than the fan's" cannot hold in this file. The check holds the decoded size to the fan's, the table size field and LZ11 header to that size, and the stored size to the literal-only bound, and it requires the twelve cards to be rewritten.

**Room names** (`tools/room_names.py`, called as step 4d of `title_assets.apply`). It re-letters `jpn/cutobj_local.bin` 10 (52 frames show a wedge; the three that do not are untouched) and `jpn/idlocal.bin` 321, 324 and 327 in the fan's own faces, cut out of the fan's own labels at build time, so nothing game-derived is committed. Every source label is erased and redrawn from letters cut from that same label and compared whole with the fan's pixels: 0 differing pixels, except one corner of the halo beside the v of "Dover's" (321 x126 y71), which breaks the fan's own halo rule and is registered as a known quirk. The strip keeps the fan's "Contest Venue: " and the shadow rule matched all 342 shadow pixels. The small wedge face has no T, F or hyphen anywhere in the fan's map pieces, so T and F are borrowed from the "Temp." and "Film Lot" labels (340; identical bar shapes in the Grand Tower label) and are 5 px wide against the face's 4 px capitals, the one place a trained eye might see a seam. The fan squeezed "Gustavia's" and "Master's" by hand; the three names that fit use normal letters. Tangaroa's is the hard one. In the wedge it is 45 px of ink, the wedge holds 33 px between its edge and the dome border, and the dome's own label "Fountain" starts on the same rows. Options A to F (normal spacing, one pixel pulled, three lines with a borrowed hyphen, the wider strip face, the fan's squeezed letters) all touch or overlap that label or split Capcom's word. Options G and G' move the label right with its pixels and halo unchanged (the label is erased and redrawn from its own ink mask, and the code raises if any moved pixel leaves the dome), using F's squeezed lettering pulled one pixel. G moves it 6 px and leaves no margin on its right; G' moves it 1 px, the most that keeps the left and right margins within 2 px of the fan's, with 3 columns between the name and the label. G' was chosen after an outside review of the rendered options and is the default (`TANGAROA_OPTION = "G'"`, a one-line switch). What it does not fix: Tangaroa's ink still sits on the dome wall, up to 8 px past the wedge. The big labels in 324 and 327 fit inside their lit boxes: "Tangaroa's / Room" on two lines (58 px wide), strip ending at column 148 of 160, and "Scone's Room" on one line (72 px). `bufcheck` check (h): stored 2,956 of the fan's 3,072 (321), 1,356 of 1,376 (324), 1,284 of 1,376 (327) and 4,112 of 4,320 (`cutobj_local` 10), decoded sizes identical (12,464, 11,696, 11,696 and 15,136).

**Opening card** (`tools/opening_card.py`, called as step 2b; `bufcheck` check i). The card is `jpn/opening_local.bin` entry 13 (art, 52,912 bytes decoded) and 14 (palette), with the cell and animation data in 11 and 12, loaded by overlay 19 through the sprite-bundle loader, which allocates the decoded size, so the buffer is unchanged by this fix. Capcom's own bundle holds the DS cell bank (`opObj02_032_256`) and the English sheet (`opObj02_032_256_eng`); the sprite parts and the animation lists match the fan's cells 0 to 12. At the native scale (one DS pixel is 5.625 sheet pixels) Capcom's Japanese logo fits the retail DS card silhouette at IoU 0.9915. A mask of 22,194 logo pixels marks where the English differs from Capcom's Japanese twin (1,259), where the fan drew its own art (4,308) or both (16,627); inside it the logo takes the English art (area average), outside it every pixel keeps the fan's index, so the fan's characters, cake, cream and whisk stay. Overlay frames (cells 1 to 8) copy the new logo where the fan's frame copied the logo and take Capcom's English sprite where the fan drew its own pose; the frame matches the card underneath in 375 of 376, 452 of 452, 250 of 251 and 270 of 270 opaque pixels. Palette: the 183 indices the kept pixels use keep their colours and 53 new colours go into 72 free slots (k-means in CIELAB, no dither; mean error 2.8, max 13.7). The art is stored in 21,928 bytes against the fan's 23,936 and decodes to the same 52,912; entry 14 is 570 bytes. The build raises unless the sha256 of the fan's decoded entries 11 to 14 and the cell list match; under `--any-rom` it logs "NOT redrawn" and leaves the bytes alone. The three Collection files it needs are extracted to `dump/title/opening/` and listed in the `--skip-extract` requirements. Two look notes: at DS size "PM" in "Your 3 PM Cakestravaganza" reads close to "DM" because Capcom's P has a short leg (the same in Capcom's own texture), and where the new lettering meets the fan's art the Capcom side is a little softer.

**Evidence icons** (`tools/idcom_icons.py`, `idcom_icons_reg.json`; `bufcheck` check j). The business card is `com/idcom.bin` 280/281 and the victim's letter 572/573 (64x64 detail) and 574/575 (40x40 list icon). Capcom's English item textures (`itm01_017_00_l_eng`, `itm03_00f_00_l_eng`) are registered onto the fan icon's framing, box-filtered to 64, 64 and 40 px, tone-mapped (the texture's flat grey 128 to the fan's 123), lightly sharpened, and quantised without dithering to 15 colours plus the key. The registration was fitted against the Japanese twin texture (NCC 0.9476, 0.9272, 0.9239; about 4.7 texels per icon pixel, no rotation) by `idcom_icons_register.py`, which needs scipy and is not imported by the build. Each icon has its own palette in the entry before it, and slot 0 stays the key. The container is written in place: `com/idcom.bin` keeps its 944,494 bytes and its table, and only entries 280, 281, 572, 573, 574 and 575 differ. Streams are 997 of the fan's 1,024 bytes (281), 1,004 of 1,056 (573) and 629 of 672 (575), decoded sizes unchanged. The card name reads "Eddie Fender" in bold; the victim's letter reads "Ms. Rosie Ringer", a smudge at 1x as the fan's "J. Crane" was. The Promise Notebook icon (563) was left alone: it differs from Capcom's only by "NOTE" against "NOTEBOOK" on the cover, and Capcom's art does not register onto the fan's drawing (NCC 0.78), so a swap would replace the drawing instead of correcting a word.

**The Promise Notebook strip** (`tools/plates.py`, `RETAIL_JAPANESE` guard; `bufcheck` check d2). `jpn/idlocal.bin` 172 is the Court Record title strip of itm03_00c, which Capcom's `gk2_item_name_en` calls "Promise Notebook". It was never redrawn because the fan never touched it (byte-identical to retail), so neither `TITLES` nor `FAN_TITLES` had a row, and `compose()` guards a strip by counting letter runs against the fan's English text, which a kanji strip has none of. `TITLES` gets one row, and a new table `RETAIL_JAPANESE = {172: (text, sha256 of the strip's 1,024 tile bytes)}` replaces the run guard for that row only: `compose()` raises unless the strip hashes to exactly the retail strip and the row's text matches. Every other strip still goes through the old guard, and `audit_titles` section C checks the row on its own ("retail-Japanese guard rows: 1, disagreeing with the fan strip: 0"; official names checked 120). The text is 109 of 126 px. Stored size: real LZ11 needs 410 bytes (412 with alignment) against the fan's slot of 352, so "stored no larger than the fan's" cannot be met; the other 119 redrawn strips are stored literal-only (1,480 bytes each) and have shipped, so the entry is stored as real LZ11 (412 bytes, `LZ_STORED = (172,)`), decoded size 1,312 like the fan's. Check d2 requires an LZ11 stream that decodes to its size inside its stored bytes and a stored size at most the literal-only form (1,480). A scan of the 183 title-shaped strips (entries 88 to 270) against the retail ROM found 172 as the only retail strip with text; 144, 146, 202 and 269 are a plain framed bar with nothing to translate.

**Buffer checks.** `tools/bufcheck.py` now runs checks a to j, and `tools/test_bufcheck.py` has 66 negative tests in sections a, b, c, d, d2, e, f, g, h (rooms), i (opening card) and j (icons), each of which raises, ending "all negative tests raised, boundary cases passed". The build line reads (f) 266 logic cards checked and 12 punctuation-matched name cards rewritten; (h) room names as above; (i) `opening_local` 13 decodes to 52,912 bytes, stored 21,928 of 23,936; (j) `idcom.bin` in place, 281 stream 997 of 1,024, 573 1,004 of 1,056, 575 629 of 672; and for (d) 676 entries the same size as the fan's except 25 (35,896 to 40,052, stored 9,008). The first two commit messages of the opening card and the icons still say "(h)"; the merge re-lettered them to i and j, and the history was not rewritten.

**Proof.** The release ROM against 7a13e4b7 (the build before the picture fixes and scream round 5) differs in six files: `com/idcom.bin`, `jpn/cutobj_local.bin`, `jpn/idlocal.bin`, `jpn/logic_keyword_local.bin`, `jpn/opening_local.bin` and `jpn/spt.bin`; arm9 and arm7 are identical. Exactly 25 entries change and each equals the clone that made it: 12 Logic cards, `idlocal` 172, 321, 324 and 327, `cutobj_local` 10, `opening_local` 13 and 14, `idcom` 280, 281, 572, 573, 574 and 575; every changed entry decodes to the fan's size and no table size field differs. Two builds of the final tree give the same hash, and a full extraction build (an empty `dump/` holding only the three tracked json files, `--collection` pointing at the install) gives it too, with the extracted `dump/title/opening` and `dump/title/idcom` byte-identical to the kept ones. `build.py --selftest` passes, all 18 audit scripts exit 0 with logs identical to the build before apart from the ROM name, the strip-172 guard line, the 76,273 line count and the selftest's module list, and the refuter (reviewing the diff from 5678798 without the builders' notes, planting faults in checks f, h, i, j and d2, all raised) accepted it. Its two should-fixes were done: the not-the-fan's error from `idcom_icons` was raised twice with a doubled message (the hash compare now sits outside the try block, as in `opening_card`), and the `want_rows` parameter of `_fill_screams` was dead and is documented as unused.

### Not a defect: the Mind Chess banner letters scatter in and snap together

The same report mentioned the end-of-Mind-Chess banner, whose letters arrive out of place and then snap together. That is the original game's arrival animation: pieces scatter above and below, overshoot at tick 62 and rest at 64. The animation data for the name row is the same in the fan patch, in 1.10.0 and in 1.11.0, and the Japanese ROM's is within 1 px; frames modelled from each ROM's animation data show the same motion in all four (offline, not an emulator capture). Nothing was changed.

### Testing for this release

On a running game I checked the purse paper (as above), Wang's breakdown, the Episode 3 opening card and the victim's letter in the Court Record, and two of the three cake-contest map pieces (idlocal 324 Tangaroa's Room and 327 Scone's Room, from case_3_part_1/2 free roam; the four-wedge piece 321 and cutobj_local 10 were not reached and are checked by decoding: 321 uses the same loader and file as the two seen). The scream rows were measured against the 240 px box (above). Wang's breakdown at the end of Episode 1 was recorded frame by frame on an earlier 1.11.1 candidate: all eight scream boxes match the expected rows and letter counts, the box that used to show the gap reads three rows of 19 letters, and no row has a gap or reaches the box edge. The scream boxes advance on their own, two of them within about a frame of finishing. Round 5 then re-laid three of those boxes (27/2 boxes 14, 16 and 20), and those were checked by decoding the built ROM and by rendering, not by a new recording. The opening card was reached from `case_3_part_1.sav` and read "Samson & Judy's", "Bake 'n' Bop!" and "Your 3 PM Cakestravaganza" with the fan's characters, cake and whisk as in the render. The victim's letter was reached from `case_4_part_6.sav` (Court Record page 2): the title bar reads "Victim's Letter" and the card reads roughly "Ms. Rosie Ringer", the old "J. Crane" shape gone. Not seen on a running game: the business card (list id 69), which no script bank I could find adds on the DS, and the Promise Notebook strip (list id 169 by the numbering pattern, likewise), so both are checked by decoding only; and the Logic card "Mr. Saint's big moment", where the rig reached the right chapter but not the card. The rest was checked by decoding the built ROM entry by entry and by renders against the fan's pictures. Hardware: The 1.11.1 release build (sha256 a411e3f0...) boots on both: the user booted it on a DSi through TWiLight Menu++ and on a DSPico, title stamp v1.11.1, into the first case (2026-10-01). The tester JPScaravino's record is as in 1.11.0 (Episodes 1, 3 and 4 and the second half of Episode 2 finished across several builds; Episode 5 not reported finished on any build). Saves carry over from 1.11.0, and the patch is applied to the AAI2 Final v2 fan ROM exactly as before.

## v1.11.0: the Case 4 crash after talking to Lotta, long script rows split to fit the engine's load buffer, the fan's touch-tap switches restored, the Mind Chess banner in Capcom's lettering, the burn-mark tap, Logic banner tails, held-B entrances, sentence-end box breaks, and more of the script in Capcom's words

This release is the `next` branch of `port`: 27 commits after the v1.10.0 tag, ending with the 1.11.0 version commit. The DS program code (arm9 and every overlay) is byte-identical to 1.10.0 and to the fan ROM; four files in the ROM differ from 1.10.0 (`jpn/spt.bin`, `jpn/idlocal.bin`, `jpn/logic_keyword_local.bin`, `com/cutdata.bin`), read back with `python audits/romdiff.py` on the 1.10.0 output against the release candidate. Coverage, measured with `python tools/coverage.py` on the release ROM:

    python tools/coverage.py out/GK2-v1.11.0-official-english.nds
                  official   char units
    Episode 1        97.7%  175,424 / 179,474
    Episode 2       100.0%  368,696 / 368,696
    Episode 3       100.0%  377,751 / 377,751
    Episode 4       100.0%  297,663 / 297,663
    Episode 5       100.0%  497,811 / 497,811
    Menus & UI       94.5%  105,423 / 111,588
    TOTAL            99.4%  1,822,768 / 1,832,983
    TOTAL (without the identical-wording counter fix):  99.4%  1,822,573 / 1,832,983
    identical-wording counter fix adds: 10 rows / 195 char units
    rows rewritten in Capcom's style: 29 rows, replacing 1,783 fan units

1.10.0 measured 98.8% (1,810,475 / 1,832,983; rerun today on the released 1.10.0 ROM, sha256 d6f3891a..., with the same counting), so the official-text total is up by 12,098 units counted the same way, or 12,293 with the counter fix's 195. The remaining 10,215 units (0.6%) are fan text or rows written for this port (see the counting note below).

### The Case 4 crash after talking to Lotta (commits 2e474d1 and 912ae1b)

A tester reported that in early Case 4, after talking to Lotta, the Logic, Organizer and Save menus failed: Logic showed a white screen forever, Save a black one, Organizer still worked. His melonDS save state from that point reproduced it at once on 1.10.0 (the public release) and on the release candidates of the time, and did not reproduce on the fan ROM. Entry 230's load size was then measured on 1.8.4, 1.8.5, 1.8.6, 1.9.0, 1.9.1 and 1.10.0, and it is over 0x2000 in all six, so the public docs say 1.10.0 and earlier versions are affected; earlier than 1.8.4 was not measured. A snapshot of the frozen state showed an ARM9 data abort in the heap's free routine, on the block right after the overrun one (the field object keeps five 0x31C-byte script records, each with its own 0x2000-byte buffer).

Cause. The field engine loads the current map's NPC or check script (an entry of `jpn/spt.bin`) into a fixed 0x2000-byte heap buffer. It sizes the read as the 12-byte header plus 8 bytes per row-table entry plus two bytes per unit of the longest row, and it reads that many bytes straight into the buffer with no comparison against 0x2000 (arm9 0200d9ac computes the size, 0200d974 does the read, overlay 7 020b6444 is the slot loader). In this port entry 230 (the Case 4 storeroom talk script) needs 0x2400 to 0x2408 bytes, because its longest row, row 82, the auction conversation with Lotta, is 4,205 units against the fan's 3,551. The extra bytes land on the next record's heap header, and the next Logic or Save teardown frees that block and aborts. The fan has no NPC or check script over the limit; the port had exactly this one.

A second family, the chapter scene scripts loaded into the fifth record, also runs past 0x2000 in both ROMs (27 in the port, 11 in the fan). Those spill into free heap rather than a live header, which is why they had never crashed.

Fix (`tools/rowsplit.py`, runs after `sentence_breaks` and the tap-switch pass, before the archive is built). Every field-slot entry is now held to a need of 0x2000 or less: 29 entries were over it, and 33 rows in them were split, with every word kept. A cut is allowed only after an `{E102}` (box end) that is followed by `{E100}` or `{E101}`. The first piece ends in a jump to the appended row (`{E081:n}`, a plain jump within the same entry, checked in the arm9 handler), and the new row's read mark is the original row's mark plus the boxes before the cut, so the game's read-flag bookkeeping is unchanged. No words are cut and no code is dropped. Entry 230's row 82 is cut at unit 2,048 into pieces of 2,050 and 2,157 units, as new row 99, and the entry's need falls from 0x2400 to 0x17e2. Across the whole ROM the largest field-slot need is now 0x1e30 (entry 290, slot 3, the NPC and check scripts) and 0x1fd4 (entry 334, slot 4, the chapter scene scripts); the only entry still over 0x2000 is 342, a Logic/trial script loaded another way, and it is byte-identical to the fan's.

Checks run. A verifier with its own copy of the arity table checked all 33 rows: pieces rejoin to the original row, every cut sits after `{E102}` before `{E100}`/`{E101}`, every jump targets the new row, every read mark matches. The 421 rows in those entries that were not split are identical to the baseline. Only `jpn/spt.bin` differs from the previous candidate. `coverage.py` and the per-index audits fold the appended rows back through the build's split manifest (`tools/rowfold.py`), so coverage is unchanged by the split (the figure above). On the rig, replaying the tester's crash recipe (examine the statue, watch the Lotta scene, walk left and Talk, then open Save and Logic) now shows the Save prompt and opens Logic, and the split auction conversation plays the same as before the split. The tester then finished Episode 4 on a later test build that carries this fix.

Predictive checks after the fix, because this is a class of bug and not one row (`tools/bufcheck.py`, now run by every build right after the last writer of the affected files, and covered by `tools/test_bufcheck.py` negative tests): (a) every script entry's load need against its buffer, (b) the longest text box in units, (c) the longest examine row, (d) every idlocal entry against the fan's size, (e) the cutdata slot in use, and (f) the Logic banner tails below. A static search (disassembly and data, not run on an emulator) of every other loader of `spt`, `idlocal` or `cutdata` into a fixed buffer found none that can overflow: every other loader sizes its buffer from the entry's own header, and compressed graphics are decompressed through temporary buffers sized from the archive table.

### The Mind Chess banner file is stored properly compressed (commit 912ae1b)

The Mind Chess banner graphic (`jpn/idlocal.bin` entry 25) had been stored as literal-only LZ11, bigger than its own raw data. Nothing overflowed, but the banner needed far more temporary memory while loading than the fan's did. It now uses a real LZ11 encoder (`tools/lz11.py`, optimal parse, window 0x1000, minimum displacement 2 like every stream in the fan's file), which brings the load much closer to what the fan's needed. The decoded bytes are identical to before (compared with two independent decoders), so nothing on screen changes; only this one entry's stored bytes differ, and the ROM file is about 36 KB smaller.

### The fan's touch-tap switches restored (commit 0363089)

`{E11C:n}` sets or clears one bit in the main game-state block. Its only reader is the per-frame tap test of the field's tappable hotspots (overlay 7 020BC8DC), which honours a stylus tap inside a hotspot only while the bit is 1, so it is an on/off switch for taps during scripted scenes. The fan script has 91 of them; 1.10.0 had 79. Fifteen of the fan's switches were missing, in 12 rows (16/6, 16/33, 16/34, 89/1, 89/2, 101/5, 177/5, 231/48, 264/0, 277/1, 310/17, 310/23), and three rows (22/0, 293/9, 387/1) carried an off-switch the fan never had. `tools/e11c.py` puts back the fifteen and removes the three, each guarded by the hash of the row it expects; afterwards every row's ordered list of these commands equals the fan's (91 against 91). This was not the cause of the Lotta crash (reading the code shows a missing switch only leaves taps live during a scene), and no report traces back to it; it restores the fan's behaviour.

### The Mind Chess banner in Capcom's lettering (commit 27fdd2f)

The banner that flies in at the start of a Mind Chess and the one that ends it now use Capcom's own lettering for "Mind", "Chess", "Checkmate" and "Commence", laid out the way Capcom's banner is. "Checkmate" is drawn as one piece instead of pieces that grew separately, which removes the 1.10.0 frame sequence "Clckmate", "Chckmate", "Chickmate" while it zooms in. On the rig every zoom step reads "Checkmate" whole. One thing remains and was accepted: for a single frame a 1 to 2 pixel hairline can show between the e and the c, because the seam runs through outline ink; 1.10.0 had the same hairline at one zoom scale. The tester's comment on the first candidate was that the lettering looks great.

### The Logic keyword banner tails (commit 532583e)

The tester found the Logic keyword banner "Hidden body" reading "Hidden body den?". Cause: `jpn/logic_keyword_local.bin` banners 242, 244 and 246 ("Hidden body", "Was he stomped on?", "Side gate chain cut") span six sprites (192 px wide) but their graphic header declares 1,280 bytes, while the fan stored 256 more bytes after the declared data (fragments of the fan's own text: "den?", "r", "en"). `logic_cards.py` rewrote only the declared 1,280 bytes, so the fan's leftover tails showed beside the new lettering. This has been so since 1.8.5. Fix: the builder now reads the cell's full extent, redraws exactly as before, writes back the whole extent, and reads each rewritten card back as the display sees it, raising if it differs from what was drawn. In the three banners the leftover ink bytes go from 56, 31 and 37 to 0, 3 and 0 (the 3 in banner 244 is the port's own question mark). A scan of every graphic file the build writes (Logic cards, plates, strips, Mind Chess, close-ups, title, opening and save screens) found no other entry with the quirk. Only those three entries differ from the previous candidate, only in the tail bytes. This is checked by rendering the built graphics and by the build's own read-back, not yet on a running game.

### Known limit: "Gavelle" without its accent

The Case 4 visitor log (`upcut_local` entry 242, drawn by `tools/cg_names.py` in the fan's close-up face, `txtcut_font.json`) has no accented glyphs, so it reads "Gavelle". Organizer descriptions and Mind Chess use the small font, which has no accent slot, so the same. No glyph was drawn by hand. In dialogue the accent shows (1.10.0). The keycard log pictures `upcut_local` 210 and 242 now carry a grave e built from the face's own e (see the 1.11.2 branch section at the top), so this limit no longer applies to entry 242.

### The burn-mark tap (commit cac8385)

In Case 4's Coroner's Findings you are asked to point at the burn mark on the document. The close-up screen carries Capcom's English wording, but the tap rectangle in `com/cutdata.bin` (slot 47, for cut 208) still sat where the Japanese lettering was, so in 1.10.0 it covered the words "of victim's" instead of "burn" and "mark", and the right answer was rejected. `tools/cutdata_hotfix.py` derives the rectangle from the text renderer's own line layout (no typed coordinates), guarded by the hashes of the row text and of the fan's `cutdata.bin`. `audits/audit_hotspots.py` (new) decodes the ROM's image and slot and checks that every "burn" and "mark" pixel is real ink inside an accepted rectangle and that no other lit pixel is; for the other point-at prompts (photos and maps, no phrase) it checks that image and slot are byte-identical to the fan's. On the rig a tap on "burn" was accepted and a tap on "of victim's" rejected. The audit covers only this prompt's text; the other 23 point-at prompts show pictures the build does not modify.

### Held B and the entrances that froze mid-move (commit 3348857)

An animated entrance (`{E111 a,...}`) is normally followed by `{E112 a}`, which waits for that actor's move to finish; 4,188 of the game's 4,221 entrances have it. The other 33 are Capcom's own script, identical in the fan ROM. With B held to skip, the next box's `{E12F ...}` overwrites the actor's single task slot and the move stops where it stands: entry 119, string 3, box 1 leaves Edgeworth at about x = -100 with only a sleeve on screen. `tools/skipguard.py` inserts `{E112 a}` after the `{E111}` at 13 of those entrances, each guarded by the hash of its string; the rest are left alone. Only those strings change, by one command each. On the rig, the Edgeworth scene with B held is now whole.

### Box breaks moved to sentence ends (commit 1c24721)

When Capcom's text does not fit one box, the port splits it, and a scan found 432 dialogue messages where that split fell mid-sentence although a sentence end fit. A three-tier rule classified them (266 automatic, 47 flagged, 119 kept as they were, 60 of those because an animation or sound code blocks the move); I reviewed the flagged tier and approved 46 of the 47. That made 312 breaks to move; 15 were dropped because the new break would cross an animation or sound code, leaving 297. `tools/sentence_breaks.py` moves them. Words, their order and every control code are unchanged, and each moved box is laid out again by the port's own layout and checked against the recorded widths.

### Scenes laid into the fan's box structure, condensed rows, and more Capcom rows

- **Relaid scenes** (a81e78f). Three scenes had stayed the fan's wording because the fan's boxes are laid out differently from Capcom's: entry 93 (Episode 2), entry 236 (Episode 4) and entry 340 (Episode 1, a Logic scene). `tools/relaid_rows.py` keeps the fan's box skeleton byte for byte and lays Capcom's converted words into it, guarded by hashes of the fan strings, Capcom's source strings and the result. In 10 of 101 boxes Capcom's words need a fourth line at 240 px and become two boxes, as the port already does elsewhere.
- **Condensed rows** (425feff, f343782). 89 small-font rows (Mind Chess options in banks 453 to 455, Logic cards and item descriptions in banks 395 and 432) whose Capcom text overflows now carry shorter wording that keeps Capcom's words, each wording approved before it was built; the last four descriptions (tunnel photo, bouquet, shoes, nurse profile) were added in f343782. 89 applied, 0 fell back to the fan.
- **Tolerant lookup** (513b197). 23 descriptions and Logic cards whose Japanese differs from Capcom's only by a comma or the DS-only details suffix now match Capcom's row.
- **Last rows** (7813789). Capcom's line for the Episode 4 gift refusal is ported; one candidate row (DS[36] string 37) was dropped as unreachable. The coverage counter now credits fan rows that already read exactly as Capcom's (see the counting note).

### Rows Capcom never wrote (commits 77fd6b5 and 0064f36)

29 rows had no Capcom counterpart that fit: two guard conversations (13/1, 13/3), the red-dot line (37/9), three organizer descriptions (432/245, 312, 333), 14 save-system prompts (bank 460) and nine save-slot labels ("End" became "Latter"). They were written for this port, in Capcom's style, in `tools/rewrite.py`, each guarded by the hash of the fan row it replaces and each control code checked against the fan row's own. They are measured against their boxes (dialogue in the main font at 240 px and three lines, descriptions in a 140.5 px field of at most four lines, save prompts in a 181 px budget) and are excluded from the official-text count, which reports them on a separate line. The rewritten wording was approved before it was built; six of the save-menu rows (delete confirmation, saving, two load errors, new episode, and the matching dots) were added in 0064f36 so they sit in the same style as the first eight prompts.

### Counting note

Three things about the coverage counter changed in this release, and none of them changes the 99.4%. First, a fan row that already reads exactly as Capcom's own wording (for example a few Mind Chess lines such as "Objection!" and "Hold it!") is now counted as Capcom's; before, it counted as fan text because the bytes matched the fan row. It adds 10 rows and 195 units, and the total is 99.4% with or without it. Second, the rows written for this port in Capcom's style are not counted as Capcom's, and are reported on their own line (29 rows replacing 1,783 fan units). Third, the rows appended by the buffer split are folded back into their original rows through the build's split manifest before rows are compared, so the split does not affect the count. The method for everything else (a row is official when its bytes differ from the fan row after names and titles are applied) is the one set in 1.5.0. The figure is from `python tools/coverage.py`, run against the current build.

### Coverage of the text the game can show (static analysis, no playthrough)

`tools/coverage.py` counts every stored row, so the 99.4% includes text the game never displays (Japanese placeholder rows in the Mind Chess banks, 15 orphaned script rows, dead rows nothing points to). A separate analysis listed every place the engine can start a script row (56 call sites, the three row-setting primitives at 0x0200dc54, 0x0200dc20 and 0x0200db2c), decoded every table and script command feeding them, and marked each of the 5,442 rows SHOWN, UNKNOWN or UNUSED, using the same official/fan split as coverage.py. SHOWN only: 99.857%. SHOWN plus UNKNOWN (the conservative figure): 99.813%. With display-only arguments distrusted as well: 99.709%. All rows (coverage.py): 99.443%. A second model checked it with its own code and reproduced 99.857% and 99.813% at three decimals after two path corrections. "99.9%" is not used because two Mind Chess rows and every chapter after the first Mind Chess hang off one edge (E201) whose reader was not found. The remaining visible non-Capcom text is mainly DS-only save and load messages, a few Episode 1 lines Capcom's release lacks, and a handful of item descriptions and Mind Chess options. Public wording: "Based on an analysis of the game's code rather than a full playthrough, about 99.8% of the text you can actually see in the game is Capcom's official wording."

### The Mind Chess wait button reads "Bide my time"

The Mind Chess "wait" button showed the fan's "Wait and see", drawn as a picture, where Capcom's Collection says "Bide my time". A tester pointed it out. It is redrawn in Capcom's wording.

### Also in this release

- Every `assert` in the tools became an explicit raise (b34c96b, 86a9172), so a check can no longer be switched off by running Python with `-O`. The output ROM is byte-identical before and after.
- The index-argument guard also restores the string indices of six more codes (`E200`, `E1FD`, `E20A`, `E17E`, `E17F`, `E180`) from the fan (19791cd). A whole-script comparison found all 1,114 occurrences in 1.10.0 already identical to the fan's, so nothing changed in the ROM; it is a guard with an audit fixture.
- `audits/measure_linewidth.py` now measures every dialogue-font line, narration included (8c5aa8a).
- Workflow actions moved to their Node 24 versions (a8f5b5b); saves, zips and 7z archives are ignored by git (0c2e623).

### Testing for this release

The rig replayed the crash recipe and the split conversation (above), the burn-mark tap, the held-B Edgeworth scene, the save and delete prompts, and the Mind Chess banner at start and end. The tester, JPScaravino, finished Episode 4 on the 1.11 test builds (started on the first, finished on the third, "works perfectly from start to finish"); Episode 5 has not been reported finished on any build. I booted test builds of this release on a DSi through TWiLight Menu++ and on a DSPico, into the first case on both. Not seen on the rig: the two guard lines (13/1, 13/3), the red-dot line (37/9), card 432/245 (the last two have no route the scripts could find, so they were checked in the data), the officers' cards, the episode-clear prompts, and the erase-all screen reached by holding B, X and Select at power-on. The Logic banner fix and the tap-switch restoration have been checked in the data and by rendering, not on a running game.

## v1.10.0: the Case 2 rebuttal freeze and its Case 4 twin, four box-boundary defects, the DS-only gate lifted, restored DS staging, Mind Chess fixes, accents, louder shouts and ROM compaction

This release closes out the `fix-string-index-args` branch (commits 180ddaff through 50d11fa
on `port`, ahead of the v1.9.1 tag) plus the earlier button-glyph work. Coverage is
character units of official text over total; the counting method itself has not changed
since it was corrected in 1.5.0 (see that entry above), only the amount of text that
qualifies. Measured today with `python tools/coverage.py "out/GK2 (Official English, DS port).nds"`:

    Episode 1        97.7%  175,424 / 179,474
    Episode 2        99.9%  368,362 / 368,696
    Episode 3       100.0%  377,751 / 377,751
    Episode 4        98.4%  292,970 / 297,663
    Episode 5       100.0%  497,811 / 497,811
    Menus & UI       88.0%  98,157 / 111,588
    TOTAL            98.8%  1,810,475 / 1,832,983

The Menus & UI and total figures are below the 89.3%/98.9% an earlier 1.10.0 candidate measured,
because the Mind Chess font-measurement fix below reverts some rows to the fan's wording
where Capcom's does not fit the bar (723 character units), partly offset by more official
text elsewhere. sha256 of the release build is
`d6f3891ab53609cfff938adb2c79d4bc3f26a6d86697b5167db8f864da0a4a51` (VERSION and
REFERENCE_ROM_SHA256, commit 757baf3), 50,627,184 bytes; two identical builds and a
clean-clone executable doing a full extraction reproduce it.

### The Case 2 and Case 4 rebuttal freezes (entries 92 and 248)

A tester's report of a freeze in Case 2, right at Gavelle's prison rebuttal, reproduced on
the rig from his own save: the rebuttal setup ({E11F} x5, {E120}) points each of the five
statements at a string in the same entry by index, and every one of those indices was one
string early, because `dstext.py` copies the Collection's argument units through unchanged
while the region aligner's re-cutting (`RECUT_SHIFTED`) skews them. Statement 0 landed on an
empty stub, no statement box was drawn, the next menu handler dereferenced a widget that was
never made, and the ARM9 data-aborted and parked in the BIOS. A
proof build with only entry 92's index arguments corrected, opened the rebuttal clean: five
correct statements in order, on-topic Press reply, no crash, verified by eye.

The toolchain already copied {E187}'s arguments from the fan ROM (the 1.8.6 fix) and
`region_align` rewrote {E081}'s. Commit 0548c257 extends that same copy, gated on equal
argument counts per string, to every other code whose arguments are string indices:

    E187 (both, unchanged)  E11F 1-3  E120 1  E080 0  E0B0 1,3,5,7
    E1C1 0  E164 1  E161 1  E162 0  E1A6 1-3  E1E9 0  E11B 1  E160 0

90 argument units change across 12 entries in Cases 2, 4 and 5; nothing else in the ROM
moves. Entry 248, a Case 4 rebuttal (Gramma's report), carried the identical fault, with one
of its strings pointing at itself. `audits/audit_indexargs.py` (new) fails any build whose
index arguments disagree with the fan ROM's; its fixture checks exit codes clean 0 / broken
1, and the pre-fix release output fails the new audit as expected.

Entry 248 has not been reached on the rig: no known save sits close enough, and it needs
three earlier rebuttals solved first. It is verified only at the data level, the same way
every other entry the rig has not reached is verified: its argument units now match the fan
ROM's exactly, gated the same way as entry 92's.

### Seam cues and the map value (entries 95, 221, 259, 411)

At a re-cut seam the fan ROM keeps some cue commands between a string's last box and its
jump tail; the converter had been moving the Collection's equivalents to the head of the
next string instead. Of five seams flagged by a 2026-08-23 review, three remain in the
current script: entries 95, 221 and 259. Entry 95 is Dogen's testimony in Case 2, a few
scenes after the Gavelle rebuttal: {E11B}<55,18> is a conditional jump (flag 55 -> string
18), and in the fan ROM it is checked at the end of string 16, just before the jump back to
string 8. Mine ended string 16 with that jump and put the check at the head of string 17
instead, so after string 16 the flag was never tested and the testimony could loop forever.
Commit aa605a8 restores each seam's run to match the fan unit for unit, gated so the commands
removed from the next string's head must equal the commands copied into the previous one
(a first cut of this change lost entry 95's {E100}<01>{E121}, which is what that gate now
catches). Entry 411's map list ({E131}) held 3 where the fan and the Japanese retail hold 2;
`DS_VALUE_ARGS` restores it and `audit_indexargs` checks it, the same way the 1.8.6 strip ids
are protected.

### 16 prompt questions and 28 testimony statements trimmed to fit

The DS engine shows each testimony or rebuttal statement in exactly one message box, three
lines; all 262 statements in the fan patch and the Japanese retail fit one box. Capcom's
English for 28 of them needs four lines, so the converter had been spreading them across two
boxes, and the engine only ever shows the first. This was watched on the rig in Case 2:
Gavelle's third statement never showed its second half. Each of the 28 now gives up a word or
two, chosen with the rule that no time, place or detail a contradiction could hinge on is
dropped, reviewed with Gemini before use and signed off by the
user.

Separately, when the game asks you to present evidence, point at a spot or press a statement,
the question stays on screen in the box that ends the previous utterance while you choose.
Capcom's English for 16 of these prompts runs to four lines, so the same two-box split
happened, and only the second box stayed up during the choice. A tester's screenshot of
Winner's confrontation ("...couldn't possibly have taken the weapon out of the prison with
them!") showed exactly that, the question missing its first half. Each of the 16 now gives up
a word or two the same way; the Winner line drops the standalone word "possibly"
(option B of the review with Gemini).

Both sets of edits are stored the way `tools/condense.py` already stores condensed
descriptions: keyed by entry and string, a hash of the source text, word positions to delete
or replace, and a hash of the result. No Capcom or fan text is stored in the repository; a
Collection whose wording does not match the hash is left untrimmed (the old two-box behaviour,
not a hang). `tools/stmt_trim.py` was also rewritten so every unit outside an edited word
passes through exactly as it was; the previous version treated the zero-space seam between two
messages in one string as a single word and moved its control codes, which shifted every
message's first word into the box before it on a first build. The generator now refuses any
edit that touches a seam or a box end.

Measured on the merged output: 44 trims (16 prompt, 28 statement) are byte-identical across
every later build in the branch; prompt questions split across boxes go from 9 (the
pre-existing, structurally necessary ones) to the same 9, with three further {E106}
continuations that genuinely need two boxes (Fender's line, and two others).

### The {E106} box-boundary fix

{E106} does not end a message box. Its handler, overlay 7 address 0x020ACEB0, does the
engine's read-mark bookkeeping and returns; only {E102} and {E104} clear the render buffer and
canvas. The converter had been treating {E106} as a box boundary and laying out the text on
each side independently, so where the two sides met on one line the renderer cut the line off
mid-word at the box edge. Eddie Fender's line in Episode 2 ("...I do remember?" / "You
betraying everything you were supposed to stand for") rendered as one run, "remember?You
betraying everythin" with "g you were" lost, photographed on the rig.

Correcting the instruments to measure this properly first (commit 3c1fdee) found the true
count of dialogue lines wider than the 240px box was 278 (worst 473px), not the 2 the old,
buggy instrument reported; the fan ROM itself measures 278 the same way, so this is an
inherited defect the tooling could not previously see, not a regression. The fix
(`dstext.e106_clears()`, merged as fa3edcb) keeps buffering both sides of an {E106} as one run
except where a prompt or popup code (one of {E163} {E1CF} {E198} {E160} {E113} {E234} {E19C})
follows before the next text; there, the Japanese retail script shows the box does clear, and
210 of 283 such cases already ran more than 3 lines without clearing, against 0 of 27 on the
other side of the rule. The same helper is shared by `audits/audit_typography.py` and
`audits/measure_linewidth.py` so the instruments and the converter agree.

A rescue pass in the same merge also moves where an over-long message breaks between boxes,
towards a comma or dash instead of mid-phrase, changing 137 strings with every word, control
code and glyph colour unchanged. Measured on the merged output against the pre-merge build:
lines over the 240px box width go from 26 to 2 (widest 469px to 253px), the 44 statement and
prompt trims stay byte-identical, and coverage is unchanged. Verified on the rig:
two complete boxes with the arrow visible on a proof build (sha256 52ca3e4e...), matching the
earlier proof against the pre-merge candidate.

### DS button glyphs get Capcom's wording and the real DS button name (commit 180ddaff)

Capcom's how-to-play lines carry {E2B0}, an inline picture of the controller button being
described, which the DS engine does not know; `inject.py`'s foreign-code gate discarded the
whole string and the fan translation's version survived instead. Measured on the pre-fix
build, this cost 20 strings and 15,212 character units, almost entirely tutorial material.
`tools/buttons.py` substitutes the DS button's name for the glyph before conversion, from a
20-row, 40-glyph table in `tools/button_icons.json`, every icon id verified against the real
Collection strings. Which button to name comes from the fan row for that same scene, never a
global table, because the same icon means Rewind in one scene and the information list in
another. The inserted name is wrapped in the keyword colour the fan used for the same picture.
18 of the 20 rows now pass the DS-only-command gate on their own; coverage moves from 93.8% to
94.6% (Episode 1 86.4% to 90.3%). The two rows that still fall back to fan text are the
Gumshoe partner-topic rows, where the fan highlights eleven words against Capcom's six.

Commit 2e3d11d closes the last of the 21 button rows: entry 106 string 0, the Episode 2
re-creation switch, names no button in the fan row at all ("select Little Thief on the bottom
screen"). Three independent sources agree it is the Y button: Episode 5's own fan wording for
the same action, Episode 1's fan line naming Y as the partner button, and StrategyWiki's DS
walkthrough for the same scene. 19 of the 21 rows land with this table complete; the injector
reports zero records kept as fan for an official-only control code, where it reported three.

### Zero-unit audit (commit 7e60963, on top of 66ee62d)

The DS engine walks a string with its own arity table, and a zero unit in text position ends
the string there; anything after it never runs. The gate change below already guards the main
conversion path against this. `audits/audit_zeros.py` (new) additionally walks every shipped
string, arity-aware, on whichever path produced it (including the row-by-row menu-bank path
and the localisation-table patches, which bypass the per-string guard) and fails on any
text-position zero except the one the fan ROM itself carries at entry 95 string 16, after
{E121}, in the same place in both scripts. On the current output: 10,705 strings, one zero,
allowed as the fan's.

### The DS-only gate lifted (commit 66ee62d): coverage 94.6% to 98.9% (98.8% after the Mind Chess fix)

A block in the converter kept the fan's line whenever Capcom's version carried fewer
{E041}/{E042} codes than the fan's, added for the v1.4.2 hang at the Episode 1 Gourd Lake
handoff. Re-analysis showed both codes are plain colour setters (orange keyword text, blue
monologue text), not something the engine waits on, and that the v1.4.2 hang was really an
unmapped {E2B0} button-glyph code passing through, which `_has_foreign` and `tools/buttons.py`
already stop. A throwaway build with the gate off ran Episode 1 past the Gourd Lake handoff
twice on the rig with no freeze, plus a six-attack adversarial review pass.

The gate is now `KEEP_DSONLY_GATE = False` (code kept, not deleted), replaced by the guard
that matches the real hang: a converted string with a zero unit in text position before its
end keeps the fan's version instead. This refused two menu strings in entry 460, which is
rejected as a whole by a separate control-code profile check anyway. 77 of the 90 rows the old
gate held back are now Capcom's; 13 stay fan text for other reasons (a per-row menu pixel-width
budget in three menu banks, a box-loss safety net, and entry 460's rejection). Verified on the
rig: Episode 1 reaches the Gourd Lake handoff live with the gate off (captured on the rig).

### Coverage-counting note

As stated in the intro above, the method by which a row counts as "official" (bytes differ
from the fan row after names and titles are applied) has not changed since the correction
made in 1.5.0. Every percentage in this entry comes from `python tools/coverage.py` run
against the current build, quoted with that context so it is not mistaken for a new counting
change.

### All 20 shout slots are Capcom's audio (commit e67c26b)

The fan patch re-recorded 20 samples in `com/kenji2_sound.sdat`. `tools/voices.py` had imported
Capcom's English for 13 of them and said the Collection had no language variants for the other
seven. It did, for five of them: the tool matched wave archives by name, and on the DS the name is
not the SE number (SE 31 is `wav_se_013`, SE 33 `wav_se_019`, and so on). It now resolves every slot
through the `seq_se` sequence archive's records and the bank table, and imports all 20: eighteen of
Capcom's English shouts and, for SE 32 and SE 102, which are plain sound effects with no language
variants, Capcom's base clips. The seven new slots are IMA ADPCM at 22 kHz like the other ADPCM
shouts. The thirteen slots imported before come out byte-identical; only the sound archive changes,
and every sample decodes back and correlates 0.990 to 1.000 with Capcom's clip. Ten of Capcom's
clips stop at about 1.3% of full scale rather than at silence, where every retail DS shout ends at
zero, so every clip now gets an 8 ms half-cosine fade at its end; all 20 decode to a final sample of
exactly 0.

A pre-compaction candidate (sha256 `cf361075...`, superseded, sent to a tester before the fixes
below landed) booted on melonDS to a title screen reading v1.10.0 and played from a chapter save.
The rig's emulator runs without an audio device, so the shouts were checked by decoding them, not
by ear on the rig; I approved the loudness stage below by ear from the decoded clips before
turning it on.

### The DS camera, character positions and poses restored (commit 149a0db)

The Collection re-tuned camera framing, character positions and poses for its own wider screen,
and dropped some poses outright. On the DS that showed up as the camera stopping short of its
mark, an officer or Edgeworth left out of frame, or a character standing in the wrong pose for
the line. Each string's sequence of position, camera and pose commands now matches the fan ROM's,
placed in the same box and on the same side of the text, the same copy-from-the-fan approach used
for the string-index arguments above. `audits/audit_staging.py` (new) checks this, with three
fixtures: the Case 2 camera argument that motivated the fix, a staging command moved into the
wrong box in a string whose box-end count still matches the fan's, and a staging command moved
from after some text to before any text in the same box. The same commit prices the two accent
slots below like a plain "e" in the sparse-bank width check, so an accented row is priced
normally instead of being forced wide as unpriceable.

### Mind Chess measured in the font it is actually drawn in (commit 90fe921)

A text-box sweep found Mind Chess banks had been measured against the dialogue font's widths,
although the game draws Mind Chess topic banners and option rows in its own smaller face. That
mismatch was losing the second line of a topic banner and the last letter of an option row
("hopping ma."). Those banks are now measured in the small font against limits taken from what
the game actually shows on screen; a row that still does not fit keeps the fan's own wording
rather than being cut, and the accented "e" below, which that small font does not have, falls
back to a plain "e" only in this font. The wrap now counts a closing parenthesis added at a box
break, one fan line gets a guarded line-break move, and `audits/audit_widgets.py` and
`audits/measure_linewidth.py` both fail on any Mind Chess overflow left after the fix.

### Accented letters in dialogue, and which fan font slot is which (commits 1b41147, c363ee6)

The fan font already draws e-grave and e-acute, in two slots the fan translation never used;
dialogue now uses them instead of the plain letter, so "Gavèlle" and "attaché" show their
accents. The smaller description and Logic card face's accent slots are unverified, so it
keeps the plain letter there. Trim tables (`stmt_trim.py`
and `txtcut_trim.py`) hash accent-insensitively, so an accent does not break a trim keyed to
the unaccented text.

The first reading of the font data had the two slots backwards: the glyph rows are stored least
significant bit first, and reading them most-significant-bit first mirrors and swaps the pair, so
the judge's surname rendered with an acute accent instead of a grave one. Corrected: e-grave is
the fan font's U+30A7 slot, e-acute is U+0415. Seen on the rig as "Judge Gavèlle!", the accent
correct. Mind Chess banks carry no accents (see above).

### Two-line titles break at a natural phrase (commit 1b41147)

A testimony or rebuttal title too long for one line used to break wherever the wrap fell, which
could strand a single word alone on the second line. The title composer now looks for a
preposition to break before when one is available, and keeps a title's closing dashes together on
the second line rather than splitting them from the word before.

### The Mind Chess banner reads "Mind Chess" (commit 040d68f)

The animated Mind Chess banner still read "Logic Chess", the older working name, where
Capcom's script calls it "Mind Chess" and ends its win screen on "Checkmate" rather than the
fan's wording. Both are now drawn from the player's own Collection install into the fan's
existing banner pieces: only tile pixels and each piece's horizontal offset change, the animation
itself is untouched. Rendered from the ROM with the game's own animation positions.

A tester's video of the first candidate showed three problems, all fixed in commit a8ac8a4:
"Mind" and "Checkmate" were drawn in two colours only, next to the fan's "Chess", which shades
from blue to white through the banner's 11-step palette ramp (idlocal entry 26, bank 0). All
redrawn letters now use that ramp. "Checkmate" was upright; it now has the same lean as "Mind".
And the cut between its first sprite piece (cell 9) and the rest (cell 10) ran through the "e";
it now falls in the gap between "e" and "c", with the word narrowed slightly (183 of 192 px) and
re-centred so the cut lands on the piece boundary. The build stops if no clean cut exists.

Checked on the rig on 2026-09-27 at 60 fps, Case 4's Mind Chess against Excelsius Winner: both
banners are right at rest. During the end banner's zoom-in, the first three frames still hide part
of "Checkmate" ("Clckmate", "Chckmate", "Ch|ckmate"), as the earlier build did. Cells 9 and 10
scale about their own anchors and overlap while enlarged; the seam inside cell 10's two objects
never breaks. The fix is to carry the whole word in one cell, which means adding an OAM entry to
the cell data, the same change "Commence" needs for Capcom's name-on-top layout. Both are planned
for the next release.

### Louder shouts (commits e688f39, f0c37be)

The shouts imported from the Collection peak-normalise quieter than the DS mix expects, so
Capcom's English sat several dB under the Japanese level and under the music once played. Each
of the 20 imported clips is now gained toward its Japanese counterpart's loudness for
that slot and peak-limited afterward, closing most of that gap; a few shouts are still 1 to 4 dB
under the Japanese level on purpose, to avoid squashing them against the music bed. The 20 gain
targets are stored as plain numbers in the tool, so every player's build applies the same values
without needing a copy of the Japanese ROM to measure them from. The stage was optional and off
by default in the first commit; the second turns it on for every build. I approved the loudness
by ear from the decoded clips before turning it on.

### The output ROM packs smaller (commit 5750653)

Earlier builds left the old copy of a file behind inside the ROM's filesystem whenever a later
pass replaced it, since nothing ever reclaimed that space. The build now packs the output so a
replaced file's old copy is not carried along; every file that ships is byte-identical to before,
but the file offsets, the FAT, the header's size and capacity fields, its CRC, and the padding
between files all change to match the tighter layout. The ROM drops from about 72.7 MB to
50.6 MB, and the patch built against it from about 4.3 MB to 3.9 MB.

### Also in this release

- `225b325` and `b33a9f8` (internal only, no ROM change): the public repository no longer
  stores lines of Capcom's or the fan's dialogue, narration or document text in comments or
  review tables (`tools/txtcut_trim.py`, hash-and-edit-ops the same way `stmt_trim.py` does).
  Names, titles and UI labels the build needs are unaffected. The output ROM is byte-identical
  before and after (`52ca3e4e...`).

## v1.9.0: every line re-measured against the game's own font

Short version: the tool had been guessing how wide each letter is, and guessing narrow. It
now reads the real width of every character out of your own ROM, so the text fills the box
the way it should and stops running off the right edge.

Here's what was wrong. To decide where to break a line, the injector has to know how wide
the line is so far. It never had the real numbers, so it used a rough model: this class of
character is about this wide. That model ran narrow, and two things followed from it. Lines
came out shorter than they needed to be, which wasted space in every box. And 59 lines in
the shipped script were actually wider than the box, so their last word or two ran off the
edge of the screen where you can't read it.

The real widths were there the whole time. The fan patch keeps a table of 2,012 characters
inside the DS's own code, each with the exact number of pixels the game moves along after
drawing it. That code is compressed, which is why nothing had ever read it.
`tools/fontwidths.py` decompresses it at build time and lifts the table straight out of the
ROM you supply. As with everything else here, nothing ships with the tool.

The worst offenders were the long shouts. A scream with no spaces in it can't be broken at a
space, and the old code just let it overflow. A word too long for the box is now split
across lines instead.

Measured on the actual release build:

    python audits/measure_linewidth.py "GK2_186.nds" "GK2 (Official English, DS port).nds"
    1.8.6   59 lines wider than the 240px box, widest 335px
    1.9.0    2 lines wider than the 240px box, widest 253px

The two that are left aren't the same story, so here's both. The first is a tutorial line
that opens with a round bracket and overhangs by 13 pixels. It does exactly that in 1.8.6
too, and this release neither causes it nor fixes it. The second one I did cause. It ends a
thought, and when a thought runs over a box the closing bracket gets added afterwards
without being charged against the line's width. That gap has always been there; the old
wrapping just left enough slack that it never showed. Now that lines fill the box properly
it tips one line one pixel over. One pixel of a bracket, on one line, and the fix belongs
with the wider rework rather than bolted on here.

One audit came out worse, and I'd rather say so here than have you find it.
`audits/audit_widgets.py` checks the option widgets, meaning the lists of questions you pick
from in Mind Chess and the Logic keyword cards, against the widest line the fan patch ever
put in that same widget.
Those lists are wrapped by the same code as the dialogue, so widening the dialogue budget
widened them too:

    python audits/audit_widgets.py "GK2 (Official English, DS port).nds"
    1.8.6   68 rows over      1.9.0   94 rows over

Nearly all of that is two of the nine banks, 456 and 457, where the fan patch left the
widget almost empty. The "widest line the fan ever put there" is therefore drawn from a
handful of Japanese rows and doesn't bound much: 227 pixels for one and 172 for the other.
The sibling widgets show the strip is a good deal wider than that, since the fan patch
itself draws a 340 pixel line in one of them, and nothing I write into these two goes past
240. Of the other seven banks, one improved and six didn't move.

I did finally get one of these widgets on screen, in the first Mind Chess of Episode 1, and
it says something useful about that count. The option strip is about 238 pixels of the
256 pixel screen, and the question drawn in it measures 179 pixels on screen against the
263 the audit credits it with. So this widget draws in a smaller face than the dialogue
box does, and the audit is pricing it in the dialogue font's pixels, which overstates the
real width by roughly a third. Nothing in these banks is close to the edge of the strip,
and the only widget where anything comes near it is one where the fan patch's own longest
line is still longer than mine.

That doesn't make the count meaningless, since both sides of it are measured the same way,
but it does mean the right fix is to give these widgets their own font rather than to
narrow the text, and that's a job for after this release. Bank 457 in particular still has
not been seen drawing anywhere: the menu I captured turned out to come from a different
bank. I'd rather say that than leave you with the impression it's all been watched.

Coverage hasn't changed: 93.8% of the script is Capcom's writing, Menus and UI 86.9%, the
same figures 1.8.6 carried. This release rewraps text rather than adding any.

It does move characters around, though, and in one way that's worth calling out because you
might notice it. When a thought is too long for one box, the game has to close the bracket,
turn the page and open it again. Because lines now hold more, 136 thoughts that used to be
split across two boxes fit in one, so that break and its brackets are simply gone.

Character names are decided by a separate set of budgets that were cut against the old
model, so those are pinned to the old model on purpose rather than quietly re-measured
against numbers nothing has verified. The 73 rows that take Capcom's name and the 1 that
keeps the fan's are exactly what 1.8.6 shipped.

One warning worth reading. This moves every line in the game, and only one episode of this
port has been played through to the end, on an older build. If you find a line broken in a
strange place, or text sitting oddly in a box, please open an issue and say where.

## v1.8.6: the answer menus that froze the game

A tester playing 1.8.5 hit a hard freeze in Episode 2, right after the crime scene has been
examined. Edgeworth asks what's missing from it, the red "Select your answer" bar comes up,
and then nothing. No buttons, no input, the game is gone. The same thing happened in Episode
3, at the second rebuttal against Gusto.

It's my bug, and it has been in every release since 1.4.4. When the game builds an answer
menu it names the button image to use for each option. Those numbers come from Capcom's
script, and Capcom's numbering is not the DS's. Fifty of the game's sixty two answer menus
happened to line up anyway. Twelve did not. The Episode 3 one pointed at a colour palette
instead of a button image, which is the kind of thing that stops a game dead.

Five of the twelve had a second problem: the number saying which line an answer continues
from was one too low, which would have sent you down the wrong branch. The build already
fixed exactly that for another command, and simply wasn't doing it here.

Both are fixed the same way now, by taking those numbers from the fan patch, which has the
DS's own numbering. Twenty five of them were corrected in this build. Nothing else in the
script moved: the read back against 1.8.5 shows the script file and the title screen's
version stamp, and nothing else.

There's also a new build check, `audits/audit_choicearg.py`, which refuses a build whose
answer menus name a button image that isn't there. It's the ninth audit, and like the others
it's tested against a deliberately broken copy of the build so I know it can actually fail.

Proof: the tester's own save file, on the 1.8.6 ROM, at the exact spot that froze. The three
answers appear, the scene plays on.

## v1.8.5: the Logic keyword cards in the fan patch's own lettering

The same tester who found the Episode 3 talk bug said the Logic keyword graphics I edit
looked a bit odd. They did. Those cards and the banner above each keyword's description are
images, not text, so the official name has to be drawn into them. Until now it was drawn in
the Collection's own font squashed down to the DS size and forced to one bit per pixel, on a
card interior wiped to flat bands, and long names were squeezed sideways until the letters
touched. Next to an untouched fan card it stood out immediately.

They are now drawn in the fan team's own pixel lettering. Nothing ships with the tool: every
letter, the spacing between letters and words, and a clean copy of the card with no text on
it are all cut out of your own ROM at build time by `tools/logic_font.py`, from the fan's 133
cards and banners. What the repository holds is the fan's own card text, so the harvester
knows which shape is which letter.

Proof, since none of that is worth anything unless it reproduces the fan's work: redrawing
the fan's own card text with the finished pipeline gives back 75 of its 101 cards and 83 of
its 93 banners pixel for pixel, whole images, background and the dark outline under the white
letters included. Of the 26 cards that differ, 10 come out exact once the block of text moves
the one row the fan moved it by hand (the fan used two heights for a two-line card with
nothing in the text to tell them apart, and I use the one it used more often), 14 differ
where the fan tightened a line by hand, and for 2 my record of the fan's text only holds the
first line, so they were never a fair comparison. Where Capcom's name for a keyword is the
same as the fan's, my card and banner come out byte-identical to the fan's: 17 cards and 18
banners.

103 of the 133 keywords have an official name and all 206 of their images are redrawn (this entry shipped 97 and 194; 1.11.1 added six, see its entry). Two
names are wider than any banner can hold even with the spaces narrowed, so their banner
carries a shorter form while the card keeps Capcom's full name on three lines: "Sound of
something breaking" becomes "Something breaking" above its description, and "Festival at
Sunshine Coliseum" becomes "Festival at the Coliseum". Four characters the fan never drew are
built out of ones it did: the double quote, the digit zero, a lowercase z, and a capital I on
banners. Read back against 1.8.4, one file changes, the Logic image bank, plus the version
number painted on the title screen. The eight audits are identical to 1.8.4's output.

Reference sha256 for 1.8.5 is `d2f7988c...`.

## v1.8.4: talking to Ms. Bound opens her conversation, not Larry's

A Reddit tester playing Episode 3 found that at the Zodiac Art Gallery's Fountain Patio, choosing Talk on Ms. Bound opened Larry's scene and his topics instead of hers. He sent his save. It reproduced on 1.8.3 in the emulator, and the same save on the fan ROM talks to her correctly, so it was mine.

The cause was one unit. The talk script for that area holds a four-unit string that is nothing but a command sending the game to the string with her conversation. The command's last argument, that string's number, sits just past the string's declared length, in the slot where a string normally ends with a zero. The fan ROM keeps it there and the engine reads it. The injector rebuilt the entry from the declared lengths and wrote a zero in that slot, which pointed the talk at string 0: Larry's scene. Every release I could still check has it, 1.4.4 and 1.7.0 included.

The rebuild now keeps whatever the fan ROM stores after a string's declared end whenever the string itself is unchanged. Across the whole script the fan ROM stores something there in 11 places. Nine were already kept, one is a stray newline after text I replace, which the game doesn't read, and this was the one I lost. Only two strings in the fan ROM have a command whose arguments run past their declared end, and the other one has a zero there anyway. Read back against 1.8.3, one unit in one file changes.

None of the seven audits could see this: they all read strings up to their declared length and stop. A new one, `audits/audit_tails.py`, compares those slots with the fan ROM and reports 1.8.3's lost unit; its fixture in `audit_fixtures.py` proves it can fail. Checked in the emulator with the tester's own save: talking to Ms. Bound now opens her conversation in Capcom's words.

Reference sha256 for 1.8.4 is `3bcd80c0...`.

## v1.8.3: location cards laid out the DS way

A Reddit tester playing Episode 3 pointed out that the time and place cards read "Detention Center - Visitor's Room" on one line, where the DS games give the building and the room a line each. Checking every card showed it was worse than a style difference. Capcom's script puts the whole place on one line because the Collection's box is wide. On the DS that line often didn't fit, the converter wrapped it with a plain line break, and the wrapped part printed flush left under the centred text, so "Room" sat on its own at the left edge. Every line of a card has to start with the engine's centring code, and the wrapped part didn't have one.

`tools/dstext.py` now moves the part after a place's " - " onto its own centred line when both halves fit and the card still fits the box, which is how the fan translation lays out its own cards. That covers 64 of the 70 date cards that change and 12 of the 13 place labels. The Committee for Prosecutorial Excellence cards (six of them, plus one label) can't split cleanly, because the committee's name alone is wider than the box, so they keep Capcom's two lines and the wrapped line is centred instead. The same centring now applies to the 18 testimony titles that wrap onto a second line, and to one narrated box in Episode 3; those were flush left too. Seven of those titles used to wrap so that the second line held nothing but the closing "--", so the closing "--" now stays with the word before it: "-- President Wang's" over "Testimony --". Same words, one wrap point moved.

Read back against 1.8.2, only the script bank changes, and inside it only line breaks, centring codes and the " - " separators moved: 87 entries, no other character touched. The audits match their 1.8.2 output except audit_cmdloss, where the centring code now goes missing 5 times against the fan ROM's 385 uses, down from 88. Checked in the emulator: the Episode 2 chapter 3 Visitor's Room card and the Episode 4 chapter 2 Committee card. The testimony titles haven't been seen in game yet.

Reference sha256 for 1.8.3 is `8eff2315...`.

## v1.8.2: "John Doe" is John Doe again, and two more names come out right

The same tester, an hour after 1.8.1: the unidentified man in Episode 1 was being introduced as "Shaun Doe". The rename table has always carried a protection pair for "John Doe" so that the given-name swap for the character whose fan name is John cannot touch it. The protection never worked, and neither did any other pair with a space in it. The renamer projects the fan text to ASCII before matching, and the fan ROM's space glyph sits inside the fullwidth range it tests first, so every space became an underscore and "John Doe" could never equal "John Doe". Single-word pairs did all the work, which is why nobody noticed: given name plus surname usually adds up to the same result as the full-name pair.

Testing the space first changes exactly three strings in the whole ROM, read back against 1.8.1: the Episode 1 introduction says John Doe again; an Episode 3 line that named the blind assassin twice over ("Kanis Kanis") now names him once; and a nurse's profile that called the coroner "Hilda Young" now says Hilda Hertz, which is what the Collection calls her. The seven audits are unchanged apart from the first of those strings dropping out of the "swapped" count, because it is now byte-identical to the fan ROM's.

Not checked in the emulator this time: the change is three text strings, the read-back is exact, and nothing else in the ROM moved.

Reference sha256 for 1.8.2 is `ff5b6ea2...`.

## v1.8.1: silent boxes no longer move the speaker's mouth

A Reddit tester playing 1.7.0 noticed that in the first Logic Chess of Episode 1, choosing to wait made Edgeworth's mouth move as if he were talking through a box that holds nothing but dots. He was right, and it was mine: every release so far did it, in every silent box in the game and, less visibly, on every ellipsis inside a line.

The cause is a glyph, not a control code. The fan translation prints its ellipses with the two-dot leader character (U+2025), and the DS engine treats that character as silence: the mouth stays still while it prints. Capcom's script writes ellipses as ordinary periods, and the converter carried them across as fullwidth periods, which draw the identical dot but count as letters, so the engine animates the mouth for each one. The print-mode argument that precedes an ellipsis (7 in the Collection's script, 8 in the DS original) turned out not to matter: with the periods kept, both values flap; with the fan's glyph, neither does. This was settled in the emulator from one save state at the wait move, with three builds differing only in those two things, thirty-odd frames each at 60 ms.

The fix in `tools/dstext.py` swaps every run of three or more periods for the same number of U+2025 after the line layout is done, so nothing re-wraps and no page break moves: the glyph has the same advance as a period in both the dialogue and description fonts. Read back from the built ROM against 1.8.0, exactly one file differs, the script bank, and inside it exactly one kind of change: 14,213 ellipsis runs in 2,894 strings, each period replaced one for one, no string changing length. The seven audits are identical to their 1.8.0 output. Checked in game at the reported site: the wait move now prints its dots with the mouth shut on all twenty printing frames, and the opponent's next line still animates.

A lone period is still a period, and so is a pair.

Reference sha256 for 1.8.1 is `7050029a...`. The six pictures, the coverage figure and everything else are as in 1.8.0.

## v1.8.0: the six pictures with lettering drawn into the artwork carry Capcom's names

Six close-up pictures in the fan translation had English drawn straight into real artwork rather than onto a flat page: the two Secret Service briefing diagrams, the three placards on the cake-contest table, the logo of the TV baking show (one drawing shown across 61 pictures as the camera pulls back from the screen), the monster movie poster, and the magazine cover with the child actor. All six still carried the fan translation's character names and titles, which contradicted the dialogue around them. This release replaces them.

For four of the six, Capcom's Collection contains its own English version of the same picture, re-lettered by Capcom's artists with the official names: the placards read Scone, Frost and Gusto; the show is Samson & Judy's Bake 'n' Bop; the poster is The Legendary Taurusaurus vs. Gourdy; the magazine headline names Shaun Fenn. The new placards and TV logo are Capcom's lettering set onto the fan patch's DS pictures. The poster and the magazine are Capcom's own pictures reframed to the DS screen, since Capcom recomposed both for widescreen. The two briefing diagrams have no Collection counterpart; every official name there is shorter than the fan one (Rook for Rooke, Knight for Knightley), so the trailing letters were removed from the fan's own lettering and the rest of each handwritten line slid along its baseline to close the gap.

Unlike every other graphic in this port, these six are not composed by the build. Composing them at build time gave visibly worse results than preparing them once by hand, so they were prepared outside the build, checked at DS size, and ship as six 256x192 pictures in the repository under tools/cg_art_final. The build writes them into the ROM as they are. That is a change of policy for the repository, which until now carried tools and no game-derived art; the README's legal section says so plainly. The 60 zoom frames of the TV logo are still derived by the build: each frame's screen glass is filled with the logo at that frame's scale, measured against Capcom's picture, and softened to match the fan's own frame.

Each of these pictures carries its own 256-colour palette in the ROM, so every one is re-quantised with a fresh palette. The 60 zoom frames share one palette with the in-room view and are quantised together. Translation coverage is unchanged: pictures were never counted as script.

A look over every other redrawn graphic (28 nameplates, 119 title cards, 297 option strips, 39 text screens, all compared against the fan pictures at 2x and 3x) found one cosmetic fault, fixed here: the four option strips that carry quotation marks ("Kay", "scoop" twice, "Non-standard means") drew the ASCII quote as a small raised tick in Capcom's face. They now use the face's own curly quotes.

Building from source now needs numpy as well as UnityPy and Pillow, and the frozen executables no longer exclude it. The Collection is not needed for the shipped pictures.

The executables attached to 1.7.0 could not build from a Collection at all: they passed their self-test and then stopped at the logo extraction step, because the packaging did not carry the native libraries UnityPy's sprite export loads. Nobody reported it, which suggests everyone used the patch. The 1.8.0 executables carry those libraries, and the Windows one was downloaded from the release page and run through a full extraction and build to confirm it reproduces the reference hash.

## v1.7.0: the close-up text screens use Capcom's official words

The game displays 39 documents as full-screen pictures on the bottom screen when you press Check in the Organizer: autopsy reports, case files, letters, notes, and the tape transcripts. The fan translation team drew every one of those by hand in their own pixel lettering. Capcom's Collection provides the official text for the same screens, so 1.7.0 renders Capcom's exact wording into the pictures, in the fan team's own face (harvested from their screens, so the letters are theirs) and with their margins and spacing. 38 Capcom text rows cover all 39 screens. Three more pictures contain no Capcom text but carried fan character names in their artwork, a room map and two log tables. Those names are re-lettered in place with the official ones using the fan team's map lettering, and the room names follow Capcom's official English map.

Because Capcom set these text rows for a wide card, the text is re-flowed for the DS screen. Six rows carry a minor edit so they fit. All of them use Capcom's own vocabulary and were checked against the original Japanese: a label Capcom uses elsewhere, two line breaks inside a date, two dropped articles, and four short phrases cut from the letter and the contest rules. Those cuts were necessary because the text could not fit under the Organizer's Back button at any legible line spacing. The rest of the text is verbatim. Thirteen screens sit at a slightly tighter line spacing than the fan team used.

Verified in the game rather than on paper: the Interim Autopsy Report was opened on the real engine and matched the render. The patched ROM grows by about 6 MB because the rewritten container is stored uncompressed and the old copy remains in the file. Translation coverage is unchanged, since these screens were never counted as script.

## v1.6.4: a highlighted term split across two boxes keeps its colour

When a coloured term was too long for one text box, the half that landed in the second box
lost its colour and drew plain white. So a keyword the game had marked as important stopped
looking important halfway through. It showed most on the green testimony and deduction lines,
and on orange keywords like *Animal Taming Department*, where the term itself splits
across the box break, the first half keeping its colour and the second opening the
next box in plain white.

A box-terminating code resets the engine's inline style, the same way a thought box loses its
blue when its opening "(" is stranded on the previous page. The converter already put the
parenthesis back across a break; it never put the *style* back. It does now: whichever colour
is open is closed before the break and re-opened after it. **98 places across all five
episodes**, and 81 of them are the green style, so a fix written only for the orange keywords
would have missed five sixths of it.

Judged by the ROM rather than by the build running: the previous tools reproduce the 1.6.3
hash exactly, so this change is the only difference; every audit's output is identical, the
guard counts are unchanged, and coverage is unchanged at 93.8%. The ROM grows by 512 bytes.

Confirmed on the hardware, not on paper. The Episode 2 line above was checked in game before
and after: white, then orange. The green case was proved the same way, by changing a single
byte in a test ROM so that term used the green style instead: both halves come back green,
while a *separate* coloured term in that same second box was orange throughout. The engine
can draw colour in the second box perfectly well; what it could not do was carry one over.

The green case is now confirmed in the wild as well, on the shipped ROM with nothing patched:
a phone call in Episode 2 chapter 2 whose coloured span runs past the end of a box comes back
green in the next box, from its first character, reached by ordinary play from a chapter save.
And the colour is not a per-speaker or per-scene effect: elsewhere a single line turns from
white to green and back within one box, exactly where the style opens and closes.

## v1.6.3: long evidence titles are no longer squashed

The evidence and profile card titles are drawn strips 128 px wide, and 18 of the 119
official titles do not fit that at normal letter spacing. Through 1.6.2 the renderer
squashed those to zero letter gap before it would consider a shorter title, so cards
like *Creature Feature Flyer*, *Mr. Aldown's Final Call* and *Behind-the-Scenes Photo*
were drawn with their letters touching and were hard to read.

Now every candidate title is tried at normal spacing before any candidate is squashed,
and 17 of the 18 have a shorter form built only from words in Capcom's own title, with
the Japanese name used to decide which words carry the meaning: *Creature Flyer*,
*Gemini Results*, *Statutes Book*, *Guard Uniform*, *Poison Ingredients*, *Building
Pamphlet*, *Behind-the-Scenes*, *Rehearsal Tape*, *SS-5 Case File*, *Blood Stain*, and
the honorific dropped from *Tangaroa's Teapot*, *Scone's Statement*, *Niedler's
Statement*, *Wang's Autopsy*, *Aldown's Autopsy*, *Aldown's Photograph* and *Aldown's
Final Call* (the Japanese names carry no honorific either). *Ringleader's Appearance*
has no shorter form that keeps its meaning and still squashes. The 101 titles that
already fit are byte-identical. Nothing else in the ROM changed; all audits identical;
coverage unchanged at 93.8%.

## v1.6.2: closing quotation marks no longer draw as an apostrophe

Every closing double quote in the ported text came out as an apostrophe:
`"Taurusaurus Vs. Gourdy'.` where the script says `"Taurusaurus Vs. Gourdy".` The fan
patch's font has no separate closing-quote glyph. Its U+201D slot *is* the apostrophe
(the fan script uses it that way 16,482 times), and the fan team drew both ends of a
quotation with the same U+201C glyph, 925 times. The converter emitted U+201D for the
closing half, so every release through 1.6.1 had this: 995 places in 657 strings.

One line changed (`DQ_CLOSE` in `tools/dstext.py`). Judged by the ROM rather than by
the build running: the 1.6.1 tools reproduce the 1.6.1 hash exactly, the fixed tools
change one file in the ROM, and every one of the 657 string changes is that single
character substitution. No line re-wrapped, every audit's output is identical, coverage
is unchanged at 93.8%. Found by the rig playtest on the Creature Feature Flyer card in
Episode 5 and verified on that card with the fixed build.

## v1.6.1: the 1.6.0 downloads were incomplete

The 1.6.0 executables crashed before finishing: two data files the tools read from
beside their own code (`desc_font.json`, the measured description-card font, and
`select_strips.json`, the choice-button pairing) were not bundled into the frozen
build. Building from source was unaffected. 1.6.1 is the same tools with both files
bundled, the self-test now checks for them, and the version stamp on the title screen
reads 1.6.1, which is the only reason the ROM hash differs from 1.6.0.

## New in v1.6.0: the choice buttons are in Capcom's words, and descriptions no longer clip

The option plates of every choice menu and talk-topic list were still the fan's
lettering, and one of them put a fan character name on screen: in Episode 1 one
choice, naming a character by a distinguishing feature, offered *Nicole Swift*
while the script around it said *Tabby Lloyd*. The 297 plates (`jpn/idlocal.bin` 364-670, all of
them graphics) are now redrawn with the official option text, read from your
Collection at build time and set in its UD Kakugo M face.

Each plate was paired with its Collection string through the retail Japanese ROM,
whose plates sit at the same entries: the Japanese lettering was matched glyph by
glyph to Capcom's own Japanese select tables, and the English follows from the id.
Nothing was matched by meaning. Nine strings Capcom lists twice with different
English are resolved by episode; three plates Capcom's own data labels with debug
text ("Her position aaaaaa") take their twin's clean line. 48 long options are
condensed by up to 12% and 20 step down a size to fit, the way the episode titles do.

**Evidence and profile descriptions no longer lose their last letter.** The
description card draws a smaller font than the dialogue box, but the fitter had been
using the dialogue box's budget for it, so lines near the top of the range ran off the
140-pixel field and the game cut the final glyph (a place name on Carmelo Gusto's
profile, a descriptive line on the mask, each losing their last letter). Every release
through 1.5.2 had this. The card font was measured in game (per-glyph advances fitted
from lines rendered on 18 cards, kept in `tools/desc_font.json`) and 84 description rows are
re-wrapped against it; twelve more rows stay on the fan's text because the official
wording needs a fifth line the card does not have (rows kept as fan: 78 -> 90). Verified
on the chapter saves: Fender, Gusto, Deauxnim and the mask card all read complete.
Coverage is 93.8% (was 93.9%).

## New in v1.5.2: a hang in Episode 1 that every release had

Every release through 1.5.1 could stop dead in Episode 1, in the audience area, right
after the bodyguard introduces himself: the music keeps playing, the text box never
comes back, and no button or tap does anything. It was found by a scripted playthrough
of the build, not by a report, and it is a bug in this port, not in the fan patch.

The cause is one control code. Capcom's script uses a code the DS engine has never seen,
where the DS script uses its own equivalent (the pair that opens and closes a scripted
wait). The converter passed the unknown code through unchanged. The engine skips a code
it does not know and then reads the code's arguments as text; one of them is zero, which
ends the string early, and the closing half of the pair is left waiting forever. There
are 15 such sites in 12 strings across the game, all with the same shape, plus five
sites of a second unknown code (the Collection's inline button icon, in tutorial lines).

The fix does two things. The converter now translates that code to its DS equivalent,
and the injector keeps the fan's string whenever a converted string still carries any
code the fan script never uses, so the five button-icon lines fall back to the fan text
rather than gamble. That guard is now part of the build report
(`records kept as fan - official-only control code`). Exactly 14 strings differ from
1.5.1; every audit passes; the first chapter of Episode 1 was replayed on the fixed build
and runs clean. Coverage moves from 94.3% to 93.9% because those four tutorial lines are
fan text again.

If you built 1.5.1 or earlier, rebuild.

```
sha256  d9d27354ecbd734cc4d01683d57f51a0a447e6c0ed826318baa76b776a899047
```

## New in v1.5.1: the last five fan-named lines

1.5.0 left five dialogue lines with a fan character name because the official name pushed
each one past its box and re-breaking had nowhere to put the extra word. They now carry
the official names, each with the smallest edit the width allows: a title or an
honorific dropped, or a contraction, never a changed meaning. Measured in the game's own
font against the 216 px line budget (measured with a private script). The
per-line renamer now applies these hand fixes too; before, a row with a second over-wide
line silently discarded them. A full scan of the built ROM finds no fan character name
left in any kept-fan row. Coverage is unchanged at 94.3%: renamed fan rows count as fan.

```
sha256  2f5ba692e0c0bc2c45ab3c88dced781b8800bd117503dd69f5eca7a7873f1a61
```

## New in v1.5.0: Capcom's titles everywhere, and a stricter coverage count

**The last fan names are gone from the screens you see most.** The title screen now shows
Capcom's *Ace Attorney Investigations 2: Prosecutor's Gambit* logo; the episode-select
buttons, the splash card at the start of each episode and the save screen all carry the
official episode titles. The logo sprite and the two fonts (Modé Mina B, UD Kakugo M) are
read from your own Collection at build time and rendered into the DS graphics; nothing
Capcom-owned ships with the tool. The splash-card face the fan team hand-drew turned out
to be Modé Mina, so those cards read as the same design with the official words.

Verified in melonDS on a cleared save: title screen, save panel ("Turnabout for the
Ages"), episode select and splash card ("Turnabout Trigger"), all at 60/60.

### The shouts, in Capcom's English voices

The fan patch recorded its own English "Objection!", "Hold it!", "Take that!" and the
rest over the Japanese samples. The Collection carries Capcom's 2024 audio for all twenty
of the sound-effect slots the fan team replaced: eighteen are Capcom's English lines, and
the other two (SE 32, SE 102) are plain sound effects with no dialogue in the Collection at
all, so Capcom's base clip goes in instead of an English take. All twenty now play Capcom's
takes: read from your Collection at build time, downmixed and resampled (IMA ADPCM at
22 kHz; 16-bit PCM at 32 kHz for the long one), and written back into the sound archive
with every header rebuilt from the sample data. The DS plays each shout to the end of its
sample, so nothing is time-compressed or cut; takes that run longer than the fan's (by up to
half a second) go in whole. None of the fan team's shout recordings remain in the build.
Every new sample was decoded back out of the rebuilt archive to confirm length, rate and
level, and correlated against Capcom's own clip.

### Logic keyword cards in Capcom's words

The cards on the Logic board were the last large fan-lettered surface. They are images,
not text, and the fan team drew their own English into 206 of them. 194 of those images
(97 keywords, card plus banner) now carry the official short names, rendered in UD Kakugo M
from your Collection over a cleaned card face; the six keywords the Collection has no name
for, and the unused dummy slots, keep the fan's lettering. Verified in melonDS on the
Episode 1 Logic board ("Assassination attempt", "Six-shot revolver").

### Character names: line by line

v1.4.4 left ten whole conversations in the fan's names because one line in each could not
take the longer official name. The rename now works line by line: the official name where
it fits, Capcom's surname where only that fits, the fan line only if even that is too wide.
Hyphenated forms ("Courtney-pie") rename too; they were being skipped. Result: 94 rows
renamed (was 84), and **five lines in the whole game still carry a fan name** (resolved in 1.5.1), each because
the fan drew that line already at the edge of the box:

- `DS[29]` str 14: a one-line declaration ending in the character's surname
- `DS[76]` str 7: a two-clause question addressed to a character by title and name
- `DS[94]` str 2: a short noun phrase naming an escaped character by name
- `DS[99]` str 4: a short clause naming a character before its verb
- `DS[117]` str 28: a parenthetical naming the true culprit by title and surname

### 108 descriptions and Logic cards, condensed to fit

Official English existed for 108 evidence descriptions, profiles and Logic cards but did not
fit the DS box, so every release until now showed the fan's text there. They now carry
Capcom's wording, condensed: deletions first, names and facts kept, hedges kept. The
Japanese line was the guide for what had to survive and the fan line for what fits. The
edits are word-index operations with result hashes (no Capcom text in the repo), and all
108 can be listed Japanese / Capcom / condensed / fan with `tools/desc_overflow.py`. Menus &
UI coverage rises from 81.1% to 90.2%; total from 93.7% to 94.3%.

### One evidence description, one hedge

The Episode 2 autopsy description used to state the time of death as flat fact. Capcom's
line hedges it, and the Japanese hedges too; in a game where autopsies get overturned
that is not a decoration. The hedge is restored, paid for by dropping a redundant
location phrase that repeats what the wound description already says. Still exactly
four lines.

### Coverage: 93.7%, not 96.5%

`tools/coverage.py` counted a string as official whenever its bytes differed from the fan
ROM's. Since v1.4.0 the rename pass has been swapping Capcom's character names into
fan-written rows, and every one of those rows was being counted as official. It now counts
a row as official only if it differs from the fan row *after* names and titles are applied.
By that rule v1.4.4 was **93.8%**, and 1.5.0 is **94.3%** (93.7% before the 108 condensed rows). The ROM did not get worse; the
count got stricter. Per-episode figures are in the README.

### Also

- `tools/nitro.py`: the palette reader started four bytes late (no visible effect on the
  nameplates, wrong colours on every 8bpp screen). Fixed; a rebuild of 1.4.4 hashed
  identically.
- New tools, all build-time, none shipping game data: `ncer.py`, `title_art.py`,
  `title_logo.py`, `extract_logo.py`, `title_text.py`, `title_assets.py`,
  `logic_names.py`, `logic_cards.py`, `voices.py`.
- The build now has five steps; the Collection is needed for the title assets as well as
  the script, and `--skip-extract` checks for them.
- The splash-card episode titles are now anti-aliased in the same grey steps as the fan's
  "Episode N" line above them, and drawn at the same weight, so the two rows read as one
  piece of lettering (edge pixels used to be thresholded, which left the second line
  harder-edged and lighter than the first).
- The title screen now shows the build's version ("v1.5.0") in small white digits in its
  top-right corner, so a screenshot or a bug report says which build it came from. Painted
  into the composed picture by `tools/title_version.py`; no artwork is covered.

```
sha256  689c599401d3f5221fc71a778d53217649cc0af941db28514f503f8576c46263
```

```bash
python tools/build.py --verify
```

## New in v1.4.4: ten lines that shipped clipped, and two corrected claims

**Ten lines in v1.4.3 shipped clipped at the right edge of their box.** If you
are already playing v1.4.3 this is cosmetic: no hangs, no save incompatibility.
Rebuilding is optional but recommended.

v1.4.3 reverted 105 rows to fan text so they would keep the engine commands the
DS-only tutorials need. That had a side effect nobody looked for: the
name-substitution pass only touches rows byte-identical to the fan ROM, so
handing it 105 more such rows gave it **84 rows to rename, up from 45**.

Capcom's names are often longer than the fan's, and ten of those rows ended up
wider than the box they draw into. The build re-breaks a row to make it fit, but
it cannot when the over-wide line is the *last* line of a box, because there is
nowhere to push the word to. Those ten now keep the fan's name instead. A single
line still reading *Fender* costs less than a line running off the screen.

The build had printed a warning about this. It scrolled past in a wall of thirty
counters, after the tag was already cut.

### Corrections to the v1.4.3 notes

The v1.4.3 release said the revert was "93 strings, nearly all in Episode 1's
tutorial-heavy opening." Both halves were wrong, and it is now measured rather
than recalled:

- It is **105 rows, across 67 script banks.**
- They are spread across the whole game: partner conversations, examine checks
  and NPC entries, wherever DS-only interaction sits. Episode 1 is not where they
  cluster, it is where one of them locked the game.

The README also claimed **97.5% coverage**. Re-measured with `tools/coverage.py`:
**96.5%**. That figure had been written from memory instead of from the tool.

### Also in this release

- `inject.py` reports how many script banks the DS-only revert touched.
- The over-wide report is no longer phrased as a `WARNING`, since those rows are
  reverted rather than shipped.
- README: refreshed per-episode coverage and the new guard documented.

```
sha256  8ab40704f4abed647ec1fe602dd8f8cb92b6b25ee38ba2abc8af74a4b744fa6e
```

## New in v1.4.3: Episode 1 hands you the controls again. Update before playing.

**Every release from v1.2.0 to v1.4.2 hangs in Episode 1**, at the exact moment the
game stops talking and gives you control at the Gourd Lake stage. A speaker's
nameplate sits over an empty message box, the scene keeps animating, the music keeps
playing, and nothing advances. Reproduced from a cold boot, and confirmed against the
fan translation, which reaches free roam at the same point.

The cause is a guard that was measuring the wrong thing. The Collection's script has
no touch-screen, A-Button or Logic tutorials, they are DS-only, so converting it can
silently drop the engine commands that drive them. The existing guard caught that by
counting **message boxes**, on the reasoning that missing content means missing boxes.
It does not: Capcom's prose is longer, so the converted string ended up with *more*
boxes than the fan's (18 against 16) while the tutorial command pair inside it was
gone. The box count looked healthy and the scene hung anyway.

The guard now compares the **engine commands** rather than the boxes, and any string
that would drop one keeps the fan's line.

That turned out to be bigger than the one scene. **93 strings across all five
episodes** were dropping a DS-only command, 34 in Episode 1, 27 in Episode 2, 16 in
Episode 5, 9 in Episode 3, 4 in Episode 4. They sit in the partner-conversation,
examine-check and NPC entries, which is where DS-only interaction lives throughout the
game, not just in the tutorial. Only the Episode 1 one is known to hang, because it is
the only one anybody has reached and stopped at; the rest were the same defect waiting
in the same kind of place.

That costs real coverage, and it is worth being plain about it: **the total falls from
98.4% to 97.5%**, with Episode 1 taking most of it (97.7% to 91.8%) and every other
episode giving up a little. Those strings are the DS-only content Capcom never wrote,
so they were always the least translatable part of the game, and the alternative is a
scene that stops. A scene that plays in the fan's words beats a scene that does not
play at all.

This is the third hang found by someone actually playing rather than by any offline
check, and the second in Episode 1's opening, which had never been played on a build
this recent. If you are on any earlier release, update before starting.

## New in v1.4.2: an Episode 1 hang, found by a player. Update if you are playing.

**Every release from v1.3.0 to v1.4.1 can lock up early in Episode 1**, while you
are examining the scene. The screen keeps animating and the music keeps playing,
but a speaker's nameplate sits over an empty message box and no button advances it.
Your save is not damaged, text is read-only data, but the only way out is to
restart the chapter on this build.

Seven rows of the examine-response bank had been emptied outright. The Collection
has no text for them (the fan patch left them untranslated), and when a row is
replaced by nothing it loses its **message box** along with its words. A box that
opens with nothing inside never closes, so the scene simply stops.

There was already a net for this: a row the Collection empties keeps the fan's row
instead. It only ran when the fan's row was in English, which is why these seven, 
Japanese in the fan patch, fell straight through it. The net is now split in two.
The old English rule still governs *wording*. A second, stricter rule governs
*structure*: **a row whose replacement has no message box at all keeps the fan's
row, whatever language it is in.** Untranslated text is a blemish; a lost box is a
lock, and structure now wins. A whole-ROM check confirms no string anywhere is
missing a box any more, and the fix touches that one bank and nothing else.

Thanks to the player who hit it and left the game running, a live lock is worth
far more than a bug report, and this was found and fixed from that one screen.

## New in v1.4.1: one renamed line brought back inside its widget

An audit of v1.4.0 against the injector's own rules found a single line that broke
one. The confrontation and Logic Chess option widgets have no measured width in
the game; what the tool trusts instead is **the widest line the fan translation
ever displayed in that widget**, anything wider keeps the fan's line rather than
risk a clipped word. v1.4.0's rename pass did not apply that rule to its own
output, and one line, where a shorter surname became a longer official one, ended
up 8 pixels past the widest that widget has ever been proven to draw.

The line now drops an honorific to fit (243px against a 262px budget), and the
rename pass enforces the same per-widget budget the injector does, so a future
name can't quietly overrun one: any renamed row wider than the fan proved simply
keeps the fan line and says so at build time. No other line in the game was
affected, the other renamed banks came in at or under budget.

Also in this release: the guard meant to stop a title card being redrawn with the
wrong item's name was a no-op, and is now real. It never mattered, every one of
the 177 fan titles was independently re-read and confirmed, and all 119 official
names were checked to exist verbatim in Capcom's own tables, but the check now
actually runs.

## New in v1.4.0: Capcom's character names, everywhere

The fan translation named this cast years before Capcom did, and until now the
port wore both sets at once: the dialogue (98.4% Capcom's) said *Fender*,
*Saint* and *Laguarde* while the nameplate above it still said *Ray*, *Simon*
and *Roland*, and the Organizer agreed with neither. This release retires the
fan names entirely, the official localization is the canon this port follows.

- **All 28 dialogue nameplates whose names Capcom changed are redrawn**
  (Ray→Fender, Simon→Saint, Courtney→Gavèlle, Debeste→Eustace, Roland→Laguarde,
  Dogen→Kanis, Knightley→Knight, MIB→Man in Black, and twenty more). Nameplates
  are graphics, not text: the tool decodes them from your fan ROM, harvests the
  fan patch's own pixel font from the plates themselves, and re-renders the
  official names in it, so the plates still look exactly like the fan patch drew
  them, and no fan-drawn graphics ship with this tool.
- **All 119 evidence and profile title cards with outdated names or titles are
  redrawn the same way**, profile cards now read *Eddie Fender* and *Simeon
  Saint*, and evidence titles use Capcom's item names (*Ms. Lloyd's Tape*,
  *Pocket Chess Set*, *Mr. Kanis's Bells*, *Taurusaurus Head*, ...). A few
  official titles are wider than the DS card and drop one filler word, built
  only from the official title's own words. One card the fan patch left in
  Japanese (約束ノート) is now *Promise Notebook*.
- **Every kept-fan text string is renamed to match**, 45 strings (Organizer
  descriptions, Logic cards, DS-only tutorials and the fan-kept scenes) now use
  the official names, verified string-by-string against the fan ROM first so
  official text is never touched, with line widths re-checked and re-wrapped
  where a longer name needed it. The mapping was derived from the two scripts
  themselves: for every line that exists in both translations, fan names were
  paired with the official names appearing in the same line (139 co-occurrences
  for Knightley→Knight alone), then spot-checked in context.
- The pairing also covers the non-people: *Moozilla* is officially
  *Taurusaurus*, the elephant *Astique* is *Azea*, the chairman's nickname
  *Blaisie* is *Celsius*, the masked *Conductor* is the *Ringleader*, and the
  *Dye-Young Hospital* is *Hertz Hospital*.

The episode titles on the save screen already used Capcom's names (since
v1.1.0); the episode-select artwork remains the fan's bitmap, as before. The
reference hash for `--verify` moves; coverage counts are unchanged (titles and
nameplates are graphics, not counted text).

## New in v1.3.4: one description stops disagreeing about a room's name

The Rubber Glove's updated Court Record description, one of the ~100 over-long
descriptions that keep the fan's fitting text, called the crime scene
"workroom A", while every official line around it (including the same item's own
earlier description) says "workshop". The playtest that found the v1.3.3 hang
also caught this. An audit of every kept-fan row against the official vocabulary
found **exactly one such location-term conflict in the whole game**; the rest of
the fan-vocabulary differences are character names, which stay untouched until
nameplates can change with them.

The fix substitutes that one word at build time in the description/Logic banks
only, same letter count, measurably narrower, so nothing re-wraps. The ROM
changes by exactly 3 character units; full fan scenes keep their own vocabulary.
The reference hash for `--verify` moves accordingly.

## New in v1.3.3: a hang in the Little Thief scenes, found by playtest, fixed

**Every earlier release hangs, permanently, music still playing, the moment Kay
deploys Little Thief in Episode 2's final chapter.** The first hands-on playtest of
the recovered scenes hit it within the hour, on the first Little Thief scene it
reached. If you played v1.3.2 or earlier past that point, this is the fix; your
save is fine (text is read-only data, restart the chapter on a v1.3.3 ROM).

The cause is almost funny. The converter knows how many argument units follow each
control code from a statistically derived table, and that table treats any code
"followed by a letter in >85% of cases" as inline markup with no arguments. Code
`E1E2`, Little Thief's projector command, takes three arguments, and the first is
always the value 68… which is the letter **`D`**. A constant argument that spells a
letter defeated the letter test, the converter fullwidth-converted the 68 into a
`Ｄ`, and the DS engine hung on the garbage value. Two more codes fell into the same
trap: `E19D` (argument 100 = `d`) and `E1E5` (argument 115 = `s`), corrupted at 16
further sites, no confirmed symptom, but the same class of wrong.

The fix corrects those three arities (the deriver now refuses to force arity 0 when
the "prose" after a code is the same value every time, prose varies, arguments
don't), which repairs **exactly 32 units across 20 script entries and changes
nothing else**, verified by byte-diff against the v1.3.2 ROM, and every repaired
argument is now byte-identical to the fan ROM's own engine-proven value. Verified
in-game: the Episode 2 scene that hung now plays through its full Little Thief
re-creation in Capcom's text (that entire ~4,400-unit recovered scene was also
box-by-box reviewed on screen, zero text defects). The other affected scenes
(Episodes 2/4/5) are verified structurally by the same byte-comparison.

The reference hash for `--verify` moves accordingly. Coverage is unchanged.

## New in v1.3.2: checking, and clearer help

No change to the ROM (still verifies to the same hash as v1.3.1). This release makes
the tool easier to trust and to get working:

- **`gk2port --verify`** hashes a built ROM and confirms it against this version's
  published reference. A MATCH means it is the genuine, unmodified output of the tool, 
  so a ROM can be trusted without trusting whoever built it. Pass a path to check any
  file: `gk2port --verify "your.nds"`.
- **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)**, the handful of things that actually go
  wrong (wrong ROM, Collection not found, freeing the 7 GB install, unsigned-binary
  warnings) and how to fix each.

## New in v1.3.1: three autopsy descriptions stop contradicting the testimony

The Episode 2 rebuttal cites the autopsy report's *stab wound*, official dialogue
in this ROM, while the Court Record description of the body still described a
single blunt-force impact in the fan's own words, because Capcom's wording didn't
fit the DS's 4-line description box. In a series about spotting contradictions, the
game contradicting itself is the one thing text must never do.

Those three descriptions (and only those, the ~100 other over-long descriptions
keep the fan's fitting text, which agrees with the dialogue) are now Capcom's
wording, lightly condensed to fit. The condensations live in the repository as
word-index edit operations with a result checksum, no game text, applied at
build time to the text you extract from your own Collection, and falling back to
the fan line if your Collection's wording ever differs.

## New in v1.3.0: the last big recoveries, and a jump-index repair

- **The confrontation line banks are official now.** The "argument" lines you pick
  during rebuttals and Logic Chess (236 rows, one-line declarations and exclamations)
  were at 0% because their file only exists in the Collection's trial bundle. They now swap
  row-by-row, each line verified single-line and no wider than the widest line the
  fan translation ever displayed in that widget.
- **The two biggest fan-kept scenes are recovered**, a courtroom stretch of Episode 4
  and an Episode 2 investigation scene (~12k characters) whose restructuring was
  beyond the previous release's tools: the region aligner now handles multiple joins
  in one entry and regions re-cut into a different number of strings, under the same
  strict structural verification as everything else.
- **A latent v1.2.1 defect is repaired.** In five recovered entries, the jump index
  carried at the end of some strings (which string the engine plays next) was copied
  from the official layout's numbering, off by the recovery's own re-cutting, 33
  strings in Episodes 2/4/5, including two that jumped to themselves. All jump
  indices are now taken from the fan layout, and a whole-ROM scan verifies zero
  divergence. These scenes had never been played on any build; if you hit an odd
  text loop there on v1.2.x, this was it.
- Coverage: **96.9% → 98.4%**. Episode 2 is 99.9%, Episode 4 98.4%, Episodes 3 and 5
  stay 100%.

| Episode | Official | character units |
|---|---|---|
| 1, Turnabout Target | 97.7% | 175,426 / 179,476 |
| 2, The Imprisoned Turnabout | 99.9% | 368,376 / 368,710 |
| 3, The Inherited Turnabout | **100%** | 377,753 / 377,753 |
| 4, The Forgotten Turnabout | 98.4% | 292,972 / 297,665 |
| 5, The Grand Turnabout | **100%** | 497,837 / 497,837 |
| Menus & UI | 81.7% | 91,148 / 111,600 |
| **Total** | **98.4%** | 1,803,512 / 1,833,041 |

## New in v1.2.1: one restored NPC line

A post-release audit of every string in the ROM against the fan original found
exactly one real text loss: an Episode 1 free-roam NPC line ("Thank you for
waiting! There's nothing unusual here!") that the Collection's own files leave
empty, small enough to slip between two guards' thresholds. It could have shown
an empty box, or hung, if examined. A final safety net now restores any short
English fan line whose official replacement is empty; audited ROM-wide, it
changes exactly that one string.

The same audit settled a long-standing unknown: the argument on the string
terminator is the index of the next string to jump to, which proves the
v1.2.0 seam rebuilds carry the correct value by construction.

## New in v1.2.0: most of what was missing is recovered

The fan patch restructured the script in ways that used to force whole scenes back to
fan text. This release understands and inverts that restructuring, always verified
structurally before a single string is touched:

- **9 entries** where the fan split one long retail string into two are split back at
  the fan's own cut point, three independent sources (fan layout, Collection script,
  retail-JP structural profile) must agree on the fingerprint first.
- **74 strings across 33 entries** where the fan moved message boxes between
  neighbouring strings are rebuilt in the fan's layout by re-cutting the official
  text at the fan's own boundaries. The gate is strict per-string box-code equality;
  anything that doesn't reproduce the fan structure exactly stays fan.
- **5 Episode 1 entries** (46k characters) were being rejected wholesale because one
  to three strings each are empty or `DEMO TEXT` in the Collection's files. Those
  hollow strings now revert individually; the rest of each entry is official.
- **25 more evidence descriptions** fit their box after the DS-only "see the detail
  view" tail (this project's own wording, not Capcom's) was shortened to one line.

Zero message boxes are lost anywhere: across all 931 strings of the 48 entries that
changed since v1.1.0, every string's box structure matches the fan layout the engine
was built against, verified mechanically at build time.

## Testing status

Every release is verified structurally (every string audited against the fan layout,
19 audits covering the defect classes that have shipped before) and exercised in
melonDS by a scripted rig. What that rig has actually executed, measured: all 25 chapter
saves boot, load and advance; about 5,100 of the game's 41,706 message boxes have been
displayed, weighted toward chapter openings and finales; and on the 1.5.0 candidate an
Episode 1 run from a cold-boot New Game, following a walkthrough, has covered the opening,
the first investigation, the first Logic connections, the first Mind Chess to checkmate
and the second investigation area with zero defects. The rig itself has not finished
an episode or solved a rebuttal. The tester JPScaravino finished Episode 1 on
v1.8.5, Episode 3 on v1.9.0 or v1.9.1, the second half of Episode 2 (from Gavèlle's
rebuttal to the end) on the 1.10.0 candidate, and Episode 4 on the 1.11 test builds
(started on the first, finished on the third, "works perfectly from start to finish").
He then finished Episode 5, start to finish, on 1.11.1. JuanCraft_yt played all of Episode 2 on 1.11.4.
A lot of optional dialogue (wrong answers, side conversations) hasn't been played by anyone. Every hang a player actually hit was found by playing, not by audits. Two
were found another way, not by anyone hitting them: the Case 4 freeze fixed in 1.10.0, found by
searching every scene for the cause of one a tester hit in Case 2, and the stuck 1.11.6 saves
fixed in 1.11.7, found by comparing the scripts of the two versions. The Lotta crash fixed
in 1.11.0 was hit by the tester; his emulator save state reproduced it, and a snapshot of
the frozen state found the cause.

On hardware, 1.4.4 booted and reached gameplay from a DSPico flashcart on a 3DS. Test builds
of 1.11.0 booted into the first case on a DSi through TWiLight Menu++ and on a DSPico.
The 1.11.0 release build boots on both too, and the 1.11.3 one got past the opening movie and into play in Episode 1 on both. A late 1.11.7 test build ran in Episode 1 on the DSPico. 1.11.8 ran there through the openings of Episodes 2 and 3, and I haven't tried anything deeper on hardware. I haven't booted 1.11.4 to 1.11.6 there, and no original DS has been tried at all. One player had three crashes in Episode 2 on 1.11.3 on an Old 3DS (issue 4); I haven't seen those crashes in an emulator, and I don't know the cause.

If the game ever hangs mid-scene, your save isn't damaged, since text is read-only data.
Restart the chapter and open an issue saying where it happened. Issue #1 is the thread
for playtest reports.

## Downloads

| Platform | File |
|---|---|
| Windows | `gk2port-windows-x64.exe` |
| Linux (glibc 2.35+) | `gk2port-linux-x64` |

Checksums are in `SHA256SUMS`. On Linux, `chmod +x` it first. Windows SmartScreen will
warn about an unrecognised publisher, because the binary is unsigned and certificates
cost money - check the hash, or build from source. `gk2port --selftest` confirms your
download is complete.

**macOS: build from source for now.** A macOS binary compiles and self-tests fine in CI,
but nobody has run one on an actual Mac, and shipping a binary no one has executed is
not much of a favour.

## You need to supply

| | |
|---|---|
| **Gyakuten Kenji 2 (AAI2 Final v2)** | The fan-patched DS ROM, supplies the variable-width font and English graphics |
| **Ace Attorney Investigations Collection** | The **PC** build, tested on Steam |

**No game data is included in this download.** Both inputs are files you own.

There is deliberately no patch file. A delta from the fan ROM to the ported one *is*
Capcom's script, so distributing one would distribute the localization, the thing this
project is built to avoid. Owning the Collection is the reason this can exist.

Console builds are untested. The bundle lookup matches by name prefix and ignores the
platform folder name, so an already-extracted Switch or PS4 dump may work, but nothing
here has been run against one.

## Rebuilding without the Collection installed

The Collection is only read during extraction. Once `dump/` exists it holds everything
the injection needs, so you can free the ~7 GB install and still rebuild:

```
gk2port --fan-rom "GK2 (AAI2 Final v2).nds" --skip-extract
```

That needs the fan ROM and `dump/` (~55 MB) and nothing else. Verified byte-identical
to a full run. The wizard does this by itself if it finds `dump/` and no Collection.

## Notes

- The output ROM is **not redistributable**: it contains Capcom's copyrighted
  localization and the fan translation's assets. Build your own.
- Episode names stay the fan's. Capcom renamed all five, but those appear on the
  episode-select screen as a bitmap, so changing only the save-slot text would show two
  names for one episode a menu apart.
- The **[AAI2 Final v2 fan translation](https://www.romhacking.net/translations/2260/)**
  team did the hard part, this is built entirely on top of their patch, and without it
  there is nothing to inject into, no font to render the result, and no English voice
  clips (theirs stay, and they recorded them). Their ATTENTION notice is left intact in
  every build. If you haven't played their translation, play it.
- The tooling was written with **LLM assistance** (Claude Opus 5, via Claude Code). The
  measurements and format work are reproducible by running the tools; the bugs that
  mattered were found by humans and emulator testing. See the README for the full note.

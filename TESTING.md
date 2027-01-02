# Testing

A plain account of what has been played and what has not. The tester JPScaravino has
finished Episodes 1, 3, 4 and 5 and the second half of Episode 2. Reports from optional
dialogue help most.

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
They played Episode 5 start to finish on 1.11.1, the first full Episode 5 report on any build.
The first half of Episode 2 was not reported finished on any build until JuanCraft_yt played
all of Episode 2 on 1.11.4 (below), and a lot of
optional dialogue (wrong answers, side conversations) hasn't been played. Every hang a player actually hit was found by playing, not by audits. Two
were found another way, not by anyone hitting them: the Case 4 freeze fixed in 1.10.0, found by
searching every scene for the cause of one a tester hit in Case 2, and the stuck 1.11.6 saves
fixed in 1.11.7, found by comparing the scripts of the two versions. The Case 4
crash fixed in 1.11.0, after talking to Lotta, was hit by the tester; their emulator save
state reproduced it, and the rig then replayed it and confirmed the fix.

For 1.11.8, the changes are redrawn pictures (the cake show's sign and title card in Episode 3, the Breaking News banner, the Viewing Platform ticket, the "Cameraman" name label, one Logic card and the black band behind the episode titles), the version number, and 18 instructions in the game's program code, which make most picture unpacking stop at the size listed for the picture. Finished: I compared every file in the ROM with 1.11.7's, and only five picture files and that code differ. The script, the voices and the music are the same, so a 1.11.7 save should carry on.

Seen on 1.11.8 in melonDS: the title screen, a save loaded with "From chapter start" and a 1.11.5 save from Episode 1 with "From save point" (I didn't try a save made on 1.11.7), and the Logic screen opening. The cake show's title card, the TV sign, the ticket, the news banner with its fade and the name label came up correctly in a copy of 1.11.8 that puts the pictures up one after another, and the Logic card in a copy that holds it from the start.

On hardware, I started Episodes 2 and 3 on 1.11.8 on a DSPico and played each one up to where the first investigation starts. Nothing froze and the pictures looked right. The ticket and the news banner come later, in Episode 4, and I've only seen those two in melonDS.

The new code was tried outside the game, by running the game's own loading routine on a PC. 19,220 undamaged loads gave the same result as with the old code. With damaged data from two of the game's picture files, the old code wrote over other memory or crashed in about 95 of 100 tries. The new code did neither, but in about 1 try in 90 with the second file the damage had hit the file's own table, and the picture couldn't be loaded at all. Damaged tables aren't covered, and neither are pictures the game unpacks straight into video memory. In melonDS, parts of Episodes 1, 2 and 3 looked the same as on 1.11.7 on a test build with this code and the 1.11.7 pictures.

Not done: nobody has played 1.11.8 through, on hardware or in an emulator. I've only looked at the black band behind the episode titles on an earlier test build. I don't know what caused the crashes in issue 4, so I can't say whether this code helps with them.

For 1.11.7, the changes are the saved places in Episode 1's first chapter, four answer buttons, leftover fan wording in pictures, character positions in a number of scenes, the order of the credits pages, a few profile ages, the "Commence" banner, some lines that started with a stray punctuation mark, and the build program. The game's own program code is byte for byte the fan ROM's.

Seen on late 1.11.7 test builds in melonDS: the new version number on the title screen, the "Commence" banner both sliding in and at rest, one of the repaired punctuation lines, the "Presidential Plane" label on the Gourd Lake map, the four new answer buttons, the four changed profile pages, the changed close-up pictures and plans, and some pages of the staff roll (not watched to the end).

I also played the scenes where characters' movements changed on 1.11.7, and nearly all of them on the fan ROM too, to compare. People stand, walk and leave the same way in both; only the words differ. That includes the guard and prisoner scene and the two scenes where a character vanished while still on screen in 1.11.6 and now leaves the way they do in the fan ROM. I got to almost all of this with test copies that jump straight to the scene or put the pictures up one after another, not by playing up to it, so the way into and out of those scenes is less well covered.

Seen only on earlier test builds: a new game with a save and a reload, and the investigation banners.

Old saves, played on a late 1.11.7 test build in melonDS: two 1.11.5 saves from Episode 1's first chapter, one of them a save that sticks on 1.11.6, loaded with "From save point" and both carried on past both of the places that used to stick, into Mind Chess. One of them, saved again on 1.11.6 while walking around, got past both spots too, two saves made on 1.11.6 loaded and played on, and "From chapter start" got out from the stuck save. I loaded nine more saves from Episodes 1 to 5 with "From save point", including two from the fan translation, one from 1.10.0 and one from 1.11.2 or older. All nine came back where they were made and didn't get stuck in the few minutes I played. That's one place per save, so "From chapter start" is still the safer choice for a chapter started on 1.11.2 or older. It worked for all five of the nine I tried it on. Two things come from reading the script and not from play: that 1.11.3 and 1.11.4 saves behave like 1.11.5 ones, since the script there is the same, and most of what I say about 1.11.2 and older. Those checks were on late test builds. The release differs from them only in one hidden code in front of the "Gourd Lake" caption, which takes up the same room, and, for the older of them, in where one line breaks in Episode 3. On the release itself I saw that caption centred again, and loaded two 1.11.5 saves from Episode 1's first chapter: I could walk around and talk in both.

Not seen in a running game: the new answer buttons in their own questions, most of the small redrawn map pieces and title strips, a box label, a map marker and two Logic cards. The sounds are the same as in 1.11.6. I measured the voice clips from the ROM's own files, and most of the shouts are somewhat quieter than in the fan ROM. I haven't listened to them in the game on this build. On hardware, a late 1.11.7 test build ran in Episode 1 on a DSPico. That's where I saw the "Gourd Lake" caption sitting against the right edge, which is fixed in the release. I've checked the fix in an emulator, and 1.11.7 hasn't been tried on a DSi.

For 1.11.6, the change is one message box in Episode 1, right after the first Logic connection, and the build is otherwise the same as 1.11.5, apart from the version text on the title screen. Finished: I compared the script of every scene with 1.11.5's and only that one line differs (three control units removed), the game's own code is byte for byte the same, and the bufcheck test that no location card opens an empty box passes on all 1,515 cards. In the emulator, at that spot, the banner is gone after the fade without a button press and the location line is on screen, where 1.11.5 shows the stuck banner over an empty box. One press of A then moves on to Gumshoe's next line.

Not seen: the banner sliding in and out frame by frame, and nobody has booted 1.11.6 on a DSi or a DSPico. The reporter hasn't confirmed the fix yet.

For 1.11.5, the changes are the DS menu title (now "Prosecutor's Gambit") and the paper name on four newspaper pictures, and the build is otherwise the same as 1.11.4, apart from the version text on the title screen. Finished: I decoded the built ROM and checked that only those pictures and the menu title bytes differ from 1.11.4, that every picture stays within its original size, and I looked at all four pictures beside the fan's. In the emulator the Newspaper Clipping shows Capcom's wording in the Court Record of an Episode 1 save, and about five minutes of play from there went fine.

Not seen: the other three pictures in a running game and the new title in a DS menu, and nobody has booted 1.11.5 on a DSi or a DSPico. If the menu still shows the old title, or a newspaper looks wrong, a photo would settle it.

For 1.11.4, the change is the lettering of 17 topic buttons in the conversation and decision
menus, and the build is otherwise the same as 1.11.3, apart from the version text on the title
screen. Finished: I looked at every button as a rendered picture, and measured that all 297 fit
their box, the 17 changed ones included. JuanCraft_yt, who reported the bold look with a
screenshot, looked at renders of the 17 new buttons ("significantly better"), then played all of
Episode 2 on 1.11.4 and reported that everything works and looks good. They also said they
finished Episode 3 and it worked, without saying which build.

Not seen: I haven't checked each button in a running game, and nobody has booted 1.11.4 on a
DSi or a DSPico. If a topic button looks bold, cut off or crowded in play, a photo would settle it.

For 1.11.3, the changes are three lines of text, and the build is otherwise the same as
1.11.2: exactly five strings differ, none of them in wording. Finished: every centred line in
the game was checked against the two widths that go wrong, and no other line is affected. A
new audit flags any such line; on 1.11.2 it flags the four title lines and the one
cooking-show line, and on this build none. The fixed build came out identical every time it was
built, the other audits give the same results as on 1.11.2, and the coverage figure is unchanged.
In the emulator the rig built test boxes at many line widths and read where each line landed.
The two bad widths drew at the left edge or ended the box with nothing printed; the widths I
tried either side of them centred, and so did the fixed-position form the fix uses. A real
title that was already centred, "-- President Wang's Testimony --", still draws centred. For the
cooking show, I put its box into a scene the rig can reach and compared 1.11.2 with the fix:
on 1.11.2 the box shows two lines and moves on, and on the fix all three lines print.

Not seen: the two fixed testimony titles in their own scenes. The tester's save resumes by
bringing back the open box from the save file, so it shows the old layout whatever the ROM
says, and the rig cannot reach those scenes from a new game in reasonable time. The same fix
was checked in the emulator on other lines, but nobody has watched these two titles print.
If you reach either one (Episode 5's testimony, or the last chapter of Episode 3), a photo
would settle it.

For 1.11.2, the Case 3 freeze fix was checked in the emulator. The rig put the memory scene
into a save from just before it, once on a copy of 1.11.1 and once on a test build carrying
this one script change. On 1.11.1 and on 1.10.0 the top screen goes white on the first press
and is pixel-identical after 201 presses; on 1.11.1 the other buttons and the touch screen
don't answer either.
On 1.9.1 and on the test build the next box, "(There's a huge block of ice on display here.)",
appears on the second press and the scene runs on to Bound's next line. A new audit flags a
wait on a character the scene never placed: on 1.11.1 it flags exactly the two waits that
caused this, and on the fixed build none. The rebuttal that leads into the memory could not be
played on the rig, so that part was compared by script and not played, and the reporter hasn't
confirmed the fix yet.

The pictures JPScaravino reported while playing Episode 5 on 1.11.1 (the city map, a
floor-plan marker, a nameplate) and the pictures found by the sweep that followed were
checked by decoding the built ROM and by rendering each one beside the fan's and Capcom's.
The release ROM was built twice with identical results, `--verify` matches the published
reference, and a build from a full extraction of the Collection gives the same picture data.
On a running game, in melonDS from the tester's own Episode 5 save, the floor-plan marker
now reads W, and all twenty evidence icons in the Organizer draw the same as the ROM's own
pictures, in the list and up close. The city maps sit behind Mind Chess and a
microphone mini-game the rig can't play, so they and the rest of the new pictures were
checked from the ROM only. I booted the 1.11.2 release build on a DSi and a DSPico, and it
played the Episode 1 opening movie on both.

For 1.11.1, the purse paper was checked on a running game: the rig played a new game
through the first investigation to the Episode 1 trash can, opened the purse and looked
at the paper in the examine view, and its legend and handwriting read Rook and Knight
with no Rooke or Knightley left. The handwriting is small and soft at DS size, so a few
words were settled by their length against the 1.11.0 texture, side by side. That check was
repeated on a release candidate whose paper data is the same as the shipped one (title v1.11.1): the legend and handwriting
read Rook and Knight, nothing of the old names is left, and the erased spots look like the
paper around them.

The scream rows were measured: every row of the changed strings is within the 240-pixel
box (the widest is 226), no row of one or two letters is left in the boxes that were
re-laid, and the audits give the same results as on 1.11.0. The last scream change covers
long screams that had no line break in Capcom's script: 17 boxes in 12 strings, such as
one in Wang's breakdown that showed a row of 21 letters over a row of 7 and now shows two
rows of 14. In the emulator, Wang's breakdown at the end of Episode 1 was recorded on an
earlier 1.11.1 candidate: all eight scream boxes showed even rows with no gaps, matching
the expected layout. The last change re-laid three of those eight boxes afterwards, so
those three were checked by decoding the built ROM and by rendering them with the game's
font, not by a new recording. The four strings with joined hyphen words were checked by
rendering their boxes with the game's font, not in the emulator.

The picture fixes were checked this way. On a running game, from saves and with the title
reading v1.11.1, I checked the purse paper, Wang's breakdown (on the earlier candidate
above), the Episode 3 opening card and the victim's letter in the Court Record, and two of the
cake-contest room maps (Tangaroa's Room and Scone's Room). The four-room map and one
cutscene label set were not reached and were checked by decoding.
The opening card shows "Samson & Judy's", "Bake 'n' Bop!" and "Your 3 PM Cakestravaganza"
in Capcom's lettering, with the fan's characters, cake and whisk as expected; at DS size
"PM" reads close to "DM", as it does in Capcom's own picture. In the Court Record the title
bar reads "Victim's Letter" and the card in the picture reads roughly "Ms. Rosie Ringer",
a smudge at DS size, as the fan's picture was. Not seen on a running game: the business
card and the Promise Notebook title (as far as decoding goes, no script on the DS adds
either one to the Court Record, so they may never appear) and the Logic card "Mr. Saint's
big moment" (the right chapter was reached, the card was not). The rest I checked by
decoding the built ROM entry by entry against the fan's and against what the build
produced, and by rendering each changed picture beside the fan's.

On hardware, 1.4.4 booted and reached gameplay from a DSPico flashcart on a 3DS, and test
builds of 1.11.0 booted into the first case on a DSi through TWiLight Menu++ and on a
DSPico, and the 1.11.0 release build boots on both. For 1.11.1: The 1.11.1 release build boots on both as well. The 1.11.2 release build played the Episode 1 opening movie on both, and the 1.11.3 release build got past it and into play in Episode 1 on both. A late
1.11.7 test build ran in Episode 1 on the DSPico. 1.11.8 ran on the DSPico through the openings of Episodes 2 and 3, and that's as far
as I've gone on hardware. I haven't booted 1.11.4 to 1.11.6 there, and no original DS has been tried at all. One player had three crashes in Episode 2 on 1.11.3 on an Old 3DS (issue 4); I haven't seen those crashes in an emulator, and I don't know the cause.

If the game ever hangs mid-scene, your save isn't damaged. Restart the chapter and open an issue saying where it happened. If you updated partway through that chapter, see TROUBLESHOOTING.md first. On 1.11.6, two 1.11.5 saves from the first chapter of Episode 1 got stuck with "From save point" in the emulator; both play on 1.11.5. 1.11.7 fixes that; what was played is above. Issue #1 is the thread
for playtest reports.

## If you find something

Report it in the [issues](../../issues) tab. Don't check first to see whether it's
already known. A duplicate costs me nothing and something you talked yourself out of
reporting costs me a defect.

The full technical record of every release, including the detail behind these figures,
is in [BUILD_NOTES.md](BUILD_NOTES.md).

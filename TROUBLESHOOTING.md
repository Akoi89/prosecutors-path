# Troubleshooting

Most problems are one of a few things. Run `gk2port --selftest` first if the tool
itself seems broken, and `gk2port --verify` to check a ROM you already built.

## The two files you need

| | What it is | Where it comes from |
|---|---|---|
| **AAI2 Final v2 ROM** | the fan-patched DS ROM, `sha256 08e1f7af…`, 45,165,392 bytes | the AAI2 Final v2 patch applied to your own DS ROM (romhacking.net) |
| **AA Investigations Collection** | the **PC** build (Steam tested) | your own install; the tool extracts about 160 MB from it into `dump/` |

The tool ships **no game data**; both inputs are files you already own.

If you applied the release `.xdelta` instead of building, only the first row applies; the
Collection is never read on that route. Everything below about builds can be skipped, but
`--verify` and the hang advice still apply, because the ROM is the same apart from two
newspaper graphics.

## Common problems

**"this is not the AAI2 Final v2 ROM"**
You pointed it at the wrong ROM: a raw Japanese cart, a different patch, or an
already-built output. It must be the AAI2 Final v2 fan ROM, hash above. Building on
anything else produces a ROM that boots to a black screen, which is why the check
exists. Check your ROM against [Getting the right ROM](INSTALL.md#getting-the-right-rom).

**"could not find the Ace Attorney Investigations Collection"**
Auto-detection scans your Steam libraries. If your copy is elsewhere (non-Steam, or a
console dump you extracted), pass it: `--collection "<the folder containing GK12_Data>"`.
It accepts the game folder, the `StreamingAssets/aa` folder, or the platform folder
inside it.

**It ran once; can I delete the 7 GB Collection now?**
Yes. `gk2port --fan-rom "…nds" --skip-extract` rebuilds forever from the `dump/`
folder (about 160 MB) the first run left behind. The wizard does this automatically if it finds `dump/`
and no Collection.

**The window closes instantly (Windows)**
Run it from a terminal, or just double-click; recent versions keep the window open when
double-clicked so you can read any message. `gk2port --selftest` confirms the download
is intact.

**"Build failed" partway through (1.11.5 or 1.11.6)**
The first programs for those versions had a fault. Delete the unfinished ROM and
get the program from the latest release page. The patch isn't affected.

**The patch fails to apply, or the patched ROM boots to a black screen**
The source ROM was wrong. `xdelta3` needs the AAI2 Final v2 ROM exactly (hash above): a
raw Japanese cart, a different fan patch, or an already-built output will either be
rejected outright or decode into something that will not boot. Check the source
ROM's SHA-256 first, then the finished ROM with `gk2port --verify`.

**Windows SmartScreen warns**
The Windows and Linux downloads are unsigned. Compare the file's SHA-256 with the release
page before you run it, or build from source. On macOS, building from source is the only way.

**Is my built ROM the real thing?**
`gk2port --verify` (or `--verify "path\to\rom.nds"`) hashes it and checks it against the
version's two published hashes, one for the patched ROM and one for a ROM the program builds.
MATCH with either means it is exactly this version's result, whoever built it.

**The game gets stuck after I updated**
On 1.11.6, get the latest version first: 1.11.7 fixed the known spot. Then go back to the title screen, choose Continue, and pick by the rule below.

Which choice to pick depends on the version you started or restarted your current chapter on, even if you've saved again on a newer one since. **1.11.3 or newer:** select "From save point" to resume. **1.11.2 or older, or the fan translation:** update, then choose "From chapter start", which restarts the chapter. You can finish the chapter before you update instead, but only if you started it on 1.11.2 or the fan translation. Older versions always freeze in some chapters. If 1.11.8 ever gets stuck, "From chapter start" gets you out. Keep a copy of your save file before you update.

**Already updated to 1.11.6 and saved again?** The same rule applies, so go by where you started or restarted the chapter. If that was 1.11.3 to 1.11.5, copy your save file, then load it on the latest version with "From save point". I tried one save of this kind, made on 1.11.5 and saved again on 1.11.6 while walking around, and it carried on past both spots. If yours shows an empty box or a black top screen, or nothing happens where the story should move on, choose "From chapter start". In the stuck spot I tried on 1.11.6, START did nothing, so no save could be made there.

A save remembers its exact place in the script, and that place can move when a new version changes the text before it. A save in the wrong place can play on for a while and then stop with an empty message box or a black top screen, and no button helps.

What I've played, on a late 1.11.7 test build in an emulator: two 1.11.5 saves from Episode 1's first chapter, one of them a save that sticks on 1.11.6, loaded with "From save point" and both carried on past both of the places that used to stick, into Mind Chess. One of them, saved again on 1.11.6 while walking around, got past both spots too, two saves made on 1.11.6 loaded and played on, and "From chapter start" got out from the stuck save. Two things come from reading the script and not from play: that 1.11.3 and 1.11.4 saves behave like 1.11.5 ones, since the script there is the same, and most of what I say about 1.11.2 and older. I also loaded a few older saves, and they carried on for the few minutes I played.

**A scene hangs mid-dialogue while playing**
Your save is not damaged; the text is read-only data. Restart the chapter and please
[open an issue](https://github.com/Akoi89/prosecutors-path/issues) with where it
happened. Optional dialogue has been played the least; [TESTING.md](TESTING.md) has the details.

**In-game issues inherited from the fan translation**
The voice-command shout ("Objection!"/"Hold It!" into the mic) and the occasional empty
text box on save-load are known AAI2 fan-patch issues, not caused by this tool. If the box stays empty and no button works after an update, see "The game gets stuck after I updated" above.

## Still stuck?

Open an issue with: `gk2port --version`, your OS, the full output (or a screenshot of
the error), and, for a build failure, the SHA-256 of your fan ROM
(`certutil -hashfile "your.nds" SHA256` on Windows).

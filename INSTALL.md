# Install guide

The short version is in the [README](README.md#install). This page has the details, the other ways to install, and more fixes.

- [Getting the right ROM](#getting-the-right-rom)
- [Patching by hand](#patching-by-hand)
- [Checking the result](#checking-the-result)
- [Building it yourself](#building-it-yourself)
- [Your save](#your-save)
- [More fixes](#more-fixes)

## Getting the right ROM

The patch goes on top of the fan translation **AAI2 Final v2**, not on the original Japanese ROM. If you haven't got that ROM yet, get the fan team's patch from [romhacking.net](https://www.romhacking.net/translations/2260/) and apply it to your own dump of *Gyakuten Kenji 2* with the instructions there.

It has to be exactly this file:

| Size | SHA-256 |
|---:|---|
| 45,165,392 | 08e1f7afbbd99731d7d63f0fdf4b0dcaace590d14e1b1247cb4c105534c366de |

To check yours, open the folder that holds it, click the address bar, type `powershell` and press Enter. Then run this, with your file's name in place of this one if it's different:

```powershell
Get-FileHash "Gyakuten Kenji 2 (AAI2 Final v2).nds" -Algorithm SHA256
```

A different version of the fan patch, or a ROM that already has Prosecutor's Path on it, won't work. Keep a copy of the right one, because every update starts from it.

## Patching by hand

You need the AAI2 Final v2 ROM and `Prosecutors-Path-1.11.8-fan-base.xdelta`, which is in the zip and also on its own on the [release page](https://github.com/Akoi89/prosecutors-path/releases/latest).

Put your ROM and the patch in one folder. If your ROM has another name, use that in place of the first name in the command.

**With xdelta3 on Windows,** extract the zip, put your ROM in the same folder and run this in PowerShell there:

```powershell
.\xdelta3.exe -d -s "Gyakuten Kenji 2 (AAI2 Final v2).nds" "Prosecutors-Path-1.11.8-fan-base.xdelta" "GK2 (Official English, DS port).nds"
```

**On Linux,** with your distribution's xdelta3, in the folder with both files:

```bash
xdelta3 -d -s "Gyakuten Kenji 2 (AAI2 Final v2).nds" "Prosecutors-Path-1.11.8-fan-base.xdelta" "GK2 (Official English, DS port).nds"
```

**With DeltaPatcher,** pick your ROM and the patch file and apply. Do it on a copy of your ROM, because it can write over the file you pick.

If the ROM is wrong, xdelta3 stops with an error. Then [check the result](#checking-the-result).

## Checking the result

`apply_patch.bat` does this for you. If you patched by hand, run this in Windows PowerShell, in the folder that holds the new file:

```powershell
Get-FileHash "GK2 (Official English, DS port).nds" -Algorithm SHA256
```

It has to be this one, and the file has to be 49,031,524 bytes:

```
1847b58bcc90b5dfce24d41da6481b835db77030e6eb791e6bbc16474732e247
```

If it isn't, don't use the file. See [More fixes](#more-fixes).

The build program from the release page checks a ROM too. With both files in one folder: `.\gk2port-windows-x64.exe --verify "GK2 (Official English, DS port).nds"`.

## Building it yourself

If you'd rather the localization came out of your own files than out of the patch I uploaded, you can build the ROM from your copy of the *Ace Attorney Investigations Collection*. You need the PC version (tested on Steam) and the same AAI2 Final v2 ROM.

1. Download `gk2port-windows-x64.exe` or `gk2port-linux-x64` from the [latest release](https://github.com/Akoi89/prosecutors-path/releases/latest) and put it in a folder of its own, next to the AAI2 Final v2 ROM.
2. Run it. On Windows, double-click it. It finds the ROM, looks for the Collection in your Steam libraries, shows you what it found and asks before it does anything.
3. The finished ROM ends up in the `out` folder. It takes a couple of minutes.

[DETAILS.md](DETAILS.md#building-it-yourself) has the options, the Linux notes and how to build from source.

**A ROM you build isn't quite the same as a patched one.** Two Episode 1 newspapers (the one about the Zheng Fa president's visit, and "The Yatagarasu Reappears!") use patch data that isn't in this repository or in the released programs. If you build, those two graphics stay the fan translation's, so the paper is called Daily Express instead of Mercurial News, and the first one keeps the fan's headline. Everything else is the same. A ROM you build is 49,032,060 bytes, with this SHA-256:

```
eea3624b4e36ee2a5c9919dc2b10f81354db4748e8a2b0f8c3a33bef71e5ed69
```

`--verify` accepts either ROM.

## Your save

Keep a copy of your save file before you update. The new ROM has to have the same name as the old one, or your flashcart or emulator won't find the save.

Then choose Continue. Which choice to pick depends on the version you started or restarted your current chapter on, even if you've saved again on a newer one since.

- **1.11.3 or newer:** select "From save point" to resume.
- **1.11.2 or older, or the fan translation:** choose "From chapter start", which restarts the chapter. You can finish the chapter before you update instead, but only if you started it on 1.11.2 or the fan translation. Older versions always freeze in some chapters.

If 1.11.8 ever gets stuck (an empty message box or a black top screen that no button clears), "From chapter start" gets you out. [TROUBLESHOOTING.md](TROUBLESHOOTING.md) has more on why that happens and what I've tried.

## More fixes

- **"Target window checksum mismatch", or an incorrect ROM size:** the ROM isn't AAI2 Final v2. See [Getting the right ROM](#getting-the-right-rom).
- **"Unavailable secondary compressor":** you used the cut-down `xdelta3decode.exe` that some packages ship, and it can't read this patch. Use the `xdelta3.exe` in the zip or another full build.
- **The patched game boots to a black screen:** the ROM you started from was probably wrong. Check its hash, then the hash of the result.
- **The dialogue turns into strings of accented letters on real hardware:** that's the game's own anti-piracy check. Current versions of TWiLight Menu++ and the DSPico's Pico Loader handle it for this patch. Update your loader, or switch to one of those.
- **The size is right but the hash isn't:** the file got damaged somewhere. Download the zip again, start from your own copy of AAI2 Final v2 and patch once more.
- **Your save file isn't recognized after updating:** rename the new ROM to the name the old one had.
- **The build program stops with "Build failed":** the first 1.11.5 and 1.11.6 programs did that. Delete the unfinished ROM it left and get the program from the latest release. The patch was never affected.
- **Windows warns about the build program:** it isn't signed. Its hash is in `SHA256SUMS` on the release page.

[TROUBLESHOOTING.md](TROUBLESHOOTING.md) has the longer answers, mostly about the build program. Still stuck? Open an [issue](https://github.com/Akoi89/prosecutors-path/issues) and tell me what the error said and the SHA-256 of the ROM you started from.

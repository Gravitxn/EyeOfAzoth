# Eye of Azoth

**Daily pixel-horror visions for the OLED screen on the ASUS ROG Azoth keyboard, without Armoury Crate.**

Eye of Azoth puts a different hand-made 20-second animation on the keyboard's little screen every
day: survival horror, the occult, deep space, things in the fog. It shows a warning when the battery
runs low, and it does all of this from a tiny background helper that wakes every 10 minutes and goes
straight back to sleep.

<p align="center"><img src="docs/black_hole.gif" alt="Black hole animation"><br>
<img src="docs/corridor.gif" alt="Corridor animation"></p>

<p align="center"><img src="docs/window.png" width="800" alt="The Eye of Azoth window"></p>

<details>
<summary><b>More from the archive</b> (6 of the 57)</summary>

| | |
|---|---|
| ![A lighthouse in a storm](docs/gallery/lighthouse.gif) | ![A stoat giving a lecture](docs/gallery/stoat_lecture.gif) |
| ![Three tarot cards by candlelight](docs/gallery/tarot.gif) | ![Jupiter and a passing probe](docs/gallery/jupiter.gif) |
| ![A bartender at his bar](docs/gallery/bartender.gif) | ![Shadows on a brick wall](docs/gallery/shadow.gif) |

</details>

> **Unofficial.** Not affiliated with, endorsed or supported by ASUS. ROG and Azoth are trademarks of
> ASUSTeK Computer Inc. Use at your own risk (see *Safety* below).

> **Made with AI.** The code, the window design and the animations were written by
> [Claude](https://claude.ai), an AI model made by Anthropic. Gravitxn came up with the
> idea, directed it and tested everything on a real keyboard. See [AUTHORS.md](AUTHORS.md).

> **Beta.** It has run daily on one keyboard, a ROG Azoth (M701) on its 2.4 GHz receiver. If yours is different,
> see *Hardware* below, and please say how it went. This is a hobby project, so replies may take a week or two.

## What it does

- **The Archive:** browse and preview every animation, pixel-perfect, with the keyboard's icon zones marked.
- **Upload:** send any animation to the keyboard (about 80 seconds for a full one over 2.4 GHz).
- **The Daily Rite:** a Windows scheduled task runs `EyeOfAzothAgent.exe` every 10 minutes. It uploads
  each day's animation once, swaps to a low-battery warning under 10 % (until you plug in or it's back
  over 15 %), and keeps special dates for special animations. No window needs to stay open.
- **Lifeforce:** battery percentage and voltage straight from the keyboard, plus an mAh estimate.
- **[?]** marks everywhere: hover for a plain-English explanation.

## Install

1. Download `EyeOfAzoth.zip` from the latest [release](../../releases) and unzip it anywhere you like.
2. Close Armoury Crate if it's running (two programs drawing on one screen will fight).
3. Run `EyeOfAzoth.exe`. Windows may say *"Windows protected your PC"* because the program is new
   and not yet code-signed: click **More info → Run anyway**.
4. To have it change by itself every day, click **BEGIN THE RITE**.

**Updating?** Close the window, then unzip the new version over the old folder and replace the files. Your settings
and your own animations stay. Using a new folder instead? Click **END THE RITE** in the old one first.

No installer, no admin rights, nothing else to download: it runs on the .NET Framework 4.8 that's
already part of Windows 10 and 11.

## Remove

There's no installer, so removing it takes a minute. Do these in this order:

1. Open `EyeOfAzoth.exe` and click **END THE RITE**. This removes the scheduled task.
   If you'd like a built-in animation back, choose one and click **SHOW BUILT-IN**.
2. Close the window and delete the folder.
3. Optional: delete `%LOCALAPPDATA%\EyeOfAzoth`, a tiny folder holding the count of recent writes.
   Leave it for a day if you're reinstalling, so the count stays right.

Already deleted the folder? Paste this into PowerShell to remove the leftover task:

```
schtasks /Delete /TN EyeOfAzoth /F
```

Nothing else is left on the PC. The keyboard keeps its last animation until you change it.

## Hardware

| Keyboard / connection | USB ID | Status |
|---|---|---|
| ROG Azoth (M701), original 2.4 GHz receiver | `0B05:1A85` | **Tested** (receiver fw 3.00.19, keyboard 4.00.18) |
| ROG Azoth (M701), USB cable | `0B05:1A83` | Should work (same protocol as other tools), untested here |
| ROG Azoth via ROG Omni receiver | `0B05:1ACE` | Should work, untested here |
| ROG Azoth X | `0B05:1C24` / `1C25` | Untested |
| ROG Azoth 96 HE, Azoth Extreme | | **Not supported** (different screens and protocols) |
| Bluetooth | | Not supported |

The app asks before its first write to an unconfirmed model (Omni receiver or Azoth X), and the daily
helper leaves those alone until you agree. If you try one, please report how it went.

`AzothCheck.exe` is a read-only check: it lists the keyboard's USB interfaces and asks only for the
firmware version and battery, writing `AzothCheck-report.txt`. Please add that to
[bug reports](../../issues/new/choose).

## Safety

- Eye of Azoth **never** touches firmware. It can send only these commands, enforced in code:
  firmware/battery/screen queries (`12 00`, `12 01`, `21 00`), pick a built-in animation (`61 00`),
  and the custom-animation upload (`61 01`, `61 02`, `61 03`).
- Uploads are stored in the keyboard's flash memory, which wears out after very many writes.
  Eye of Azoth allows at most **8 writes in any 24 hours**, counted across all its programs and every copy
  on your Windows account, and keeps the last one for the low-battery warning. Daily use is 1-3.
- Nothing reads game memory or injects into anything. It only talks to the keyboard over USB HID.
- The keyboard can't send its current picture back, so take a photo first if you care about it.
  You can always return to a built-in animation (0-5) from the window.

## Your own animations

Drop `.bin` files into the `animations` folder and they join the daily rotation in name order.
The format is in [docs/FORMAT.md](docs/FORMAT.md).

You can also give a date its own animation. The download doesn't include any of these, so bring your own:

1. Make a folder called `special` inside `animations` and put your `.bin` file in it.
2. Add a line to `animations/schedule.txt` (the app creates this file the first time it runs), as month-day = file:

```
10-31 = special/halloween.bin
```

If the file is missing, that day just uses the normal rotation.

The animations are generated by small Python scripts in `animations/generator` (numpy, pillow, scipy):
run `./make_animations.sh` to render them all. To share one, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Building

`./build.sh` compiles the programs with Mono's `mcs` (on Linux: `sudo apt install mono-devel`).
GitHub Actions builds every push and attaches `EyeOfAzoth.zip` to tagged releases.

## Credits

Protocol knowledge from OpenAzoth, azoth-scope, rog-azoth-control and omaglow, all MIT-licensed;
see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Who made what is in [AUTHORS.md](AUTHORS.md).

## Licence

MIT. See [LICENSE](LICENSE).

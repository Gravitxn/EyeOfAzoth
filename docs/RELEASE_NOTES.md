A small update to the first public beta: 57 original pixel-horror animations for the ROG Azoth's OLED screen, a new one each day,
without Armoury Crate.

**New in 0.9.1**
- The limit of 8 writes in 24 hours is now shared by every copy of the app on your Windows account.
  Before, each folder kept its own count, so two copies could go over it.
- A sleeping keyboard no longer shows up as a "PROBLEM". The app waits about 10 seconds for it to wake,
  then asks you to press a key.
- The limit is checked again right before each write, and the built-in animation button retries if the keyboard is busy.

**Updating from 0.9.0?** Close the window, unzip over your old folder and replace the files. Your settings and your
own animations stay. If you'd rather use a new folder, click **END THE RITE** in the old one first.

**To install:** download `EyeOfAzoth.zip` below, unzip it anywhere, and run `EyeOfAzoth.exe`.
Windows will probably say "Windows protected your PC", because the program is new and isn't code-signed yet.
Choose **More info**, then **Run anyway**. All the source code is here if you'd rather build it yourself.

**Please know before you start**
- Tested on a ROG Azoth (M701) with its original 2.4 GHz receiver. The USB cable should work the same way.
- The Omni receiver and Azoth X are untested. The app asks before its first upload to either.
- The Azoth 96 HE and Azoth Extreme are not supported.
- An upload replaces the custom animation stored on the keyboard, and it can't be copied back first.
- The app never touches firmware, and allows at most 8 writes in 24 hours to protect the keyboard's memory.

**Tell us how it went**, good or bad, with the form under *Issues*.

Unofficial. Not affiliated with or endorsed by ASUS. The code and animations were written by Claude, an AI model
made by Anthropic, and directed and tested by Gravitxn.

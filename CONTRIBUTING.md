# Contributing

Thanks for looking! This is a hobby project, so replies may take a week or two.
You don't need to be a programmer to help.

## Try it on a different keyboard

This is the most useful thing you can do. So far it has only been tested on a ROG Azoth (M701) with its
original 2.4 GHz receiver. If you have the USB cable, Omni receiver or Azoth X, run `AzothCheck.exe` (it only
reads, it never changes anything) and fill in [the report form](../../issues/new/choose), even if everything worked.

## Suggest an idea

Open a [blank issue](../../issues/new) and describe it. One sentence is plenty: "a lift with one button too many"
is a perfectly good animation idea.

## Send in an animation

The style is lo-fi analogue horror, a little whimsical. Things that help it fit:

- Your own original work: no characters, logos or footage from games, films or brands.
- Unsettling is good. No gore, nothing sexual, and no strobing or rapid full-screen flashing.
- 208 x 64 pixels, 16 greys, up to 196 frames (about 20 seconds), ending where it began so it loops.
- Keep anything important between x = 24 and x = 184, because the keyboard draws its icons over the edges.

[docs/FORMAT.md](docs/FORMAT.md) has the file format. The built-in ones are Python scripts in `animations/generator`;
`a24_lighthouse.py` is a good one to copy. If you drew yours another way, open an issue with a GIF and we'll work it out.

## Change the code

Open an issue first for anything big. Two rules are not up for change:

- **No firmware commands, ever.** The app sends only the display and status commands listed under *Safety* in the
  [README](README.md), and keeps its limit on writes.
- **Nothing that touches games**: no reading their memory, no injecting into them.

Run `./build.sh` before sending a pull request, and say which keyboard you tested on, or that you couldn't.
AI help is welcome. Please say so if you used it.

By contributing you agree that your work is shared under the project's [MIT licence](LICENSE).

## Security problems

Please don't post these publicly. Use **Security > Report a vulnerability** on the project's GitHub page.

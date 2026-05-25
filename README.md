# Clean Terminal Output

An NVDA add-on that strips terminal-cell whitespace from text on the clipboard.

When you copy text out of a terminal using the review cursor, you often get
trailing spaces on every line, "blank" lines that are actually full of spaces,
and leading indentation you did not want. Clean Terminal Output fixes all of that
with a single keystroke. It works on any clipboard text, but the terminal case is
what it was built for.

## What it does

After you copy text to the clipboard, press the Clean Terminal Output gesture and
it:

- Trims trailing whitespace from every line (the terminal's cell-fill runway).
- Turns space-only lines into genuinely empty lines.
- Handles leading indentation according to your settings (flush left by default).
- Collapses runs of three or more blank lines into a single blank line.

The cleaned text replaces what was on the clipboard, ready to paste.

## Usage

1. Copy the messy text however you normally do. For terminal text, that is
   usually the review cursor: NVDA+f9 to mark the start, move to the end, then
   NVDA+f10 to copy the selection.
2. Press **NVDA+Shift+C**. You will hear "Clipboard cleaned."
3. Paste anywhere with Ctrl+V.

The gesture is rebindable from NVDA's Input Gestures dialog under the
"Clean Terminal Output" category.

## Settings

Open NVDA's Settings dialog and choose the **Clean Terminal Output** category to
configure:

- **Left indentation** — flush left (default), strip shared margin only (keeps
  relative indentation, good for code), or leave leading spaces alone.
- **Collapse runs of blank lines** — on by default.
- **Speak a confirmation after cleaning** — on by default; turn off for silent
  operation. Error messages always speak.

## Compatibility

- Minimum NVDA version: 2021.1
- Last tested NVDA version: 2026.1

## Installation

Download the latest `.nvda-addon` file from the
[Releases](https://github.com/cmwalton/clean-terminal-output/releases) page and
open it, or install it from the NVDA Add-on Store.

## Building from source

The add-on is a standard NVDA add-on package. To build the `.nvda-addon` file,
zip the contents of the `addonFiles/` directory (so that `manifest.ini` is at the
root of the archive) and rename the result to
`cleanTerminalOutput-<version>.nvda-addon`.

## License

Clean Terminal Output is licensed under the GNU General Public License v2.0. See
the [LICENSE](LICENSE) file for details.

## Author

Made by [Ripple Software](https://ripple-software.com) — accessible software
development.

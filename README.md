# zehn — 10-finger typing trainer for the terminal

`zehn` (German for *ten*) is a free touch-typing tutor for the terminal that teaches
10-finger typing step by step. It was built for the **Apple German ISO keyboard (QWERTZ)**: umlauts, `ß`, the extra `< >` key,
the ⌥ layer (`@ € [ ] { } | \ ~`) and dead keys work the way they do on a Mac.
**German PC** (AltGr) and **US QWERTY** (Mac or PC) layouts are built in too.

```bash
brew install equero3008/tap/zehn
```

→ [enrico-kleffmann.com/zehn](https://www.enrico-kleffmann.com/zehn/) ·
☕ [Buy me a coffee](https://buymeacoffee.com/equero)

It's made for people who already type with their own technique and want to
relearn it properly: short lessons, mistakes you have to fix, and a keyboard on
screen so you never need to look down.

```
  zehn  Lesson 11 · T Z — index fingers up and in        0:41   17 wpm   97.6 %
[==========================--------------------------------------------------]

    ttf jzj ttt zz ftt tt zzj ttt jzz jzj ttf ftf jzz ttt ttt zz ftt ttf

    zzj tt jzj hört gut fertig zeigt kraft gast st hört tasse edel kauft

                     t   left index finger · up-right from F
 _____ _____ _____ _____ _____ _____ _____ _____ _____ _____ _____ _____ _____ ___________
|  ^  |  1  |  2  |  3  |  4  |  5  |  6  |  7  |  8  |  9  |  0  |  ß  |  ´  | backspace |
|_____|_____|_____|_____|_____|_____|_____|_____|_____|_____|_____|_____|_____|___________|
|  tab   |  q  |  w  |  e  |  r  |  t  |  z  |  u  |  i  |  o  |  p  |  ü  |  +  | enter  |
|________|_____|_____|_____|_____|_____|_____|_____|_____|_____|_____|_____|_____|__      |
|   caps   |  a  |  s  |  d  |  f  |  g  |  h  |  j  |  k  |  l  |  ö  |  ä  |  #  |      |
|__________|_____|_____|_____|_____|_____|_____|_____|_____|_____|_____|_____|_____|______|
| shift |  <  |  y  |  x  |  c  |  v  |  b  |  n  |  m  |  ,  |  .  |  -  |     shift     |
|_______|_____|_____|_____|_____|_____|_____|_____|_____|_____|_____|_____|_______________|
| fn  |ctrl | opt |  cmd  |                                | cmd  | opt |  <  | ^v  |  >  |
|_____|_____|_____|_______|________________________________|______|_____|_____|_____|_____|
```

Plain ASCII art with a single accent colour: the next key lights up in amber, keys
you haven't learned yet are dimmed, and a wrong key flashes red.

Prefer colours? The **classic design** (Settings → Design → Colour, or
`zehn --design classic`) colours every key by the finger that owns it.

## Features

- **Course per layout** in 7–8 stages: home row → top row → bottom row →
  capitals → numbers → symbols → ⌥/AltGr keys → real texts (German, English,
  engineering German, Python/LaTeX snippets). 44 lessons for the German layouts,
  39 for US. Each lesson adds 1–2 keys.
- **Keyboard layouts**: Apple German ISO (default), German QWERTZ PC (AltGr),
  US QWERTY Mac and PC. Switch in Settings or with `zehn --layout us-pc`. Each layout
  family keeps its own lessons and key statistics.
- **Finger guidance**: which finger to use, where the key is from its home key
  ("up-right from F"), and which Shift/⌥ to hold (always on the other hand).
- **Block mode** (default): a wrong key doesn't advance, so you repeat the right
  motion instead of fixing text. **Free mode** works like an editor with Backspace.
- **Stars**: ★ = passed (accuracy *and* speed goal), ★★/★★★ = mastered.
  *Continue course* always opens the first lesson you haven't passed.
- **Smart practice**: tracks the mistake rate and reaction time of every key and
  builds drills around your weakest ones.
- **Speed test** (30/60/120 s) to track progress against your old technique.
- **Text practice**: built-in texts, the clipboard (copy a paragraph from lecture
  slides, then type it) or any `.txt`/`.md` file. zehn remembers where you stopped.
- **Statistics**: daily minutes, streak, speed and accuracy trends, keyboard heatmaps
  for mistakes and speed, your most common mix-ups.
- **Technique guide**: posture, rules, a plan for retraining an old habit, Mac specifics.
- **Good for lectures**: silent by default, Esc pauses at once, short lessons take 1–2 minutes,
  and paused time isn't counted.
- **Pseudo-words**: early lessons have almost no real words, so a small Markov
  model makes pronounceable practice words from only the letters you know.
- Python standard library only; nothing to install. Works from a 52×14 window
  up to full screen (bigger windows get a bigger keyboard with Shift and ⌥ legends).

## Install

With Homebrew:

```bash
brew install equero3008/tap/zehn
brew upgrade zehn              # later, to update
```

From source (needs Python 3.9+, nothing else; the macOS one is fine):

```bash
git clone https://github.com/Equero3008/zehn.git
cd zehn
./bin/zehn                     # run it straight away

# optional: make `zehn` available everywhere
ln -s "$PWD/bin/zehn" ~/.local/bin/zehn      # ~/.local/bin must be on your PATH
# or: pipx install .
```

## Usage

```
zehn                 menu
zehn go              open the next course lesson
zehn lesson 12       open lesson 12
zehn smart           practise your weakest keys
zehn test [SECONDS]  speed test
zehn clip            type the text on the clipboard
zehn file notes.md   type a text file, part by part
zehn stats           print a progress summary
zehn lessons         print the course with your stars
zehn --layout ID     switch layout: de-mac, de-pc, us-mac, us-pc
zehn --design NAME   ascii (default) or classic (finger colours)
```

While typing: **Esc** pauses (resume, restart with a new text, toggle the keyboard, quit).

Settings (in the menu): keyboard layout, design (ASCII or colour), practice language (Deutsch / English / mixed), block or free
mode, lesson length, goals (relaxed / normal / ambitious), keyboard display
(always / only when you hesitate / hidden), finger hints, daily goal, speed-test length, sound.

## How to retrain

1. Read the technique guide once (menu item 8).
2. Take a speed test as your baseline.
3. Do the course in order, 15–20 minutes a day in short sessions. Move on at ★★.
4. Once all letters are learned, use the new technique for everyday typing — don't fall
   back to the old one for "quick" messages.
5. Switch the keyboard display to *when stuck* once the letters feel familiar. Use Smart practice
   for the keys that keep tripping you up, and take a speed test every week.

## Data

Progress is a single JSON file at `~/.local/share/zehn/progress.json`
(override with `--data FILE` or `ZEHN_DATA`). It is written atomically. If it's ever
unreadable, it is renamed and kept, never deleted.

## Terminal notes

- Use a UTF-8 terminal with 256 colours (Terminal.app, iTerm2, Ghostty, VS Code all work).
- If ⌥L opens the pause menu instead of typing `@`, your terminal sends ⌥ as Meta. zehn
  translates the common ⌥ characters anyway, but you can turn it off: Terminal → Settings →
  Profiles → Keyboard → untick "Use Option as Meta key" (iTerm2: Profiles → Keys → Left Option: Normal).

## Development

```bash
python3 -m unittest discover -s tests     # includes a pty smoke test of the real UI
ZEHN_SEED=1 ./bin/zehn                    # reproducible practice texts
```

| Module | Purpose |
|---|---|
| `zehn/layout.py` | keyboard layouts: geometry, finger map, Shift/⌥/AltGr, dead keys, text normalisation |
| `zehn/course.py` | the course for each layout family, goals and star grading |
| `zehn/generator.py` | drills, words, pseudo-words, numbers and symbol templates per lesson |
| `zehn/engine.py` | one typing session: block/free mode, timing, per-key stats |
| `zehn/storage.py` | progress file, history, streaks |
| `zehn/analysis.py` | weak keys, heatmaps, session feedback |
| `zehn/flows.py` | builds practice runs (lesson, smart, test, texts, files, clipboard) |
| `zehn/ui/` | curses screens: home, lessons, typing, results, statistics, settings, guide, texts |
| `zehn/data/` | word lists and practice sentences |
| `docs/` | the landing page (GitHub Pages) |

## Auf Deutsch

zehn ist ein kostenloser Tipptrainer fürs Terminal, mit dem du das Zehnfingersystem
(Tastschreiben) lernst oder neu lernst. Gemacht für die deutsche Apple-Tastatur (QWERTZ, ISO):
44 kurze Lektionen von der Grundreihe über Umlaute, ß, Zahlen und Sonderzeichen bis zur
⌥-Ebene, geübt mit deutschen Wörtern und Texten. Das deutsche PC-Layout (AltGr) und US-QWERTY
sind auch dabei. Installation: `brew install equero3008/tap/zehn`.

## Support

If zehn helps you, you can [buy me a coffee](https://buymeacoffee.com/equero). Bug reports and
ideas are welcome as GitHub issues.

## License

[MIT](LICENSE) © 2026 Equero

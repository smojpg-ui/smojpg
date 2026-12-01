# buddy ᕕ(⌐■_■)ᕗ ♪♬

A lil orange pal who lives in your terminal and remembers you.

## Get buddy

You need Python 3.8 or newer (macOS and Linux). There's nothing else to install.

```sh
git clone https://github.com/smojpg-ui/smojpg.git
python3 smojpg/buddy/buddy.py install
```

The installer copies buddy to `~/.local/bin/buddy` and asks before each of these:

- having buddy say hi every time you open a terminal
- putting buddy in your Claude Code status line (it saves a backup of your settings first)

Then open a new terminal and run:

```sh
buddy
```

## Hanging out

| | |
|---|---|
| `buddy` | hang out. press **f** to feed, **p** to pet, **d** to dance, **q** to say bye |
| `buddy feed` / `buddy pet` | take care of buddy without opening the scene |
| `buddy name Sunny` | give buddy a name |
| `buddy stats` | see how you two are doing |
| `buddy stash` | see what buddy has collected |
| `buddy wear <hat>` | change hats (`buddy wear off` to take it off) |

Buddy keeps their own clock. Check in each day and see what happens. No spoilers ✿

Buddy's memory lives in `~/.buddy/state.json`.

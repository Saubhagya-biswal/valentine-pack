# Mission Valentine

Makes printable friendship puzzle cards for school Valentine's Day.
It makes the full product: **36 cards, 4 PDF files, 23 pages each**.

It is a separate project. It never changes any file outside its own folder.

## 1. Where to put it

It works in any folder, for example `D:\my_automation_projects\valentine-pack`.

## 2. Install (one time)

Open PowerShell in the `mission_valentine` folder:

```powershell
uv sync
```

## 2b. Typing the names

The two printable demo PDFs have boxes for names. Open one in Adobe Reader, Chrome or Edge.
Type the child's name in one **From** box and every card gets it. Each **To** box is separate.
Leave the boxes empty to write by hand. The boxes only take letters used in Western European languages.

## 3. Add your Gemini key

```powershell
copy .env.example .env
notepad .env
```

Replace `your_actual_gemini_api_key` with your real key. Never share or upload `.env`.

To use a `.env` in another place without copying it:

```powershell
$env:KIDSBOOK_ENV_FILE = "D:\my_automation_projects\kidsbook_studio\.env"
```

## 4. Make the demo

Easy way: double-click `RUN_GEMINI_DEMO.bat`. It shows the cost and asks before spending.

Or type the commands:

```powershell
uv run python main.py --check-config     # is the key found?
uv run python main.py --check-models     # can the key use the models? (free)
uv run python main.py --estimate-cost    # how much will it cost?
uv run python main.py --demo             # makes 5 Gemini pictures and all files
```

`--demo` **spends money** when a key is present (see "Cost control").
To test without spending: `uv run python main.py --demo --dry-run`

Your files are in `output\demo`.

## 4b. Make the full product

```powershell
uv run python main.py --generate-all --dry-run
```

This builds the four PDF files again from the saved pictures. It is free and takes a few minutes.
The files go to `output\final`. Without `--dry-run` it also makes any missing picture, which costs money.

- Text, puzzles and picture descriptions of all cards: `data\cards.json`
- A card can have an `a4` part with British words. It is used only in the A4 files.
- New picture for some cards (costs money): `--generate-all --redo 9,18`

## 5. All commands

| Command | What it does | Costs money? |
|---|---|---|
| `--demo` | Five sample cards | Yes, only for missing pictures |
| `--demo --dry-run` | Same, never calls Gemini | No |
| `--render-only` | Draws everything again with saved pictures | No |
| `--resume` | Makes only the missing pictures | Yes, only for missing ones |
| `--card 1` | One card | Only if its picture is missing |
| `--card 1 --regenerate-art` | New picture for one card | Yes, one picture |
| `--compare` | One picture with Claude drawings and Gemini pictures side by side | No |
| `--validate` | Runs all checks | No |
| `--ai-review` | Gemini looks at the finished cards | Very little |
| `--approve-demo "Name"` | Saves your approval | No |
| `--generate-all --dry-run` | All four PDF files from saved pictures | No |
| `--generate-all` | Same, and makes missing pictures | Yes, only for missing ones |
| `--free-sample`, `--marketing` | Next phase, not built yet | No |
| `uv run pytest` | Runs the tests | No |

The number after `--card` is the number printed on the card: **1, 7, 13, 22, 27**.
These are their numbers in the final set of 36.

## 6. Stand-in pictures and Gemini pictures

The five drawings that come with the project are vector stand-ins. When Gemini makes a picture for a card,
the card uses that one. `generation_manifest.json` says which is which.

After Gemini makes the **detective scene** (card 27), look at it carefully:

1. It must not contain any star of its own. If it does, run `--card 27 --regenerate-art`.
2. The five stars may land in a silly place, such as on the puppy's face. Move them in
   `data\cards.json` (`x` and `y` go from 0 to 1), then run `--render-only`.

Put pictures you like in `assets\approved`. Up to two of them are sent to Gemini as a style example.

## 7. Cost control

- `MAX_IMAGE_GENERATIONS=5` counts **all** pictures ever made here, including new versions.
  After five, the program stops. Raise the number in `.env` if you want more.
- `MAX_GENERATION_COST_USD=1.00` stops the program before the estimated total goes over this.
- Finished pictures are saved at once and never paid for twice.
- `MAX_API_RETRIES=2`: a busy server is tried again after a wait. A wrong key or missing billing is not tried again.
- Usage is written to `output\reports\api_usage.jsonl`. The costs are estimates; Google's billing page is the final word.
- Prices are in `config.py` with the date they were read. Check them before a big run.

## 8. Change colours or add a card

- Colours: `data\themes.json`, then `--render-only`. `picture_boost` makes Gemini pictures stronger (1.0 = no change).
- Text and puzzles: `data\cards.json`. Change `seed` to get a different maze, code or word search.
- Change a card: edit its block in `data\cards.json`. The product always has 36 cards, numbered 01 to 36.
  The spot-the-difference items are drawn in `rendering\card_renderer.py`, in `draw_prop`.

## 9. Problems

| Message | What to do |
|---|---|
| `NOT found` for the key | Is the file named `.env` and not `.env.txt`? Is it in this folder? |
| `HTTP 429, no quota` | Turn on billing in Google AI Studio. These picture models have no free tier. |
| `HTTP 404` | The model name changed. Run `--check-models` and set `GEMINI_IMAGE_MODEL` in `.env`. |
| `Image limit reached` | Raise `MAX_IMAGE_GENERATIONS`, only if you want to spend more. |
| `Permission denied` on a PDF | Close the PDF in your viewer and run again. |
| `CHECKS FAILED` | The lines below it say which card and what is wrong. |

## 10. Printing

Print at **100% / Actual size** on thick paper. Cut on the dashed line.
The computer checks are not the same as a real print, so print one page before you sell.

Fonts: Fredoka and Nunito (SIL Open Font License, commercial use allowed). Licences are in `assets\fonts`.

<p align="center"><img src=".github/assets/hero.png" alt="Pixiv Organiser: Automatically tag your Pixiv bookmarks by category — based on artwork tags and NSFW rating" width="100%"></p>

<div align="center">

# pixiv-organiser

**Automatically tag your Pixiv bookmarks by category — based on artwork tags and NSFW rating.**

![Python](https://img.shields.io/badge/-Python-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-AGPLv3%20%2B%20Commercial-00D4C8.svg)

</div>

---

## What it does

Pixiv's bookmark tags are powerful but painful to apply at scale. pixiv-organiser reads your entire bookmark collection, matches each work against rules you define in `config.py`, and bulk-writes the resulting category tags back to Pixiv. Any artwork tagged `初音ミク` or `Hatsune Miku` gets a `miku` bookmark tag; any R-18 work automatically gets `nsfw`. One work can match multiple categories, and nothing is written until you're happy with the preview.

## Features

- **5-step pipeline** — harvest → analyse → categorise → write-back → verify, each a standalone script
- **Tag frequency analysis** — ranks every tag in your collection so you know exactly which trigger tags to use in your rules
- **Dry-run and preview modes** — inspect coverage stats and sample titles before touching Pixiv
- **Safe write-back** — rate-limited to one API call per 2 seconds, progress saved every 50 bookmarks, safe to interrupt and resume
- **Automatic re-auth** — token refreshed every 45 minutes so overnight runs on large collections don't fail mid-way
- **Multi-label matching** — one artwork can match and receive multiple category tags
- **Auto NSFW tagging** — R-18 and R-18G works are tagged `nsfw` without needing an explicit rule
- **Public and private bookmarks** — harvest either or both

## Tech Stack

| Layer | Choice |
|---|---|
| Language | Python 3.10+ |
| Pixiv API | pixivpy3 |
| Config | python-dotenv |

## Quick Start

```bash
git clone https://github.com/TheBooleanJulian/pixiv-organiser
cd pixiv-organiser
pip install -r requirements.txt
cp .env.example .env
# fill in PIXIV_REFRESH_TOKEN and PIXIV_USER_ID (see below)
```

**Get your refresh token:**

```bash
pip install gppt
python -m gppt login
# copy the refresh_token it prints into .env
```

**Your Pixiv user ID** is the number in your profile URL:
`https://www.pixiv.net/en/users/12345678` → `12345678`

Then run the steps in order:

```bash
python 1_harvest.py          # fetch bookmarks
python 2_analyse.py          # inspect tag frequencies
python 3_categorise.py       # preview category matching
python 4_writeback.py --dry-run   # check before writing
python 4_writeback.py        # write tags to Pixiv
python 5_verify.py           # spot-check results
```

## GUI

Prefer a desktop applet over the CLI? Run:

```bash
python gui.py
```

This opens a native window (Flask backend + pywebview) with three tabs:

- **Status** — shows whether `.env` is configured and which cache files have been generated
- **Rules** — a visual editor for `CATEGORY_RULES`: add/remove categories and tags, search known tags by frequency (from `cache/tag_frequencies.json`) and click to add them, then save straight back to `config.py` (a `config.py.bak` backup is written first)
- **Pipeline** — run any of the 5 steps with their common flags, with live streamed output in an on-screen console

If `pywebview` can't open a native window in your environment, it falls back to printing a `localhost` URL you can open in a browser instead.

## Configuration

| Variable | Required | Description |
|---|---|---|
| `PIXIV_REFRESH_TOKEN` | ✅ | Pixiv OAuth refresh token (obtain via `gppt`) |
| `PIXIV_USER_ID` | ✅ | Numeric Pixiv user ID from your profile URL |

Category rules are defined in `config.py`:

```python
CATEGORY_RULES = {
    "miku": ["初音ミク", "Hatsune Miku"],
    "your-tag": ["日本語タグ", "English trigger"],
}
```

Keys become the bookmark tag visible on Pixiv. Values are artwork tags that trigger it. ASCII matching is case-insensitive; Japanese matching is exact.

## Project Structure

```
pixiv-organiser/
|-- 1_harvest.py        # fetch bookmarks from Pixiv → cache/bookmarks_raw.json
|-- 2_analyse.py        # print tag frequency table
|-- 3_categorise.py     # apply config rules, preview coverage
|-- 4_writeback.py      # write category tags back to Pixiv
|-- 5_verify.py         # spot-check written tags against expected
|-- config.py           # CATEGORY_RULES definition
|-- gui.py              # desktop applet launcher (pywebview + Flask)
|-- server/             # Flask backend + web UI for the GUI
|   |-- app.py
|   |-- templates/index.html
|   `-- static/
|-- .env.example
`-- requirements.txt
```

## Screenshots

Shown with demo counts.

![Status tab with setup checks and cached bookmark counts](docs/screenshots/status.png)

## Usage Notes

- **Always run `--dry-run` before a live write-back.**
- Large collections take time — 10 000 bookmarks ≈ 6 hours. Run overnight.
- `1_harvest.py` accepts `--private` or `--both` flags.
- `2_analyse.py` accepts `--top N` and `--artist` flags.
- `3_categorise.py` accepts `--preview N` to show sample titles per category.
- `4_writeback.py` accepts `--limit N`, `--reset`, and `--dry-run`.
- `5_verify.py` accepts `--sample N`.

## Status / Roadmap

- [x] Full 5-step harvest → write-back pipeline
- [x] Auto NSFW detection
- [x] Resumable write-back with progress saving
- [x] Automatic token refresh for long runs
- [x] GUI rule editor and pipeline dashboard (`gui.py`)
- [ ] Artist-based category rules

## Changelog

- **2026-07-18** — Added desktop GUI applet (`gui.py`, Flask + pywebview) with Status, Rules, and Pipeline tabs
- **2026-04-08** — Added `thebooleanjulian-bot-core` dependency
- **2026-04-07** — Initial public release

<!-- tbj:license:start · managed by tbj-brand — edits inside are overwritten -->
## License

This project is dual licensed.

- **Community Edition** — [GNU Affero General Public License v3 (AGPLv3)](LICENSE). Free to use, modify, and self-host. If you distribute a modified version or run it as a network service, you must make the corresponding source available.
- **Commercial License** — for organisations that want to embed, modify, or distribute this software without AGPLv3's obligations. See [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md).
<!-- tbj:license:end -->

---

<div align="center">
<sub>Built by <a href="https://github.com/TheBooleanJulian">@TheBooleanJulian</a></sub>
</div>

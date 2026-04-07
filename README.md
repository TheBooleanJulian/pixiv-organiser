# pixiv-organiser

Automatically categorise your Pixiv bookmarks by writing your own category tags
back to them — based on the artwork's existing tags and NSFW rating.

Pixiv's built-in bookmark tags are powerful but tedious to apply manually.
This tool reads your entire bookmark collection, matches each work against rules
you define in `config.py`, and bulk-writes the resulting tags back to Pixiv.

**Example:** any artwork tagged `初音ミク` or `Hatsune Miku` gets a `miku` bookmark
tag. Any R-18 work automatically gets `nsfw`. One work can match multiple categories.

---

## Requirements

- Python 3.10+
- A Pixiv account with bookmarks
- Your Pixiv **refresh token** (see below)

---

## Setup

**1. Install dependencies**

```
pip install -r requirements.txt
```

**2. Get your Pixiv refresh token**

```
pip install gppt
python -m gppt login
```

This opens a browser login. Copy the `refresh_token` it prints.

**3. Find your Pixiv user ID**

It's the number in your profile URL:
`https://www.pixiv.net/en/users/12345678` → `12345678`

**4. Create your `.env` file**

```
cp .env.example .env
```

Edit `.env` and fill in both values:

```
PIXIV_REFRESH_TOKEN=your_token_here
PIXIV_USER_ID=12345678
```

---

## Usage

Run the steps in order. Each step's output feeds the next.

### Step 1 — Harvest

Fetch all your bookmarks and save them locally.

```
python 1_harvest.py              # public bookmarks (default)
python 1_harvest.py --private    # private bookmarks only
python 1_harvest.py --both       # public + private
```

This only reads from Pixiv — nothing is modified. Output: `cache/bookmarks_raw.json`.

---

### Step 2 — Analyse

Print a frequency table of every tag in your collection.

```
python 2_analyse.py
python 2_analyse.py --top 200    # show more tags
python 2_analyse.py --artist     # also rank top artists
```

**Read this output before the next step.** It shows the exact Japanese and English
tags used in your bookmarks — copy relevant ones into `config.py`.

---

### Step 3 — Categorise

Apply your rules from `config.py` and preview the results.

```
python 3_categorise.py
python 3_categorise.py --preview 10    # show 10 sample titles per category
```

Nothing is written to Pixiv yet. Edit `config.py` and re-run as many times as you
like until the coverage stats look right.

---

### Step 4 — Write-back

Write the category tags to your Pixiv bookmarks.

```
python 4_writeback.py --dry-run     # preview without writing anything
python 4_writeback.py               # live run
python 4_writeback.py --limit 50    # test on first 50 bookmarks only
python 4_writeback.py --reset       # clear progress and start over
```

- Always do a `--dry-run` first.
- Rate-limited to one API call every 2 seconds to avoid bans.
- Large collections take time — 10k bookmarks ≈ 6 hours. Run it overnight.
- Progress is saved every 50 bookmarks. Safe to Ctrl+C and resume.
- Re-auth happens automatically every 45 minutes so long runs don't fail mid-way.

---

### Step 5 — Verify

Spot-check that tags were actually written correctly by fetching a random sample
from Pixiv and comparing expected vs actual tags.

```
python 5_verify.py
python 5_verify.py --sample 20    # check 20 bookmarks per category
```

---

## Customising categories

Edit `CATEGORY_RULES` in `config.py`:

```python
CATEGORY_RULES = {
    "your-tag-name": [
        "日本語タグ",
        "English tag",
        "Another trigger",
    ],
}
```

- **Keys** become the bookmark tag visible in your Pixiv bookmarks.
- **Values** are Pixiv artwork tags that trigger that category.
- ASCII matching is case-insensitive. Japanese matching is exact.
- One artwork can match multiple categories (multi-label).
- `nsfw` is auto-assigned for any R-18 or R-18G work — no rule needed.
- Artworks that match no rules are skipped (no tag written).

Use Step 2's tag frequency table to find the right trigger tags for your
collection — the exact spelling matters, especially for Japanese.

---

## File structure

```
pixiv-organiser/
├── .env                     ← your credentials (gitignored)
├── .env.example             ← template
├── config.py                ← edit this to define your categories
├── 1_harvest.py
├── 2_analyse.py
├── 3_categorise.py
├── 4_writeback.py
├── 5_verify.py
├── requirements.txt
└── cache/                   ← gitignored, created automatically
    ├── bookmarks_raw.json   ← raw API data
    ├── tag_frequencies.json ← output of step 2
    ├── categorised.json     ← bookmarks with categories applied
    └── checkpoint.json      ← write-back resume point
```

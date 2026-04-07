"""
3_categorise.py  –  Apply category rules to cached bookmarks.

Run:   python 3_categorise.py
       python 3_categorise.py --preview 20   (show 20 sample results per category)

Output:
  cache/categorised.json   – each bookmark annotated with its assigned categories
  Printed stats breakdown by category.

Nothing is written to Pixiv at this stage — this is read-only against the local cache.
Edit config.py and re-run until you're happy, then run 4_writeback.py.
"""

import os
import sys
import json
import argparse
from collections import Counter, defaultdict

from config import CATEGORY_RULES, NSFW_TAG

CACHE_FILE  = "cache/bookmarks_raw.json"
FREQ_FILE   = "cache/tag_frequencies.json"
OUTPUT_FILE = "cache/categorised.json"


def get_categories(bookmark, tag_hits=None):
    """Return a list of category tags for a single bookmark record.

    If tag_hits is a dict, it is updated with {category: {matched_tag, ...}}
    for each match so callers can later report which tags drove each category.
    """
    categories = set()
    artwork_tags_lower = {t.lower(): t for t in bookmark.get("tags", [])}
    artwork_tags_exact = set(bookmark.get("tags", []))

    for category, trigger_tags in CATEGORY_RULES.items():
        for trigger in trigger_tags:
            matched = None
            if trigger in artwork_tags_exact:
                matched = trigger
            elif trigger.lower() in artwork_tags_lower:
                matched = artwork_tags_lower[trigger.lower()]

            if matched is not None:
                categories.add(category)
                if tag_hits is not None:
                    tag_hits.setdefault(category, Counter())[matched] += 1
                break

    # Auto-tag NSFW from x_restrict field
    if bookmark.get("x_restrict", 0) >= 1:
        categories.add(NSFW_TAG)

    if not categories:
        categories.add("uncategorised")

    return sorted(categories)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", type=int, default=0,
                        help="Print N sample titles per category")
    args = parser.parse_args()

    if not os.path.exists(CACHE_FILE):
        print(f"[ERROR] {CACHE_FILE} not found — run 1_harvest.py first.")
        sys.exit(1)

    with open(CACHE_FILE, encoding="utf-8") as f:
        bookmarks = json.load(f)

    print(f"Loaded {len(bookmarks):,} bookmarks\n")

    # Load tag frequencies from step 2 if available
    global_freq = {}
    if os.path.exists(FREQ_FILE):
        with open(FREQ_FILE, encoding="utf-8") as f:
            global_freq = json.load(f).get("tag_frequencies", {})

    categorised   = []
    cat_counts    = Counter()
    cat_samples   = defaultdict(list)
    tag_hits      = {}   # category → Counter of matched trigger tag → hit count
    cat_all_tags  = defaultdict(Counter)  # category → Counter of every tag on its bookmarks

    # Build a flat set of all trigger tags (lower-cased) for filtering later
    all_trigger_tags_lower = {t.lower() for tags in CATEGORY_RULES.values() for t in tags}

    for bm in bookmarks:
        cats = get_categories(bm, tag_hits)
        record = dict(bm)
        record["categories"] = cats
        categorised.append(record)

        for c in cats:
            cat_counts[c] += 1
            if len(cat_samples[c]) < max(args.preview, 5):
                cat_samples[c].append(bm["title"] or "(no title)")
            for tag in bm.get("tags", []):
                cat_all_tags[c][tag] += 1

    # ── Stats ─────────────────────────────────────────────────────────────────
    total = len(categorised)
    print("═" * 60)
    print(f"  CATEGORISATION RESULTS  ({total:,} bookmarks)")
    print("═" * 60)
    print(f"  {'Category':<20} {'Count':>7}  {'% of total':>10}  {'Coverage bar'}")
    print("─" * 60)

    for cat, count in cat_counts.most_common():
        pct = count / total * 100
        bar = "█" * int(pct / 2)
        print(f"  {cat:<20} {count:>7,}  {pct:>9.1f}%  {bar}")

    uncategorised_count = cat_counts.get("uncategorised", 0)
    print()
    print(f"  Uncategorised: {uncategorised_count:,} / {total:,} ({uncategorised_count/total*100:.1f}%)")
    print()

    # Multi-label stats
    label_counts = Counter(len(bm["categories"]) for bm in categorised)
    print("  Labels per bookmark:")
    for n, count in sorted(label_counts.items()):
        print(f"    {n} label(s): {count:,} bookmarks")
    print()

    # ── Tags per category ─────────────────────────────────────────────────────
    print("  TAGS PER CATEGORY")
    print("─" * 60)
    for cat, _ in cat_counts.most_common():
        if cat in ("uncategorised", NSFW_TAG):
            continue
        print(f"  [{cat}]")

        # Trigger tags that actually fired
        hits = tag_hits.get(cat)
        if hits:
            print(f"    {'— trigger tags —'}")
            for tag, matched_count in hits.most_common():
                freq = global_freq.get(tag, matched_count) if global_freq else matched_count
                print(f"      {tag:<33} {matched_count:>5,}×  (freq {freq:,})")

        # Non-trigger tags common within this category (top 15)
        other = Counter({
            tag: cnt
            for tag, cnt in cat_all_tags[cat].items()
            if tag.lower() not in all_trigger_tags_lower
        })
        if other:
            print(f"    {'— content tags —'}")
            for tag, cnt in other.most_common(15):
                print(f"      {tag:<33} {cnt:>5,}×")
        print()
    print()

    # ── Previews ──────────────────────────────────────────────────────────────
    if args.preview > 0:
        for cat, _ in cat_counts.most_common():
            samples = cat_samples[cat][:args.preview]
            print(f"  [{cat}] samples:")
            for s in samples:
                print(f"    • {s}")
            print()

    # ── Save ──────────────────────────────────────────────────────────────────
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(categorised, f, ensure_ascii=False, indent=2)

    print(f"Saved → {OUTPUT_FILE}")
    print()
    print("Happy with the results?")
    print("  → Run  python 4_writeback.py --dry-run   to preview API calls")
    print("  → Run  python 4_writeback.py              to write to Pixiv")
    print()
    print("Not happy? Edit CATEGORY_RULES in config.py and re-run this script.")


if __name__ == "__main__":
    main()

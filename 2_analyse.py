"""
2_analyse.py  –  Analyse tag frequencies across your cached bookmarks.

Run:   python 2_analyse.py
       python 2_analyse.py --top 200     (show top 200 tags, default 100)
       python 2_analyse.py --artist      (also rank top artists)

Output:
  cache/tag_frequencies.json   – full tag frequency map
  Printed table of top N tags so you can refine config.py before categorising.
"""

import os
import sys
import json
import argparse
from collections import Counter

CACHE_FILE = "cache/bookmarks_raw.json"
FREQ_FILE  = "cache/tag_frequencies.json"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--top",    type=int, default=100, help="How many top tags to print")
    parser.add_argument("--artist", action="store_true",  help="Also print top artists")
    args = parser.parse_args()

    if not os.path.exists(CACHE_FILE):
        print(f"[ERROR] {CACHE_FILE} not found — run 1_harvest.py first.")
        sys.exit(1)

    with open(CACHE_FILE, encoding="utf-8") as f:
        bookmarks = json.load(f)

    print(f"Loaded {len(bookmarks):,} bookmarks from cache\n")

    tag_counter    = Counter()
    artist_counter = Counter()
    sfw_count      = 0
    r18_count      = 0
    r18g_count     = 0
    type_counter   = Counter()

    for bm in bookmarks:
        for tag in bm.get("tags", []):
            tag_counter[tag] += 1

        artist_counter[f"{bm['artist_name']} (@{bm['artist_account']})"] += 1

        x = bm.get("x_restrict", 0)
        if x == 0:   sfw_count  += 1
        elif x == 1: r18_count  += 1
        elif x == 2: r18g_count += 1

        type_counter[bm.get("type", "unknown")] += 1

    # ── Print summary ─────────────────────────────────────────────────────────
    total = len(bookmarks)
    print("═" * 55)
    print(f"  BOOKMARK SUMMARY  ({total:,} total)")
    print("═" * 55)
    print(f"  SFW (all ages) : {sfw_count:6,}  ({sfw_count/total*100:.1f}%)")
    print(f"  R-18           : {r18_count:6,}  ({r18_count/total*100:.1f}%)")
    print(f"  R-18G          : {r18g_count:6,}  ({r18g_count/total*100:.1f}%)")
    print()
    for t, c in type_counter.most_common():
        print(f"  {t:<12}: {c:6,}")
    print()

    # ── Top tags ──────────────────────────────────────────────────────────────
    print(f"  TOP {args.top} TAGS")
    print("─" * 55)
    print(f"  {'Rank':<5} {'Count':>6}  {'Tag'}")
    print("─" * 55)
    for rank, (tag, count) in enumerate(tag_counter.most_common(args.top), 1):
        bar = "█" * min(30, int(count / total * 300))
        print(f"  {rank:<5} {count:>6}  {tag}  {bar}")
    print()

    # ── Top artists (optional) ────────────────────────────────────────────────
    if args.artist:
        print("  TOP 50 ARTISTS")
        print("─" * 55)
        for rank, (artist, count) in enumerate(artist_counter.most_common(50), 1):
            print(f"  {rank:<4} {count:>5}  {artist}")
        print()

    # ── Save full frequency map ───────────────────────────────────────────────
    output = {
        "total_bookmarks":    total,
        "sfw_count":          sfw_count,
        "r18_count":          r18_count,
        "r18g_count":         r18g_count,
        "type_counts":        dict(type_counter),
        "tag_frequencies":    dict(tag_counter.most_common()),
    }
    with open(FREQ_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Full frequency map saved → {FREQ_FILE}")
    print()
    print("Next step:")
    print("  1. Review the tags above")
    print("  2. Edit CATEGORY_RULES in config.py to match what you see")
    print("  3. Run  python 3_categorise.py")


if __name__ == "__main__":
    main()

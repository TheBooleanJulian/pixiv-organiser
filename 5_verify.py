"""
5_verify.py  –  Spot-check that categories were written correctly.

Run:   python 5_verify.py
       python 5_verify.py --sample 20   (check 20 random bookmarks per category)

Fetches live data from Pixiv for a random sample and checks that the
expected bookmark tags are actually set.
"""

import os
import sys
import json
import time
import random
import argparse
from collections import defaultdict

from dotenv import load_dotenv
from pixivpy3 import AppPixivAPI

load_dotenv()

INPUT_FILE = "cache/categorised.json"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=int, default=10,
                        help="Number of bookmarks to spot-check per category")
    args = parser.parse_args()

    if not os.path.exists(INPUT_FILE):
        print(f"[ERROR] {INPUT_FILE} not found — run 3_categorise.py first.")
        sys.exit(1)

    with open(INPUT_FILE, encoding="utf-8") as f:
        bookmarks = json.load(f)

    token = os.getenv("PIXIV_REFRESH_TOKEN")
    if not token:
        print("[ERROR] PIXIV_REFRESH_TOKEN not found in .env")
        sys.exit(1)

    print("Authenticating...")
    api = AppPixivAPI()
    api.auth(refresh_token=token)
    print("Auth OK\n")

    # Group by primary category
    by_cat = defaultdict(list)
    for bm in bookmarks:
        cats = [c for c in bm.get("categories", []) if c != "uncategorised"]
        if cats:
            by_cat[cats[0]].append(bm)

    print(f"Spot-checking {args.sample} bookmarks per category...\n")
    print("─" * 70)

    total_checked = 0
    total_ok      = 0
    total_missing = 0

    for cat, members in sorted(by_cat.items()):
        sample = random.sample(members, min(args.sample, len(members)))
        cat_ok = 0

        for bm in sample:
            illust_id = bm["id"]
            expected  = set(c for c in bm["categories"] if c != "uncategorised")

            try:
                detail = api.illust_bookmark_detail(illust_id)
                actual_tags = set()
                if hasattr(detail, "bookmark_detail") and detail.bookmark_detail:
                    actual_tags = {t.name for t in detail.bookmark_detail.tags
                                   if t.is_registered}

                ok = expected.issubset(actual_tags)
                status = "OK" if ok else "MISSING"
                if ok:
                    cat_ok += 1
                    total_ok += 1
                else:
                    total_missing += 1
                    missing = expected - actual_tags
                    print(f"  [{status}] {illust_id}  expected={expected}  actual={actual_tags}  missing={missing}")

            except Exception as e:
                print(f"  [ERROR] {illust_id}: {e}")

            total_checked += 1
            time.sleep(1.0)

        pct = cat_ok / len(sample) * 100 if sample else 0
        print(f"  {cat:<20}  {cat_ok}/{len(sample)} OK  ({pct:.0f}%)")

    print("─" * 70)
    print(f"\nTotal checked : {total_checked}")
    print(f"OK            : {total_ok}")
    print(f"Issues        : {total_missing}")


if __name__ == "__main__":
    main()

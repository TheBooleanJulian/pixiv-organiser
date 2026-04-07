"""
1_harvest.py  –  Fetch all your Pixiv bookmarks and cache them locally.

Run:  python 1_harvest.py
      python 1_harvest.py --private      (fetch private bookmarks instead)
      python 1_harvest.py --both         (fetch both public and private)

Output: cache/bookmarks_raw.json
"""

import os
import sys
import json
import time
import argparse
from dotenv import load_dotenv
from pixivpy3 import AppPixivAPI
from config import USER_ID, HARVEST_SLEEP

load_dotenv()

CACHE_DIR  = "cache"
CACHE_FILE = os.path.join(CACHE_DIR, "bookmarks_raw.json")


def build_api():
    token = os.getenv("PIXIV_REFRESH_TOKEN")
    if not token:
        print("[ERROR] PIXIV_REFRESH_TOKEN not found in .env")
        sys.exit(1)
    api = AppPixivAPI()
    api.auth(refresh_token=token)
    return api


def fetch_bookmarks(api, restrict="public"):
    """Paginate through all bookmarks for one restrict mode."""
    records = []
    next_qs = None
    page    = 0

    while True:
        page += 1

        try:
            if next_qs:
                result = api.user_bookmarks_illust(**next_qs)
            else:
                result = api.user_bookmarks_illust(USER_ID, restrict=restrict)
        except Exception as e:
            print(f"\n[WARN] API error on page {page}: {e} — retrying in 5s")
            time.sleep(5)
            try:
                api.auth(refresh_token=os.getenv("PIXIV_REFRESH_TOKEN"))
                if next_qs:
                    result = api.user_bookmarks_illust(**next_qs)
                else:
                    result = api.user_bookmarks_illust(USER_ID, restrict=restrict)
            except Exception as e2:
                print(f"[ERROR] Retry failed: {e2} — stopping.")
                break

        if not result or not hasattr(result, "illusts") or not result.illusts:
            break

        for illust in result.illusts:
            records.append({
                "id":             illust.id,
                "title":          illust.title,
                "artist_id":      illust.user.id,
                "artist_name":    illust.user.name,
                "artist_account": illust.user.account,
                "tags":           [t.name for t in illust.tags],
                "x_restrict":     illust.x_restrict,  # 0=SFW  1=R-18  2=R-18G
                "type":           illust.type,         # illust / manga / ugoira
                "create_date":    illust.create_date,
                "restrict_mode":  restrict,
            })

        total = len(records)
        print(f"  [{restrict}] page {page:4d} | {total:6,d} bookmarks", end="\r")

        if result.next_url:
            next_qs = api.parse_qs(result.next_url)
        else:
            break

        time.sleep(HARVEST_SLEEP)

    print()  # newline after \r
    return records


def main():
    parser = argparse.ArgumentParser()
    group  = parser.add_mutually_exclusive_group()
    group.add_argument("--private", action="store_true", help="Fetch private bookmarks only")
    group.add_argument("--both",    action="store_true", help="Fetch public + private bookmarks")
    args = parser.parse_args()

    modes = ["public"]
    if args.private:
        modes = ["private"]
    elif args.both:
        modes = ["public", "private"]

    os.makedirs(CACHE_DIR, exist_ok=True)

    print("Authenticating with Pixiv...")
    api = build_api()
    print("Auth OK\n")

    all_records = []
    for mode in modes:
        print(f"Fetching {mode} bookmarks...")
        records = fetch_bookmarks(api, restrict=mode)
        all_records.extend(records)
        print(f"  → {len(records):,} {mode} bookmarks fetched\n")

    # Deduplicate by id (in case public+private overlap)
    seen = set()
    deduped = []
    for r in all_records:
        if r["id"] not in seen:
            seen.add(r["id"])
            deduped.append(r)

    print(f"Total unique bookmarks: {len(deduped):,}")

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(deduped, f, ensure_ascii=False, indent=2)

    print(f"Saved → {CACHE_FILE}")
    print("\nNext step: run  python 2_analyse.py")


if __name__ == "__main__":
    main()

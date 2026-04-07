"""
4_writeback.py  –  Write bookmark categories back to Pixiv.

Run:   python 4_writeback.py --dry-run     ← ALWAYS do this first
       python 4_writeback.py               ← live run (resumable)
       python 4_writeback.py --reset       ← clear checkpoint and restart from scratch
       python 4_writeback.py --limit 100   ← process only first N bookmarks (for testing)

Pixiv bookmark tags are REPLACED on each call (not merged with existing).
The script sends category tags + original artwork tags together.

A checkpoint file (cache/checkpoint.json) saves progress so the script
can resume if interrupted. At ~2 seconds per bookmark, 13k takes ~7 hours.
Run it overnight. Re-auth happens automatically every 45 minutes.
"""

import os
import sys
import json
import time
import argparse

from dotenv import load_dotenv
from pixivpy3 import AppPixivAPI

from config import WRITEBACK_SLEEP

REAUTH_INTERVAL = 45 * 60  # re-authenticate every 45 minutes

load_dotenv()

INPUT_FILE       = "cache/categorised.json"
CHECKPOINT_FILE  = "cache/checkpoint.json"


# ── Helpers ───────────────────────────────────────────────────────────────────

def load_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"completed_ids": [], "last_index": -1}


def save_checkpoint(checkpoint):
    with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        json.dump(checkpoint, f, indent=2)


def build_api():
    token = os.getenv("PIXIV_REFRESH_TOKEN")
    if not token:
        print("[ERROR] PIXIV_REFRESH_TOKEN not found in .env")
        sys.exit(1)
    api = AppPixivAPI()
    api.auth(refresh_token=token)
    return api


def tag_bookmark(api, illust_id, categories, content_tags=None, restrict="public"):
    """
    Add bookmark tags to a single illust.
    Pixiv accepts tags as a space-separated string.
    Calling bookmark_add on an already-bookmarked work just updates the tags.
    Category tags come first; artwork content tags are appended (deduplicated).
    """
    seen = set()
    merged = []
    for t in list(categories) + list(content_tags or []):
        if t not in seen:
            seen.add(t)
            merged.append(t)
    tags_str = " ".join(merged)
    result = api.illust_bookmark_add(
        illust_id,
        restrict=restrict,
        tags=tags_str,
    )
    return result


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true",
                        help="Print what would happen, don't call Pixiv API")
    parser.add_argument("--reset",   action="store_true",
                        help="Clear checkpoint and restart from the beginning")
    parser.add_argument("--limit",   type=int, default=0,
                        help="Only process first N bookmarks (for testing)")
    args = parser.parse_args()

    if not os.path.exists(INPUT_FILE):
        print(f"[ERROR] {INPUT_FILE} not found — run 3_categorise.py first.")
        sys.exit(1)

    with open(INPUT_FILE, encoding="utf-8") as f:
        bookmarks = json.load(f)

    if args.limit > 0:
        bookmarks = bookmarks[:args.limit]
        print(f"[INFO] --limit active: processing first {args.limit} bookmarks only\n")

    total = len(bookmarks)
    print(f"Loaded {total:,} categorised bookmarks\n")

    if args.dry_run:
        print("─" * 60)
        print("  DRY-RUN MODE — nothing will be written to Pixiv")
        print("─" * 60)
        shown = 0
        for bm in bookmarks:
            cats = bm.get("categories", [])
            if "uncategorised" in cats:
                continue
            all_tags = cats + [t for t in bm.get("tags", []) if t not in set(cats)]
            print(f"  [{bm['id']}] {bm['title'][:40]:<40}  →  {', '.join(all_tags)}")
            shown += 1
            if shown >= 40:
                print(f"  ... and {total - shown:,} more")
                break
        print()

        # Stats breakdown
        from collections import Counter
        cat_counter = Counter()
        skip_counter = 0
        for bm in bookmarks:
            cats = bm.get("categories", [])
            if "uncategorised" in cats:
                skip_counter += 1
            else:
                for c in cats:
                    cat_counter[c] += 1

        print(f"  Would tag  : {total - skip_counter:,} bookmarks")
        print(f"  Would skip : {skip_counter:,} bookmarks (uncategorised — no Pixiv tag written)")
        print()
        print("  API calls needed :", total - skip_counter)
        est_hours = (total - skip_counter) * WRITEBACK_SLEEP / 3600
        print(f"  Estimated time   : {est_hours:.1f} hours at {WRITEBACK_SLEEP}s/call")
        print()
        print("Run without --dry-run to execute.")
        return

    # ── Live run ──────────────────────────────────────────────────────────────

    if args.reset and os.path.exists(CHECKPOINT_FILE):
        os.remove(CHECKPOINT_FILE)
        print("Checkpoint cleared.\n")

    checkpoint     = load_checkpoint()
    completed_ids  = set(checkpoint["completed_ids"])
    start_index    = checkpoint["last_index"] + 1

    if start_index > 0:
        print(f"Resuming from index {start_index} ({len(completed_ids):,} already done)\n")

    print("Authenticating with Pixiv...")
    api = build_api()
    print("Auth OK\n")

    success_count = 0
    skip_count    = 0
    error_count   = 0
    last_auth_time = time.time()

    for i, bm in enumerate(bookmarks):
        if i < start_index:
            continue

        illust_id  = bm["id"]
        categories = bm.get("categories", [])

        # Skip truly uncategorised works — don't write a tag to Pixiv
        if categories == ["uncategorised"]:
            skip_count += 1
            checkpoint["last_index"] = i
            if i % 50 == 0:
                save_checkpoint(checkpoint)
            continue

        # Filter out the 'uncategorised' sentinel if mixed with real categories
        real_cats = [c for c in categories if c != "uncategorised"]
        if not real_cats:
            skip_count += 1
            continue

        # Proactive re-auth every 45 minutes to avoid token expiry mid-run
        if time.time() - last_auth_time >= REAUTH_INTERVAL:
            print("\n  [Re-authenticating to keep token fresh...]")
            api.auth(refresh_token=os.getenv("PIXIV_REFRESH_TOKEN"))
            last_auth_time = time.time()
            print("  [Re-auth OK]")

        content_tags = bm.get("tags", [])
        title        = (bm.get("title") or "(no title)")[:40]
        tagged_ok    = False

        try:
            tag_bookmark(api, illust_id, real_cats, content_tags)
            tagged_ok = True

        except Exception as e:
            error_count += 1
            print(f"  [ERROR]  {illust_id}  {title:<40}  {e}")

            # Re-auth and retry once on failure
            try:
                print("  Re-authenticating...")
                api.auth(refresh_token=os.getenv("PIXIV_REFRESH_TOKEN"))
                last_auth_time = time.time()
                tag_bookmark(api, illust_id, real_cats, content_tags)
                tagged_ok = True
                error_count -= 1
                print("  Retry OK")
            except Exception as e2:
                print(f"  Retry failed: {e2} — will retry next run")

        if tagged_ok:
            completed_ids.add(illust_id)
            success_count += 1
            cats_str = "  ".join(real_cats)
            print(f"  [OK]  {illust_id}  {title:<40}  → {cats_str}")

        # Progress summary line (overwritten each tick)
        done = i + 1
        pct  = done / total * 100
        print(
            f"  {done:6,}/{total:,} ({pct:5.1f}%)  "
            f"tagged={success_count:,}  skipped={skip_count:,}  errors={error_count}",
            end="\r"
        )

        # Checkpoint every 50 bookmarks
        checkpoint["last_index"]    = i
        checkpoint["completed_ids"] = list(completed_ids)
        if i % 50 == 0:
            save_checkpoint(checkpoint)

        time.sleep(WRITEBACK_SLEEP)

    # Final checkpoint save
    save_checkpoint(checkpoint)
    print()
    print()
    print("═" * 55)
    print(f"  Write-back complete!")
    print(f"  Tagged   : {success_count:,}")
    print(f"  Skipped  : {skip_count:,}  (uncategorised)")
    print(f"  Errors   : {error_count}")
    print("═" * 55)
    print()
    print("Next step: run  python 5_verify.py  to spot-check results")


if __name__ == "__main__":
    main()

"""
4_writeback.py  –  Write bookmark categories back to Pixiv.

Run:   python 4_writeback.py --dry-run     ← preview what would be written
       python 4_writeback.py --scan        ← check current Pixiv state, skip already-tagged
       python 4_writeback.py               ← live run (resumable)
       python 4_writeback.py --reset       ← clear checkpoint and restart from scratch
       python 4_writeback.py --limit 100   ← process only first N bookmarks (for testing)

Recommended workflow for first run or after a reset:
  1. python 4_writeback.py --scan    (reads Pixiv state, ~same time as writing)
  2. python 4_writeback.py           (only writes what --scan found missing)

For ongoing use after new bookmarks are harvested:
  python 4_writeback.py              (new IDs not in checkpoint get written automatically)

Checkpoint tracks two sets:
  written_ids  — bookmarks we successfully wrote tags to
  verified_ids — bookmarks confirmed already correctly tagged on Pixiv (via --scan)
Both sets are skipped on subsequent runs. Pixiv tags are REPLACED on each write.
Re-auth happens automatically every 45 minutes.
"""

import os
import sys
import json
import time
import argparse

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf-8-sig"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv
from pixivpy3 import AppPixivAPI

from config import WRITEBACK_SLEEP

REAUTH_INTERVAL = 45 * 60  # re-authenticate every 45 minutes

load_dotenv()

INPUT_FILE      = "cache/categorised.json"
CHECKPOINT_FILE = "cache/checkpoint.json"


# ── Helpers ───────────────────────────────────────────────────────────────────

def load_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, encoding="utf-8") as f:
            data = json.load(f)
        # migrate old format (completed_ids / last_index) to new format
        if "completed_ids" in data and "written_ids" not in data:
            data["written_ids"]  = data.pop("completed_ids")
            data["verified_ids"] = []
            data.pop("last_index", None)
        return data
    return {"written_ids": [], "verified_ids": []}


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


def tag_bookmark(api, illust_id, categories, content_tags=None):
    """Write category + artwork tags to a bookmark. Replaces existing tags."""
    seen   = set()
    merged = []
    for t in list(categories) + list(content_tags or []):
        if t not in seen:
            seen.add(t)
            merged.append(t)
    api.illust_bookmark_add(illust_id, restrict="public", tags=" ".join(merged))


def reauth_if_due(api, last_auth_time):
    if time.time() - last_auth_time >= REAUTH_INTERVAL:
        print("\n  [Re-authenticating to keep token fresh...]")
        api.auth(refresh_token=os.getenv("PIXIV_REFRESH_TOKEN"))
        print("  [Re-auth OK]")
        return time.time()
    return last_auth_time


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true",
                        help="Print what would happen, don't call Pixiv API")
    parser.add_argument("--scan",    action="store_true",
                        help="Check current Pixiv state and skip already-tagged bookmarks")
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

    # ── Dry run ───────────────────────────────────────────────────────────────

    if args.dry_run:
        checkpoint    = load_checkpoint()
        done_ids      = set(checkpoint["written_ids"]) | set(checkpoint["verified_ids"])
        from collections import Counter
        cat_counter   = Counter()
        skip_uncat    = 0
        skip_done     = 0
        to_write      = []

        for bm in bookmarks:
            cats = bm.get("categories", [])
            real_cats = [c for c in cats if c != "uncategorised"]
            if not real_cats:
                skip_uncat += 1
                continue
            if bm["id"] in done_ids:
                skip_done += 1
                continue
            to_write.append(bm)
            for c in real_cats:
                cat_counter[c] += 1

        print("-" * 60)
        print("  DRY-RUN MODE — nothing will be written to Pixiv")
        print("-" * 60)
        for bm in to_write[:40]:
            real_cats = [c for c in bm["categories"] if c != "uncategorised"]
            print(f"  [{bm['id']}] {(bm['title'] or '')[:40]:<40}  -> {', '.join(real_cats)}")
        if len(to_write) > 40:
            print(f"  ... and {len(to_write) - 40:,} more")
        print()
        print(f"  Would write  : {len(to_write):,}")
        print(f"  Already done : {skip_done:,}  (in checkpoint — written or verified)")
        print(f"  Uncategorised: {skip_uncat:,}  (no tag written)")
        est = len(to_write) * WRITEBACK_SLEEP / 3600
        print(f"  Estimated    : {est:.1f} hours at {WRITEBACK_SLEEP}s/call")
        print()
        print("Run without --dry-run to execute.")
        return

    # ── Reset ─────────────────────────────────────────────────────────────────

    if args.reset and os.path.exists(CHECKPOINT_FILE):
        os.remove(CHECKPOINT_FILE)
        print("Checkpoint cleared.\n")

    checkpoint   = load_checkpoint()
    written_ids  = set(checkpoint["written_ids"])
    verified_ids = set(checkpoint["verified_ids"])
    done_ids     = written_ids | verified_ids

    print("Authenticating with Pixiv...")
    api = build_api()
    print("Auth OK\n")

    last_auth_time = time.time()

    # ── Scan mode ─────────────────────────────────────────────────────────────

    if args.scan:
        to_scan = [
            bm for bm in bookmarks
            if bm["id"] not in done_ids
            and [c for c in bm.get("categories", []) if c != "uncategorised"]
        ]
        print(f"Scanning {len(to_scan):,} bookmarks not yet in checkpoint...\n")

        newly_verified = 0
        already_wrong  = 0

        for i, bm in enumerate(to_scan):
            illust_id = bm["id"]
            real_cats = [c for c in bm["categories"] if c != "uncategorised"]
            title     = (bm.get("title") or "(no title)")[:40]

            last_auth_time = reauth_if_due(api, last_auth_time)

            try:
                detail  = api.illust_bookmark_detail(illust_id)
                actual  = {t.name for t in detail.bookmark_detail.tags if t.is_registered}
                correct = set(real_cats).issubset(actual)

                if correct:
                    verified_ids.add(illust_id)
                    newly_verified += 1
                    print(f"  [SKIP]  {illust_id}  {title:<40}  already has: {', '.join(real_cats)}")
                else:
                    already_wrong += 1
                    missing = set(real_cats) - actual
                    print(f"  [NEED]  {illust_id}  {title:<40}  missing: {', '.join(sorted(missing))}")

            except Exception as e:
                print(f"  [ERR ]  {illust_id}  {title:<40}  {e}")

            done = i + 1
            pct  = done / len(to_scan) * 100
            print(
                f"  {done:6,}/{len(to_scan):,} ({pct:5.1f}%)  "
                f"already_tagged={newly_verified:,}  needs_write={already_wrong:,}",
                end="\r"
            )

            checkpoint["verified_ids"] = list(verified_ids)
            if i % 50 == 0:
                save_checkpoint(checkpoint)

            time.sleep(WRITEBACK_SLEEP)

        save_checkpoint(checkpoint)
        print()
        print()
        print("=" * 55)
        print(f"  Scan complete!")
        print(f"  Already correctly tagged : {newly_verified:,}  (will skip on write)")
        print(f"  Need writing             : {already_wrong:,}")
        print(f"  Total skippable          : {len(verified_ids | written_ids):,}")
        print("=" * 55)
        print()
        print("Run  python 4_writeback.py  to write only the missing ones.")
        return

    # ── Live write ────────────────────────────────────────────────────────────

    to_write = [
        bm for bm in bookmarks
        if bm["id"] not in done_ids
        and [c for c in bm.get("categories", []) if c != "uncategorised"]
    ]
    skipped_uncat = sum(
        1 for bm in bookmarks
        if not [c for c in bm.get("categories", []) if c != "uncategorised"]
    )

    print(f"  To write     : {len(to_write):,}")
    print(f"  Already done : {len(done_ids):,}  ({len(written_ids):,} written + {len(verified_ids):,} verified)")
    print(f"  Uncategorised: {skipped_uncat:,}  (skipped)")
    est = len(to_write) * WRITEBACK_SLEEP / 3600
    print(f"  Estimated    : {est:.1f} hours")
    print()

    success_count = 0
    error_count   = 0

    for i, bm in enumerate(to_write):
        illust_id    = bm["id"]
        real_cats    = [c for c in bm["categories"] if c != "uncategorised"]
        content_tags = bm.get("tags", [])
        title        = (bm.get("title") or "(no title)")[:40]

        last_auth_time = reauth_if_due(api, last_auth_time)

        tagged_ok = False
        try:
            tag_bookmark(api, illust_id, real_cats, content_tags)
            tagged_ok = True

        except Exception as e:
            error_count += 1
            print(f"  [ERROR]  {illust_id}  {title:<40}  {e}")
            try:
                print("  Re-authenticating...")
                api.auth(refresh_token=os.getenv("PIXIV_REFRESH_TOKEN"))
                last_auth_time = time.time()
                tag_bookmark(api, illust_id, real_cats, content_tags)
                tagged_ok  = True
                error_count -= 1
                print("  Retry OK")
            except Exception as e2:
                print(f"  Retry failed: {e2} — will retry next run")

        if tagged_ok:
            written_ids.add(illust_id)
            success_count += 1
            print(f"  [OK]  {illust_id}  {title:<40}  -> {'  '.join(real_cats)}")

        done = i + 1
        pct  = done / len(to_write) * 100
        print(
            f"  {done:6,}/{len(to_write):,} ({pct:5.1f}%)  "
            f"tagged={success_count:,}  errors={error_count}",
            end="\r"
        )

        checkpoint["written_ids"] = list(written_ids)
        if i % 50 == 0:
            save_checkpoint(checkpoint)

        time.sleep(WRITEBACK_SLEEP)

    save_checkpoint(checkpoint)
    print()
    print()
    print("=" * 55)
    print(f"  Write-back complete!")
    print(f"  Tagged   : {success_count:,}")
    print(f"  Errors   : {error_count}")
    print("=" * 55)
    print()
    print("Next step: run  python 5_verify.py  to spot-check results")


if __name__ == "__main__":
    main()

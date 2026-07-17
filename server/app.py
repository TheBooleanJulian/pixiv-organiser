"""
server/app.py – Local Flask backend for the pixiv-organiser desktop applet.

Serves the rule editor UI and drives the 5-step pipeline scripts as
subprocesses, streaming their stdout back to the browser over SSE.
Not intended to be exposed beyond localhost.
"""

import importlib
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from flask import Flask, jsonify, request, Response, render_template
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "cache"
CONFIG_FILE = ROOT / "config.py"
ENV_FILE = ROOT / ".env"

app = Flask(__name__, static_folder="static", template_folder="templates")
app.json.sort_keys = False  # preserve CATEGORY_RULES insertion order end-to-end

CACHE_FILES = {
    "bookmarks_raw":     CACHE_DIR / "bookmarks_raw.json",
    "categorised":       CACHE_DIR / "categorised.json",
    "checkpoint":        CACHE_DIR / "checkpoint.json",
    "tag_frequencies":   CACHE_DIR / "tag_frequencies.json",
}

STEPS = {
    "harvest":    "1_harvest.py",
    "analyse":    "2_analyse.py",
    "categorise": "3_categorise.py",
    "writeback":  "4_writeback.py",
    "verify":     "5_verify.py",
}

# ── Process runner state ─────────────────────────────────────────────────────

_lock = threading.Lock()
_state = {
    "running": False,
    "step": None,
    "proc": None,
    "returncode": None,
    "log": [],       # list of str lines
    "seq": 0,        # bumped whenever log/status changes, so clients can poll deltas
}


def _append_log(line):
    with _lock:
        _state["log"].append(line)
        _state["seq"] += 1


def _run_step(step, argv):
    script = ROOT / STEPS[step]
    proc = subprocess.Popen(
        [sys.executable, str(script), *argv],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    with _lock:
        _state["proc"] = proc

    for line in proc.stdout:
        _append_log(line.rstrip("\n"))

    proc.wait()
    with _lock:
        _state["running"] = False
        _state["returncode"] = proc.returncode
        _state["seq"] += 1
    _append_log(f"[exit code {proc.returncode}]")


# ── Rules (config.py) helpers ────────────────────────────────────────────────

def _load_config_module():
    sys.path.insert(0, str(ROOT))
    try:
        if "config" in sys.modules:
            importlib.reload(sys.modules["config"])
        else:
            importlib.import_module("config")
        return sys.modules["config"], None
    except Exception as e:
        return None, str(e)
    finally:
        sys.path.pop(0)


def _find_rules_block(text):
    """Return (start, end) indices spanning 'CATEGORY_RULES = { ... }' (inclusive)."""
    marker = "CATEGORY_RULES = {"
    start = text.index(marker)
    brace_pos = start + len(marker) - 1  # index of the opening "{"

    i = brace_pos + 1
    depth = 1
    in_str = None
    while i < len(text):
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == in_str:
                in_str = None
        else:
            if c in ("'", '"'):
                in_str = c
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return start, i
        i += 1
    raise ValueError("Could not find matching closing brace for CATEGORY_RULES")


def _format_rules_block(rules):
    lines = ["CATEGORY_RULES = {", ""]
    for category, tags in rules.items():
        lines.append(f"    {json.dumps(category, ensure_ascii=False)}: [")
        current = "        "
        for tag in tags:
            piece = json.dumps(tag, ensure_ascii=False) + ", "
            if len(current) + len(piece) > 88 and current.strip():
                lines.append(current.rstrip())
                current = "        "
            current += piece
        if current.strip():
            lines.append(current.rstrip())
        lines.append("    ],")
        lines.append("")
    lines.append("}")
    return "\n".join(lines)


# ── Routes: static/page ──────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


# ── Routes: status ───────────────────────────────────────────────────────────

@app.route("/api/env-status")
def env_status():
    values = dotenv_values(str(ENV_FILE)) if ENV_FILE.exists() else {}
    return jsonify({
        "env_file_exists": ENV_FILE.exists(),
        "has_token": bool(values.get("PIXIV_REFRESH_TOKEN")),
        "has_user_id": bool(values.get("PIXIV_USER_ID")),
        "user_id": values.get("PIXIV_USER_ID") or None,
    })


@app.route("/api/cache-status")
def cache_status():
    result = {}
    for name, path in CACHE_FILES.items():
        info = {"exists": path.exists()}
        if path.exists():
            stat = path.stat()
            info["size"] = stat.st_size
            info["mtime"] = stat.st_mtime
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    info["count"] = len(data)
                elif name == "tag_frequencies" and isinstance(data, dict):
                    info["count"] = len(data.get("tag_frequencies", {}))
                elif name == "checkpoint" and isinstance(data, dict):
                    info["count"] = len(set(data.get("written_ids", [])) | set(data.get("verified_ids", [])))
            except Exception:
                pass
        result[name] = info
    return jsonify(result)


@app.route("/api/tag-frequencies")
def tag_frequencies():
    path = CACHE_FILES["tag_frequencies"]
    if not path.exists():
        return jsonify({"tags": []})
    with open(path, encoding="utf-8") as f:
        data = json.load(f).get("tag_frequencies", {})
    tags = sorted(data.items(), key=lambda kv: kv[1], reverse=True)
    return jsonify({"tags": [{"tag": t, "count": c} for t, c in tags]})


# ── Routes: rules ─────────────────────────────────────────────────────────────

@app.route("/api/rules", methods=["GET"])
def get_rules():
    config, error = _load_config_module()
    if error:
        return jsonify({"error": error}), 500
    return jsonify({
        "rules": config.CATEGORY_RULES,
        "restrict": config.RESTRICT,
        "harvest_sleep": config.HARVEST_SLEEP,
        "writeback_sleep": config.WRITEBACK_SLEEP,
        "nsfw_tag": config.NSFW_TAG,
    })


@app.route("/api/rules", methods=["POST"])
def save_rules():
    body = request.get_json(force=True)
    rules = body.get("rules")

    if not isinstance(rules, dict) or not rules:
        return jsonify({"error": "rules must be a non-empty object"}), 400
    for category, tags in rules.items():
        if not isinstance(category, str) or not category.strip():
            return jsonify({"error": "category names must be non-empty strings"}), 400
        if not isinstance(tags, list) or not all(isinstance(t, str) and t.strip() for t in tags):
            return jsonify({"error": f"tags for '{category}' must be a list of non-empty strings"}), 400

    text = CONFIG_FILE.read_text(encoding="utf-8")
    try:
        start, end = _find_rules_block(text)
    except ValueError as e:
        return jsonify({"error": str(e)}), 500

    new_block = _format_rules_block(rules)
    new_text = text[:start] + new_block + text[end + 1:]

    # keep a single-slot backup before overwriting
    (ROOT / "config.py.bak").write_text(text, encoding="utf-8")
    CONFIG_FILE.write_text(new_text, encoding="utf-8")

    return jsonify({"ok": True})


# ── Routes: pipeline runner ───────────────────────────────────────────────────

@app.route("/api/run/status")
def run_status():
    with _lock:
        return jsonify({
            "running": _state["running"],
            "step": _state["step"],
            "returncode": _state["returncode"],
            "seq": _state["seq"],
            "log_len": len(_state["log"]),
        })


@app.route("/api/run/log")
def run_log():
    since = int(request.args.get("since", 0))
    with _lock:
        lines = _state["log"][since:]
        seq = _state["seq"]
    return jsonify({"lines": lines, "next": since + len(lines), "seq": seq})


@app.route("/api/run/<step>", methods=["POST"])
def run_step(step):
    if step not in STEPS:
        return jsonify({"error": f"unknown step '{step}'"}), 400

    with _lock:
        if _state["running"]:
            return jsonify({"error": "a step is already running"}), 409
        _state["running"] = True
        _state["step"] = step
        _state["returncode"] = None
        _state["log"] = []
        _state["seq"] += 1

    args = request.get_json(silent=True) or {}
    argv = []

    if step == "harvest":
        mode = args.get("mode", "public")
        if mode == "private":
            argv.append("--private")
        elif mode == "both":
            argv.append("--both")
    elif step == "analyse":
        argv += ["--top", str(int(args.get("top", 100)))]
        if args.get("artist"):
            argv.append("--artist")
    elif step == "categorise":
        argv += ["--preview", str(int(args.get("preview", 0)))]
    elif step == "writeback":
        if args.get("dry_run", True):
            argv.append("--dry-run")
        if args.get("scan"):
            argv.append("--scan")
        if args.get("reset"):
            argv.append("--reset")
        limit = int(args.get("limit", 0))
        if limit > 0:
            argv += ["--limit", str(limit)]
    elif step == "verify":
        argv += ["--sample", str(int(args.get("sample", 10)))]

    thread = threading.Thread(target=_run_step, args=(step, argv), daemon=True)
    thread.start()
    return jsonify({"ok": True})


@app.route("/api/run/stop", methods=["POST"])
def run_stop():
    with _lock:
        proc = _state["proc"]
    if proc and proc.poll() is None:
        proc.terminate()
        return jsonify({"ok": True})
    return jsonify({"error": "nothing running"}), 409


def create_app():
    return app


if __name__ == "__main__":
    app.run(port=5175, debug=True)

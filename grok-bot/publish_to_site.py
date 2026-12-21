#!/usr/bin/env python3
"""Publish sanitized advisor messages to the live house-view site and deploy.

Preferred (routines): pass a JSON file of one or more archive-schema items.

    python3 /workspace/advisor/publish_to_site.py /workspace/advisor/site-items/items.json

The JSON file may be a single item object, a list of items, or {"items": [...]}.

Simple one-item form (flags may be combined with --markdown):

    python3 /workspace/advisor/publish_to_site.py \\
      --type scout --title "Headline" --date 2026-11-26 \\
      --layers 2b --verdict watch --bullet "Fact one. [S]" --bullet "So what." \\
      --counter-view "The other side." --source "Name|https://example.com" \\
      --source-id A-20261126-01

    python3 /workspace/advisor/publish_to_site.py --type scout --title "Headline" \\
      --date 2026-11-26 --markdown /tmp/item.md

Read items from stdin with --stdin (JSON) or --markdown -.

The script sanitizes public wording, fails on a privacy deny-list, dedupes by
id, appends and date-sorts messages, updates meta.coverage from the data,
syncs thesis-preview/public/, deploys the house-view Worker, and verifies
the live archive. It then commits and pushes archive.json to
main. A git push failure does not fail the deploy.

Idempotent: existing ids are skipped. Exit non-zero on failure. The deploy
keeps the Worker script and notes bindings in wrangler.jsonc; it never
rewrites that file. Use --force-deploy to republish the Worker when there
are no new archive items. See also /workspace/advisor/PUBLISH_SITE.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import time
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

DEFAULT_REPO = Path("/workspace/advisor/../house-view-deploy").resolve()
# Prefer the well-known clone path.
if not DEFAULT_REPO.exists():
    DEFAULT_REPO = Path("/workspace/house-view-deploy")

ACCOUNT_ID = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
LIVE_ORIGIN = os.environ.get("HOUSE_VIEW_ORIGIN", "https://house-view.<your-subdomain>.workers.dev")
LIVE_ARCHIVE_URL = f"{LIVE_ORIGIN}/content/archive.json"
BRANCH = os.environ.get("HOUSE_VIEW_BRANCH", "main")
GIT_NAME = os.environ.get("GIT_AUTHOR_NAME", "House View Bot")
GIT_EMAIL = os.environ.get("GIT_AUTHOR_EMAIL", "bot@example.com")
TIMEZONE_NAME = "Europe/Paris"
PARIS = dt.timezone(dt.timedelta(hours=1))  # CET; CEST is +2, handled below

PUBLIC_TYPES = {"brief", "scout", "alert", "evening", "thinkers", "thesis-change"}
PUBLIC_VERDICTS = {"strengthens", "weakens", "watch", "neutral"}
TYPE_SORT = {
    "brief": 0,
    "thesis-change": 1,
    "thinkers": 2,
    "scout": 3,
    "alert": 4,
    "evening": 5,
}
DATE_ONLY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SENT_AT = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?(?:Z|[+-]\d{2}:\d{2})$"
)
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)+$")
LAYER_RE = re.compile(r"^[1-5][a-d]?$")

# Same deny-list as thesis-preview v2 check.py, plus explicit personal phrases.
BANNED = [
    re.compile(r"RISK_PROFILE"),
    re.compile(r"Revolut", re.I),
    re.compile(r"accumulate bias", re.I),
    re.compile(r"core wealth", re.I),
    re.compile(r"AKIA[0-9A-Z]{8,}"),
    re.compile(r"ghp_[A-Za-z0-9]{10,}"),
    re.compile(r"sk-[A-Za-z0-9]{10,}"),
    re.compile(r"-----BEGIN"),
    re.compile(r"\bpassword\b", re.I),
    re.compile(r"\$\d"),
    re.compile(r"\b\d+(?:\.\d+)?\s*(?:shares|bps|MW|GW)\b", re.I),
    re.compile(r"portfolio weight", re.I),
    re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I),
    re.compile(r"€"),
    re.compile(r"\bact now\b", re.I),
    re.compile(r"\bdip-add\b", re.I),
    re.compile(r"\bbought\b", re.I),
    re.compile(r"\bP&L\b", re.I),
    re.compile(r"\byou hold\b", re.I),
    re.compile(r"\byour position\b", re.I),
    re.compile(r"\bkill line\b", re.I),
]
EXTRA = [
    re.compile(r"\bholdings?\b", re.I),
    re.compile(r"\bweights?\b", re.I),
    re.compile(r"\byour\b", re.I),
    re.compile(r"\bposition\b", re.I),
]
OK_PHRASE = "not holdings, allocations, or recommendations"

# Personal lines are dropped, not rewritten into softer ownership language.
PERSONAL_LINE = re.compile(
    r"("
    r"\byou hold\b|"
    r"\byour position\b|"
    r"\byou hold no\b|"
    r"\bdip-add\b|"
    r"\bkill line\b|"
    r"\byour \$|"
    r"\bP&L\b"
    r")",
    re.I,
)

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


class PublishError(Exception):
    pass


def log(msg: str) -> None:
    print(msg, file=sys.stderr if False else sys.stdout, flush=True)


def die(msg: str, code: int = 1) -> None:
    print(f"error: {msg}", file=sys.stderr, flush=True)
    raise SystemExit(code)


def paris_now() -> dt.datetime:
    # Europe/Paris: CET (+01) or CEST (+02). Use zoneinfo when available.
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo(TIMEZONE_NAME))
    except Exception:
        return dt.datetime.now(PARIS)


def format_coverage_range(start: str, end: str, short: bool = False) -> str:
    def parse(iso: str):
        m = DATE_ONLY.match(iso or "")
        if not m:
            return None
        y, mo, d = (int(p) for p in iso.split("-"))
        return y, mo, d

    a = parse(start)
    b = parse(end) or a
    if not a:
        return ""
    sy, smo, sd = a
    ey, emo, ed = b
    sm, em = MONTHS[smo - 1], MONTHS[emo - 1]
    if (sy, smo, sd) == (ey, emo, ed):
        return f"{sd} {sm}" if short else f"{sd} {sm} {sy}"
    if sy == ey and smo == emo:
        rng = f"{sd}–{ed} {sm}"
        return rng if short else f"{rng} {sy}"
    if sy == ey:
        rng = f"{sd} {sm}–{ed} {em}"
        return rng if short else f"{rng} {sy}"
    return f"{sd} {sm} {sy}–{ed} {em} {ey}"


def slugify(text: str, max_words: int = 4) -> str:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    stop = {"the", "a", "an", "of", "and", "or", "to", "for", "in", "on", "is"}
    words = [w for w in words if w not in stop][:max_words]
    return "-".join(words) or "item"


# --- sanitizer -----------------------------------------------------------

_MW_GW = re.compile(r"\b(\d+(?:\.\d+)?)\s*(MW|GW)\b", re.I)
_DOLLAR = re.compile(
    r"\$(\d+(?:\.\d+)?)(\s*(trillion|billion|million|thousand)|[TBMK])?\b",
    re.I,
)
_KYC = re.compile(r"know-your-customer", re.I)


def _spell_dollar(match: re.Match) -> str:
    num = match.group(1)
    suffix = (match.group(2) or "").strip()
    mapping = {
        "T": "trillion dollars",
        "B": "billion dollars",
        "M": "million dollars",
        "K": "thousand dollars",
        "trillion": "trillion dollars",
        "billion": "billion dollars",
        "million": "million dollars",
        "thousand": "thousand dollars",
    }
    if suffix:
        key = suffix if suffix.lower() in mapping else suffix.upper()
        # T/B/M/K vs word
        if suffix.lower() in mapping:
            spoken = mapping[suffix.lower()]
        elif suffix.upper() in mapping:
            spoken = mapping[suffix.upper()]
        else:
            spoken = "dollars"
        return f"{num} {spoken}"
    return f"{num} dollars"


def sanitize_text(text: str) -> tuple[str, list[str]]:
    """Return (cleaned, notes). Drops personal-finance lines/clauses."""
    notes: list[str] = []
    if not text:
        return text, notes
    original = text
    text = _KYC.sub("customer-screening", text)
    if text != original and "customer-screening" in text:
        notes.append("rephrased know-your-customer to customer-screening")

    def mw_gw(m: re.Match) -> str:
        unit = "megawatts" if m.group(2).upper() == "MW" else "gigawatts"
        notes.append(f"spelled out {m.group(1)} {m.group(2).upper()} as {unit}")
        return f"{m.group(1)} {unit}"

    text = _MW_GW.sub(mw_gw, text)

    def dollar(m: re.Match) -> str:
        spoken = _spell_dollar(m)
        notes.append(f"removed dollar sign: {m.group(0)} -> {spoken}")
        return spoken

    text = _DOLLAR.sub(dollar, text)
    return text, notes


def sanitize_item(item: dict) -> tuple[dict, list[str]]:
    notes: list[str] = []
    out = json.loads(json.dumps(item))  # deep copy

    def clean_string(value: str, field: str) -> str:
        # Drop a whole string if it is a personal-finance line.
        if PERSONAL_LINE.search(value):
            notes.append(f"dropped personal wording in {field}")
            return ""
        cleaned, extra = sanitize_text(value)
        notes.extend(f"{field}: {n}" for n in extra)
        return cleaned

    for key in ("title", "counterView", "provenance"):
        if isinstance(out.get(key), str):
            cleaned = clean_string(out[key], key)
            if not cleaned and key in ("title", "counterView", "provenance"):
                raise PublishError(
                    f"{out.get('id', '?')}: {key} became empty after sanitizing"
                )
            out[key] = cleaned

    bullets = []
    for i, b in enumerate(out.get("bullets") or []):
        if not isinstance(b, str):
            continue
        cleaned = clean_string(b, f"bullets[{i}]")
        if cleaned.strip():
            bullets.append(cleaned.strip())
        else:
            notes.append(f"removed bullets[{i}] after sanitizing")
    out["bullets"] = bullets

    # layers / source names
    for src in out.get("sources") or []:
        if isinstance(src, dict) and isinstance(src.get("name"), str):
            src["name"], extra = sanitize_text(src["name"])
            notes.extend(extra)
    return out, notes


def privacy_scan(text: str) -> list[str]:
    errors = []
    for pat in BANNED:
        for m in pat.finditer(text):
            snippet = text[max(0, m.start() - 40) : m.end() + 40].replace("\n", " ")
            errors.append(f"{pat.pattern}: {snippet}")
    for pat in EXTRA:
        for m in pat.finditer(text):
            window = text[max(0, m.start() - 80) : m.end() + 80]
            if OK_PHRASE in window:
                continue
            snippet = window.replace("\n", " ")
            errors.append(f"{pat.pattern}: {snippet}")
    return errors


# --- item loading / validation ------------------------------------------

def load_json_items(raw: Any) -> list[dict]:
    if raw is None:
        return []
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        if "items" in raw and isinstance(raw["items"], list):
            return raw["items"]
        if "messages" in raw and isinstance(raw["messages"], list):
            return raw["messages"]
        return [raw]
    raise PublishError("JSON must be an item, a list, or an object with items")


def parse_markdown_item(markdown: str, base: dict) -> dict:
    item = dict(base)
    bullets = list(item.get("bullets") or [])
    sources = list(item.get("sources") or [])
    counter = item.get("counterView")
    title = item.get("title")
    for raw_line in markdown.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        lower = line.lower()
        if lower.startswith("counter-view:") or lower.startswith("counter view:"):
            counter = line.split(":", 1)[1].strip()
            continue
        if lower.startswith("#"):
            if not title:
                title = line.lstrip("#").strip()
            continue
        if lower.startswith("source:") or lower.startswith("sources:"):
            rest = line.split(":", 1)[1].strip()
            if rest:
                sources.extend(parse_source(part) for part in re.split(r"\s+[·•;]\s+|\s+\|\s+", rest) if part.strip())
            continue
        if line.startswith(("- ", "* ")):
            bullets.append(line[2:].strip())
            continue
    if title:
        item["title"] = title
    if bullets:
        item["bullets"] = bullets
    if counter:
        item["counterView"] = counter
    if sources:
        item["sources"] = [s for s in sources if s]
    return item


def parse_source(spec: str) -> dict | None:
    spec = (spec or "").strip()
    if not spec:
        return None
    if "|" in spec:
        name, url = spec.split("|", 1)
        return {"name": name.strip(), "url": url.strip()}
    if spec.startswith("http://") or spec.startswith("https://"):
        host = re.sub(r"^https?://(www\.)?", "", spec).split("/")[0]
        return {"name": host, "url": spec}
    return {"name": spec, "url": ""}


def normalize_item(raw: dict) -> dict:
    if not isinstance(raw, dict):
        raise PublishError("each item must be an object")
    item_type = (raw.get("type") or "").strip()
    if item_type not in PUBLIC_TYPES:
        raise PublishError(f"invalid type {item_type!r}; expected one of {sorted(PUBLIC_TYPES)}")
    date = (raw.get("date") or "").strip()
    if not DATE_ONLY.match(date):
        raise PublishError(f"invalid date {date!r}; expected YYYY-MM-DD")
    title = (raw.get("title") or "").strip()
    if not title:
        raise PublishError("title is required")
    item_id = (raw.get("id") or "").strip()
    if not item_id:
        item_id = f"{item_type}-{date}-{slugify(title)}"
    if not ID_RE.match(item_id):
        raise PublishError(f"invalid id {item_id!r}")
    layers = raw.get("layers") or []
    if isinstance(layers, str):
        layers = [part.strip() for part in re.split(r"[,\s]+", layers) if part.strip()]
    if not isinstance(layers, list) or not layers:
        raise PublishError(f"{item_id}: layers is required")
    layers = [str(x).strip() for x in layers]
    for layer in layers:
        if not LAYER_RE.match(layer):
            raise PublishError(f"{item_id}: invalid layer {layer!r}")
    primary = (raw.get("primaryLayer") or layers[0]).strip()
    if primary not in layers:
        layers = [primary] + layers
    verdict = (raw.get("verdict") or "").strip()
    if verdict not in PUBLIC_VERDICTS:
        raise PublishError(f"{item_id}: invalid verdict {verdict!r}")
    bullets = raw.get("bullets") or []
    if not isinstance(bullets, list) or not bullets:
        raise PublishError(f"{item_id}: at least one bullet is required")
    bullets = [b.strip() for b in bullets if isinstance(b, str) and b.strip()]
    if not (1 <= len(bullets) <= 8):
        raise PublishError(f"{item_id}: expected 1–8 bullets, got {len(bullets)}")
    counter = (raw.get("counterView") or "").strip()
    if not counter:
        raise PublishError(f"{item_id}: counterView is required")
    sources = raw.get("sources") or []
    if not isinstance(sources, list):
        raise PublishError(f"{item_id}: sources must be a list")
    norm_sources = []
    for src in sources:
        if not isinstance(src, dict):
            raise PublishError(f"{item_id}: each source must be {{name, url}}")
        name = str(src.get("name") or "").strip()
        url = str(src.get("url") or "").strip()
        if not name or not url:
            raise PublishError(f"{item_id}: source name and url are required")
        norm_sources.append({"name": name, "url": url})
    sent_at = raw.get("sentAt", None if item_type == "scout" else raw.get("sentAt"))
    if item_type == "scout":
        # Clock times were not recorded for scouts; never invent one.
        if raw.get("sentAt") not in (None, ""):
            # Allow an explicit timestamp if the caller recorded one, but default is null.
            if not (isinstance(raw.get("sentAt"), str) and SENT_AT.match(raw["sentAt"])):
                raise PublishError(f"{item_id}: scout sentAt must be null or a zoned ISO timestamp")
            sent_at = raw["sentAt"]
        else:
            sent_at = None
    else:
        if sent_at is None:
            raise PublishError(f"{item_id}: sentAt is required for type {item_type}")
        if not (isinstance(sent_at, str) and SENT_AT.match(sent_at)):
            raise PublishError(f"{item_id}: sentAt must be a zoned ISO timestamp")

    provenance = (raw.get("provenance") or "").strip()
    source_id = raw.get("sourceId")
    if source_id is not None:
        source_id = str(source_id).strip() or None
    if not provenance:
        if source_id:
            provenance = f"alpha-log.json {source_id}."
        else:
            provenance = "Advisor message as sent."
        if sent_at is None:
            provenance = provenance.rstrip(".") + ". Clock time was not recorded, so sentAt is null."

    timezone = (raw.get("timezone") or TIMEZONE_NAME).strip()
    item = {
        "id": item_id,
        "date": date,
        "sentAt": sent_at,
        "timezone": timezone,
        "type": item_type,
        "title": title,
        "layers": layers,
        "primaryLayer": primary,
        "verdict": verdict,
        "bullets": bullets,
        "counterView": counter,
        "sources": norm_sources,
        "provenance": provenance,
    }
    if source_id:
        # Keep sourceId next to id, matching existing archive order.
        item = {"id": item_id, "sourceId": source_id, **{k: v for k, v in item.items() if k != "id"}}
        item["id"] = item_id
        # rebuild in field order
        item = {
            "id": item_id,
            "sourceId": source_id,
            "date": date,
            "sentAt": sent_at,
            "timezone": timezone,
            "type": item_type,
            "title": title,
            "layers": layers,
            "primaryLayer": primary,
            "verdict": verdict,
            "bullets": bullets,
            "counterView": counter,
            "sources": norm_sources,
            "provenance": provenance,
        }
    return item


def items_equal(a: dict, b: dict) -> bool:
    def drop(obj):
        return {k: v for k, v in obj.items() if k != "provenance"}
    return drop(a) == drop(b)


# --- archive update ------------------------------------------------------

def sort_messages(messages: list[dict]) -> list[dict]:
    return sorted(
        messages,
        key=lambda m: (m.get("date") or "", TYPE_SORT.get(m.get("type"), 9), m.get("id") or ""),
    )


def refresh_meta(archive: dict) -> None:
    messages = archive["messages"]
    dates = [m["date"] for m in messages if DATE_ONLY.match(m.get("date") or "")]
    if not dates:
        raise PublishError("archive has no dated messages")
    start, end = min(dates), max(dates)
    counts = dict(Counter(m["type"] for m in messages))
    now = paris_now().replace(microsecond=0).isoformat()
    meta = archive.setdefault("meta", {})
    coverage = meta.setdefault("coverage", {})
    coverage["from"] = start
    coverage["to"] = end
    coverage["label"] = f"{format_coverage_range(start, end)}, Europe/Paris"
    coverage.setdefault(
        "note",
        "Sanitized public copy of messages that were actually sent in this window. "
        "It is not the complete historical archive. Silent off-day briefs and silent "
        "evening checks are omitted. Scout items have a date but no recorded clock "
        "time, so sentAt is null and is not invented.",
    )
    # Keep the existing note, but drop a stale hardcoded week if present.
    note = coverage.get("note") or ""
    note = re.sub(r"in this week", "in this window", note)
    coverage["note"] = note
    meta["timezone"] = TIMEZONE_NAME
    meta["generatedAt"] = now
    meta["counts"] = counts
    meta["messageCount"] = len(messages)


def apply_items(archive: dict, incoming: list[dict], replace: bool) -> dict:
    existing = {m["id"]: i for i, m in enumerate(archive["messages"])}
    added, skipped, replaced = [], [], []
    for item in incoming:
        item_id = item["id"]
        if item_id in existing:
            current = archive["messages"][existing[item_id]]
            if items_equal(current, item) or (current == item):
                skipped.append(item_id)
                continue
            if not replace:
                raise PublishError(
                    f"id {item_id} already exists with different content; pass --replace to overwrite"
                )
            archive["messages"][existing[item_id]] = item
            replaced.append(item_id)
        else:
            archive["messages"].append(item)
            existing[item_id] = len(archive["messages"]) - 1
            added.append(item_id)
    archive["messages"] = sort_messages(archive["messages"])
    refresh_meta(archive)
    return {"added": added, "skipped": skipped, "replaced": replaced}


# --- filesystem / deploy / git ------------------------------------------

def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name, dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            if not text.endswith("\n"):
                fh.write("\n")
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def sync_public(preview: Path) -> None:
    public = preview / "public"
    public.mkdir(parents=True, exist_ok=True)
    shutil.copy2(preview / "index.html", public / "index.html")
    for folder in ("css", "js"):
        src, dst = preview / folder, public / folder
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
    content_dst = public / "content"
    content_dst.mkdir(exist_ok=True)
    shutil.copy2(preview / "content" / "archive.json", content_dst / "archive.json")


def run_cmd(argv: list[str], cwd: Path, env: dict | None = None, timeout: int = 180) -> subprocess.CompletedProcess:
    return subprocess.run(
        argv,
        cwd=str(cwd),
        env=env,
        text=True,
        capture_output=True,
        timeout=timeout,
        check=False,
    )


def load_wrangler_jsonc(preview: Path) -> dict:
    path = preview / "wrangler.jsonc"
    if not path.exists():
        raise PublishError(f"missing wrangler config: {path}")
    raw = path.read_text(encoding="utf-8")
    stripped = re.sub(r"//.*?$", "", raw, flags=re.M)
    try:
        return json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise PublishError(f"wrangler.jsonc is not valid JSONC: {exc}") from exc


def assert_wrangler_bindings(preview: Path) -> dict:
    """Refuse to deploy a config that would drop the notes Worker or its store."""
    cfg = load_wrangler_jsonc(preview)
    main = cfg.get("main")
    if not main:
        raise PublishError("wrangler.jsonc is missing main; refusing to drop the notes Worker")
    if not (preview / main).exists():
        raise PublishError(f"wrangler.jsonc main file is missing: {main}")
    assets = cfg.get("assets") or {}
    first = assets.get("run_worker_first") or []
    if "/api/*" not in first and first is not True:
        raise PublishError("wrangler.jsonc must set assets.run_worker_first to include /api/*")
    kv = cfg.get("kv_namespaces") or []
    d1 = cfg.get("d1_databases") or []
    if not kv and not d1:
        raise PublishError("wrangler.jsonc is missing notes KV or D1 bindings; refusing to drop them")
    return cfg


def wrangler_env() -> dict:
    token = os.environ.get("CLOUDFLARE_DEPLOY_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN")
    env = os.environ.copy()
    env["CLOUDFLARE_ACCOUNT_ID"] = ACCOUNT_ID
    if token:
        env["CLOUDFLARE_API_TOKEN"] = token
        return env
    # After a box refresh the deploy token may not be in the process
    # environment. Use the existing wrangler login instead of failing.
    env.pop("CLOUDFLARE_API_TOKEN", None)
    log("CLOUDFLARE_DEPLOY_TOKEN is unset; using existing wrangler login")
    return env


def check_deploy_plan(preview: Path) -> str:
    """Dry-run wrangler deploy and confirm the Worker plus notes binding remain."""
    cfg = assert_wrangler_bindings(preview)
    env = wrangler_env()
    proc = run_cmd(
        ["npx", "--yes", "wrangler", "deploy", "--dry-run"],
        cwd=preview,
        env=env,
        timeout=180,
    )
    token = env.get("CLOUDFLARE_API_TOKEN") or ""
    out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).replace(token, "[redacted]")
    if proc.returncode != 0:
        raise PublishError("wrangler deploy --dry-run failed")
    if re.search(r"Binding|env\.", out) and not re.search(r"\bNOTES\b|D1 Database", out):
        raise PublishError("wrangler dry-run did not mention the notes binding")
    return f"bindings ok ({cfg.get('main')})"


def deploy(preview: Path) -> str:
    assert_wrangler_bindings(preview)
    env = wrangler_env()
    token = env.get("CLOUDFLARE_API_TOKEN") or ""
    # Never log token values. Use the env, not a command-line flag.
    proc = run_cmd(
        ["npx", "--yes", "wrangler", "deploy"],
        cwd=preview,
        env=env,
        timeout=300,
    )
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    # Redact just in case wrangler echoed an env binding we don't expect.
    out = out.replace(token, "[redacted]")
    if proc.returncode != 0:
        raise PublishError(f"wrangler deploy failed (exit {proc.returncode})")
    version = parse_version_id(out)
    return version or "unknown"


def parse_version_id(text: str) -> str | None:
    patterns = [
        r"Current Version ID:\s*([0-9a-f-]{8,})",
        r"Version ID:\s*([0-9a-f-]{8,})",
        r"version:\s*([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})",
        r"Deployment ID:\s*([0-9a-f-]{8,})",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.I)
        if m:
            return m.group(1)
    # wrangler v4 sometimes prints a workers.dev URL and an id nearby
    m = re.search(r"\b([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\b", text)
    return m.group(1) if m else None


def fetch_live_archive(url: str = LIVE_ARCHIVE_URL) -> dict:
    """Fetch the live archive. workers.dev blocks the default Python UA."""
    headers = {
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
        "User-Agent": "Mozilla/5.0 (compatible; HouseViewPublish/1.0)",
        "Accept": "application/json,text/plain,*/*",
    }
    bust = url + ("&" if "?" in url else "?") + "t=" + str(int(time.time() * 1000))
    try:
        req = urllib.request.Request(bust, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read()
        return json.loads(body.decode("utf-8"))
    except Exception as urllib_err:
        # curl often succeeds when urllib is blocked.
        proc = subprocess.run(
            [
                "curl", "-sS", "-f", "-A", headers["User-Agent"],
                "-H", "Cache-Control: no-cache",
                "-H", "Accept: application/json,text/plain,*/*",
                bust,
            ],
            text=True,
            capture_output=True,
            timeout=30,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout:
            return json.loads(proc.stdout)
        raise urllib_err


def git_env() -> dict:
    env = os.environ.copy()
    # Prefer the working gh binary; some clones still point the helper at /usr/bin/gh.
    gh = "/usr/local/bin/gh" if Path("/usr/local/bin/gh").exists() else "gh"
    env.setdefault("GIT_CONFIG_COUNT", "2")
    env.setdefault("GIT_CONFIG_KEY_0", "credential.https://github.com.helper")
    env.setdefault("GIT_CONFIG_VALUE_0", f"!{gh} auth git-credential")
    env.setdefault("GIT_CONFIG_KEY_1", "credential.https://gist.github.com.helper")
    env.setdefault("GIT_CONFIG_VALUE_1", f"!{gh} auth git-credential")
    return env


def git_commit_and_push(repo: Path, paths: list[Path]) -> str:
    """Commit listed paths and push. Returns a status string. Push errors are warnings."""
    env = git_env()
    rels = []
    for path in paths:
        try:
            rels.append(str(path.resolve().relative_to(repo.resolve())))
        except ValueError:
            rels.append(str(path))
    # Ensure identity (local to this repo).
    run_cmd(["git", "config", "user.name", GIT_NAME], cwd=repo, env=env)
    run_cmd(["git", "config", "user.email", GIT_EMAIL], cwd=repo, env=env)
    status = run_cmd(["git", "status", "--porcelain", "--"] + rels, cwd=repo, env=env)
    if not (status.stdout or "").strip():
        return "git: nothing to commit"
    add = run_cmd(["git", "add", "--"] + rels, cwd=repo, env=env)
    if add.returncode != 0:
        return f"git add failed: {(add.stderr or add.stdout).strip()}"
    msg = "Publish house-view archive updates"
    # Use a slightly more specific message if only archive.json changed.
    if rels == ["thesis-preview/content/archive.json"] or all(p.endswith("archive.json") for p in rels):
        msg = "Add new sanitized items to the house-view archive"
    commit = run_cmd(["git", "commit", "-m", msg, "--"] + rels, cwd=repo, env=env)
    if commit.returncode != 0:
        err = (commit.stderr or commit.stdout).strip()
        if "nothing to commit" in err.lower():
            return "git: nothing to commit"
        return f"git commit failed: {err}"
    push = run_cmd(["git", "push", "origin", f"HEAD:{BRANCH}"], cwd=repo, env=env, timeout=120)
    if push.returncode != 0:
        err = (push.stderr or push.stdout).strip()
        return f"git push failed (deploy already succeeded): {err}"
    return f"git: committed and pushed to {BRANCH}"


# --- CLI ----------------------------------------------------------------

def build_item_from_args(args: argparse.Namespace, markdown: str | None) -> dict:
    layers = []
    for value in args.layers or []:
        layers.extend(part.strip() for part in re.split(r"[,\s]+", value) if part.strip())
    sources = [parse_source(s) for s in (args.source or [])]
    sources = [s for s in sources if s]
    base = {
        "id": args.id,
        "sourceId": args.source_id,
        "date": args.date,
        "sentAt": args.sent_at if args.sent_at is not None else (None if args.type == "scout" else args.sent_at),
        "timezone": args.timezone or TIMEZONE_NAME,
        "type": args.type,
        "title": args.title,
        "layers": layers,
        "primaryLayer": args.primary_layer,
        "verdict": args.verdict,
        "bullets": list(args.bullet or []),
        "counterView": args.counter_view,
        "sources": sources,
        "provenance": args.provenance,
    }
    # Drop empty optional fields so normalize can fill defaults / error clearly.
    base = {k: v for k, v in base.items() if v not in (None, "", [], {})}
    if "sentAt" not in base and args.type == "scout":
        base["sentAt"] = None
    if markdown:
        base = parse_markdown_item(markdown, base)
    return base


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Sanitize, append, deploy, and verify house-view archive items."
    )
    p.add_argument("items_file", nargs="?", help="JSON file: one item, a list, or {items: [...]}")
    p.add_argument("--stdin", action="store_true", help="Read JSON items from stdin")
    p.add_argument("--type", choices=sorted(PUBLIC_TYPES))
    p.add_argument("--title")
    p.add_argument("--id")
    p.add_argument("--date", help="YYYY-MM-DD in Europe/Paris")
    p.add_argument("--layers", action="append", help="Layer or sublayer id; repeat or comma-separate")
    p.add_argument("--primary-layer")
    p.add_argument("--verdict", choices=sorted(PUBLIC_VERDICTS))
    p.add_argument("--bullet", action="append", dest="bullet")
    p.add_argument("--counter-view")
    p.add_argument("--source", action="append", help="Name|https://url")
    p.add_argument("--source-id", help="Internal log id, e.g. A-20261126-01")
    p.add_argument("--markdown", help="Markdown file, or - for stdin, used with --type/--title")
    p.add_argument("--provenance")
    p.add_argument("--timezone", default=TIMEZONE_NAME)
    p.add_argument("--sent-at", help="Zoned ISO timestamp; scouts default to null")
    p.add_argument("--repo", default=str(DEFAULT_REPO), help="Path to trading-lab-briefs / house-view clone")
    p.add_argument("--replace", action="store_true", help="Overwrite an existing id if content differs")
    p.add_argument("--dry-run", action="store_true", help="Validate and print the plan; do not write or deploy")
    p.add_argument("--skip-deploy", action="store_true")
    p.add_argument("--skip-git", action="store_true")
    p.add_argument("--force-deploy", action="store_true", help="Deploy even when there are no new archive items")
    return p.parse_args(argv)


def collect_incoming(args: argparse.Namespace) -> list[dict]:
    incoming: list[dict] = []
    markdown = None
    if args.markdown:
        if args.markdown == "-":
            markdown = sys.stdin.read()
        else:
            markdown = Path(args.markdown).read_text(encoding="utf-8")

    if args.items_file and args.stdin:
        raise PublishError("pass either a JSON file or --stdin, not both")
    if args.items_file:
        raw = json.loads(Path(args.items_file).read_text(encoding="utf-8"))
        incoming.extend(load_json_items(raw))
    elif args.stdin:
        raw = json.loads(sys.stdin.read())
        incoming.extend(load_json_items(raw))

    if args.type or args.title or markdown:
        if not args.type or not (args.title or markdown):
            raise PublishError("simple form requires --type and --title (or --markdown with a heading)")
        incoming.append(build_item_from_args(args, markdown))

    if not incoming and not getattr(args, "force_deploy", False):
        raise PublishError("no items provided; pass a JSON file, --stdin, or --type/--title")
    return incoming


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    repo = Path(args.repo).resolve()
    preview = repo / "thesis-preview"
    archive_path = preview / "content" / "archive.json"
    if not archive_path.exists():
        die(f"archive not found: {archive_path}")

    try:
        assert_wrangler_bindings(preview)
        raw_items = collect_incoming(args)
        prepared = []
        all_notes = []
        for raw in raw_items:
            item, notes = sanitize_item(raw)
            all_notes.extend(f"{item.get('id', raw.get('id', '?'))}: {n}" if not n.startswith(str(item.get("id", ""))) else n for n in notes)
            # sanitize_item notes already include field names; prefix id
            prepared.append(normalize_item(item))
    except (PublishError, json.JSONDecodeError, OSError, ValueError) as exc:
        die(str(exc))

    # Privacy scan on the incoming items first (fail fast).
    incoming_blob = json.dumps(prepared, ensure_ascii=False, indent=2)
    leaks = privacy_scan(incoming_blob)
    if leaks:
        die("privacy check failed on incoming items:\n  " + "\n  ".join(leaks))

    archive = json.loads(archive_path.read_text(encoding="utf-8"))
    try:
        result = apply_items(archive, prepared, replace=args.replace)
    except PublishError as exc:
        die(str(exc))

    # Full-archive privacy scan (same deny-list as v2 content check).
    planned = json.dumps(archive, ensure_ascii=False, indent=2) + "\n"
    leaks = privacy_scan(planned)
    if leaks:
        die("privacy check failed on updated archive:\n  " + "\n  ".join(leaks))

    wanted_ids = [item["id"] for item in prepared]
    if args.dry_run:
        bindings = "unchecked"
        try:
            bindings = check_deploy_plan(preview)
        except PublishError as exc:
            die(str(exc))
        log(
            "dry-run: "
            + json.dumps(
                {
                    "ids": wanted_ids,
                    "added": result["added"],
                    "skipped": result["skipped"],
                    "replaced": result["replaced"],
                    "messageCount": archive["meta"]["messageCount"],
                    "coverage": archive["meta"]["coverage"]["label"],
                    "sanitize": all_notes,
                    "bindings": bindings,
                    "forceDeploy": bool(args.force_deploy),
                },
                ensure_ascii=False,
            )
        )
        return 0

    if not result["added"] and not result["replaced"]:
        # Idempotent no-op. Still verify the ids are live if we can, but do
        # not redeploy unless the live archive is missing them.
        missing_live = []
        try:
            live = fetch_live_archive()
            live_ids = {m.get("id") for m in live.get("messages", [])}
            missing_live = [i for i in wanted_ids if i not in live_ids]
        except Exception as exc:
            missing_live = wanted_ids
            log(f"warning: could not read live archive ({exc}); will deploy")
        if not missing_live and not args.force_deploy:
            bindings = "bindings skipped"
            if not args.skip_deploy:
                bindings = check_deploy_plan(preview)
            git_status = "git skipped"
            if not args.skip_git:
                git_status = git_commit_and_push(repo, [archive_path])
            log(
                "already published: "
                + (", ".join(wanted_ids) if wanted_ids else "no new items")
                + f" | coverage {archive['meta']['coverage']['label']} | {archive['meta']['messageCount']} items"
                + f" | {bindings} | {git_status}"
            )
            return 0
        # Archive on disk has the ids but live does not — fall through to deploy.
        log("ids present in repo archive but missing live; deploying")

    atomic_write(archive_path, planned)
    sync_public(preview)

    version = "skipped"
    if not args.skip_deploy:
        try:
            version = deploy(preview)
        except PublishError as exc:
            die(str(exc))

        live = None
        missing = wanted_ids
        last_err = None
        for attempt in range(5):
            try:
                live = fetch_live_archive()
            except Exception as exc:
                last_err = exc
                log(f"warning: live archive fetch failed ({exc}); retrying")
                time.sleep(2)
                continue
            live_ids = {m.get("id") for m in live.get("messages", [])}
            missing = [i for i in wanted_ids if i not in live_ids]
            if not missing:
                break
            log("warning: live archive still missing " + ", ".join(missing) + "; retrying")
            time.sleep(2)
        if live is None:
            die(f"deployed but failed to fetch live archive: {last_err}")
        if missing:
            die(f"live archive is missing ids: {', '.join(missing)}")
        live_blob = json.dumps(live, ensure_ascii=False)
        live_leaks = privacy_scan(live_blob)
        if live_leaks:
            die("privacy check failed on live archive.json:\n  " + "\n  ".join(live_leaks))
    else:
        live = None

    git_status = "git skipped"
    if not args.skip_git:
        git_status = git_commit_and_push(repo, [archive_path])

    parts = [
        f"published {', '.join(wanted_ids)}",
        f"added {len(result['added'])}",
        f"skipped {len(result['skipped'])}",
        f"replaced {len(result['replaced'])}",
        f"coverage {archive['meta']['coverage']['label']}",
        f"{archive['meta']['messageCount']} items",
        f"version {version}",
        git_status,
    ]
    if all_notes:
        parts.append("sanitized: " + "; ".join(all_notes))
    log(" | ".join(parts))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        die("interrupted")

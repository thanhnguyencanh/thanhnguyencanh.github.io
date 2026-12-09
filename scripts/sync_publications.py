#!/usr/bin/env python3
"""Sync data/publications.json from the PAIRS Lab site (../pairslab.github.io/data/publications.json).

The personal list mirrors the lab list, covering title, authors, venue, status, abstract, links and media.
Add or edit papers on the lab site, never here. Media paths become absolute URLs on pairs-lab.github.io with
a content fingerprint, so a changed figure is refetched. The CV reference numbers kept here (cv_reference)
survive a sync, matched by id or title. Run it, then scripts/build_site.py.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB_ROOT = ROOT.parent / "pairslab.github.io"
LAB_URL = "https://pairs-lab.github.io/"
OUT = ROOT / "data/publications.json"

FIELDS = ["id", "title", "authors", "year", "type", "venue", "status", "topics", "abstract", "image", "video", "poster", "links", "cv_reference"]
LINK_ORDER = ["paper", "arxiv", "code", "website"]


def absolute(path):
    if not path or path.startswith(("http://", "https://")):
        return path
    f = LAB_ROOT / path
    tag = f"?v={hashlib.sha256(f.read_bytes()).hexdigest()[:8]}" if f.is_file() else ""
    return LAB_URL + path + tag


def from_lab(lab, mine):
    p = {k: lab.get(k, "") for k in FIELDS if k != "cv_reference"}
    p["status"] = lab.get("status", "") or ""
    for k in ("image", "video", "poster"):
        p[k] = absolute(lab.get(k, ""))
    p["links"] = {k: lab["links"][k] for k in LINK_ORDER if lab["links"].get(k)}
    ref = (mine or {}).get("cv_reference") or lab.get("cv_reference")
    if ref:
        p["cv_reference"] = ref
    return p


def dump(papers):
    """Two-space JSON with short string arrays on one line, like the hand-written file."""
    def value(v, ind):
        if isinstance(v, list) and all(isinstance(x, str) for x in v):
            return "[" + ", ".join(json.dumps(x, ensure_ascii=False) for x in v) + "]"
        if isinstance(v, dict):
            if not v:
                return "{}"
            pad = " " * (ind + 2)
            return "{\n" + ",\n".join(f"{pad}{json.dumps(k)}: {value(x, ind + 2)}" for k, x in v.items()) + "\n" + " " * ind + "}"
        return json.dumps(v, ensure_ascii=False)
    return "[\n" + ",\n".join("  " + value({k: p[k] for k in FIELDS if k in p}, 2) for p in papers) + "\n]\n"


def main():
    lab = json.loads((LAB_ROOT / "data/publications.json").read_text(encoding="utf-8"))
    mine = json.loads(OUT.read_text(encoding="utf-8"))
    norm = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
    by_id = {p["id"]: p for p in mine}
    by_title = {norm(p["title"]): p for p in mine}
    out = [from_lab(p, by_id.get(p["id"]) or by_title.get(norm(p["title"]))) for p in lab]
    lab_ids, lab_titles = {p["id"] for p in lab}, {norm(p["title"]) for p in lab}
    gone = [p["id"] for p in mine if p["id"] not in lab_ids and norm(p["title"]) not in lab_titles]
    OUT.write_text(dump(out), encoding="utf-8")
    json.loads(OUT.read_text(encoding="utf-8"))
    print(f"{len(out)} papers from the lab list. Removed, not on the lab list: {', '.join(gone) or 'none'}")


if __name__ == "__main__":
    main()

"""Load corpus documents (Markdown with a simple front-matter block)."""
from __future__ import annotations
import json, re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

@dataclass
class Doc:
    slug: str
    meta: dict
    body: str
    path: str = ""
    status: str = "active"          # active | archived | rejected
    errors: list = field(default_factory=list)

def parse(path: Path) -> Doc:
    raw = path.read_text(encoding="utf-8")
    meta, body = {}, raw
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", raw, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        body = m.group(2)
    return Doc(slug=path.stem, meta=meta, body=body, path=str(path))

def load_corpus(folder: str | Path = ROOT / "corpus") -> list[Doc]:
    return [parse(p) for p in sorted(Path(folder).glob("*.md"))]

def load_config(overrides: dict | None = None) -> dict:
    cfg = json.loads((ROOT / "config" / "rag.json").read_text())
    for k, v in (overrides or {}).items():
        if k == "profiles":
            for dt, prof in v.items():
                cfg["profiles"].setdefault(dt, {}).update(prof)
        else:
            cfg[k] = v
    return cfg

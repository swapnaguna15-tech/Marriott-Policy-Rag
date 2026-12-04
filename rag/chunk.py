"""Structure-aware chunking with per-doc_type profiles, contextual headers and parent ids."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from rag.docs import Doc

@dataclass
class Chunk:
    id: str
    parent_id: str
    text: str            # what gets indexed (may include the contextual header)
    raw: str             # the window without header
    parent_text: str     # the full section, handed to the model
    meta: dict = field(default_factory=dict)

def sections(doc: Doc):
    """Yield (num, heading_path, text) for every leaf section (## or ###)."""
    path, cur, buf, out = {}, None, [], []
    def flush():
        if cur and " ".join(buf).strip():
            out.append((cur[0], cur[1], " ".join(buf).strip()))
    for line in doc.body.splitlines():
        h = re.match(r"^(#{1,3}) (.*)", line)
        if h:
            level, title = len(h.group(1)), h.group(2).strip()
            if level >= 2:
                flush(); buf = []
            path = {k: v for k, v in path.items() if k < level}
            path[level] = title
            if level >= 2:
                n = re.match(r"^(\d+(?:\.\d+)*)\s+(.*)", title)
                num = n.group(1) if n else re.sub(r"\W+", "-", title.lower())[:20]
                cur = (num, [path[k] for k in sorted(path) if k >= 2])
        elif line.strip():
            buf.append(line.strip())
    flush()
    return out

def windows(words: list[str], size: int | None, overlap: int):
    if not size or len(words) <= size:
        yield words; return
    step = max(size - overlap, 1)
    for i in range(0, len(words), step):
        yield words[i:i + size]
        if i + size >= len(words):
            break

def chunk(doc: Doc, cfg: dict) -> list[Chunk]:
    p = cfg["profiles"].get(doc.meta["doc_type"], {"child": 60, "overlap": 10})
    out = []
    for num, hpath, text in sections(doc):
        header = f"{doc.meta.get('title','').split(' (')[0]} · {doc.meta['brand']} · {doc.meta['region']} · {' > '.join(hpath)}"
        for i, w in enumerate(windows(text.split(), p.get("child"), p.get("overlap", 0))):
            raw = " ".join(w)
            out.append(Chunk(
                id=f"kb:{doc.slug}#{num}.{i}",
                parent_id=f"kb:{doc.slug}#{num}",
                text=f"{header}\n{raw}" if cfg.get("contextual_header", True) else raw,
                raw=raw, parent_text=text,
                meta={**doc.meta, "slug": doc.slug, "section": num,
                      "section_path": " > ".join(hpath), "status": doc.status}))
    return out

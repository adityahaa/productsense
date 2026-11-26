"""Span-level excerpt validation with explicit match tiers and character offsets.

Design rules (scientific):
* A quoted excerpt is located in a source text at the strictest tier that works:
    exact      - byte-identical substring
    whitespace - identical after collapsing runs of whitespace
    markdown   - identical after also removing markdown decoration (*, _, `, #, >, list markers)
    none       - not locatable; best fuzzy similarity is reported but NEVER counts as a match
* Tiers 'whitespace' and 'markdown' are formatting normalisations, not paraphrase acceptance.
  Callers decide whether to admit them; the tier is always recorded so sensitivity analyses
  can be run with and without them. Literal presence never proves semantic entailment.
* Repeated quotations are distinguished from repeated claims: two items may quote the same
  span legitimately if their claim texts differ.
"""
from __future__ import annotations
import re
from difflib import SequenceMatcher

TIER_ORDER = ("exact", "whitespace", "markdown")
_MD_CHARS = set("*_`#>")


def _normalise(text: str, strip_markdown: bool):
    """Return (normalised_text, index_map) where index_map[i] is the offset in `text`."""
    out, idx = [], []
    prev_space = False
    at_line_start = True
    for i, ch in enumerate(text):
        if strip_markdown:
            if ch in _MD_CHARS:
                continue
            if at_line_start and ch in "-+" :
                continue
        if ch.isspace():
            at_line_start = ch == "\n" or at_line_start
            if prev_space or not out:
                continue
            out.append(" "); idx.append(i); prev_space = True
            continue
        at_line_start = False
        prev_space = False
        mapped = ch.lower() if strip_markdown else ch
        out.append(mapped)
        idx.extend([i] * len(mapped))
    return "".join(out), idx


def locate(excerpt: str, text: str, *, fuzzy_diagnostic: bool = True) -> dict:
    """Locate excerpt in text. Returns {tier, start, end} (offsets in the ORIGINAL text) or tier 'none'."""
    if not excerpt or not excerpt.strip():
        return {"tier": "empty", "start": None, "end": None}
    pos = text.find(excerpt)
    if pos >= 0:
        return {"tier": "exact", "start": pos, "end": pos + len(excerpt)}
    for tier, strip_md in (("whitespace", False), ("markdown", True)):
        ntext, imap = _normalise(text, strip_md)
        nex, _ = _normalise(excerpt.strip(), strip_md)
        nex = nex.strip()
        if not nex:
            continue
        p = ntext.find(nex)
        if p >= 0:
            return {"tier": tier, "start": imap[p], "end": imap[p + len(nex) - 1] + 1}
    result = {"tier": "none", "start": None, "end": None}
    if fuzzy_diagnostic:
        result["best_ratio"] = round(_best_ratio(excerpt, text), 3)
    return result


def _best_ratio(excerpt: str, text: str) -> float:
    """Best fuzzy similarity of the excerpt against any line/sentence of text (diagnostic only)."""
    ex = " ".join(excerpt.lower().split())
    best = 0.0
    for seg in re.split(r"(?<=[.!?])\s+|\n+", text):
        seg = " ".join(seg.lower().split())
        if not seg:
            continue
        best = max(best, SequenceMatcher(None, ex, seg).ratio())
    return best


def locate_in_any(excerpt: str, texts: list[str]) -> dict:
    """Locate in any of several source texts; keep the strictest tier found and which text index."""
    best = None
    for i, t in enumerate(texts):
        r = locate(excerpt, t)
        r["source_index"] = i
        matched = r["tier"] in TIER_ORDER
        best_matched = best is not None and best["tier"] in TIER_ORDER
        if matched:
            if not best_matched or TIER_ORDER.index(r["tier"]) < TIER_ORDER.index(best["tier"]):
                best = r
        elif best is None or (not best_matched and r.get("best_ratio", 0) > best.get("best_ratio", 0)):
            best = r
    return best or {"tier": "empty", "start": None, "end": None}


def admit(tier: str, allow: tuple[str, ...]) -> bool:
    return tier in allow

"""Reference reading of the Principal Handoff Program binding 0.6 (program/SPEC.md sections 4 and 5), on ph_core.

Standard library only, Python >= 3.11.

  result(records, ext, config) -> {"result": "apply" | "open" | "dismissed" | "judgement", "value": str | None}

`records` are all the records one program requester holds for one item; `ext` is ph_acts.EXT or ph_decisions.EXT.
"""
from __future__ import annotations

import ph_core


def _applicable(settled: dict, needs: list[dict]) -> dict | None:
    """program/SPEC.md section 1: the held need record with the settlement's terms_rev whose terms digest equals its
    terms_digest, if any."""
    for r in needs:
        if (r["type"] in ("raised", "amended") and r.get("terms_rev") == settled.get("terms_rev")
                and ph_core.terms_digest(r) == settled.get("terms_digest")):
            return r
    return None


def result(records: list[dict], e: ph_core.Ext, cfg: ph_core.Config) -> dict:
    mine = [r for r in records if r.get("type") in ph_core.NEED + ph_core.SETTLEMENT]
    state = ph_core.fold(mine, e, cfg)
    if state["conflict"]:
        return {"result": "judgement", "value": None}
    held = ph_core.held(mine, e, cfg)
    current, _ = ph_core._register([r for r in held if r["type"] in ph_core.SETTLEMENT])
    if current is None or current["type"] == "reopened":
        return {"result": "open", "value": None}
    terms = _applicable(current, [r for r in held if r["type"] in ph_core.NEED])
    if state["stale"] or terms is None:
        return {"result": "judgement", "value": None}
    outcome = current["outcome"]
    if e.name.startswith("acts/"):
        return {"result": "apply", "value": "dropped" if outcome == "dropped" else "done"}
    if outcome == "dismissed":
        return {"result": "dismissed", "value": None}
    option = (current.get("answer") or {}).get("option")
    ids = {o.get("id") for o in terms["terms"].get("options") or [] if isinstance(o, dict)}
    if option is not None and option in ids:
        return {"result": "apply", "value": option}
    return {"result": "judgement", "value": None}

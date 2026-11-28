"""Reference reading of the Principal Handoff Program binding (program/SPEC.md sections 4 and 5), on ph_core.

Standard library only, Python >= 3.11.

  result(records, e, config, program, accepted=ACCEPTED)
      -> {"result": "apply" | "open" | "withdrawn" | "dismissed" | "judgement", "value": str | None}

`records` are all the records one program requester holds for one item; `e` is ph_acts.EXT or ph_decisions.EXT;
`program` is the program's party identifier; `accepted` the authority kinds it acts on (section 1).
"""
from __future__ import annotations

import ph_core

ACCEPTED = frozenset({"principal", "confirmed"})


def _out(result: str, value: str | None = None) -> dict:
    return {"result": result, "value": value}


def _applicable(settled: dict, needs: list[dict], program: str) -> dict | None:
    """Section 1: the program's own need record with the settlement's terms_rev and terms digest."""
    for r in needs:
        if (r["type"] in ("raised", "amended") and r["by"] == program and r.get("terms_rev") == settled.get("terms_rev")
                and ph_core.terms_digest(r) == settled.get("terms_digest")):
            return r
    return None


def result(records: list[dict], e: ph_core.Ext, cfg: ph_core.Config, program: str,
           accepted: frozenset[str] = ACCEPTED) -> dict:
    mine = [r for r in records if r.get("type") in ph_core.NEED + ph_core.SETTLEMENT]
    state = ph_core.fold(mine, e, cfg)
    held = ph_core.held(mine, e, cfg)
    needs = [r for r in held if r["type"] in ph_core.NEED]
    if state["conflict"] or any(r["by"] != program for r in needs):
        return _out("judgement")
    if state["withdrawn"]:
        return _out("withdrawn")
    current, _ = ph_core._register([r for r in held if r["type"] in ph_core.SETTLEMENT])
    if current is None or current["type"] == "reopened":
        return _out("open")
    terms = _applicable(current, needs, program)
    if state["stale"] or terms is None or current["authority"]["kind"] not in accepted:
        return _out("judgement")
    outcome = current["outcome"]
    if e.name.startswith("acts/"):
        return _out("apply", outcome) if outcome in ("done", "dropped") else _out("judgement")
    answer = current.get("answer")
    if outcome == "dismissed":
        return _out("dismissed") if answer is None else _out("judgement")
    labels = {o.get("id"): o.get("label") for o in terms["terms"].get("options") or [] if isinstance(o, dict)}
    option = (answer or {}).get("option")
    text = (answer or {}).get("text")
    if option in labels and (text is None or text == labels[option]) and "note" not in current:
        return _out("apply", option)
    return _out("judgement")

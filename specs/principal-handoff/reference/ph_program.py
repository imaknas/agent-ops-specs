"""Reference reading of the Principal Handoff Program binding (program/SPEC.md sections 4 and 5), on ph_core.

Standard library only, Python >= 3.11.

  result(records, e, config, program, principal_sides)
      -> {"result": "apply" | "open" | "withdrawn" | "dismissed" | "judgement" | "fault", "value": str | None}

`records` are all the records one program requester holds for one item; `e` is ph_acts.EXT or ph_decisions.EXT;
`program` is the program's party identifier; `principal_sides` the party identifiers of the implementations acting as
the principal side that the deployment configures for this binding (section 1).
"""
from __future__ import annotations

import ph_core

ACCEPTED = ("principal", "confirmed")  # sections 4 and 5


def _out(result: str, value: str | None = None) -> dict:
    return {"result": result, "value": value}


def _applicable(settled: dict, needs: list[dict], program: str) -> dict | None:
    """Section 1: the program's own need record with the settlement's terms_rev and terms digest."""
    for r in needs:
        if (r["type"] in ("raised", "amended") and r["by"] == program and r.get("terms_rev") == settled.get("terms_rev")
                and ph_core.terms_digest(r) == settled.get("terms_digest")):
            return r
    return None


def result(records: list[dict], e: ph_core.Ext, cfg: ph_core.Config, program: str, principal_sides) -> dict:
    mine = [r for r in records if r.get("type") in ph_core.NEED + ph_core.SETTLEMENT]
    state = ph_core.fold(mine, e, cfg)
    held = ph_core.held(mine, e, cfg)
    needs = [r for r in held if r["type"] in ph_core.NEED]
    need, _ = ph_core._register(needs)
    if state["conflict"] or (need is not None and need["by"] != program):
        return _out("fault")
    if state["withdrawn"]:
        return _out("withdrawn")
    current, _ = ph_core._register([r for r in held if r["type"] in ph_core.SETTLEMENT])
    if current is None or current["type"] == "reopened" or state["stale"]:
        return _out("open")
    terms = _applicable(current, needs, program)
    if current["by"] not in principal_sides or terms is None:
        return _out("fault")
    if current["authority"]["kind"] not in ACCEPTED:
        return _out("judgement")
    outcome, answer = current["outcome"], current.get("answer")
    if e.name.startswith("acts/"):
        if "note" in current or outcome == "already_done":
            return _out("judgement")
        return _out("apply", outcome)
    if outcome == "dismissed":
        return _out("dismissed") if answer is None else _out("judgement")
    labels = {o.get("id"): o.get("label") for o in terms["terms"].get("options") or [] if isinstance(o, dict)}
    option = answer.get("option")
    if "note" not in current and option in labels and answer.get("text") == labels[option]:
        return _out("apply", option)
    return _out("judgement")

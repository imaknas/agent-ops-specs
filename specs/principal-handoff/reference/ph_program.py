"""Reference reading of the Principal Handoff Program binding (program/SPEC.md sections 4 and 5), on ph_core.

Standard library only, Python >= 3.11.

  result(records, e, config, program, principal_sides)
      -> {"result": "apply" | "open" | "withdrawn" | "dismissed" | "judgement" | "fault", "value": str | None}
  step(state, records, e, config, program, principal_sides, irreversible=(), crash=False)
      -> (state, result, [action])          section 6, and section 8's intents across a crash

An action is one of: assume:<option>, act:<value>, record:<settlement id>, undo:<value or "dismissed">,
cannot_undo:<value> (a note to the principal), dismissal, ask_again:<settlement id>, report:<settlement id or "-">,
late:<settlement id> (a note to the principal), drop:<action> (an intent not carried out after a restart).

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


def new_state() -> dict:
    """What a program stores per item for section 6 (section 8): what it has acted on, whether a settlement has been
    current, the settlements it asked again, reported or noted as late for, and the intents of a step not marked done."""
    return {"acted": None, "settled_once": False, "asked": [], "reported": [], "late": [], "pending": []}


def _current(records: list[dict], e: ph_core.Ext, cfg: ph_core.Config) -> tuple[dict | None, dict | None]:
    held = ph_core.held([r for r in records if r.get("type") in ph_core.NEED + ph_core.SETTLEMENT], e, cfg)
    need, _ = ph_core._register([r for r in held if r["type"] in ph_core.NEED])
    settle, _ = ph_core._register([r for r in held if r["type"] in ph_core.SETTLEMENT])
    return need, settle


def step(state: dict, records: list[dict], e: ph_core.Ext, cfg: ph_core.Config, program: str, principal_sides,
         irreversible=(), crash: bool = False) -> tuple[dict, dict, list[str]]:
    """Section 6 over all the records held so far. `irreversible` are the values the program cannot undo. With
    `crash`, the actions' intents are stored but not marked done: the state keeps them pending, and the next step
    carries out those that section 6 still gives and drops the others (section 8)."""
    st = {k: (list(v) if isinstance(v, list) else v) for k, v in state.items()}
    res = result(records, e, cfg, program, principal_sides)
    need, settle = _current(records, e, cfg)
    sid = settle["id"] if settle is not None and settle["type"] == "settled" else None
    acted, out = st["acted"], []

    def leave() -> bool:
        """Leaves an apply or a dismissal; False if it could not be undone."""
        value = acted["value"] if acted["kind"] == "apply" else "dismissed"
        st["acted"] = None
        if value in irreversible:
            out.append(f"cannot_undo:{value}")
            return False
        out.append(f"undo:{value}")
        return True

    kind = acted["kind"] if acted else None
    r, v = res["result"], res["value"]
    if r == "apply":
        rev = next(x for x in records if x.get("id") == sid and x.get("type") == "settled")["terms_rev"]
        if kind == "apply" and acted["value"] == v and acted["terms_rev"] == rev:
            if acted["settlement"] != sid:
                out.append(f"record:{sid}")
        elif kind == "assumption" and acted["value"] == v:
            out.append(f"record:{sid}")
        else:
            if kind in ("apply", "dismissal"):
                leave()
            out.append(f"act:{v}")
        st["acted"] = {"kind": "apply", "settlement": sid, "terms_rev": rev, "value": v}
    elif r == "open":
        if kind in ("apply", "dismissal"):
            leave()
        elif kind is None and not st["settled_once"] and need is not None and need.get("terms", {}).get("default") \
                and e.name.startswith("decisions/"):
            out.append(f"assume:{need['terms']['default']}")
            st["acted"] = {"kind": "assumption", "value": need["terms"]["default"]}
    elif r == "withdrawn":
        if kind in ("apply", "dismissal"):
            leave()
        if sid and sid not in st["asked"] + st["reported"] + st["late"]:
            out.append(f"late:{sid}")
            st["late"].append(sid)
    elif r == "dismissed":
        if not (kind == "dismissal" and acted["settlement"] == sid):
            if kind == "apply":
                leave()
            out.append("dismissal")
            st["acted"] = {"kind": "dismissal", "settlement": sid}
    elif r == "judgement":
        undone = leave() if kind in ("apply", "dismissal") else True
        if undone and sid not in st["asked"]:
            out.append(f"ask_again:{sid}")
        if sid not in st["asked"]:
            st["asked"].append(sid)
    elif r == "fault":
        key = sid or "-"
        if key not in st["reported"]:
            out.append(f"report:{key}")
            st["reported"].append(key)
    if sid:
        st["settled_once"] = True
    dropped = [f"drop:{a}" for a in state.get("pending", []) if a not in out]
    if crash:
        new = dict(state)
        new["pending"] = list(state.get("pending", [])) + [a for a in out if a not in state.get("pending", [])]
        return new, res, dropped + out
    st["pending"] = []
    return st, res, dropped + out

"""Reference reading of the Principal Handoff Program binding (program/SPEC.md sections 4 and 5), on ph_core.

Standard library only, Python >= 3.11.

  result(records, e, config, program, principal_sides)
      -> {"result": "apply" | "open" | "withdrawn" | "dismissed" | "judgement" | "fault", "value": str | None}
  new_state(replaces=False, decisions=True, acted=None)
  step(state, records, e, config, program, principal_sides, irreversible=(), crash=None)
      -> (state, result, [action])          section 6, and section 8's intents across a crash

An action is one of: assume:<option>, act:<value>@<settlement id>, record:<settlement id>, undo:<what>,
cannot_undo:<what> (a note to the principal), record:terms_rev=<n> (the working assumption under amended terms),
dismissal@<settlement id>, ask_again:<settlement id>,
report:<settlement id or "-">, late:<settlement id> (a note to the principal), drop:<action> (an intent dropped after a
restart). <what> is an option or outcome acted on, or "dismissed".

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


def new_state(replaces: bool = False, decisions: bool = True, acted: dict | None = None) -> dict:
    """What a program stores per item for section 6 (section 8). `replaces`: the item replaces one the program asked
    again about (section 7), whose acted-on state it takes over as `acted`; `decisions`: the program implements
    Decisions, so that it can ask again about an act."""
    return {"acted": dict(acted) if acted else None, "stuck": False, "asked": [], "reported": [], "late": [],
            "replaces": replaces, "decisions": decisions, "pending": []}


def _copy(state: dict) -> dict:
    return {k: (list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict) else v) for k, v in state.items()}


def _plan(st: dict, records: list[dict], e: ph_core.Ext, cfg: ph_core.Config, program: str, principal_sides,
          irreversible) -> tuple[dict, list]:
    """Section 6: the result, and the actions it gives, each with what it changes in the stored state."""
    res = result(records, e, cfg, program, principal_sides)
    held = ph_core.held([r for r in records if r.get("type") in ph_core.NEED + ph_core.SETTLEMENT], e, cfg)
    need, _ = ph_core._register([r for r in held if r["type"] in ph_core.NEED])
    settle, _ = ph_core._register([r for r in held if r["type"] in ph_core.SETTLEMENT])
    sid = settle["id"] if settle is not None and settle["type"] == "settled" else None
    first = any(r["type"] == "settled" for r in held)
    a, plan = st["acted"], []

    def set_(**kw):
        def f(s):
            for k, v in kw.items():
                if k in ("asked", "reported", "late"):
                    s[k].append(v)
                else:
                    s[k] = v
        return f

    def leave() -> bool:
        if a is None:
            return True
        if a.get("stuck"):
            return False
        what = "dismissed" if a["kind"] == "dismissal" else a["value"]
        if what in irreversible:
            plan.append((f"cannot_undo:{what}", set_(acted={**a, "stuck": True}, stuck=True)))
            return False
        plan.append((f"undo:{what}", set_(acted=None)))
        return True

    r, v = res["result"], res["value"]
    kind = a["kind"] if a else None
    if r == "apply":
        rev = settle["terms_rev"]
        applied = {"kind": "apply", "settlement": sid, "terms_rev": rev, "value": v}
        if kind == "apply" and a["value"] == v and (a["terms_rev"] == rev or a.get("stuck")):
            if a["settlement"] != sid:
                plan.append((f"record:{sid}", set_(acted={**a, "settlement": sid})))
        elif kind == "assumption" and a["value"] == v and a["terms_rev"] == rev:
            plan.append((f"record:{sid}", set_(acted=applied)))
        else:
            leave()
            plan.append((f"act:{v}@{sid}", set_(acted=applied)))
    elif r == "open":
        default = (need or {}).get("terms", {}).get("default") if e.name.startswith("decisions/") else None
        if kind in ("apply", "dismissal"):
            leave()
        elif not first and kind == "assumption" and a["value"] != default:
            if leave() and default:
                plan.append((f"assume:{default}", set_(acted={"kind": "assumption", "value": default, "terms_rev": need["terms_rev"]})))
        elif not first and kind == "assumption":
            if a["terms_rev"] != need["terms_rev"]:
                plan.append((f"record:terms_rev={need['terms_rev']}", set_(acted={**a, "terms_rev": need["terms_rev"]})))
        elif not first and kind is None and default:
            plan.append((f"assume:{default}", set_(acted={"kind": "assumption", "value": default, "terms_rev": need["terms_rev"]})))
    elif r == "withdrawn":
        if sid and not (a and a.get("settlement") == sid) and sid not in st["asked"] + st["reported"] + st["late"]:
            plan.append((f"late:{sid}", set_(late=sid)))
    elif r == "dismissed":
        if kind == "dismissal":
            if a["settlement"] != sid:
                plan.append((f"record:{sid}", set_(acted={**a, "settlement": sid})))
        else:
            if kind == "apply":
                leave()
            plan.append((f"dismissal@{sid}", set_(acted={"kind": "dismissal", "settlement": sid})))
    elif r == "judgement":
        def leave_settled() -> bool:  # the working assumption stays (section 6)
            return leave() if kind in ("apply", "dismissal") else True
        if st["stuck"]:
            leave_settled()
        elif st["replaces"] or (e.name.startswith("acts/") and not st["decisions"]):
            leave_settled()
            if sid not in st["reported"]:
                plan.append((f"report:{sid}", set_(reported=sid)))
        else:
            if leave_settled() and sid not in st["asked"]:
                plan.append((f"ask_again:{sid}", set_(asked=sid)))
    elif r == "fault":
        key = sid or "-"
        if key not in st["reported"]:
            plan.append((f"report:{key}", set_(reported=key)))
    return res, plan


def step(state: dict, records: list[dict], e: ph_core.Ext, cfg: ph_core.Config, program: str, principal_sides,
         irreversible=(), crash: int | None = None) -> tuple[dict, dict, list[str]]:
    """Section 6 over all the records held so far, then section 8. With `crash` = k, the program stores the intents of
    the step's actions, the first k take effect, and it stops before marking any done; the next step is a restart. A
    restart counts what took effect as done (the stored state already holds it), computes section 6 again, carries out
    the intents it still gives and drops the others."""
    st = _copy(state)
    pending, st["pending"] = st["pending"], []
    res, plan = _plan(st, records, e, cfg, program, principal_sides, irreversible)
    out = [name for name, _ in plan]
    dropped = [f"drop:{p}" for p in pending if p not in out]
    done = plan if crash is None else plan[:crash]
    for _, change in done:
        change(st)
    if crash is not None:
        st["pending"] = [name for name, _ in plan[crash:]]
    return st, res, dropped + out

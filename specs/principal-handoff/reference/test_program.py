"""Runs the Principal Handoff Program binding conformance suite against the reference implementation.

    cd specs/principal-handoff/reference && python3 -m unittest -v
"""
from __future__ import annotations

import json
import pathlib
import unittest

import ph_acts
import ph_decisions
import ph_program
from ph_core import Config

CONF = pathlib.Path(__file__).resolve().parent.parent / "program" / "conformance"
EXTS = {"acts/0.6": ph_acts.EXT, "decisions/0.6": ph_decisions.EXT}


class Conformance(unittest.TestCase):
    def test_apply(self):
        s = json.loads((CONF / "apply.json").read_text())
        for c in s["cases"]:
            with self.subTest(c["id"]):
                for records in (c["records"], list(reversed(c["records"]))):  # the result does not depend on order
                    self.assertEqual(ph_program.result(records, EXTS[c["ext"]], Config(s["principal"]), c["program"], c["principal_sides"]), c["expect"])

    def test_steps(self):
        s = json.loads((CONF / "steps.json").read_text())
        for c in s["cases"]:
            with self.subTest(c["id"]):
                state, held = ph_program.new_state(**c.get("start", {})), []
                for n, st in enumerate(c["steps"]):
                    held = held + st["records"]
                    state, res, actions = ph_program.step(state, held, EXTS[c["ext"]], Config(s["principal"]), c["program"],
                                                          c["principal_sides"], c["irreversible"], st.get("crash"))
                    self.assertEqual({"result": res["result"], "value": res["value"], "actions": actions}, st["expect"], n)


if __name__ == "__main__":
    unittest.main()

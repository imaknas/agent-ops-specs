# Principal Handoff Program binding 0.6 conformance suite

JSON fixtures for the [Program binding](../SPEC.md). The reference runner is
[`../../reference/test_program.py`](../../reference/test_program.py) (`cd ../../reference && python3 -m unittest`).

The file is `{"suite": "program/0.6", "principal": …, "description": …, "cases": [ … ]}`; `principal` is the
configured principal identifier (core R6).

- `apply.json` (SPEC §4 and §5): `{id, ext, spec, records, expect}`. `ext` is the extension the item belongs to
  (`acts/0.6` or `decisions/0.6`); `records` are all the records one program requester holds for one item, in arrival
  order; `expect` is `{result, value}`, with `result` one of `apply`, `open`, `dismissed` and `judgement`, and `value`
  the value applied (`done` or `dropped` for an act, an option id for a decision), or `null`. `spec` names the section
  that decides the case; it changes no expected result. `expect` does not depend on arrival order: the reference runner
  also computes each case reversed.

A program requester also runs the suite of each extension it uses as a requester (Acts §7.2, Decisions §7.2).

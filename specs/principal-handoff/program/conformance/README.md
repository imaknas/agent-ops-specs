# Principal Handoff Program binding conformance suite

JSON fixtures for the [Program binding](../SPEC.md). The reference runner is
[`../../reference/test_program.py`](../../reference/test_program.py) (`cd ../../reference && python3 -m unittest`).

The file is `{"suite": "program", "principal": …, "description": …, "cases": [ … ]}`; `principal` is the
configured principal identifier (core R6).

- `apply.json` (SPEC §4 and §5): `{id, ext, spec, program, principal_sides, records, expect}`. `program` is the program's
  party identifier; `principal_sides` the party identifiers of the implementations acting as the principal side that are
  configured for the binding (SPEC §1). `ext` is the extension the item belongs to
  (`acts/0.6` or `decisions/0.6`); `records` are all the records one program requester holds for one item, in arrival
  order; `expect` is `{result, value}`, with `result` one of `apply`, `open`, `withdrawn`, `dismissed`, `judgement` and `fault`, and `value`
  the value applied (`done` or `dropped` for an act, an option id for a decision), or `null`. `spec` names the section
  that decides the case; it changes no expected result. `expect` does not depend on arrival order: the reference runner
  also computes each case reversed.
- `steps.json` (SPEC §6 and §8): `{id, ext, spec, program, principal_sides, irreversible, start?, steps}`.
  `irreversible` lists what the program cannot undo (an option, an outcome, or `dismissed`). `start` sets what the
  program stores for the item before the first step: `replaces` (the item is the new decision of asking again, §7),
  `acted` (what it takes over from the first: `{kind, value, terms_rev}`, with `settlement` for an `apply`), and `decisions: false` (the program does
  not implement Decisions). Each step is `{records, crash?, expect}`: the records that arrive at that step (added to
  those held before), and `expect` is `{result, value, actions}` once the program has computed §6 over everything held.
  Actions, in the order done:
  - `assume:<option>`: proceeds on its working assumption;
  - `act:<value>@<settlement id>`: acts on a value of `apply`;
  - `record:<settlement id>`: records a settlement for what it has already done; `record:terms_rev=<n>`: records the
    terms its working assumption is now under;
  - `undo:<what>`: undoes what it acted on (`<what>` is an option, an outcome, or `dismissed`);
  - `cannot_undo:<what>`: the `note` telling the principal it cannot be undone;
  - `dismissal@<settlement id>`: does what its terms said a dismissal leads to;
  - `ask_again:<settlement id>`: asks again (§7); what the item acted on moves to the new decision. It stands for the
    records §7 sends, each an intent of its own; the fixtures do not split it;
  - `report:<settlement-register record id>`, or `report:-` with none: reports to the deployment;
  - `late:<settlement id>`: the `note` saying a settlement came too late;
  - `drop:<action>`: after a restart, an intent §6 no longer gives.

  With `crash: k`, the program stores the intents of the step's actions, the first k of them take effect, and it stops
  before marking any done. The next step is a restart (§8): what took effect counts as done, §6 is computed again over
  the records held (with those that arrive at that step), and each other intent is carried out if §6 still gives it,
  or dropped. A runner compares each step in order. The records of a step include those the program emits itself, such
  as its withdrawal after asking again. §7's new decision is an item of its own, set up by `start`; its key is `k1` in
  the fixtures for brevity, where a program would use `k1.1`.

A program requester also runs the suite of each extension it uses as a requester (Acts §7.2, Decisions §7.2).

The records are Acts 0.6 and Decisions 0.6 records, the versions the binding is written against. Keys are short here;
a program's keys carry the prefix its deployment assigns (SPEC §3).

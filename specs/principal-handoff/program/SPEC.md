# Principal Handoff: Program binding

| | |
|---|---|
| Status | Proposal, on hold: not released, and not scheduled for a release |
| Version | None yet. It is taken up once a program requester that asks the principal itself is built, and checked against what that program needs; it would then be released with the Acts and Decisions versions that name it (core §11, §14). Written against [Acts 0.6](../acts/SPEC.md) and [Decisions 0.6](../decisions/SPEC.md) |
| Binding | of Acts and Decisions, for requesters that are programs |
| License | Apache-2.0 |
| Records | Those of the extensions it binds |
| Conformance suite | [`conformance/`](conformance/) |
| Reference | [`../reference/ph_program.py`](../reference/ph_program.py) |

## Abstract

Some requesters are not agents but programs: a backup job that needs the principal to approve a deletion, a service
that asks which of two schedules to use. A program cannot read an answer's text and decide what it means, yet core §8
lets "only an extension's binding" apply records mechanically, and Decisions §5 has a requester apply decisions by
judgement. This binding says what a program may act on without judgement: a function from the records it holds for an
item to one result. A program acts on `apply` only when the principal chose an option, or settled an act, plainly and
in person, against terms the program itself wrote. An answer that says more goes back to the person as a new decision;
records that don't fit together are reported to the deployment. The binding also says how a program raises items,
what it stores, and what a principal side does when a program asked.

It binds two extensions. Each has its own section (§4, §5) and conformance class, so that the document could be split
without rewriting either.

**When it is needed.** Only a program that asks the principal itself, with no agent between, and acts on the answer
by code: a nightly job that asks before deleting, a bot that asks before paying. A service that agents call and that
never asks the principal does not need it: the agent that calls it asks, and applies the answer by judgement, under
Acts and Decisions as they are. No requester of this kind exists yet, which is why the binding is on hold.

## Table of contents

1. [Conventions and terminology](#1-conventions-and-terminology)
2. [Program requesters](#2-program-requesters)
3. [Raising items](#3-raising-items)
4. [The result for an act](#4-the-result-for-an-act)
5. [The result for a decision](#5-the-result-for-a-decision)
6. [Acting on the result](#6-acting-on-the-result)
7. [Asking again](#7-asking-again)
8. [What a program stores](#8-what-a-program-stores)
9. [The principal side](#9-the-principal-side)
10. [Conformance](#10-conformance)
11. [Security considerations](#11-security-considerations)
12. [Open issues](#12-open-issues)

## 1. Conventions and terminology

The key words in this document are to be interpreted as in the [core](../core/SPEC.md#1-conventions-and-terminology),
which also defines *requester*, *principal side*, *item*, *terms*, *current record*, *settlement view* and *stale*;
[Acts](../acts/SPEC.md) defines *act*, and [Decisions](../decisions/SPEC.md) *decision*, *option* and *working
assumption* (`default`). This binding is normative for requesters the deployment configures as programs, and for
principal sides the deployment configures for this binding. It has no `ext` value of its own: it is versioned and
released with the extensions it binds (core §11, §14). It adds:

**Program requester**
: A requester that acts on settlements by code, without judgement. It is one party (one `by`). Which requesters are
programs, and which implementations acting as the principal side follow §9, is configured per deployment, like roles
(core §1), and known to the program.

**Result**
: What §4 or §5 computes for one item: `apply` with a value, `open`, `withdrawn`, `dismissed`, `judgement` or `fault`.

**Applicable terms**
: For a `settled`, the need record (`raised` or `amended`) whose `by` is the program, that the program holds with that
settlement's `terms_rev`, and whose terms digest equals its `terms_digest` (core §4, §6): the terms the principal
settled, as the program wrote them.

**Acted on**
: Per item, what the program last did on it: nothing; the option it proceeds on as its working assumption, with the
`terms_rev` it is under; the settlement id, `terms_rev` and value of an `apply`; or a dismissal (its settlement id).
It becomes nothing when the program undoes it; what could not be undone stays (§6).

## 2. Program requesters

- A program requester is a requester of each extension it uses (core §12): it validates and deduplicates what it
  receives, folds the registers, and computes each item's settlement view. Beyond the settlement view (core §6), its
  result also needs the current need record, whether either register has a conflict, and the `by` of the records
  involved.
- For a program, this binding takes the place of the rule that a requester applies decisions by judgement (Decisions
  §5): it acts on an item only as §6 says on the result §4 or §5 computes, and on the terms it wrote itself. It never
  acts on `answer.text`, a `note`, a `quote`, a claim, a relation, or terms another party wrote.
- Records reach it as they reach any requester: the principal side delivers them to its project (core §8), over any
  transport ([Transport](../transport/SPEC.md) is one). A platform that carries records into a program's inbox is
  delivering them; it applies nothing, and is not a registrar (Acts Markdown §2).
- A program SHOULD NOT raise items in a deployment where no implementation acting as the principal side is configured
  for this binding: none of their settlements could give `apply` (§4, §5).

## 3. Raising items

- **Keys.** A program's keys begin with a prefix the deployment assigns to it, so that no other requester of the
  project uses the same key (Acts §2 does the same for a registrar). It stores each key, and every need record it is
  about to send, before sending it.
- **Ids.** It gives its records ids it can derive again after a crash (core §10): `r:<key>`, `a:<key>:<terms_rev>`
  (as Acts §4 does), `w:<key>`, `rel:<key>` for the relation it sends from an item, and `n:<key>:<settlement id>` for a
  note about a settlement (`n:<key>:-` with none).
- **One action per item.** An item stands for an action the program applies as one: a decision MAY cover a set of
  objects ("delete these 10 snapshots") if its terms name them, not a rule that is evaluated later ("older than a
  year").
- **Options.** A decision whose answer the program will apply MUST carry `options`, one per course the program can
  take. Its `terms.text` says what the decision is about, what each option leads to, what the program does if the
  decision is dismissed or the program stops waiting (§6), and that only the option chosen is acted on.
- **Working assumption.** When the program goes on with one option while it waits, it gives that option's id as
  `default` (Decisions §2), and it MUST be able to undo what it does on it. The default is never an answer (core R4),
  and neither are silence and `due`.
- **Claims.** A claim a program emits about one of its items settles nothing (core R3, §7): it is evidence for the
  principal side to weigh, and the program waits for the settlement.
- A program SHOULD NOT amend an item after it has acted on its settlement: the amendment makes the settlement stale
  (core §6).

## 4. The result for an act

The first row that matches gives the result.

| Condition | Result |
|---|---|
| Either register has a conflict, or the current need record's `by` is not the program | `fault` |
| The current need record is `withdrawn` | `withdrawn` |
| The current settlement-register record is none, or `reopened`, or a `settled` that is stale | `open` |
| The current `settled`'s `by` is not an implementation configured for this binding, its authority kind is neither `principal` nor `confirmed` (§9), or the program holds no applicable terms for it | `fault` |
| It carries a `note` | `judgement` |
| Its `outcome` is `done` | `apply`, value `done` |
| Its `outcome` is `dropped` | `apply`, value `dropped` |
| Its `outcome` is `already_done` | `judgement` |

A stale settlement is open for the program because the principal side presents it to the principal again (core §6).
An `already_done` may say that the act was done before it was raised, or that it repeats another item whose outcome
the program cannot see (Acts §2).

## 5. The result for a decision

The first row that matches gives the result.

| Condition | Result |
|---|---|
| Either register has a conflict, or the current need record's `by` is not the program | `fault` |
| The current need record is `withdrawn` | `withdrawn` |
| The current settlement-register record is none, or `reopened`, or a `settled` that is stale | `open` |
| The current `settled`'s `by` is not an implementation configured for this binding, its authority kind is neither `principal` nor `confirmed` (§9), or the program holds no applicable terms for it | `fault` |
| Its `outcome` is `dismissed` and it carries no `answer` | `dismissed` |
| Its `outcome` is `decided`, it carries no `note`, `answer.option` is the id of an option of the applicable terms, and `answer.text` is that option's `label`, code point for code point | `apply`, value that option's id |
| Otherwise | `judgement` |

- Text in an answer is what counts (Decisions §3, Criteria §2), so an answer whose text is not just the option's label
  ("delete them, but not March's") is for judgement, as is a `decided` with a `note`. A dismissal's `note` says why
  (Decisions §2) and does not change its result.
- The value names an option of the applicable terms. A program maps option ids to actions per terms, never across
  amendments.

## 6. Acting on the result

The program computes the result again whenever it receives or emits a record about the item, its own records included,
and compares it with what it has acted on (§1). The item's **first answer** has come once a result has been `apply`,
`dismissed` or `judgement`. For each result, the first row that matches gives the actions.

| Result | When | Actions |
|---|---|---|
| any but `withdrawn` and `fault` | something it did on the item could not be undone | if `apply` of the value it acted on, record the new settlement id, if it is new; otherwise report the item to the deployment, once per current settlement-register record |
| `apply` | it has acted on an `apply` of the same value under the same `terms_rev`, or took over an `apply` of that value (§7) | record the new settlement id, if it is new |
| `apply` | it has acted on its working assumption, the same option under the same `terms_rev`, or took over a working assumption of that option (§7) | record the `apply`; nothing to redo |
| `apply` | otherwise | undo what it acted on, then act on the value |
| `open` | it took over what it has acted on from the item it replaces (§7) | nothing |
| `open` | it has acted on an `apply` or a dismissal | undo it |
| `open` | before the first answer, it has acted on a working assumption that is not the current terms' `default` | undo it, then proceed on the current `default`, if there is one |
| `open` | before the first answer, it has acted on the current terms' `default` | record the current `terms_rev` with it, if it is new |
| `open` | before the first answer, it has acted on nothing | proceed on the current `default`, if there is one |
| `open` | otherwise | nothing |
| `withdrawn` | (always) | keep what it did, unless its terms said it stops when it withdraws; tell the principal in a `note`, once per settlement, that a current settlement it has not acted on, asked again about or reported came too late to be used (an act stays open for the principal, Acts §2) |
| `dismissed` | it has acted on a dismissal | record the new settlement id, if it is new |
| `dismissed` | otherwise | undo an `apply` it acted on, then do what its terms said a dismissal leads to |
| `judgement` | the item is the new decision of asking again (§7), or it is an act and the program does not implement Decisions | keep what it did; report the item to the deployment, once per settlement |
| `judgement` | otherwise | keep what it did; ask again (§7), once per settlement |
| `fault` | (always) | keep what it did; report the item to the deployment, once per current settlement (once, if there is none) |

- **Undoing.** The program undoes what it acted on if it can, and then has acted on nothing. What a dismissal led to,
  including what became of the working assumption, is undone with it. If it cannot undo, it tells the principal once,
  in a `note` on the item, what it did and that it cannot be undone; what it did stays what it has acted on, and from
  then on, starting with the computation that found it, the first row applies: it acts on nothing new for the item,
  and reports instead.
- **Keeping what it did on `judgement`.** Asking again does not undo: the new decision takes over what the item acted
  on (§7), and its answer decides whether to keep it or undo it.
- **The working assumption** is proceeded on only before the first answer, and follows the current terms' `default`
  until then. Afterwards the program starts no new work on it.
- **`fault`.** The records don't fit together: forked registers, a need record another party wrote, a settlement by an
  implementation not configured for this binding or with an authority kind it does not use, terms the program no
  longer holds. The program acts on nothing new and does not undo what it did, since the records it would undo on are
  themselves in doubt. Under a fork, the current settlement is the one core §6 names, which may change as more records
  of the fork arrive.
- **Waiting has a limit only if the program sets one.** A program that cannot wait beyond a time it sets withdraws the
  item (`reason: "not_needed"`, with a `note` saying why), and keeps or stops what it did on its working assumption, as
  its terms said. It never treats the time as an answer (core R4).
- **Reports** go to the deployment's own interface, keyed by the item and the settlement-register record they are about,
  so that a report repeated after a restart is the same report.

## 7. Asking again

When the result is `judgement`, the program asks the person again, once per settlement of the item, under a new key:
the item's key followed by `.` and the number of the time it asks again (`k1.1`, `k1.2`), within core §1's key
pattern.

- **A decision.** The program raises a new decision (`r:<new key>`) with the same options and default, whose
  `terms.text` quotes what it could not apply (as data: core §13), says why it asks again, and says what the first
  answer has already led to. It relates the first to it with `replaced_by` (`rel:<key>`), and withdraws the first with
  `reason: "replaced"` (`w:<key>`), so that only the new one is answered (core §7, Decisions §2).
- **An act.** A program that also implements Decisions raises a decision (`r:<new key>`) related to the act by
  `derived_from` (`rel:<new key>`), asking what it should do now, with options for what it will do; it withdraws the
  act with `reason: "not_needed"` (`w:<key>`) and a `note` naming the decision. A program that implements only Acts
  reports the item to the deployment instead.
- **What the new decision takes over.** What the first item acted on moves to the new decision, which keeps it while it
  waits and compares its own answer with it (§6); the first item has acted on nothing from then on. The new decision's
  first answer has come.
- Each of these records is an action of its own under §8, sent in this order, with these ids, so that a restart sends
  the same records again.

The person decides only through the principal side (core R2): nothing a program learns elsewhere settles its items.

## 8. What a program stores

- Its own need records, every revision, stored before they are sent (§3).
- The records it holds for each item, stored before it computes a result from them.
- Per item: what it has acted on (§6), whether its first answer has come (§6), whether something it did could not be undone, the settlements it asked again
  about, reported or sent a late note for, and the item it replaces when it asked again (§7).
- Before every action of §6 and §7 (acting on a value, recording a settlement, undoing, proceeding on the working
  assumption, a dismissal, a note, a report, each record of asking again): an intent naming the item, the action, and
  the settlement id, `terms_rev` and value it is for, which together are the action's idempotency key. It marks the
  intent done, and updates what it has stored for the item, once the action has taken effect.
- Each action is either idempotent under its key, so that doing it twice is doing it once, or one whose effect the
  program can check afterwards. Records it sends are idempotent: their ids are derived (§3, §7, core §10).
- **On restart**, for each intent not marked done, in order, it first finds out whether the action took effect, and if
  so updates what it has stored as if it had marked it done; an action that is idempotent it may simply count as not
  done. Then it computes §6 again from the records it holds, including any that arrived since: an intent §6 still gives is carried out, and one it no
  longer gives is dropped. An action whose effect it cannot tell, and that is not idempotent, it does not redo: it
  reports the item to the deployment and acts on nothing new for it.
- A program that has lost its store fetches the project's records from the beginning, its own included (the Transport
  returns them, Transport §5), before it acts or raises anything; it never raises an item again because it does not
  remember it.

A program acknowledges records on the transport only after it has stored them and the intents of what it will do.

## 9. The principal side

An implementation acting as the principal side that the deployment configures for this binding knows which requesters
are programs.

- When the person answers a decision from a program requester by choosing an option, it MUST record that option's
  `label`, unchanged, as `answer.text`, and no `note`. Anything else the person says goes into `answer.text` instead
  (Decisions §3), and the program will ask again.
- When it presents a decision from a program requester, it SHOULD show the options as the way to answer, and say that
  only the option chosen is acted on, and that adding text sends the question back.
- When it presents an act from a program requester, it SHOULD say that the program acts on `done` and `dropped` alone.
- It settles a program's items only with authority `principal` or `confirmed`: a program does not act under a mandate
  (§4, §5 give `fault`).
- When a program has asked again (§7), it presents the new decision, and the first only with it (Decisions §2), so
  that the person answers the new one.

## 10. Conformance

### 10.1 Conformance classes

- A **conforming program requester of Acts** follows core §12 and Acts §7.1, and §2 to §4 and §6 to §8 of this binding.
- A **conforming program requester of Decisions** follows core §12, and Decisions §7.1 with §2 here in place of
  Decisions §5's rule that the requester applies by judgement, and §2, §3 and §5 to §8 of this binding.
- A **conforming principal side for program requesters** is a conforming principal side of each extension it
  implements, and follows §9.

### 10.2 Conformance suite

[`conformance/`](conformance/) holds JSON fixtures; its [README](conformance/README.md) documents the format.

| File | Exercises |
|---|---|
| `apply.json` | §4 and §5: the records one program holds for one item → its result |
| `steps.json` | §6 and §8: records arriving one step at a time, and restarts with an intent not marked done → the result and the actions at each step |

A program requester also runs the suite of each extension it uses as a requester (Acts §7.2, Decisions §7.2). §7's new
decision is an item of its own; the fixtures stop at asking again.

## 11. Security considerations

The [core considerations](../core/SPEC.md#13-security-and-privacy-considerations) apply. In addition:

- **Code acts at once.** An agent might notice that an answer makes no sense; a program does not. Hence the narrow
  result (§4, §5): forks, stale terms, terms another party wrote, settlements by a principal side not configured for
  this binding, authority other than the principal's own, text that says more than an option, notes, and
  `already_done` never give `apply`.
- **Other requesters of the project.** Any party with the project's requester role may emit need records for its items
  (core §1), and an id reused with greater content displaces the program's own record (core §10). Keys carry the
  program's prefix (§3), applicable terms are only the program's own (§1), and a current need record by another party
  is a `fault`.
- **Options are the program's contract.** The program decides which options it offers, and so what it may be told to
  do. It SHOULD offer only options whose effect it can undo, or say in `terms.text` which cannot be undone, and never
  proceeds on one that cannot as its working assumption (§3).
- **The records are only as trustworthy as their path.** A compromised principal side can settle anything (core §13),
  and a relay is trusted only as far as it authenticated the senders it carries (Transport §10).
- **Text is untrusted input** (core §13). What a program quotes in a new decision is data, and its readers treat it so.

## 12. Open issues

- **Naming the binding in the extensions.** Core §11 item 7 has an extension document define any binding that applies
  records mechanically; Acts §5 calls the Markdown binding "the binding of this extension that applies records
  mechanically"; Decisions §5 has every requester apply by judgement. Acts and Decisions 0.7 would name this binding
  and the exception it makes.
- **Fixtures for a lost store** (§8): recovering from the records the transport returns.
- **An agent of the program's project** as a judgement path, instead of asking the person again.
- **Other authority kinds.** Whether a program may accept `delegated` or `attested` settlements for some items, and how
  it says so; until then they are a `fault` (§4, §5, §9).

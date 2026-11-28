# Principal Handoff: Program binding 0.6

| | |
|---|---|
| Status | Experimental (proposal, not released) |
| Version | 0.6 (unreleased); a binding is released with the extensions it binds (core §14) |
| Binding | of [Principal Handoff: Acts 0.6](../acts/SPEC.md) (`acts/0.6`) and [Decisions 0.6](../decisions/SPEC.md) (`decisions/0.6`), for requesters that are programs |
| License | Apache-2.0 |
| Records | Those of the extensions it binds |
| Conformance suite | [`conformance/`](conformance/) |
| Reference | [`../reference/ph_program.py`](../reference/ph_program.py) |

## Abstract

Some requesters are not agents but programs: a backup job that needs the principal to approve a deletion, a service
that asks which of two schedules to use. A program cannot read an answer's text and decide what it means, yet core §8
lets "only an extension's binding" apply records mechanically, and Decisions §5 has a requester apply decisions by
judgement. This binding says what a program may act on without judgement: a pure function from the records it holds
for an item to one result, `apply` with a value, `open`, `dismissed` or `judgement`. Everything a program can't act on
goes to a judgement path the deployment names. It also says how a program raises items so that their answers can be
applied, and what a principal side tells the person when a program asked.

It binds two extensions. Each has its own section (§4, §5) and conformance class, so that the document could be split
without rewriting either.

## Table of contents

1. [Conventions and terminology](#1-conventions-and-terminology)
2. [Program requesters](#2-program-requesters)
3. [Raising items](#3-raising-items)
4. [Applying Acts settlements](#4-applying-acts-settlements)
5. [Applying Decisions settlements](#5-applying-decisions-settlements)
6. [Acting on the result](#6-acting-on-the-result)
7. [The principal side](#7-the-principal-side)
8. [Conformance](#8-conformance)
9. [Security considerations](#9-security-considerations)
10. [Open issues](#10-open-issues)

## 1. Conventions and terminology

The key words in this document are to be interpreted as in the [core](../core/SPEC.md#1-conventions-and-terminology),
which also defines *requester*, *principal side*, *item*, *terms*, *settlement view* and *stale*; [Acts](../acts/SPEC.md)
defines *act*, and [Decisions](../decisions/SPEC.md) *decision*, *option* and *working assumption* (`default`). This
binding is normative for requesters the deployment configures as programs, and for principal sides that serve them. It
has no `ext` value of its own: it is versioned and released with the extensions it binds (core §11, §14). It adds:

**Program requester**
: A requester that acts on settlements by code, without judgement. Which requesters are programs is configured per
deployment, like roles (core §1).

**Judgement path**
: The party the deployment names, for each program requester, to which the program hands an item it may not act on
by itself: an agent session of the program's project, or the person through their principal side.

**Result**
: What §4 or §5 computes for one item: `apply` with a value, `open`, `dismissed` or `judgement`.

**Applicable terms**
: For a `settled`, the need record (`raised` or `amended`) the program holds with that settlement's `terms_rev` and
whose terms digest equals its `terms_digest` (core §4, §6): the terms the principal settled.

## 2. Program requesters

- A program requester is a conforming requester of each extension it uses (Acts §7.1, Decisions §7.1, core §12): it
  validates and deduplicates what it receives, folds the registers, and computes each item's settlement view. This
  binding adds what it then does with that view.
- Records reach it as they reach any requester: the principal side delivers them to its project (core §8), over any
  transport ([Transport](../transport/SPEC.md) is one). A platform that carries records into a program's inbox is
  delivering them; it applies nothing, and is not a registrar (Acts Markdown §2).
- A program acts on an item only through the result §4 or §5 computes from the records it holds for that item. It
  reads, of a settlement, only the members those sections name. It never acts on `answer.text`, a `note`, a `quote`,
  the text of terms, a claim or a relation: those are applied by judgement (core §8), or not at all.
- The program computes the result again whenever it receives a record about the item, and acts on a change as §6
  says.

## 3. Raising items

- A program assigns its own keys (Acts §2, Decisions §2), and its Acts keys MUST NOT begin with the prefix of a
  registrar the deployment runs (Acts §2).
- A decision whose answer the program will apply MUST carry `options`, one per course the program can take. Its
  `terms.text` says what the decision is about and what each option leads to, since the person reads it and the
  program does not. A decision raised without options can only be answered for judgement (§5).
- When the program goes on with one option while it waits, it gives that option's id as `default` (Decisions §2). The
  default is never an answer (core R4): the program proceeds on it as a working assumption, and MUST be ready to undo
  or revise what it did when the answer differs (Decisions §5).
- A program MUST NOT emit claims about its own items to settle them: whatever it observes, it reports to the person
  in a `note` (core §7, R3).

## 4. Applying Acts settlements

For an act, the program computes the result from the item's settlement view (core §6) and its held need records:

| Current settlement-register record | Result |
|---|---|
| none, or `reopened` | `open` |
| `settled`, stale, or whose applicable terms the program does not hold | `judgement` |
| `settled`, `outcome` `done` or `already_done` | `apply`, value `done` |
| `settled`, `outcome` `dropped` | `apply`, value `dropped` |

If either register has a conflict (core §6), the result is `judgement`, whatever the table says.

## 5. Applying Decisions settlements

For a decision, the program computes the result from the item's settlement view (core §6) and its held need records:

| Current settlement-register record | Result |
|---|---|
| none, or `reopened` | `open` |
| `settled`, stale, or whose applicable terms the program does not hold | `judgement` |
| `settled`, `outcome` `dismissed` | `dismissed` |
| `settled`, `outcome` `decided`, `answer.option` the id of an option of the applicable terms | `apply`, value that option's id |
| `settled`, `outcome` `decided`, otherwise (no `answer.option`, or one the applicable terms do not list) | `judgement` |

If either register has a conflict (core §6), the result is `judgement`, whatever the table says.

- `answer.option` alone is applied, never `answer.text`. Decisions §3 makes `answer.text` authoritative when the option
  is not one of the options at the settlement's `terms_rev`; this binding then gives `judgement`, which hands the text
  to a reader that can weigh it.
- A `dismissed` means no answer is needed (Decisions §4): the program stops waiting. It MAY keep what it did on its
  working assumption, and SHOULD raise a new decision if the need returns. An `answer` that a `dismissed` carries is
  not applied.

## 6. Acting on the result

- **`apply`.** The program acts on the value. When the value differs from one it acted on before for the same item (a
  settlement that supersedes another, core §6), it MUST undo or revise what it did before, or, if it cannot, hand the
  item to its judgement path.
- **`open`.** Nothing is settled: the program keeps waiting, on its working assumption if it has one. After `apply`,
  an `open` (a `reopened`) means the principal took the settlement back: the program undoes what it did if it can, and
  otherwise hands the item to its judgement path.
- **`dismissed`.** As §5 says.
- **`judgement`.** The program MUST hand the item to its judgement path, with the records it holds for it, and MUST NOT
  act on the settlement as if it had applied. It MAY go on with its working assumption meanwhile. What the judgement
  path decides reaches the program as the judgement path's own instruction (or a new decision raised with options),
  not as this binding's result.
- A settlement of an item the program has withdrawn gives a result like any other. For a decision the program MAY
  ignore it (Decisions §2); an act stays open until the principal settles it (Acts §2), and its settlement is acted
  on.
- A program MUST NOT drop a settlement it can neither apply nor hand to its judgement path; when no judgement path is
  configured, it reports the item to the deployment and keeps waiting.
- A program SHOULD act on a result only once it has durably stored the records it was computed from, so that after a
  crash it computes the same result again and acts at most once on it; when its actions are not idempotent, it records
  which result it acted on.

## 7. The principal side

The principal side knows, from the deployment's configuration (§1), which requesters are programs.

- When it presents a decision from a program requester, it SHOULD show the options and say that only the option chosen
  is acted on: a reservation written in the answer's text ("yes, but only in the mornings") does not reach the program.
  It SHOULD let the person answer with an option, and MAY let them answer with text, which the program hands to its
  judgement path (§5).
- When it presents an act from a program requester, it SHOULD say that the program acts on the outcome alone.
- It delivers settlements to the program's project like any other (core §8, Decisions §5).

## 8. Conformance

### 8.1 Conformance classes

- A **conforming program requester of Acts** is a conforming requester of Acts (Acts §7.1), raises acts as §3 says,
  computes the result of §4 for each of its acts, and acts on it as §6 says.
- A **conforming program requester of Decisions** is a conforming requester of Decisions (Decisions §7.1), raises
  decisions as §3 says, computes the result of §5 for each of its decisions, and acts on it as §6 says.
- A **conforming principal side for program requesters** is a conforming principal side of each extension it
  implements, and follows §7.

### 8.2 Conformance suite

[`conformance/`](conformance/) holds JSON fixtures; its [README](conformance/README.md) documents the format.

| File | Exercises |
|---|---|
| `apply.json` | §4 and §5: the records one program holds for one item → its result |

A program requester also runs the suite of each extension it uses as a requester (Acts §7.2, Decisions §7.2).

## 9. Security considerations

The [core considerations](../core/SPEC.md#13-security-and-privacy-considerations) apply. In addition:

- **Code acts at once.** An agent might notice that an answer makes no sense; a program does not. Hence the narrow
  result (§4, §5): stale settlements, forked registers, options the terms don't list and text-only answers all go to
  judgement.
- **Options are the program's contract.** The program decides which options it offers, and so what it may be told to
  do. It SHOULD offer only options whose effect it can undo, or say in `terms.text` that one cannot be undone.
- **Text is untrusted input** (core §13). A program that passes an item to its judgement path passes text that a
  language model may read: the judgement path treats it as data.

## 10. Open issues

- **Naming the binding in the extensions.** Core §11 item 7 has an extension document define any binding that applies
  records mechanically, and Acts §5 calls the Markdown binding "the binding of this extension that applies records
  mechanically". Until Acts and Decisions name this binding too, it is a proposal.
- **Authority kinds.** Whether a program may refuse to act on a settlement of some authority kinds (for example
  `delegated`), and say so in its terms.
- **Criteria.** A program that raises a decision with acceptance criteria ([Criteria](../criteria/SPEC.md)) gets a
  settlement by a verifier, which §5 applies like any other; whether a program may require the principal instead is
  not settled.

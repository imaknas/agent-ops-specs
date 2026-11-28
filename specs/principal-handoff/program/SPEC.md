# Principal Handoff: Program binding

| | |
|---|---|
| Status | Proposal, not released |
| Version | Proposed for 0.7, to be released with the Acts and Decisions versions that name it (core §11, §14). Written against [Acts 0.6](../acts/SPEC.md) and [Decisions 0.6](../decisions/SPEC.md) |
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
item to one result, `apply` with a value, `open`, `withdrawn`, `dismissed` or `judgement`. Everything a program may
not act on by itself goes to a judgement path, which for a program with no agent of its own is the person, asked again
with options. It also says how a program raises items so that their answers can be applied, what it stores, and what a
principal side tells the person when a program asked.

It binds two extensions. Each has its own section (§4, §5) and conformance class, so that the document could be split
without rewriting either.

## Table of contents

1. [Conventions and terminology](#1-conventions-and-terminology)
2. [Program requesters](#2-program-requesters)
3. [Raising items](#3-raising-items)
4. [The result for an act](#4-the-result-for-an-act)
5. [The result for a decision](#5-the-result-for-a-decision)
6. [Acting on the result](#6-acting-on-the-result)
7. [The judgement path](#7-the-judgement-path)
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
: A requester that acts on settlements by code, without judgement. Which requesters are programs, and which principal
sides implement §9, is configured per deployment, like roles (core §1). A program requester is one party (one `by`).

**Judgement path**
: Where a program hands an item it may not act on by itself (§7): an agent of the program's project that the deployment
names, or else the person, asked again with options.

**Result**
: What §4 or §5 computes for one item: `apply` with a value, `open`, `withdrawn`, `dismissed` or `judgement`.

**Applicable terms**
: For a `settled`, the need record (`raised` or `amended`) whose `by` is the program, that the program holds with that
settlement's `terms_rev`, and whose terms digest equals its `terms_digest` (core §4, §6): the terms the principal
settled, as the program wrote them.

**Accepted authority kinds**
: The authority kinds (core §5.1) on which the program acts without asking again: `principal` and `confirmed`, and any
other the program's configuration adds for the item.

## 2. Program requesters

- A program requester is a requester of each extension it uses (core §12): it validates and deduplicates what it
  receives, folds the registers, and computes each item's settlement view. For it, this binding takes the place of the
  rule that a requester applies decisions by judgement (Decisions §5) for the results §5 gives as `apply`; everything
  else it receives it applies by judgement, through §7, or not at all.
- Records reach it as they reach any requester: the principal side delivers them to its project (core §8), over any
  transport ([Transport](../transport/SPEC.md) is one). A platform that carries records into a program's inbox is
  delivering them; it applies nothing, and is not a registrar (Acts Markdown §2).
- A program acts on an item only through the result §4 or §5 computes from the records it holds for that item. It never
  acts on `answer.text`, a `note`, a `quote`, the text of terms, a claim or a relation.
- A program gives `judgement` for every item while its principal side is not configured for this binding (§9): it
  cannot know that the person was told how the answer would be used.

## 3. Raising items

- A program assigns its own keys (Acts §2, Decisions §2). It stores each key, and the need record it is about to send,
  before sending it, so that a crash never makes it raise the same need twice under two keys.
- It gives its records ids that it can derive again after a crash (core §10): for a Decisions `amended`, it uses
  `a:<key>:<terms_rev>`, as Acts §4 does.
- One item stands for one action the program applies on its own: ten deletions that may be answered differently are
  ten decisions.
- A decision whose answer the program will apply MUST carry `options`, one per course the program can take. Its
  `terms.text` says what the decision is about, what each option leads to, what a dismissal leads to, and that only
  the option chosen is acted on. A decision raised without options can only be answered for judgement (§5).
- When the program goes on with one option while it waits, it gives that option's id as `default` (Decisions §2), and
  it MUST be able to undo what it does on it. The default is never an answer (core R4), and neither are silence nor
  `due`.
- A claim a program emits about one of its items settles nothing (core R3, §7): it is evidence for the principal side
  to weigh, and the program waits for the settlement.
- A program SHOULD NOT amend a decision after it has acted on its settlement: the amendment makes that settlement stale
  (core §6), and the result becomes `judgement`.

## 4. The result for an act

The inputs are the records the program holds for the act: its settlement view, its current need record, its held need
records, and whether either register has a conflict (core §6). The first row that matches gives the result.

| Condition | Result |
|---|---|
| Either register has a conflict | `judgement` |
| A held need record's `by` is not the program | `judgement` |
| The current need record is `withdrawn` | `withdrawn` |
| The current settlement-register record is none, or `reopened` | `open` |
| The current `settled` is stale, or the program holds no applicable terms for it | `judgement` |
| Its authority kind is not accepted | `judgement` |
| Its `outcome` is `done` | `apply`, value `done` |
| Its `outcome` is `dropped` | `apply`, value `dropped` |
| Its `outcome` is `already_done` | `judgement` |

An `already_done` may say that the act was done before it was raised, or that it repeats another item, whose outcome
the program cannot see (Acts §2); a reader that can follow its `same_as` decides.

## 5. The result for a decision

The inputs are as in §4. The first row that matches gives the result.

| Condition | Result |
|---|---|
| Either register has a conflict | `judgement` |
| A held need record's `by` is not the program | `judgement` |
| The current need record is `withdrawn` | `withdrawn` |
| The current settlement-register record is none, or `reopened` | `open` |
| The current `settled` is stale, or the program holds no applicable terms for it | `judgement` |
| Its authority kind is not accepted | `judgement` |
| Its `outcome` is `dismissed`, and it carries no `answer` | `dismissed` |
| Its `outcome` is `decided`; `answer.option` is the id of an option of the applicable terms; `answer.text` (which every answer carries, Decisions §3) equals that option's `label`; it carries no `note` | `apply`, value that option's id |
| Otherwise | `judgement` |

- The value names an option of the applicable terms. A program that maps option ids to actions does so per terms,
  never across amendments.
- Text in an answer is what counts (Decisions §3, Criteria §2). An answer whose text says more than the option's label
  ("delete them, but not March's") is therefore for judgement, as is a settlement with a `note`, or a `dismissed` that
  also carries an answer.
- A `dismissed` means no answer is needed (Decisions §4): the program stops waiting and does what `terms.text` said a
  dismissal leads to.

## 6. Acting on the result

The program computes the result again whenever it receives or emits a record about the item, and compares it with what
it last **acted on** for the item: the settlement id and value of its last `apply`, or the option it proceeded on as a
working assumption.

- **`apply`.** If the program has not acted on this value, it acts on it. If it acted on another value (a settlement
  that supersedes another, core §6, or an answer that differs from the working assumption), it MUST undo or revise what
  it did, or, if it cannot, hand the item to its judgement path saying what it did.
- **`open`.** Nothing is settled: the program keeps waiting, on its working assumption if it has one. If it had acted
  on a settlement (a `reopened` took it back), it undoes what it did, or, if it cannot, hands the item to its judgement
  path saying what it did.
- **`withdrawn`.** The program no longer asks. It acts on no settlement of the item; if it had acted on one, it treats
  the change as for `open`. (Acts keeps the act open for the principal, Acts §2; the program is not bound by its
  settlement. Decisions lets a requester ignore a settlement it no longer needs, Decisions §2.)
- **`dismissed`.** As §5 says.
- **`judgement`.** The program hands the item to its judgement path (§7), with the records it holds for it and what it
  has done on it. It MUST NOT act on the settlement as if it had applied, and starts no new work on its working
  assumption once a settlement is current; work it has already done stays as it is until the judgement path answers.
- **Every change away from an `apply` it acted on** (to `judgement`, `dismissed`, `open`, `withdrawn` or another value)
  is handled as above: undo, revise, or hand over saying what was done. When what it did cannot be undone, it also
  tells the principal in a `note`.
- **Deadlines.** A program that cannot wait beyond a time it sets withdraws the item with `reason: "not_needed"` and a
  `note` saying why, and does what its terms said it would do without an answer; it never treats the time as an
  answer (core R4).
- A program MUST NOT drop a result it may not act on: when it has no judgement path it can reach, it reports the item
  to the deployment and keeps waiting.

## 7. The judgement path

- **An agent.** Where the deployment names an agent of the program's project as the judgement path, the program passes
  it the item and the records. The agent's instruction names the item and the settlement id it resolves; a later
  settlement of the item overrides it; and the program records in a `note` on the item what it did on it.
- **The person.** Where no agent is named, the judgement path is the person, asked again: the program raises a new
  decision with options and a `derived_from` relation to the first (core §7), quoting what it could not apply (as
  data: core §13). The new decision's settlement is computed as §5 says. If it too gives `judgement`, the program
  reports the item to the deployment and acts on neither.
- The judgement path never settles the program's item itself; only the principal side does (core R2).

## 8. What a program stores

- Its own need records, every revision, and the key of each item before raising it (§3).
- The records it holds for each item, durably, before it computes a result from them.
- Per item, what it last acted on (§6).
- Before it acts on a result: an intent naming the item, the settlement id and the value. On restart it finds each
  intent it has not marked done and checks what it did, or uses the settlement id as the action's idempotency key, so
  that it acts at most once on a settlement and never forgets one.
- The items it has handed to its judgement path, and the transport's cursor.

A program acknowledges records on the transport only after it has stored them and the intents of the results it will
act on.

## 9. The principal side

A principal side the deployment configures for this binding knows which requesters are programs.

- When it presents a decision from a program requester, it SHOULD show the options as the way to answer, and say that
  only the option chosen is acted on: text added to the answer, or a `note`, sends the item back to the person or an
  agent instead of being carried out.
- When it presents an act from a program requester, it SHOULD say that the program acts on `done` and `dropped` alone.
- It delivers settlements to the program's project like any other (core §8, Decisions §5).

A program MUST NOT rely on a principal side the deployment has not configured for this binding (§2).

## 10. Conformance

### 10.1 Conformance classes

- A **conforming program requester of Acts** follows core §12 and Acts §7.1, and §2 to §4 and §6 to §8 of this binding.
- A **conforming program requester of Decisions** follows core §12 and Decisions §7.1 except Decisions §5's rule that
  the requester applies by judgement where §5 here gives `apply`, and §2, §3 and §5 to §8 of this binding.
- A **conforming principal side for program requesters** is a conforming principal side of each extension it
  implements, and follows §9.

### 10.2 Conformance suite

[`conformance/`](conformance/) holds JSON fixtures; its [README](conformance/README.md) documents the format.

| File | Exercises |
|---|---|
| `apply.json` | §4 and §5: the records one program holds for one item → its result |

A program requester also runs the suite of each extension it uses as a requester (Acts §7.2, Decisions §7.2). §6 to §8
have no fixtures yet.

## 11. Security considerations

The [core considerations](../core/SPEC.md#13-security-and-privacy-considerations) apply. In addition:

- **Code acts at once.** An agent might notice that an answer makes no sense; a program does not. Hence the narrow
  result (§4, §5): forks, stale terms, terms another party wrote, authority the program did not accept, text that says
  more than an option, and `already_done` all go to judgement.
- **Other requesters of the project.** Any party with the project's requester role may emit need records for its items
  (core §1), and an id reused with greater content displaces the program's own record (core §10). Applicable terms are
  only the program's own (§1), and a need record by another party sends the item to judgement (§4, §5).
- **Options are the program's contract.** The program decides which options it offers, and so what it may be told to
  do. It SHOULD offer only options whose effect it can undo, or say in `terms.text` which cannot be undone; it never
  proceeds on one that cannot as a working assumption (§3). It SHOULD NOT add to the accepted authority kinds of an
  item whose options cannot be undone.
- **The records are only as trustworthy as their path.** A compromised principal side can settle anything (core §13),
  and a relay is trusted only as far as it authenticated the senders it carries (Transport §10).
- **Text is untrusted input** (core §13). What a program passes to its judgement path, and quotes in a new decision,
  is data, and its readers treat it so.

## 12. Open issues

- **Naming the binding in the extensions.** Core §11 item 7 has an extension document define any binding that applies
  records mechanically; Acts §5 calls the Markdown binding "the binding of this extension that applies records
  mechanically"; Decisions §5 has every requester apply by judgement. Acts and Decisions 0.7 would name this binding
  and the exception it makes.
- **Fixtures for §6 to §8**: sequences of arrivals and the action expected at each (act, undo, hand over, none).
- **Answers whose text repeats the label in other words.** §5 compares `answer.text` with the label exactly; a
  principal side that writes other text for an option sends every such answer to judgement.

# Principal Handoff: Transport 0.6

| | |
|---|---|
| Status | Experimental (proposal, not released) |
| Version | 0.6 (unreleased) |
| Carries | Records of the [core](../core/SPEC.md) and of every extension and module, unchanged |
| License | Apache-2.0 |
| Conformance suite | Not yet (§9.2 gives its format) |
| Reference | Not yet |

## Abstract

The [core](../core/SPEC.md) defines records and leaves transport open: "Any transport with at-least-once delivery and
authenticated senders will do" (core §10). That freedom has a cost: a requester and a principal side written by
different people have to agree on an interface before they can exchange a single record. This document defines one.

It has two layers. §3 to §7 define three operations (send records, fetch a project's records from a cursor, and
acknowledge what was fetched) and the duties that make them meet the core: at-least-once delivery, authenticated
senders, delivery to the project rather than a session, and a log that a party can read in full, which for parties
using this transport answers core §15's open issue on completeness. §8 maps the operations onto HTTP. A mapping onto
MCP tools is to follow (§11) and uses the same operations, so that a party can offer both.

This is a transport, not a binding in the sense of core §11: it carries the records of every extension and module,
reads no member beyond those §2 names, and applies nothing.

## Table of contents

1. [Conventions and terminology](#1-conventions-and-terminology)
2. [Model](#2-model)
3. [Identity](#3-identity)
4. [Send](#4-send)
5. [The log and fetch](#5-the-log-and-fetch)
6. [Acknowledge](#6-acknowledge)
7. [Delivery and versions](#7-delivery-and-versions)
8. [HTTP mapping](#8-http-mapping)
9. [Conformance](#9-conformance)
10. [Security considerations](#10-security-considerations)
11. [Open issues](#11-open-issues)

## 1. Conventions and terminology

The key words in this document are to be interpreted as in the [core](../core/SPEC.md#1-conventions-and-terminology),
which also defines *party identifier*, *principal side*, *requester*, *project*, *item* and *record*. This document
is normative for parties that use this transport. It has no `ext` value: it changes no record, and parties that use
another transport are unaffected by it. It adds:

**Server**
: The principal side, which keeps the log (§5) and answers the operations.

**Client**
: Any other party that uses the transport: a requester, an agent emitting claims, relations or notes, a registrar,
another implementation acting as the principal side (core §6), or a platform relaying for several of these (§3).

**Credential**
: What a client presents with each operation, which the server verifies (§3). How credentials are issued, rotated and
revoked is the deployment's.

**Log**
: The server's append-only sequence, per project, of the records it holds about that project (§5).

**Position**
: A record's place in a project's log. A **cursor** names a position; it is opaque to the client.

## 2. Model

A deployment has one server per principal side. Clients send it records (§4) and fetch from it what it holds about
the projects they serve (§5). Nothing is pushed to a client: a record is delivered once the client can fetch it
(§7), so clients need no address of their own and may be offline for any length of time.

The server reads these members of a record, and no others: `project`, `ext`, `origin`, `id`, `by`. Everything else it
validates and folds as the core and its extensions say, in its role as the principal side; the transport adds no
rule about it.

Where more than one implementation acts as the principal side (core §6), one of them is the server and the others are
clients: each sends the settlement-register records it makes (§4), and fetches those of the server and of the
others (§5). Core §6's "deliver ... to the others ... before it reports the record to the person as made" is met
when the send of that record returns `accepted`.

## 3. Identity

The core requires that "Transports MUST authenticate the sender, and receivers MUST check that `by` is the
authenticated sender and that its role may emit the record" (core §13). This transport authenticates the credential.
The deployment configures, for each credential, the party identifiers it authenticates: usually one; several for a
platform that relays records for its projects' agents and its registrar, having authenticated them itself. A record
sent with a credential is from an authenticated sender when its `by` is one of the party identifiers configured for
that credential.

- The server MUST verify the credential on every operation, and MUST refuse a record whose `by` is not configured for
  the credential, or whose `origin` the party named by `by` does not hold in the record's `project` (core §1, §3).
- The server MUST NOT accept, from a client, a record whose `origin` is `principal` unless `by` is configured as an
  implementation acting as the principal side. A credential configured for any party that holds the requester role
  MUST NOT also be configured for such an implementation (core R1–R3, R6).
- The server MUST refuse a fetch or an acknowledgement for a project in which no party configured for the credential
  holds a role.
- A party identifier never comes from a member of the request other than the credential: not from a header, a query
  parameter or the body.

## 4. Send

A client sends one or more records. The server answers with one result per record, in the order sent:

| `status` | Meaning | Client does |
|---|---|---|
| `accepted` | Durably stored and appended to the log (§5) before the answer was returned. | Stops sending it |
| `duplicate` | A record identical to it (the same JSON value) with the same (`ext` name, `project`, `origin`, `id`) is already in the log. | Stops sending it |
| `kept` | Valid under the core, but of a version or extension the server doesn't implement (core §4, §6): stored and appended, not acted on. | Stops sending it |
| `invalid` | Fails validation (core §4, §5 and the extension's rules for the version it names). `errors` lists why. Not stored. | Doesn't send it again; reports it |
| `not_authorised` | Refused under §3. Not stored. | Doesn't send it again; reports it |
| `too_large` | Exceeds a limit the server states (§8.6). Not stored. | Doesn't send it again; reports it |

- **At-least-once.** A send whose answer the client didn't receive, or that failed as a whole (§8.5), accepted none of
  its records. The client MUST send each record again, unchanged and with the same `id`, with backoff, until it gets one
  of the results above for it (core §10). Sending a record again is always safe: the server answers `duplicate`.
- **Durability.** `accepted`, `duplicate` and `kept` mean the record survives a restart of the server. This is "the
  transport accepting it" (core §6, §10).
- **One record, one result.** Each record is judged alone: one invalid record does not refuse the others of the send.
- A record with an id already in the log under different content is judged as any other. If valid, it is `accepted`
  and appended; which of the two every reader keeps is core §10's rule, which the server SHOULD report.

## 5. The log and fetch

### 5.1 The log

For each project it serves, the server keeps a log of positions, each holding one record whose `project` is that
project.

- The log holds every record the server answered `accepted` or `kept` about the project, and every record the server
  made about it, as sent: the same JSON value, unknown members included (core §4, §14). It holds nothing else, and no
  record twice.
- A record the server makes is appended only once the server will not retract it. A record that may still be taken
  back (a settlement held for an undo window, core §10) stays out of the log until then; appended, it is sent, and is
  changed only by a later record that supersedes it.
- Positions are assigned in the order appends commit, and a position is never reused, reassigned or removed while the
  server serves the project. A record that commits later never takes a position before one a client may already have
  fetched past.

### 5.2 Fetch

A client asks for a project's records after a cursor, or from the beginning without one, with an optional limit and
an optional time to wait. The server answers with records in log order, the cursor of the last position returned (or
the one given, when none is), whether more follow, and the client's acknowledged cursor (§6).

- The server MUST return records in log order with none skipped: fetching from the beginning and following each
  answer's cursor until no more follow returns every record in the log at the time of the last answer.
- An answer with no records is valid. With a time to wait, the server MAY hold the answer until a record is appended
  or the time passes, whichever is first; it MAY answer sooner.
- What a fetch returns is the log, filtered as §7 says. Records are returned as §7 says for versions.
- A cursor the server does not recognise is refused (§8.5); the client fetches from the beginning.
- **Completeness.** A client that has fetched a project's log to its end holds every record the server held about that
  project at that time, apart from those §7 filters. This is the completeness core §15 leaves open, for parties that
  use this transport.

## 6. Acknowledge

A client tells the server that it has durably taken the records of a project up to a cursor. The server keeps, per
project and credential, the greatest cursor so acknowledged, and returns it with every fetch.

- An acknowledgement is how a project, rather than one of its sessions, keeps its place: a new session, or a
  different process of the same platform, resumes from the acknowledged cursor instead of fetching from the beginning.
- An acknowledgement changes no record, no register and no state, and is not a receipt: a record is delivered when it
  can be fetched (§7), whether or not anyone acknowledges it.
- An acknowledgement of a cursor before the one already acknowledged is ignored.
- A client SHOULD acknowledge only after it has durably stored, or applied, what it fetched.

## 7. Delivery and versions

- **Delivery.** A record is delivered to a project (core §8) once a fetch by a party holding a role in that project
  can return it. The server's duty to deliver its records to the project, not to a session (core §8), is met by
  appending them to the project's log. Clients SHOULD fetch when a session starts and before relying on a working
  assumption.
- **What a fetch returns.** To a party holding a role in a project, the server returns the project's log as it is:
  the need records (a later session needs the current one to amend it), the settlements, claims, relations and
  notes. The core already requires that what the principal side sends a project carries only what that project may
  know (core §8, §13); the server makes that true when it makes the record, and never returns a record of another
  project.
- **Versions.** Which version of each extension a party speaks is configured, per role, project and extension (core
  §14); this transport negotiates nothing. The server returns a record it made in the version configured for the
  fetching party, converted as core §14 says when it implements two versions; it returns every other record as it
  was sent, never in a converted form (core §14, item 2).

## 8. HTTP mapping

### 8.1 Base URL and media type

A server has one base URL, which the deployment configures in each client; the paths below are relative to it. Bodies
are JSON (RFC 8259, I-JSON, RFC 7493) in UTF-8, of media type `application/json`. A member name that appears twice in
one record makes that record invalid; anywhere else in a request, the request.

### 8.2 Authentication

- The server MUST be reached over HTTPS (RFC 9110, TLS), except on the loopback interface of one machine.
- The client presents its credential as `Authorization: Bearer <token>` (RFC 6750): a static token the deployment
  issued, or an OAuth 2.0 access token (RFC 6749) the server validates, including its audience (RFC 8707). Which one
  is the deployment's.

### 8.3 Send: `POST records`

Body: `{"records": [<record>, ...]}`, at least one record.

Answer: `200` with `{"results": [{"id": <the record's id, or null if it has none>, "status": <§4>, "errors"?: [<string>,
...]}, ...]}`, one entry per record, in the order sent. A `200` answer is the only one that accepts records.

### 8.4 Fetch and acknowledge

`GET records?project=<name>[&after=<cursor>][&limit=<n>][&wait=<seconds>]`

Answer: `200` with `{"records": [...], "cursor": <cursor>, "more": <boolean>, "acked": <cursor or null>}`.

- `cursor` is a string or a non-negative integer, which the client passes back unchanged as `after`. Without `after`,
  the log is read from the beginning.
- `limit` is at least 1; the server MAY return fewer. `wait` is at most 60; the server MAY treat a larger one as 60.

`POST records/ack` with `{"project": <name>, "through": <cursor>}`. Answer: `200` with `{"acked": <cursor>}`.

### 8.5 Errors

| Code | When | Client does |
|---|---|---|
| `400` | The request as a whole is malformed: not JSON, no `records` array, an unknown cursor (`{"error": "unknown_cursor"}`), a project name that does not match core §1 | Doesn't send it again unchanged; fetches from the beginning on `unknown_cursor` |
| `401` | No credential, or one the server does not verify | Reports it |
| `403` | A fetch or acknowledgement for a project the credential holds no role in (§3) | Reports it |
| `413` | The body exceeds the server's limit | Sends fewer records at a time |
| `429`, `503` | The server is busy (`Retry-After` MAY say for how long) | Sends again after the time, or with backoff |
| other `5xx`, no answer | — | Sends again with backoff (§4) |

An answer other than `200` accepted nothing.

### 8.6 Limits

The server SHOULD bound the records per send, the size of a record, and the records per project per hour (core §13),
and MAY say its limits in the answer to `GET limits`: `{"records_per_send": <n>, "record_bytes": <n>}`.

### 8.7 Example

A requester sends a Decisions `raised`; the principal side settles it; a later session fetches and acknowledges.

```http
POST /ph/records HTTP/1.1
Host: assistant.example
Authorization: Bearer 9b1f…
Content-Type: application/json

{"records": [{"ph": "0.6", "ext": "decisions/0.6", "project": "garden", "origin": "requester",
  "by": "agent:garden", "id": "r:water-schedule", "type": "raised", "key": "water-schedule",
  "ts": "2026-11-28T09:00:00Z", "terms_rev": 1,
  "terms": {"text": "Water twice a day in the dry season, or once?",
            "options": [{"id": "twice", "label": "Twice a day"}, {"id": "once", "label": "Once a day"}],
            "default": "once"}}]}
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"results": [{"id": "r:water-schedule", "status": "accepted"}]}
```

```http
GET /ph/records?project=garden&after=41&wait=30 HTTP/1.1
Host: assistant.example
Authorization: Bearer 9b1f…
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"records": [{"ph": "0.6", "ext": "decisions/0.6", "project": "garden", "origin": "principal",
  "by": "assistant", "id": "s:water-schedule:1", "type": "settled", "key": "water-schedule", "…": "…"}],
 "cursor": 42, "more": false, "acked": 41}
```

```http
POST /ph/records/ack HTTP/1.1
Host: assistant.example
Authorization: Bearer 9b1f…
Content-Type: application/json

{"project": "garden", "through": 42}
```

## 9. Conformance

### 9.1 Conformance classes

- A **conforming server** implements §3 to §8 for the principal side it acts as, and is a conforming principal side of
  each extension it implements (core §12).
- A **conforming client** sends as §4 says, fetches as §5 says, and acknowledges only what it has durably stored or
  applied (§6).

### 9.2 Conformance suite

Not yet written. It will hold JSON cases, each a sequence of steps (a credential, an operation and its arguments)
with the expected answers, run against a server over HTTP, including: retries and `duplicate`; per-record results in
one send; `by` not configured for the credential; a project the credential holds no role in; fetching from the
beginning and from a cursor under appends that commit out of order; `wait`; and acknowledgements that go backwards.

## 10. Security considerations

The [core considerations](../core/SPEC.md#13-security-and-privacy-considerations) apply. In addition:

- **A relaying credential is as strong as the relay.** A credential configured for several parties lets whoever holds
  it send as any of them. The relay MUST authenticate the parties it sends for before it sends as them, MUST keep their
  records apart by project, and its credential is a secret to be kept like the principal side's own.
- **Settling credentials.** A credential configured for an implementation acting as the principal side can settle
  every item it may fetch. It is never given to an agent (§3).
- **Fetching reads everything about a project.** A party that may fetch a project's log reads every record about it,
  from every party. Deployments give a credential roles only in the projects it serves.
- **Waiting answers hold connections.** Servers SHOULD bound the waiting fetches per credential.
- **Text is untrusted input** (core §13), including text in `errors`.

## 11. Open issues

- **An MCP mapping**, the same operations as MCP tools (a draft exists, not yet published).
- **Notifying a client** that its project's log has grown, without the client asking. A callback needs a second
  authentication design, from server to client; until then clients fetch, with `wait` when they want to know soon.
- **A principal side reading every project** at once, rather than one project per fetch.
- **Whether core §13's "the authenticated sender"** admits a credential configured for several parties (§3), or
  intends one party per credential. This document reads it as the former, since core §1 leaves to the deployment
  which parties hold which roles, and a registrar already acts on the requester's behalf.

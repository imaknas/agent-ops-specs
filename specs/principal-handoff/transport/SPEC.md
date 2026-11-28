# Principal Handoff: Transport 0.1

| | |
|---|---|
| Status | Experimental (proposal, not released) |
| Version | 0.1 (unreleased), its own line: it carries every version of the family's records |
| Carries | Records of the [core](../core/SPEC.md) and of every extension and module, unchanged |
| License | Apache-2.0 |
| Conformance suite | Not yet (§9.2 gives its format) |
| Reference | Not yet |

## Abstract

The [core](../core/SPEC.md) defines records and deliberately no transport: "Any transport with at-least-once delivery
and authenticated senders will do" (core §10). That freedom has a cost: a requester and a principal side written by
different people have to agree on an interface before they can exchange a single record. This companion document
defines one such transport. The family still defines none; parties that use another are unaffected by this one.

It has two layers. §3 to §7 define three operations (send records, fetch a project's records from a cursor, and
acknowledge what was fetched) and the duties that make them meet the core: at-least-once delivery, authenticated
senders, delivery to the project rather than a session, and a log a party can read in full, which for parties using
this transport answers core §15's open issue on completeness. §8 maps the operations onto HTTP. A mapping onto MCP
tools is to follow (§11) with the same operations, so that a party can offer both.

This is a transport, not a binding in the sense of core §11: it applies nothing, and reads records only as §2 says.

## Table of contents

1. [Conventions and terminology](#1-conventions-and-terminology)
2. [Model](#2-model)
3. [Identity](#3-identity)
4. [Send](#4-send)
5. [The log and fetch](#5-the-log-and-fetch)
6. [Acknowledge](#6-acknowledge)
7. [Delivery, authentication of fetched records, and versions](#7-delivery-authentication-of-fetched-records-and-versions)
8. [HTTP mapping](#8-http-mapping)
9. [Conformance](#9-conformance)
10. [Security considerations](#10-security-considerations)
11. [Open issues](#11-open-issues)

## 1. Conventions and terminology

The key words in this document are to be interpreted as in the [core](../core/SPEC.md#1-conventions-and-terminology),
which also defines *party identifier*, *principal side*, *requester*, *project*, *item*, *record*, *held* and *kept*
(core §6). This document is normative for parties that use this transport. It has no `ext` value and changes no
record. It adds:

**Server**
: The principal side, which keeps the log (§5) and answers the operations.

**Client**
: Any other party that uses the transport: a requester, an agent emitting claims, relations or notes, a registrar,
another implementation acting as the principal side (core §6), or a platform relaying for several of these (§3).

**Credential**
: What a client presents with each operation, which the server verifies (§3). How credentials are issued, rotated and
revoked is the deployment's.

**Log**
: The server's append-only sequence, per project, of the records it delivers about that project (§5).

**Position**
: A record's place in a project's log. A **cursor** names a position. It is opaque: clients never compare, order or
compute cursors.

## 2. Model

A deployment has one server per principal side. Clients send it records (§4) and fetch what it delivers about the
projects they serve (§5). Nothing is pushed to a client: a record is delivered once the client can fetch it (§7), so
clients need no address of their own and may be offline for any length of time.

As a transport, the server reads a record's `project`, `ext`, `origin`, `id` and `by`, and compares whole records to
find duplicates (§4). In its role as the principal side it also validates and folds records as the core and its
extensions say; the transport adds no rule about that.

Where more than one implementation acts as the principal side (core §6), one is the server and the others are clients.
Each client sends the settlement-register records it makes (§4) and fetches the others' (§5). Core §6 asks each to
deliver its settlement-register records to the others "before it reports the record to the person as made". A client
meets this when its send returns `accepted` or `duplicate` for the record; a `kept` answer to a principal-side
client's settlement means the two are configured for different versions, which it reports. The server meets it by
appending the record to the log (§5.1) before it reports the record as made.

## 3. Identity

The core requires that "Transports MUST authenticate the sender, and receivers MUST check that `by` is the
authenticated sender and that its role may emit the record" (core §13). This transport authenticates the credential.

The server knows, from the deployment's role configuration (core §1), every party and the roles it holds in each
project. The deployment also configures, for each credential, the parties it may speak for: a list of party
identifiers, or every party that the role configuration gives certain roles in certain projects (a platform that
relays records for its projects' agents and registrar, having authenticated them itself). A record sent with a
credential is from an authenticated sender when its `by` names a party the credential may speak for.

- The server MUST verify the credential on every operation, before anything else about the request. It MUST refuse a
  record whose `by` the credential may not speak for, or whose `origin` that party does not hold as a role in the
  record's `project` (core §1, §4).
- A credential configured for an implementation acting as the principal side MUST NOT be configured for any other
  party. The server MUST NOT accept, from a client, a record whose `origin` is `principal` unless `by` is such an
  implementation (core R2, R6).
- A fetch or an acknowledgement is made for one party, which the credential may speak for and which holds a role in
  the project: the party named in `as` (§5.2), or, when the credential may speak for one party only, that one. The
  server MUST refuse it otherwise. A deployment MAY give a party the right to send records in a project without the
  right to fetch its log.
- A party identifier never comes from the request except through the credential, and through `as` within what the
  credential may speak for.
- **Project names.** A log is kept per project name. A project that the role configuration names but that has no
  records yet has an empty log. A deployment that renames a project keeps serving the former name, to the parties
  configured for it, for as long as items raised under it may be settled.

## 4. Send

A client sends one or more records. The server answers with one result per record, the nth result for the nth record:

| `status` | Meaning | Transport accepted it (core §10) |
|---|---|---|
| `accepted` | Durably stored and appended to the log (§5.1). | Yes |
| `duplicate` | A record with the same RFC 8785 serialisation is already stored in the log, whatever it was answered then. | Yes |
| `kept` | Of a version or extension the server does not implement, or with no form in the version the server holds records in (core §4, §6, §14): stored and appended, not acted on. `reason` is `not_implemented` or `no_form`. | Yes |
| `invalid` | Breaks a validity rule of the core or of the extension, for the version it names. `errors` says which. Not stored. | No |
| `not_authorised` | Refused under §3. Not stored. | No |
| `too_large` | Exceeds the server's limit on the size of one record (§8.6). Not stored. | No |
| `deferred` | Over a rate limit for its project (§8.6). Not stored. | No |

- **Order of checks.** For each record the server checks, in this order: §3; its size; whether it is a `duplicate`;
  the rate limit; validity, or what makes it `kept`. The first that applies gives the result.
- **What is judged.** A record that names a version and extension the server implements is judged by every validity
  rule of the core and that extension (core §3 to §7, §11); breaking a module's structural rule never makes it
  `invalid` (core §11). A record of a version or extension the server does not implement is judged only as I-JSON
  (RFC 7493) with the members §2 names, `ext` of the form core §4 gives it, and under §3. An element of `records` that
  is not an object is `invalid`.
- **At-least-once.** A client treats an answer it did not receive, and any answer other than `200` (§8.5), as accepting
  none of the records, though the server may in fact have stored some. It MUST send each record again, unchanged (or
  re-created as core §10 allows after a crash), with backoff, until the transport accepts it. Sending again is safe: a
  stored record is answered `duplicate`.
- **Records not accepted.** The client MUST NOT drop a record answered `invalid`, `not_authorised` or `too_large`: it
  keeps it and reports it, and sends it again once the deployment or the record has changed. A corrected record MAY
  keep the id of the one refused, since a refused record is not stored and blocks no valid record with its id (core
  §10). It sends a `deferred` record again after the time the result gives, or with backoff.
- **Durability.** `accepted`, `duplicate` and `kept` mean the record survives a restart of the server, short of the
  loss §5.1 covers.
- **One record, one result.** Each record is judged alone: one record not accepted does not refuse the others.
- **Ids reused.** A valid record with the same (`ext` name, `project`, `origin`, `id`) as one stored, but other
  content, is `accepted` and appended; core §10 decides which of the two every reader keeps. The server reports such a
  reuse to the deployment unless the two differ only in `ts` (core §10), and MUST report it when their `by` differ
  (§10).

## 5. The log and fetch

### 5.1 The log

For each project it serves, the server keeps a log of positions, each holding one record whose `project` is that
project.

- The log holds every record the server has stored about the project (answered `accepted` or `kept`), and every record
  the server makes and delivers about it (core §8). A record that reached the server by another transport enters the
  log only once its sender was authenticated and its role checked as §3 requires. The log does not hold records the
  server keeps unsent: notes a module lets the principal side keep (core §8; Evidence §4), and records it has not yet
  sent (below). It holds no record twice, by §4's `duplicate`.
- A record a client sent is stored as it was sent: the same JSON value, unknown members included (core §4, §14). A
  record the server makes is stored in the form of the version the server holds records in (core §14, item 2), and
  converted only when returned (§7).
- A record the server makes is appended only once the server will not retract it. A record that may still be taken
  back (a settlement held for an undo window, core §10) stays out of the log until then, and the server does not report
  it to the person as made before it is appended; until then other implementations acting as the principal side do
  not see it. Appended, it is sent: an undo after that is a new record that supersedes it (core §10). The undo window
  is therefore a delay before delivery.
- Positions are assigned in the order appends commit, and a position is never reused, reassigned or removed while the
  server serves the project. A record that commits later never takes a position before one a client may already have
  fetched past. (A server can do this by serialising the appends of each project, or by returning only positions below
  the lowest one not yet committed.)
- **A log that lost records.** A server that restores an older copy of a log, or otherwise loses records it answered
  `accepted`, MUST start a new generation of the log: cursors of the old one become unknown (§8.5) and its
  acknowledgements are dropped. A client that gets an unknown cursor fetches from the beginning and sends again every
  record it made that the log no longer has; those it still has come back `duplicate`.

### 5.2 Fetch

A client asks for a project's records after a cursor, or from the beginning without one, for one party (§3), with an
optional limit and an optional time to wait. The server answers with records in log order, and:

- `cursor`: the cursor of the last position returned; the cursor given, when none is returned; or null, when nothing
  is returned and no cursor was given.
- `more`: whether records follow. When `more` is true, the answer holds at least one record.
- `acked`: the cursor acknowledged for the project and that party (§6), or null.

Rules:

- The server MUST return records in log order with none skipped: fetching from the beginning and following each
  answer's cursor until `more` is false returns every record in the log at the time of the last answer.
- An answer with no records is valid. With a time to wait, and no record after the cursor, the server MAY hold the
  answer until a record is appended or the time passes; it MAY answer sooner. It does not wait when it has records to
  return. Before answering a held fetch it checks the credential again.
- A fetch returns records of every origin, the client's own included: a client that has its own records already skips
  them itself. Fetching a part of the log would let a client fold, and acknowledge, less than the log holds.
- A cursor that names no position of this log, or of its current generation (§5.1), is refused (§8.5); the client
  fetches from the beginning.
- **Completeness.** A client that holds every record of a project's log from the beginning to its end, fetched now or
  in earlier fetches, holds every record the server delivers about that project at that time. This is the
  completeness core §15 leaves open, for parties that use this transport.

## 6. Acknowledge

A client tells the server that it has durably taken the records of a project up to a cursor. The server keeps, per
project and party (§3), the cursor so acknowledged, and returns it with every fetch for that party.

- An acknowledgement is how a project, rather than one of its sessions, keeps its place: a new session, or another
  process of the same platform, resumes from the acknowledged cursor. Resuming is a convenience: completeness (§5.2)
  still needs every record from the beginning, fetched now or held from earlier fetches.
- An acknowledgement changes no record, no register and no state, and is not a receipt: a record is delivered when it
  can be fetched (§7), whether or not anyone acknowledges it.
- A client MUST acknowledge only what it has durably stored or applied.
- The cursor MUST name a position of this log in its current generation; one that does not is refused as unknown
  (§8.5). One before the cursor already acknowledged is ignored.

## 7. Delivery, authentication of fetched records, and versions

- **Delivery.** A record is delivered to a project (core §8) once a fetch for a party that holds a role in the project,
  and the right to fetch its log, can return it. The server's duty to deliver its records to the project, not to a
  session (core §8), is met by appending them to the project's log. Clients SHOULD fetch when a session starts and
  before relying on a working assumption.
- **What a fetch returns.** The project's log (§5.1): the need records (a later session needs the current one to amend
  it), settlements, claims, relations and notes, whichever party of the project made them. The core already requires
  that what the principal side sends a project carries only what that project may know (core §8, §13); the server
  makes that true when it makes the record, and never returns a record of another project.
- **Authentication of fetched records.** Every record in the log came from a sender authenticated as §3 says, or is the
  server's own. A client that fetches over this transport treats the `by` of a fetched record as the authenticated
  sender, and its role as checked (core §13): the server's check under §3 stands in for its own. It still MUST refuse
  a fetched record whose `origin` is `principal` and whose `by` is not a party it is configured to know as the principal
  side (core R6), and validates every record as the core says.
- **Versions.** Which version of each extension a party speaks is configured, per role, project and extension (core
  §14); this transport negotiates nothing. The server returns a record it made in the version configured for the
  fetching party's role in the project, converted as core §14 says when it implements two versions; a deployment MUST
  NOT configure different versions for two roles one party holds in one project. It returns every other record as it
  was sent, never in a converted form (core §14, item 2). Conversion never changes a record's position. A relay fetches
  once per project, for one party of the project: all parties holding a role there read the same log.

## 8. HTTP mapping

### 8.1 Base URL, media type and query strings

A server has one base URL, ending in `/`, which the deployment configures in each client; the paths below are
appended to it. Bodies are JSON (RFC 8259, I-JSON, RFC 7493) in UTF-8, of media type `application/json`. In query
strings, values are percent-encoded as RFC 3986 says, and `+` stands for itself, not a space. A parameter other than
those §8.4 lists, or one given twice, is a `bad_parameter`.

### 8.2 Authentication

- The server MUST be reached over HTTPS (RFC 9110, TLS). Clients MUST verify the server's certificate against the
  configured base URL, and MUST NOT follow redirects. On one machine, a deployment MAY instead use a Unix domain socket
  whose file permissions let only the server listen and only configured clients connect; plain HTTP on a TCP loopback
  port authenticates no server, and is not conforming.
- Servers MUST check `Host` against the base URL, and send no CORS headers.
- The client presents its credential as `Authorization: Bearer <token>` (RFC 6750): either a static token the
  deployment issued, or an OAuth 2.0 access token (RFC 6749). The server validates an access token as RFC 9068 says,
  its issuer, audience, expiry and signature included, and maps it to a credential by issuer and subject together, or
  by client id. Which kind of token is used is the deployment's.

### 8.3 Send: `POST records`

Body: `{"records": [<record>, ...]}`, with 1 to the server's maximum number of records.

Answer: `200` with `{"results": [<result>, ...]}`, the nth result for the nth record. A result is `{"status": <§4>,
"id"?: <the record's id, when it has a string id>, "reason"?: <for kept>, "errors"?: [<error>, ...], "retry_after"?:
<integer seconds, for deferred>}`. Within a record, a member name that appears twice or a value that is not I-JSON
makes that record `invalid`; elsewhere in the body, the request `malformed`.

### 8.4 Fetch and acknowledge

`GET records?project=<name>[&after=<cursor>][&as=<party>][&limit=<n>][&wait=<seconds>]`

Answer: `200` with `{"records": [...], "cursor": <string or null>, "more": <boolean>, "acked": <string or null>}`.

- A cursor is a string of 1 to 256 characters from `A`–`Z`, `a`–`z`, `0`–`9`, `-`, `.`, `_` and `~`, which the
  client passes back unchanged as `after`. Without `after`, the log is read from the beginning.
- `limit` is an integer of at least 1. Without it, or above the server's maximum, the server returns at most its
  maximum, which is at least 100. `wait` is an integer from 0 to 60.
- `as` is required when the credential may speak for more than one party (§3).

`POST records/ack` with `{"project": <name>, "through": <cursor>, "as"?: <party>}`. Answer: `200` with `{"acked":
<cursor>}`, the cursor now acknowledged.

### 8.5 Errors

An error answer is `{"errors": [<error>, ...]}`. An error, here and in an `invalid` result, is `{"code": <string>,
"message": <string>, "path"?: <JSON Pointer, RFC 6901>}`. `message` is for people and is untrusted text (core §13).

| Code | `code` | When | Client does |
|---|---|---|---|
| `400` | `malformed` | The body is not JSON, has no `records` array, has an empty one, or breaks §8.3 outside a record | Fixes the request; keeps its records |
| `400` | `bad_parameter` | A query or body parameter missing, out of range, of the wrong type, unknown or repeated; a project name that does not match core §1; `as` missing where required | Fixes the request; keeps its records |
| `400` | `unknown_cursor` | A cursor that names no position of the log's current generation (§5.1, §6) | Fetches from the beginning (§5.1) |
| `401` | `unauthenticated` | No credential, or one the server does not verify | Keeps its records and reports it |
| `403` | `no_role` | A fetch or acknowledgement for a party the credential may not speak for, or that holds no role in the project, or lacks the fetch right (§3) | Reports it |
| `413` | `too_large` | The body exceeds the server's limit, or holds more records than its maximum per send | Sends fewer records at a time |
| `429`, `503` | `busy` | The server is busy; `Retry-After` (RFC 9110) MAY say for how long | Sends again after that time, or with backoff |
| other `5xx`, no answer | | | Sends again with backoff (§4) |

Servers SHOULD log a `no_role` with the credential and project, so that a missing configuration can be found.

### 8.6 Limits

The server SHOULD bound the records per send, the size of a record, the records per project per hour (`kept` records
included, core §13), the records per answer, and the waiting fetches per credential and project.

### 8.7 Example

A requester sends a Decisions `raised`, the principal side settles it, and a later session fetches the settlement and
acknowledges it. The records are complete and valid under Decisions 0.6, with `person:owner` as the principal
identifier; the credential speaks for `agent:garden` alone.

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

{"results": [{"status": "accepted", "id": "r:water-schedule"}]}
```

The record took position `g7.41`. Later, a new session fetches from there:

```http
GET /ph/records?project=garden&after=g7.41&wait=30 HTTP/1.1
Host: assistant.example
Authorization: Bearer 9b1f…
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"records": [{"ph": "0.6", "ext": "decisions/0.6", "project": "garden", "origin": "principal",
  "by": "assistant", "id": "s:water-schedule:1", "type": "settled", "key": "water-schedule",
  "ts": "2026-11-28T18:30:00Z", "outcome": "decided",
  "answer": {"option": "twice", "text": "Twice, while it stays this dry."},
  "authority": {"kind": "principal", "decider": "person:owner"}, "terms_rev": 1,
  "terms_digest": "sha-256:905153497ecc6db4dfd54c615e37dfe36d18abf67a88f41c95139941509e6200"}],
 "cursor": "g7.42", "more": false, "acked": "g7.41"}
```

```http
POST /ph/records/ack HTTP/1.1
Host: assistant.example
Authorization: Bearer 9b1f…
Content-Type: application/json

{"project": "garden", "through": "g7.42"}
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"acked": "g7.42"}
```

## 9. Conformance

### 9.1 Conformance classes

- A **conforming server** implements §2 to §8 for the principal side it acts as, and is a conforming principal side of
  each extension it implements (core §12).
- A **conforming client** authenticates the server and presents its credential as §8.2 says, sends as §4 says,
  fetches and names its party as §3 and §5 say, checks fetched records as §7 says, and acknowledges only what it has
  durably stored or applied (§6).

### 9.2 Conformance suite

Not yet written. It will hold JSON cases, each a sequence of steps (a credential, an operation and its arguments)
with the expected answers, run against a server over HTTP, including: retries and `duplicate`; per-record results in
one send, and the order of checks; `kept` for a version the server does not implement; an id reused with other
content; `by` the credential may not speak for; a `principal` origin from a client; `as` missing or not allowed; a
project the credential holds no role in; fetching from the beginning and from a cursor while appends commit out of
order; `wait`; a new log generation; and acknowledgements that go backwards or name no position.

## 10. Security considerations

The [core considerations](../core/SPEC.md#13-security-and-privacy-considerations) apply. In addition:

- **The server vouches for every fetched record.** Because clients take a fetched record's `by` as authenticated
  (§7), a compromised server can forge any party's records, need records included, not only settlements as core §13
  expects of a compromised principal side. Only records signed with each sender's own credential would remove this;
  core §15's open profile covers the principal's proofs, not other parties'.
- **A relaying credential is as strong as the relay.** A credential that may speak for several parties lets whoever
  holds it send as any of them. The relay MUST authenticate the parties it sends for before it sends as them, MUST keep
  their records apart by project, and MUST return a project's fetched records only to parties it has authenticated as
  holding a role in that project. Its credential is a secret, kept like the principal side's own.
- **Settling credentials.** A credential configured for an implementation acting as the principal side can settle
  every item it may fetch. It is configured for nothing else (§3), and SHOULD NOT be held by a process that accepts
  records from agents.
- **Ids reused across parties.** Ids are scoped by origin, not by party, so one requester can displace another's
  record of the same origin by reusing its id with greater content (core §10). The server reports such a reuse when
  the two `by` differ (§4).
- **Fetching reads everything about a project.** A party that may fetch a project's log reads every record about it,
  from every party of the project, including what agents wrote in their claims and notes. Deployments give a
  credential roles only in the projects it serves, and the fetch right only where it is needed (§3).
- **Order of checks.** The server checks the credential and §3 before anything else (§4), so that its answers tell a
  party nothing about projects it holds no role in.
- **Waiting answers hold connections**, and `kept` records of unknown extensions take space and reach every fetcher:
  §8.6's limits cover both.
- **Text is untrusted input** (core §13), including the `message` of errors.

## 11. Open issues

- **An MCP mapping**, the same operations as MCP tools (a draft exists, not yet published).
- **Notifying a client** that a project's log has grown, without the client asking. A callback needs a second
  authentication design, from server to client; until then clients fetch, with `wait` when they want to know soon.
- **Fetching several projects in one call**, for a principal-side client or a relay serving many projects, which
  today makes one fetch per project.
- **Starting from the end of a log**, for a client that has received the same records another way before and wants
  only new ones, without fetching them all.
- **Revocation.** What happens to records in the log that were accepted under a credential later found compromised.
- **Whether core §13's "the authenticated sender"** admits a credential that may speak for several parties (§3), and a
  server vouching for the records a client fetches (§7). This document reads it so, since core §1 leaves to the
  deployment which parties hold which roles, and a registrar already acts on the requester's behalf.

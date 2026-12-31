# Platform Index 1.1.0 · offline guide

This internal candidate answers PI-001 for the frozen 2026-12-29 snapshot.
It grants no trust, installation assurance or redistribution rights. In a fresh
kit extraction run `python -I -B replay.py` with Python 3.11–3.13.
Run `python -I -B replay.py rehearse` for the Runtime, Integration, Observation and Atlas projections and dated support transition. No external packages or network are needed. Verify the archive digest from
a separate delivery record first. Internal checksums detect accidental drift.

## Windows channel hold since adapter revision 3

This internal, unqualified adapter leaves the 1.1.0 selection, schema, rules and Engine
unchanged. For Windows 11 Home 24H2 (`p7ec1`), the frozen `channel` field
comes from lifecycle claim `c-p7ec1-win` revision 1. Its dependency cites
the 24H2 row and Modern Lifecycle note. The term “Modern channel” in the
historical acceptance review is ambiguous. A lifecycle policy cannot settle
a servicing channel comparison. The build binding supplies no separate
channel field. No replacement value is selected.

* `evaluate` reports a null actual value and an unknown term for both
  `eq` and `ne`, including “Modern” and “General Availability Channel”.
  `filter` applies the same rule. Independent mandatory failures and
  successful alternative paths remain decisive. Unavailable evidence keeps
  its own reason. This hold does not change the separate `standard` and
  `LTS` selectors for `lifecycle`.
* `inspect` retains the historical observation for replay. Read the
  top-level `adapter` warning before using the row. `compare` withholds the
  affected side and equality as null, even for two names of the same row.
  The warning identifies the adapter revision, ID, field and reason. Input
  and operation digests refer to the underlying common call. The raw
  Engine and export reproduce the old representation and must not be used
  for servicing decisions.

For example, run `python -I -B replay.py evaluate '{"id":"p7ec1","requirements":[[["channel","eq","Modern"]]]}'`
inside this candidate kit. Expect `unknown`. Pin the adapter Git revision
and archive digest separately. To reproduce the earlier answers use the
unchanged adapter and inventory at `a0ce9379a572382aa6ad43ec822988edee1cf9cc`.
Any replacement requires distinct reviewed scope and evidence for policy
and servicing, updated claim and projection revisions, independent operation
review and both protected checks on that candidate. This hold grants no
new qualification or distribution rights.

## Requirement validation in adapter revision 4

Before evaluating row facts, `evaluate` and `filter` check every mandatory path.
Each field must admit at least one typed value satisfying all its terms.
An impossible path rejects the entire request with a field and a one-based
path number, even when another path could succeed. The CLI returns an
error without a verdict or partition. A request can be valid even when
no row in this inventory matches.

For example, asking for `channel eq Modern` and `channel ne Modern` in the
same path is invalid. Put those terms in separate paths and each remains
unknown on `p7ec1`. Compatible repetitions retain their order and individual
evidence. Separate paths can specify different values for the same field.
Earlier adapters could report a contradiction for two different required
OS values on a known row. To test a mismatch, replace the original value
with the other value. Supplying both now gives a validation error.

* Equality must agree with exclusions, bounds and required list members.
  List equality preserves order. Multiple membership tests are allowed.
* Exclusions cannot exhaust both booleans or a bounded integer interval.
  Numeric dates count actual Gregorian days. `released` and `releaseDay`
  represent the same date, as do `supportEnd` and `endDay`.
* Dotted minimum versions for a field must share a component count and
  leave a possible version. An exact version in the same path must satisfy
  those minima. On a valid request, an incomparable stored version still
  yields an unknown term.

Successful CLI responses for these two operations include `adapterRevision`
beside `approval` and `result`. Python callers can read `app.revision`.
Keep the exact adapter revision, kit digest and request together for replay.
The common reader hashes alone cannot identify an adapter decision.
The historical `platform-policy` reference stays at its original edition.

## Unicode inputs in adapter revision 5

Supply Unicode scalar text in Python names, string operands and every
string list member. A Python string containing any code point from U+D800
through U+DFFF raises `ValueError`, even when a high surrogate immediately
precedes a low surrogate. The whole request fails, including when another
alternative would succeed. Use the single character `"\U0001f600"` in Python.
In JSON, the escape pair `"\ud83d\ude00"` decodes to that same character.
An isolated surrogate escape is invalid. No normalization or replacement
is applied by this check.

Earlier direct Python calls could return a verdict for malformed text.
For historical replay, keep adapter 4 at
`80e02096541068f26cb56c589423d9da8acdb2cf` with its own kit inventory.
The 1.1.0 data, schema and rules and Engine 1.1.1 remain unchanged.

## Queries

For a checkout use Commons Engine 1.1.1 at
a86b40ced8a6c064b47033a14bcfcbd16f16a35f on PYTHONPATH, then substitute
`python -B tools/client.py` for `python -I -B replay.py` in queries.
Pass one JSON object as the second argument or use a dash to read stdin.
The following examples use PowerShell 7.3+.

```powershell
python -I -B replay.py find '{"query":"deb"}'
python -I -B replay.py resolve '{"name":"Debian"}'
python -I -B replay.py resolve '{"publisher":"Alpine","name":"aarch64"}'
python -I -B replay.py inspect '{"id":"p7ec1"}'
python -I -B replay.py compare '{"left":"pd900","right":"pa480"}'
python -I -B replay.py successor '{"id":"pab32"}'
python -I -B replay.py predecessor '{"id":"p018f"}'
python -I -B replay.py releasedBy '{"day":20240916}'
python -I -B replay.py available '{"id":"p7ec1","day":20261014}'
python -I -B replay.py lifecycle '{"id":"pab32","day":20270101,"channel":"LTS","port":"amd64"}'
python -I -B replay.py filter '{"requirements":[[["library","eq","musl"]]]}'
python -I -B replay.py evaluate '{"id":"p4bb9","requirements":[[["taskCpu","eq","ARM64"]]],"environment":{"task.cpu":"ARM64","task.os":"LINUX","host.platform":"1.4.0","host.zone":"use1-az1"}}'
```

## Decision contracts and review boundaries

| Operation | Question and decision | Adverse case and limit |
| --- | --- | --- |
| find | Substring discovery by query returns sorted IDs | Empty list is valid. A partial name cannot resolve identity. |
| resolve | Exact ID, case-folded name or exact publisher port returns alternatives | Debian is ambiguous. Only Debian and Alpine port namespaces are supported. |
| inspect | Retrieve by ID or unique alias with typed facts and claim IDs | A null field remains unknown. Sparse records have unresolved aggregate status. |
| compare | Compare left and right field by field | Two missing values give null. Different loaders alone do not establish failure. |
| successor | Follow documented immediate replacement | No transitive expansion or automatic upgrade |
| predecessor | Reverse that same edge with the same evidence | Other relations have no inferred inverse |
| releasedBy | Partition by inclusive release day | Undated records stay unresolved. |
| available | Standard interval from release through end day inclusive | Unknown boundary cannot confirm support. Numeric YYYYMMDD must be a real date. |
| lifecycle | Standard or LTS with exact ID and optional port | Use both reported starts where they differ. A missing port list prevents LTS confirmation. Expiry cannot prove inability to run. |
| filter | Partition by supplied paths and typed fields | Omitted fields impose no requirement. Invalid fields reject the request. |
| evaluate | Check explicit requirements, independently assess the selected support profile and retain caller observation | A failed mandatory term defeats its path. Other paths remain available. No automatic host, image or guest substitution. |

See [acceptance evidence](acceptance.md) for source coverage and exact boundary decisions.
The client accepts real Gregorian days with four-digit years 1000 through 9999. The raw reader calendar guard spans 2000 through 2100. Outside this range the client checks the date and evaluates the same interval expression with the shared interpreter.
Use YYYYMMDD integers for day, releaseDay and endDay. Use YYYY-MM-DD strings
for all date-valued text fields. Invalid and non-eight-digit numeric dates are rejected
by the client. The raw reader maps them to an unresolved value for available
and the unresolved group for releasedBy. invalidCalendar is reserved for this
purpose. A nonnumeric stored version cannot abort a different alternative.
The versionAtLeast operator accepts version, minimumPlatform and libraryVersion.

The seven common reader operations in knowledge/knowledge.json use
the shared interpreter. The separately installed Platform adapter adds exact
publisher resolution, dynamic conjunctions and alternatives, version tuples,
channel guards and layer-specific explanations. Static operations cannot
express caller-sized paths or parse version components. No data chooses code.
Each query must fit within 1 MiB of UTF-8 including whitespace. Within that budget the client accepts 1–1024 paths of 1–1024 ordered triples
[field, operator, value] with all terms required per path. Use eq or ne for
typed equality, contains for list membership, ge or lt for integers and
versionAtLeast for one to four dotted unsigned decimal components of one to nine digits each, with no leading zeros except zero itself. Differing component counts and stored nonnumeric versions such as 24H2 are incomparable. Prereleases, placeholders and empty caller operands are unsupported. Use inspect for available fields and schemas/domain/profiles.json
for environment keys. Optional observation is succeeded, failed or untested.
Support verdicts address only the named prerequisites. A different task family
or translation mode contradicts that profile alone. Missing support rows remain
unknown. No recommendation, runtime observation or physical device census.

## Maintenance and replay

Read export/platform.json for governed bindings, scopes, limitations and claims.
Follow claim ID and revision through sces/records/dependency to the source,
citation and the two verification records. Source body text is excluded.
IDs are opaque. The shard is the first two hex digits after p. Keep IDs across
renames, retain old names, allocate fresh IDs for splits or mergers and preserve
all prior bindings. Append successor and disposition events for corrections.
On withdrawal, remove active selection, append the SCES advisory and withhold
all affected projections. Rebuild from a fresh selection and rerun both gates
and independent review. Keep the original source, engine, report and kit
together for historical replay. Never infer present trust from an old digest.

Rebuild with `python tools/build.py` and verify with `python tools/build.py --check`.
Review the operation cases against the new edition before refreshing hashes.
Full gates use the pinned callers in .github/workflows. They need repository
history and the external standards. Offline replay compares the distributed
projection to the source records and exercises the frozen cases. It cannot
reacquire sources or grant authority. Recheck by 2027-03-29 UTC or earlier on
source change, dispute, withdrawal, altered inputs or interpreter change.
The 1.0.0 candidate remains available for historical replay. Keep owner terms pending and upstream works excluded.

## Build an internal kit

Use a clean copy of the reviewed Platform revision and a local Commons
Engine Git checkout containing the pinned revision above. With Python
3.11–3.13, build outside the source tree.

~~~sh
python -I -B tools/package_kit.py ../commons-engine ../platform-kit.zip
~~~

The builder checks the 223 paths in the knowledge inventory and the 81
other Platform inputs in [the kit inventory](../tools/kit-inputs.json).
The latter pins the knowledge inventory itself. It covers the additional
records, [project terms](../NOTICE), guides, tests and tooling. Extra packaging candidates,
including local notes, are rejected before the builder reads their
contents. Keep scratch work outside the input directories.

The builder reads seven modules, LICENSE and NOTICE by path from the
pinned Engine commit. Missing or empty reader files stop the build before
the archive is opened for writing. When changing the reader revision,
review its complete file list and terms before updating the required paths.

For a reviewed change, check the exact path and SHA-256 of each changed
file against the proposed Git blobs. Update the affected inventory and
its parent pin, if applicable. Review every inclusion and removal before
rebuilding. Preserve earlier kits with their original inventories. Neither
inventory authenticates its own source. Verify the source revision and
final archive independently. The internal kit has no release approval.

## Adapter revision 2 for review

This internal correction uses the same 1.1.0 data, rules, profiles and
Engine 1.1.1. Keep [the previous adapter and kit inputs](https://github.com/software-commons/platform-index/tree/f532a3ef16ed3bf11c582b7be20de121a7f58630)
for historical replay. Pin the desired Git revision and archive digest
separately. A new distribution requires its own edition review and decision.

Resolve, filter, evaluate, LTS and calendar extensions depend on
`platform-policy`. A fact also depends on the entire selected row and its
own field evidence, as in the common reader. Term explanations list the
direct field references first, then other prerequisites without duplicates.
A lost row premise makes even an unrelated field on that row unavailable.
It does not suppress decisions about other rows. A missing field with
intact premises still allows an independent contradiction.

A withdrawn, refuted, conflicting, insufficient, unknown or inapplicable
premise cannot establish a match or exclusion. In particular, inapplicable
evidence differs from a documented non-Linux release for which the
Linux distribution test fails. Inspect the constraints with evaluate for a
filter result. For LTS, check the evidence, individual checks and any
blocking reason. For available and releasedBy, check status even when
there is a partition. A blocked policy withholds that partition. The same
limits apply on both sides of the common reader's calendar.

Resolve rejects a blocked policy or matching identity. A new projection
can drop aliases. Find and all queries by label or alias therefore reject
an incomplete name inventory. Losing one of two matches cannot make
the other unique. Unaffected exact IDs remain usable. Publisher lookup
rejects an incomplete namespace because a lost binding could hide an
alternative. Rows without a binding in that namespace impose no
additional restriction. These safeguards are exercised with synthetic
evidence changes in memory. The normal client still rejects a changed
inventory member or an advisory for the selection before querying.

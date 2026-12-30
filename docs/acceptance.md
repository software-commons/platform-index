# Consumer acceptance · PI-001A

The 1.1.0 data, schema and rules supersede the first internal candidate.
Use the original bb09369c762c78c0b66e7cbc61f492c875967753 checkout and its
pinned reader for exact 1.0.0 replay. The first selection report and claims
remain immutable under sces/releases/pi-v1-rc1. PI-001A adds four identities,
ten assertions and seven publisher snapshots. Its 37 claims cover 21 entities,
117 populated fields and one directed successor link. Unknown fields remain null.
The review concerns these named releases and matrices through 2026-12-29.
It does not certify other editions, products or deployment readiness.

## Reproduction and correction ledger

Run the offline checks described in [operations](operations.md). The first 28
common requests are preserved. The new fourth Debian search hit, additional
fields, population partitions and resolved Bookworm standard endpoint change
the corresponding expected responses. The package carries executable tests
for all seven challenge families. See test_product_acceptance.py for the
specific audit regressions, test_product_oracle.py for independent cases,
test_product_challenges.py for controlled fixtures and test_product.py for
production and integrity tests.

The adapter also checks repeated reads after callers edit a returned port
list or evidence list. Those edits must leave subsequent support decisions
and withdrawal checks unchanged. Matrix rows are lists or tuples of strings.
Both positive and negative tables may be iterators. Every row is checked,
including rows after a match. These are software regression cases only.
They do not extend the reviewed inventory or qualify a new kit.

| Probe on bb09369c | First result | Decision on this edition |
| --- | --- | --- |
| Debian releases at least 12 | Aborted on 24H2 | Exactly pab32 and p018f. Windows is outside the distribution domain. |
| Version at least 12 or Windows | Aborted on 24H2 | Windows included through its OS branch. Incomparable version remains unknown. |
| Raw available on 20260230 | True | Null with unresolved status. No invalid day yields a date decision. |
| releaseDay lt 20260230 | Satisfied | Rejected by the client for both evaluation and filtering. |
| Bookworm amd64 LTS on 20230609 | Unknown | Contradicted before release, irrespective of other facts. |
| Trixie amd64 LTS on 20280809 | Contradicted | Unknown. The channel begins that day and ports are pending. |
| Native-only rehearsal | All three AWS results unknown | Retain AWS uncertainty. Separate native, emulated and incomplete paths give satisfied, contradicted and unknown. |

The first repair treated 24H2 as incomparable but left the Debian-only
predicate unresolved on Windows. The distribution field denotes a Linux
distribution of that exact release. For a Windows, macOS or iOS release
an explicitly required distribution is inapplicable, so the path fails even
for a negative comparison. The OS binding and policy are shown. A missing
distribution on an unclassified identity stays unresolved. Test both path
orders, reversed inventory and per-ID agreement in test_version_partition.

## Source and scope reconciliation

IDs below lead to registry/entities by the documented shard rule. Each claim
includes a qualifier and resolves through its dependency to a citation.
Repeated publisher material is one authority. No Specification Index input
or product compatibility assertion is used.

| Scope | Admitted record and evidence | Boundary or withheld detail |
| --- | --- | --- |
| Initial Windows 11 Home 24H2 | p7ec1, win and build, Modern channel and initial GA build | Pacific calendar dates. No Enterprise or LTSC substitution. |
| Initial macOS 15 and iOS 18 | p11cd and pc410, Apple release headings | Desktop and mobile context only. No whole-series build or support expiry inferred from notices. |
| Debian 12 and 13 | pab32 and p018f, book, trix, lts and handover | One explicit successor. Separate ports and channels below. |
| Alpine 3.20 | pfe28, alpine and alife | Standard branch end. On-request coverage requires independent confirmation. |
| ISA | p412a and p15c4, debian, alang, arm, sysv | Publisher-specific names and A64 state. Baseline CPU features belong to the ABI level. No inference of optional extensions or processor model. |
| Binary interface | pe913 System V LP64 and p3b11 Windows x64, sysv, x64, model and pe | Different conventions, format and data model. No Windows loader version asserted. |
| Userland | pd900 Debian amd64 libc6 and pa480 Alpine x86_64 musl, gnu, glibc and musl | Compare packaged paths assuming dynamic loading on the stated port. Alternate loaders, static linking and compatibility layers remain outside this comparison. |
| Complete Linux object | pc2c9, pkg and binary | Evidence from one Debian amd64 ELF object, never a join across two platform lists. |
| Container | p9f08, multi | Linux amd64 image on arm64 needs emulation. Kernel shared, exact release unknown. An image label proves no guest, kernel build or running process. |
| Windows desktop PC | p78ec and p366d, woa and emu | Native Arm64 and Windows 11 emulated x64 user code. Drivers cannot use this emulator. Physical hardware and installed software remain unobserved. |
| Linux VM process | p3a42, ros | ARM Linux guest on Apple silicon, x86_64 translated process. macOS 13–26 requires Rosetta, 27 integrates translation. This does not support Intel guest installation. Guest setup and library availability remain prerequisites outside the capability check. |

### Matrix rows

* AWS ECS ARM64 guide, p4bb9, aws and fargate. Fargate and EC2 are named
  alternatives. The Fargate scope requires Linux, ARM64 and platform 1.4.0
  or later. The Northern Virginia exclusion applies to use1-az3 only.
  Fluent Bit and CloudWatch are options. EC2 offerings, regional availability
  elsewhere, network configuration, image availability, kernel version,
  processor model and actual execution mode cannot be inferred. The generic
  runtimePlatform fragment is used independently of the EC2 sample.
* Docker Mac VMM guide, docker and settings. Docker VMM pc038 requires
  at least 4 GB allocated to the Linux VM and lacks Rosetta. Apple Virtualization
  p02cf offers Rosetta acceleration on Apple silicon. HyperKit p504e is the
  deprecated Intel alternative outside Apple silicon scope. The Linux QEMU
  row and Windows alternatives are outside the current Mac choices.
  Missing Rosetta cannot exclude all emulation. Do not equate Docker settings
  with Apple guest support or treat either list as globally exhaustive.

### Evidence boundaries

For Debian 12 the full-support paragraph explicitly ends standard support
on 2026-07-11. The schedule starts LTS on 2026-06-11, while the handover
notice names 2026-07-12. Both preclude earlier starts and both agree from
July 12. In the intervening period a listed port is unresolved. A definite
port exclusion or a pre-release date still defeats the path. Both June 30
LTS endpoints are inclusive. Debian 13 schedules LTS on 2028-08-09,
also the final standard day. Its future port set remains unknown.
Port eligibility does not establish support for every package.

The libc6 package checksum is in c-pc2c9-pkg. Confirm it before inspecting
the data.tar member named by d-c-pc2c9-binary. Inspect without running
the file. Verify its SHA-256 against objectSha256, ELF64 class, GNU ABI,
machine 62, GNU/Linux ABI note, baseline ISA property, PT_INTERP bytes
and GNU C Library release string. The ABI label describes the encoded
interface. No claim is made about a specific application starting. The
complete tuple test independently changes each required property and then
removes the library. Only the altered field fails. Missing library alone
is unknown and a separate ABI contradiction still defeats the path.

New edition review is required for changes to these inputs, the adapter,
rules, eligibility, dates or reader. Source text and Debian binaries remain
outside the kit. Keep original distribution rights reserved.

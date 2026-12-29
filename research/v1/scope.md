# PI-001 · First edition research brief

Frozen 2026-12-29 for software-commons/platform-index data 1.0.0.
SCES-1.0 ab26f278422772f2d9e5d4dd016407d14372a710,
bundle 14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce.

Which execution environments meet explicit workstation, server, container,
mobile and hosted deployment requirements at a given date? Report documented
support separately from requirements and observation. Use English publisher
editions accessible through 2026-12-29 UTC. Record history through that date
and distinguish announced future dates from events.

## Inventory and questions

* P1 and P6 cover initial generally available releases only, excluding patches,
  previews and refreshes. Cover Windows 11 Home 24H2 (2024), macOS Sequoia 15
  and iOS 18 (September 2024), Debian 12 and 13 (2023–2025), Alpine 3.20
  (2024). Check each publisher's release archive and lifecycle or security
  notices for name, parent, release, initial build, predecessor and channel
  boundaries. Preserve unavailable attributes. No assumption of common support.
* P2 and P3 cover Linux x86-64 and AArch64 execution and publisher names in
  Debian and Alpine, x64 Windows versus System V AMD64, glibc versus musl.
  Inspect the ABI manuals, Microsoft Learn, GNU and musl documentation and
  distribution package records. Check mode, extensions, processor, class,
  calling convention, model, format, loader and runtime separately.
* P4 and P5 cover the AWS ECS Fargate Linux ARM64 task requirements matrix
  (all architecture-specific conditions, region exceptions and exclusions
  in the publisher's ARM64 task guide at cutoff), and Docker Desktop Mac
  virtualization options for Rosetta on Apple silicon (all named VMM rows
  in the official VMM comparison). Cross-check linked prerequisites and
  Apple virtualization documentation. Record host to guest to process
  direction, image, kernel, userland, native, translation and emulation
  constraints individually. Never expand independent lists into tuples.
  Exclude unrelated service pricing, product recommendations and benchmarks.

## Procedure

Use adoption.json scope keys for all six targeted predicates. Follow the
authority map in docs/governance.md. Search each archive or matrix directly
and separately search the publisher domain for the named release, exclusions,
errata and contrary cases. Follow controlling references one level and try
an official mirror or archive on failure. Inspect detail before excluding.
Deduplicate on publisher, edition, subject, channel and qualifiers. Retain
conflicts and aliases. Stop after both routes, every row and each question
have dispositions and independent inspection. Unavailable evidence leaves
the conclusion open. No Specification Index joins in this edition.

Pilot one release and one matrix row before bulk intake. The synthetic
challenge pilot exposed seven families including open versus exhaustive
matrices and missing versus contradicted requirements. Challenge every
positive by changing one dimension, reversing direction and withdrawing
evidence. Track subjects, questions and source editions separately.

Capture HTTPS retrieval time, execution, locator, edition and digest with
precise section or byte range. Keep restricted bytes and private reviews
outside Git. Use locator-only access where copying lacks permission. Retain
safe receipts, claim and verification revisions in sces/records, dispositions
in registry, independent fresh-context inspections and technical replays
against the exact export and offline kit. No license grant assumed.
Reopen on changed sources, terms, conflicts, withdrawals, expiry, scope,
reader, rules or selection changes. All results start unresolved.

## Amendments

2026-12-29 · Initial scope. Append dated changes and reconcile old counts.

# Platform Index

Platform Index is intended to identify the environment in which a product can execute. It will make this knowledge independently usable by software researchers and practitioners, with the distinctions needed to interpret and compare it.

## Development status

The 1.1.0 internal candidate covers 21 identities with 37 reviewed claims. See the [acceptance review](docs/acceptance.md) for the original failures, corrections and coverage. Read the [offline guide](docs/operations.md) for queries, limits and correction procedures. The [coverage register](registry/coverage/current.json) lists the bounded inventory. No release or redistribution license has been issued.

## Purpose

Identify the environment in which a product can execute. This domain merits independent stewardship because its identities, evidence, revisions, and maintenance cadence differ from those of its neighbors. A completed index should let a reader identify the relevant subject, distinguish its variants and conditions, trace its evidence, and understand where the answer is unknown. Software Commons can reuse that reference across domains; engineers can use it to make decisions without conflating different meanings or contexts.

## Information coverage

The intended inventory includes: Operating systems, families, distributions, versions, hardware architectures, instruction sets, ABI variants, device classes, deployment and hosting environments, and valid environment combinations. Records should preserve stable identities and aliases, applicable classifications and relationships, source editions, version or time boundaries, historical changes, and conditions that affect interpretation. Where quantities or results are relevant, record their units, method, context and uncertainty rather than treating a bare value as universal. Expected evidence includes vendor support matrices, architecture manuals, OS release records and platform documentation.

## Examples

These are illustrative modeling examples, not qualified research findings:

- An operating system, CPU architecture, and ABI form distinct dimensions of an execution target.
- Matching the CPU family alone does not establish that a product can run on a particular OS and ABI.

## Scope and ownership boundaries

Use typed identities for OS and ISA inside Platform. Software owns marketed products. Integration binds product releases to targets. Avoid a census of every physical device. References to entities governed elsewhere should identify the owner and immutable release or revision; they do not transfer authority. Distinguish an external source citation from a cross-index data dependency.

## Dependencies

Required inputs apply to the named cross-index output at the proposed scope, not to all independent research. Conditional inputs become necessary for the specific assertion or question that activates them. An external source can be consulted without requiring a Commons release.

### Required upstream data

None.

### Conditional upstream data

- [specification-index](https://github.com/software-commons/specification-index) — architecture or interface standards.

### Independent external evidence

Vendor support matrices, architecture manuals, OS release records and platform documentation.

### Direct downstream consumers

- [runtime-index](https://github.com/software-commons/runtime-index) — supported target environment.
- [integration-index](https://github.com/software-commons/integration-index) — deployment target.
- [observation-index](https://github.com/software-commons/observation-index) — execution setting.
- [software-atlas](https://github.com/software-commons/software-atlas) — deployment checks.

## Evidence and methodology

Future work should identify authoritative primary sources for each kind of claim, inspect exact editions and relevant passages, and record provenance, scope, conditions and reuse restrictions. Claims need stable identities and revisions, explicit evidence and independent verification; preserve conflicting evidence and distinguish unknown, untested and inapplicable from negative results. Explain discovery methods, coverage, exclusions and remaining gaps without implying completeness. Publish reproducible versioned outputs with immutable references and qualification evidence only when applicable gates have been satisfied.

The [index policy](https://github.com/software-commons/.github/blob/main/docs/INDEX_POLICY.md), [index repository standard](https://github.com/software-commons/.github/blob/main/docs/standards/INDEX_REPOSITORY_STANDARD.md), and [evidence standard](https://github.com/software-commons/.github/blob/main/docs/standards/EVIDENCE_STANDARD.md) govern future work. SCES adoption is required before substantive research. This charter does not claim those controls have already been implemented or passed.

## Relationship to Software Atlas

[Software Atlas](https://github.com/software-commons/software-atlas) is intended to use independently versioned knowledge to compare existing alternatives and evaluate opportunities for improvement. For example, an operating system, CPU architecture, and ABI form distinct dimensions of an execution target. Atlas would combine the applicable evidence with a user's requirements and scenario, retaining uncertainty rather than treating this example as a finding.

## Related repositories

- [specification-index](https://github.com/software-commons/specification-index) — Identify an authoritative document independently of what it describes.
- [runtime-index](https://github.com/software-commons/runtime-index) — Identify versioned execution targets for comparing implementation behavior.
- [integration-index](https://github.com/software-commons/integration-index) — Determine whether products can run together and exchange the required information.
- [observation-index](https://github.com/software-commons/observation-index) — Preserve comparable observations about demand, supply and actual outcomes over time.
- [Software Commons governance](https://github.com/software-commons/.github) — shared mission, policies and standards.

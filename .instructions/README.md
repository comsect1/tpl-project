# Project Instruction Index

These instructions explain the concrete scaffold already present in this
repository. They do not substitute for the folder tree and do not constitute
Comsect1 Specification law.

## Reading order

Read these documents in this order before changing the repository:

1. `README.md` at the repository root: what the repository is, where it sits,
   and its document map.
2. `ARCHITECTURE.md` at the repository root: the structure and the reasons
   for it.
3. `20_ops/guides/BUILD.md`: every build, test, and tool command line and the
   build option table.
4. [`local/README.md`](./local/README.md): the repository-specific
   instructions and their reading order.
5. The instruction index below.

[Artifact placement](./artifact-placement.md) states what each of these
documents owns; no other document repeats it.

## Instruction index

- [artifact-placement.md](./artifact-placement.md): authored, process, evidence, and issued-package paths, and the one owning document of each fact (`README.md`, `ARCHITECTURE.md`, `20_ops/guides/BUILD.md`, `.instructions/local/`)
- [lifecycle-and-traceability.md](./lifecycle-and-traceability.md): continuous development and V&V flow; currency rules of design documents, work orders, verification outputs, and reference material
- [development-feedback-and-release-evidence.md](./development-feedback-and-release-evidence.md): fast feedback, release-only evidence, and disposable cache boundary
- [build-optimization.md](./build-optimization.md): measured build speed, the shared object cache, parallel compilation, determinism and flag rules of the C build tools
- [consumed-dependencies.md](./consumed-dependencies.md): no consumer locks; pins and digests are recorded metadata; floors and interface negotiation only; references to another repository
- [reference-toolchain.md](./reference-toolchain.md): the one synchronized toolchain pin, the one reference tools location rule, and ISO/IEC 9899:2018 (C17/C18) as the only C standard, verified by `__STDC_VERSION__`
- [temporary-output-and-cleanup.md](./temporary-output-and-cleanup.md): disposable output safety boundary
- [fork-adoption.md](./fork-adoption.md): mandatory identity and tailoring checklist of a template-derived repository
- [licensing-policy.md](./licensing-policy.md): template, downstream, and third-party license boundaries
- [refactoring-and-updates.md](./refactoring-and-updates.md): current-state replacement, path normalization, and refactoring
- [version-and-compatibility.md](./version-and-compatibility.md): release authority, non-semantic work revisions, and compatibility boundaries
- [instruction-layers.md](./instruction-layers.md): common, kind, local, and task-scoped ownership and precedence, and template synchronization of the common layer
- [kind/](./kind/README.md): repository-owned kind classification and durable kind guidance
- [local/](./local/README.md): repository-owned project-specific instruction index
- [text-format-policy.md](./text-format-policy.md): canonical text bytes, verification, and explicit automatic correction
- [readme-template.md](./readme-template.md): the fixed structure of the external product `README.md`
- [runtime-location-and-environment.md](./runtime-location-and-environment.md): family runtime home grouping (`<family>`), platform base paths, dot-prefix (`.`) rule, and `<FAMILY>_HOME` override hierarchy
- [comsect1-cell-authoring.md](./comsect1-cell-authoring.md): self-contained Cell control, zone, role, classification, and prefix decisions
- [templates/](./templates/): reusable work, readiness, issue, and cleanup records

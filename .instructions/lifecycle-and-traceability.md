# Lifecycle and Traceability

The numbered `20_ops/` directories provide a readable V-shaped information flow
without encoding `v-model` in a path or mandating one named process.

```text
01_inputs (raw, notes) -> 02_specs (srs, sdd) -> 03_work
                       -> 04_verification (plan, records) -> 05_release
```

Five stages carry the flow; detail belongs in sub-directories of a stage, not
in further stages. Validation, traceability, and assurance records are kinds of
verification record and live under `04_verification/records/`.

## Currency and compaction

The process record describes the current state. Age alone is no reason to keep
a document.

- **Design documents**: each field has one living design document under
  `02_specs/sdd/`, updated in place. Its file name is the stable field name in
  `snake_case`, without a date, version, round, or iteration word (`_v2`,
  `_r3`, `_final`, `proposal`, `directive`, `reassessment`). Superseded content
  is removed from the document, not kept beside the new text, and the
  repository holds no archive folder of old internal documents.
- **Work orders**: `03_work/` holds only open work orders, each named
  `YYYYMMDD_<topic>.md` after its issue date. A work order is closed when its
  deliverables exist in the tree, and is then removed: the result lives in the
  code and in the latest verification output.
- **Verification outputs**: only the most recent output of each lane or subject
  is kept. A plan or definition that a tool loads is not an output.
- **Reference material**: `20_ops/ref/` holds only material with reference
  value that no other document states.
- **Customer raw inputs**: customer, vendor, and other third-party originals
  under `01_inputs/raw/` are never modified, unformatted ones included. Do not
  mix authored notes into that directory.
- **Removal**: removed material moves to the Git-ignored
  `99_trash/<cleanup-id>/` of the repository, by the procedure of
  [temporary output and cleanup](./temporary-output-and-cleanup.md).

Keep plans, working evidence, findings, dispositions, and readiness preparation
together in `20_ops/`. Keep executable test source in `10_pkg/`, raw runs in
`90_temps/`, and only issued final packages in `30_cert/`.

Execution success, test outcome, V&V conclusion, baseline approval, readiness,
and release authorization are distinct states and must not be inferred from one
another. Retained records bind the exact subject snapshot and input revisions.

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

- Each topic has one current document. Fold a revision, review round, or
  design/directive pair into it instead of adding a sibling file.
- A work package leaves `03_work/` when it closes: move its lasting result into
  the specification or the verification record it changed, then remove it.
- Keep customer, vendor, and other third-party originals unaltered under
  `01_inputs/raw/`, including unformatted ones. Do not mix authored notes into
  that directory.
- Move superseded material to `20_ops/ref/` only when a later reader needs it
  to understand a decision or a measurement. Quarantine the rest in
  `99_trash/`: outdated, incomplete, or abandoned documents, hand-off and
  status logs, and descriptions of code that no longer exists.

Keep plans, working evidence, findings, dispositions, and readiness preparation
together in `20_ops/`. Keep executable test source in `10_pkg/`, raw runs in
`90_temps/`, and only issued final packages in `30_cert/`.

Execution success, test outcome, V&V conclusion, baseline approval, readiness,
and release authorization are distinct states and must not be inferred from one
another. Retained records bind the exact subject snapshot and input revisions.

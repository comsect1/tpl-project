# Artifact Placement

| Material | Location |
|---|---|
| Authored implementation, test code, fixtures, build inputs | `10_pkg/` |
| Declared dependency checkouts (Git submodules; not authored content, their Cells are not this repository's) | `10_pkg/deps/<name>/` |
| Unaltered customer, vendor, and other third-party originals, in whatever form they arrived | `20_ops/01_inputs/raw/` |
| Authored digests of inputs and constraints | `20_ops/01_inputs/notes/` |
| Requirements and acceptance criteria | `20_ops/02_specs/srs/` |
| Architecture, design, and decisions | `20_ops/02_specs/sdd/` |
| Open work packages and development plans | `20_ops/03_work/` |
| Verification and validation plans and cases | `20_ops/04_verification/plan/` |
| Reviewed verification, validation, traceability, and assurance records | `20_ops/04_verification/records/` |
| Unit verification descriptor and current verification state | `20_ops/04_verification/` |
| Packaging and release preparation | `20_ops/05_release/` |
| Superseded material that still has reference value | `20_ops/ref/` |
| Executable tool scripts, build helpers, and runners | `20_ops/tools/` |
| Template-owned maintainer tool package and its tests | `20_ops/tools/comsect1_maint/` |
| Auxiliary dotfiles, third-party configs, and tool presets | `.configs/` (e.g., `.configs/cmake/`, `.configs/wsb/`) |
| Raw output, caches, traces, screenshots, staging | `90_temps/` |
| Issued immutable final packages | matching numbered `30_cert/` directory |

Raw output is not retained evidence merely because it exists. A reviewed
record in `20_ops/` binds stable IDs, relative locators, manifests, and digests.
Only an authorized issue operation creates a final package in `30_cert/`.

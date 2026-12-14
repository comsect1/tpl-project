# Artifact Placement

| Material | Location |
|---|---|
| Authored implementation, test code, fixtures, build inputs | `10_pkg/` |
| Declared dependency checkouts (Git submodules; not authored content, their Cells are not this repository's) | `10_pkg/deps/<name>/` |
| Unaltered customer, vendor, and other third-party originals, in whatever form they arrived | `20_ops/01_inputs/raw/` |
| Authored digests of inputs and constraints | `20_ops/01_inputs/notes/` |
| Requirements and acceptance criteria | `20_ops/02_specs/srs/` |
| Architecture description | root `ARCHITECTURE.md` |
| Field design documents other than architecture, one living document per field | `20_ops/02_specs/sdd/` |
| Open work orders, each `YYYYMMDD_<topic>.md` | `20_ops/03_work/` |
| Verification and validation plans and cases | `20_ops/04_verification/plan/` |
| Reviewed verification, validation, traceability, and assurance records, the most recent per lane or subject | `20_ops/04_verification/records/` |
| Unit verification descriptor and current verification state | `20_ops/04_verification/` |
| Packaging and release preparation | `20_ops/05_release/` |
| Material with reference value that no other document states | `20_ops/ref/` |
| Build, test, and tool command lines and the build option table | `20_ops/guides/BUILD.md` |
| Executable tool scripts, build helpers, and runners | `20_ops/tools/` |
| Template-owned maintainer tool package and its tests | `20_ops/tools/comsect1_maint/` |
| Repository-specific agent instructions | `.instructions/local/` |
| Auxiliary dotfiles, third-party configs, and tool presets | `.configs/` (e.g., `.configs/cmake/`, `.configs/wsb/`) |
| Raw output, caches, traces, screenshots, staging | `90_temps/` |
| Issued immutable final packages | matching numbered `30_cert/` directory |

Raw output is not retained evidence merely because it exists. A reviewed
record in `20_ops/` binds stable IDs, relative locators, manifests, and digests.
Only an authorized issue operation creates a final package in `30_cert/`.

## Document ownership

Every fact has one owning document. Another document links to the owner and
does not repeat the fact.

| Document | Owns | Holds no |
|---|---|---|
| Root `README.md` | The entry point in the fixed 6-section structure of the [README template](./readme-template.md): position, structure, deliverables, the default consumer path, the document map, and the verification lane names | Command lines beyond the one default configure-and-build pair; architecture description |
| Root `ARCHITECTURE.md` | The architecture description: the structure and the reasons for it. Every file and symbol it names exists | Command lines |
| `20_ops/guides/BUILD.md` | Every build, test, and tool command line and the build option table (name, values, default, effect), derived from the build sources (for a CMake build, the CMake files). It states its one shell dialect at the top and the expected result of each lane | Architecture description |
| `.instructions/local/README.md` | The reading order of the repository-specific agent instructions | |
| `.instructions/local/repository-guidance.md` | What the repository is, the owner's rulings, the build and output rules, and the list of actions never taken | Command lines |
| `.instructions/local/verification.md` | The verification lanes with their expected results, and which lanes close which kind of change | Command lines |
| `20_ops/02_specs/sdd/<field>.md` | The current design of one field ([lifecycle and traceability](./lifecycle-and-traceability.md)) | Architecture description |

A document that needs a command line links to `20_ops/guides/BUILD.md`; a
document that needs the structure links to `ARCHITECTURE.md`.

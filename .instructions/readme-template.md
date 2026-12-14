# Universal Isomorphic README Standard

Every repository root `README.md` across Comsect1 and downstream organizations
is an external-facing technical specification. A reader who has never opened the
repository must immediately understand **where the repository sits**, **how its
code and scaffold are organized**, **what concrete deliverables it produces**,
and **how a consumer adopts, links, mounts, or executes those deliverables**.

Because every repository in the ecosystem obeys the same Comsect1 topological
laws, every `README.md` follows **one isomorphic 6-section exposition
structure** in fixed order, regardless of kind (`T1..T4`, Embedded
`MDL`/`LIB`/`ASM`, `Umbrella`, or `Template`). Do not invent ad-hoc headings or
reorder these sections. Keep the entire document scannable (typically 1-2
screens).

## Fixed Structure

1. **Title**: `# <Canonical Name> (<ID or ABBR>)`
   The canonical repository/product name and identifier or abbreviation from
   `comsect1.json`, `.gitmodules`, or the terminology register. Never include
   history or work-revision labels (`reboot`, `legacy`, `v2`, `r{n}`).
2. **Overview** (no heading; one paragraph immediately beneath the title):
   What the repository is, what problem it solves, and the exact domain or
   platform boundary it serves.
3. `## 1. Architectural Position & Boundary`
   State the exact classification (`Tier 1..4`, Embedded `MDL`/`LIB`/`ASM`,
   `Umbrella`, or `Template`) and draw the hard authority boundary:
   - What this repository **owns** (its authored logic, contracts, Providers, or
     category index).
   - What stays **outside** its boundary (e.g., domain logic outside a T2 Bridge;
     standalone runtime/CLI outside a T3 Package; heap allocation, RTOS locks,
     or board pinmux outside an Embedded `LIB`; unit project roots or member
     implementation code outside an `Umbrella`).
4. `## 2. Repository & Code Structure`
   Explain the physical scaffold (`10_pkg/`, `20_ops/`, `30_cert/`, `90_temps/`,
   `99_trash/` for unit repos; `<NN>_<category>/` + `.gitmodules` for umbrellas)
   and the governed code layout:
   - Exact `comsect1.json` Cell path(s) and language/standard (e.g.,
     freestanding ISO C18 `-std=c17`, Rust 2021).
   - How code is partitioned across the **4 physical Cell zones** (`membrane/`
     `xpt_*` outward public API, `contract/` `pvo_*` passive types/constants &
     required consumer operations, `core/` `cfg_`/`dat_` + `smo_ -> rmp_ ->
     efx_` one-way pipeline, `capability/` `csr_`/`csf_`/`csp_`/`chf_`/`cbf_`
     shared facilities), or across board/composition integration layers for
     `ASM`/multi-expression workspaces.
   - Build, configuration, and verification entrypoints (`CMakeLists.txt`,
     `20_ops/tools/`, `20_ops/04_verification/wsb_unit.json`, etc.).
5. `## 3. Deliverables`
   Enumerate the **exact physical/logical artifacts** produced for consumers:
   artifact kind/axis, build or CMake/package target name, output file format
   (static `.a` archive, CMake library target `cmp::cmp_<unit>`, public header
   `xpt_*.h`, shared `.dll`/`.so`, sealed `.policy.bin`, `PACKAGE`/`SDK`/`RUNTIME`
   corpus with `.swidtag`, `.elf`/`.hex`/`.bin` image, or `.gitmodules` index),
   and target triple / MCU ISA. No raw exhaustive test logs or temporary paths.
6. `## 4. Consumer Integration & Usage`
   Show **how a consumer acquires, configures, binds, and runs the
   deliverable** (see Kind Binding Matrix below) with exactly three elements
   and nothing else:
   - a prerequisite table: tools and required consumer-supplied inputs
     (compile-time config header `cmp_*_config.h`, `CMP_*_CONFIG_DIR`, `pvo_*`
     injected port struct, caller-allocated instance/arena buffer, SDK
     `mount-package`, or recursive submodule clone);
   - one default configure-and-build command pair (for a kind without a build,
     the one default acquisition command);
   - the option table: each option a consumer sets, by name and purpose.
   Every other command line, and the values, default, and effect of each
   option, live in the build guide `20_ops/guides/BUILD.md`; link to it.
7. `## 5. Verification & Documentation`
   Hold two tables and no command lines:
   - a document map with the columns `If you need` and `Read`, of relative
     Markdown links to existing repository documents (`ARCHITECTURE.md`,
     `20_ops/guides/BUILD.md`, `.instructions/local/README.md`,
     `20_ops/04_verification/`);
   - the verification lane table: each lane by name with a one-line purpose.
   The commands and the expected result of every lane live in
   `20_ops/guides/BUILD.md`; the README links to them.
8. `## 6. License`
   State the exact SPDX license expression the downstream owner declared
   ([licensing policy](./licensing-policy.md), adoption requirement 2; for
   example `<owner-declared-spdx-expression>`; retained template material
   keeps the template's own terms), copyright holder,
   third-party or member-independence notice summary, and relative links to
   `LICENSE.md` / `LICENSE` and `NOTICE.md`.

## Isomorphic Kind Binding Matrix

| Repository Kind | Deliverables (`## 3`) | Consumer Integration (`## 4`) |
|---|---|---|
| **T1 Foundation** | Spec corpus, JSON schemas, common C headers (`comsect1_provider.h`), checker | Pin as submodule under `10_pkg/deps/` or set tool root; verify tags/Cells |
| **T2 Bridge / Engine / Tool** | `RUNTIME` (`<name>_abi.dll` + tag) and/or `SDK` (`comsect1_sdk.pyz`, archives, schemas) or CLI/GUI | `comsect1_sdk.pyz install-sdk` / `bundle-runtime` + C ABI lifecycle + external Provider mounting |
| **T3 Domain Package** | `PACKAGE` corpus (`providers/*.dll`, `assets/*.policy.bin`, `.admission.bin`, `.swidtag`, SBOM) | `comsect1_sdk.pyz mount-package` onto bundled T2 `RUNTIME`, open via C ABI, invoke via consumer/T4 |
| **T4 Application** | `APPLICATION` binary/bundle (`<app>.exe`, mounted runtime + domain packages) | Install/launch operator binary; supply domain project/workspace inputs |
| **Embedded Driver (`MDL`)** | Static archive target (`cmp::cmp_drv_*`), `xpt_*.h` public header, register/IRQ abstraction | `add_subdirectory` + link `cmp::cmp_drv_*`; supply peripheral clocks, ISR wiring, critical-section/HAL config |
| **Embedded Library (`LIB`)** | Static archive target (`cmp::cmp_lib_*`), `xpt_*.h` header, optional `CMP_*_CONFIG_DIR` schema | Link `cmp::cmp_lib_*`; supply `cmp_*_config.h`, `pvo_*` port operations, and caller-owned instance/arena RAM |
| **Embedded Assembly (`ASM`)** | Per-board firmware images (`.elf`, `.hex`, `.bin`, `.map`) per target MCU | Configure board CMake entry out-of-source under `90_temps/build/` with IAR/GNU toolchain and flash/simulate |
| **Umbrella** | `<NN>_<category>/` taxonomy and `.gitmodules` pinned member index (zero binaries) | `git clone --recurse-submodules` or selective `git submodule update --init <member>`; consume member repos independently |
| **Template** | Instantiable folder scaffold, `.instructions/` common layer, `comsect1_maint/` sync tools | Fork/clone, complete `.instructions/fork-adoption.md`, and run `comsect1_maint/sync.py` |

## Formatting & Integrity Rules

- Every claim, header name, target name, config macro, and file path MUST be
  verified directly against files currently present in the repository.
- One owner per fact ([artifact placement](./artifact-placement.md), document
  ownership): the README does not repeat the architecture description of
  `ARCHITECTURE.md` or the command lines of `20_ops/guides/BUILD.md`.
- No internal chatter: no session logs, no machine-local paths (`F:/...`,
  `C:/Users/...`), no commit hashes, no AI workflow notes.
- Relative Markdown links only (`./path/to/file`), verified to resolve inside the
  repository.
- Encoded in UTF-8 without BOM with LF (`\n`) line endings, verified by
  `20_ops/tools/text_format.py` (an umbrella repository uses the checker of
  its own template).

This file is a common instruction synchronized from the template SSOT. A
repository needing a local extension records it in `.instructions/local/`
rather than altering the 6-section skeleton.

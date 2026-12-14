# Comsect1 Project Template (`comsect1-project-template`)

Upstream project-repository scaffold establishing a uniform non-normative
directory layout, common Cell-authoring instructions, and maintainer tooling for
Comsect1 Platform products and components.

## 1. Architectural Position & Boundary

- **Kind**: `Template` — Canonical upstream SSOT for unit-repository folder
  layout, common operational instructions, and Python maintainer shims.
- **Owns**: The 5-root unit scaffold (`10_pkg/`, `20_ops/`, `30_cert/`,
  `90_temps/`, `99_trash/`), `.instructions/*.md` common layer, and
  `20_ops/tools/comsect1_maint/` synchronization/build/gate tooling.
- **Outside Boundary**: Product business logic and Comsect1 Gate law. A
  directory becomes a Comsect1 Cell only through its own `comsect1.json`, and
  `fnd-platform-architecture` remains the normative authority for Cell rules.

## 2. Repository & Code Structure

- `10_pkg/`: Authored product or component inputs, Cell directories (`membrane/`,
  `contract/`, `core/`, `capability/` once instantiated), recipes, and tests.
- `20_ops/`: Continuous workflow lifecycle (`01_inputs/` .. `05_release/`, plus `ref/`) and
  maintainer entrypoints (`20_ops/tools/{build.py,gate.py,native_gate.py,cross_build.py,cell_registry.py,text_format.py,comsect1_maint/}`).
- `30_cert/`: Issued deliverables and verification records (`01_verification/` ..
  `04_release/`).
- `90_temps/`: Disposable task-owned build, scratch, and test directories
  (ignored except `.gitkeep`).
- `99_trash/`: Quarantine root for cleanup operations (ignored except
  `.gitkeep`).

## 3. Deliverables

| Deliverable | Kind | Path / Format | Consumers |
|---|---|---|---|
| Unit repository scaffold | Directory + `.gitattributes` / `.editorconfig` | Repository root (`10_pkg/`, `20_ops/`, `30_cert/`, `90_temps/`, `99_trash/`) | Downstream product & component repositories |
| Common `.instructions/` layer | Markdown standards + [`readme-template.md`](./.instructions/readme-template.md) | `.instructions/*.md` | Synced into downstream repositories |
| Maintainer Python CLI & sync engine | Stdlib Python `comsect1_maint` + shims | `20_ops/tools/{build,gate,native_gate,cross_build,cell_registry,text_format}.py` | Downstream C/Rust Cell repositories |

## 4. Consumer Integration & Usage

Fork or clone this template, complete the adoption checklist in
[`.instructions/fork-adoption.md`](./.instructions/fork-adoption.md), replace
`README.md` using [`.instructions/readme-template.md`](./.instructions/readme-template.md),
and pull future common-layer updates from a clean template checkout:

```powershell
python -I -B <template>/20_ops/tools/comsect1_maint/sync.py --from <template> --to <repository>
```

Downstream repositories verify common-layer integrity locally with:

```powershell
python -I -B 20_ops/tools/comsect1_maint/sync.py --check
python -I -B 20_ops/tools/text_format.py --apply
```

## 5. Verification & Documentation

Verify maintainer tooling, text formatting, and sync manifest consistency inside
the template repository:

```powershell
python -I -B 20_ops/tools/text_format.py --apply
python -I -B 20_ops/tools/comsect1_maint/sync.py --write-manifest
python -I -B 20_ops/tools/comsect1_maint/sync.py --check
python -I -B -m unittest discover -s 20_ops/tools/comsect1_maint/test -v
```

- Authoring and routing: [`AGENTS.md`](./AGENTS.md) and
  [`.instructions/README.md`](./.instructions/README.md)
- Isomorphic README contract:
  [`.instructions/readme-template.md`](./.instructions/readme-template.md)

## 6. License

- **Owner & Principal Architect**: Kim Hyeongjeong ([@comsect1](https://github.com/comsect1))
- **License**: `Apache-2.0` with the Comsect1 Template Instantiation Exception
  ([`LICENSE.md`](./LICENSE.md) and [`NOTICE.md`](./NOTICE.md)); downstream
  instantiations gain full licensing independence for their own authored work.

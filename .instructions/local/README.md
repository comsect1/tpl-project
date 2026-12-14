# Repository-Local Instruction Index

This directory owns durable guidance unique to this project. Examples include
product boundaries, subsystem ownership, domain rules, interface constraints,
project-specific build or verification requirements, and persistent operational
decisions.

Keep temporary experiments, one-time migrations, and individual work orders in
`20_ops/`. Promote them here only after review establishes a durable project
rule. Local guidance may narrow or strengthen broader instructions but may not
weaken them.

Template synchronization must never overwrite, delete, or replace this
directory. Conflicts with a new common instruction require explicit review.

## Local instructions

This file states the reading order of the local instructions. Every repository
holds at least these two ([artifact placement](../artifact-placement.md),
document ownership):

- `repository-guidance.md`: what the repository is, the owner's rulings, the
  build and output rules, and the list of actions never taken.
- `verification.md`: the verification lanes with their expected results, and
  which lanes close which kind of change.

Command lines live in `20_ops/guides/BUILD.md`; the local instructions link to
it. The template holds neither file: the adopting repository writes them.

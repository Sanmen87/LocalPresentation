# Authored migration inputs

These are immutable authored template seeds, not a user database or project
export. Migrations 0006/0007/0012/0013 already consume these exact files.
The original unanchored `data/` ignore rule accidentally excluded this package
directory. Exact exceptions now track only the reviewed inputs and manifest.
Runtime/project data directories remain ignored.

`manifest.json` records recovered byte sizes, SHA256 and consuming migration.
The inputs contain no project-owned raster/font references or AI job provenance.
Do not regenerate these files, rewrite template UUIDs or re-seed existing rows.
This fix changes packaging/reproducibility only; no migration logic or revision
is changed. Tests verify the bytes and run existing migrations on fresh storage.

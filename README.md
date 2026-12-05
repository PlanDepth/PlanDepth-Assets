# PlanDepth Assets — Catalog schema v1

Static, versioned JSON catalog for PlanDepth. This repository is the future data contract between PlanDepth Studio (publisher) and the Android app (reader). It contains metadata only; binaries are distributed as individually downloadable Release assets. The initial state is **bootstrap**, with categories seeded and no live models, materials, companies, or releases.

## Structure

- `index.json`: small root index. Read periodically, using ETag/conditional requests; retain the last valid version offline.
- `catalogs/<collection>/r000001/p000001.json`: immutable pages (max 256 KiB each), with exact SHA-256 and byte length in the root index. Only changed pages need to be downloaded. Retain pages referenced by previous published indexes for compatibility.
- `schemas/catalog-v1.schema.json`: JSON Schema Draft 2020-12 for the root, pages, categories, companies, sources, file objects, PBR materials, models, lighting, physics, motion, sponsorship, and releases.
- `examples/street-light.demo.json`: non-published synthetic three-bulb lamp; the geometry URL is deliberately invalid and the example is not redistributable.
- `tools/validate.py`: schema, integrity, referential and demo checks.
- `requirements.txt`: validator dependency.

## Data model / contract

| Collection | Purpose |
| --- | --- |
| categories | Stable hierarchical IDs; model/material applicability |
| companies | Manufacturers, brands, suppliers, designers and distributors |
| sources | Provenance and redistribution rights |
| files | Immutable logical id/revision, SHA-256, byte length, format, release tag, direct HTTPS download |
| materials | Reusable PBR maps, channel packing, color space, scalar properties and optional tile dimensions |
| models | Stable IDs, dimensions, geometry high/mid/far, geometric part identifiers, material slots, capability requirements, components |
| campaigns | Company, assets, publishing interval, and explicit "sponsored" disclosure |
| releases | Published release tag, asset count and byte total |

Names support 12 language keys; every localized record requires English and Arabic in v1 and falls back to English if a locale is missing. Model coordinate system is local X=width, Y=up, Z=depth, meters; sizes and collision boxes from legacy millimeters must be converted by Studio. PDB legacy IDs and role + joint selectors are preserved (missing joint means 0) during migration. A GLB node index selector is available as a future format contract, not an assertion that the current app supports downloading GLB.

The components are declarative data, not executable code:
- placement: local anchors, required floor/wall/ceiling/object/opening/free placement, normal and snap distance.
- physics: static/kinematic/dynamic body, colliders, mass, friction, restitution and walk blocking.
- motion: revolute/prismatic/continuous-rotation joints, associated parts, pivot, axis, range and initial value.
- lighting: individual real light points, spot direction/cones, intensity unit, emissive part IDs, shadows and independently switchable/dimmable power groups.
- support-surface: surface for a supported object, with local normal and extent.
- interaction: explicit controls targeting a joint or light power group.

The capabilities array defines **catalog vocabulary only**, and doesn't mean V40.6 implements them. The future client must compare each record's requiredCapabilities and minAppVersion with its actual supported capabilities. It must ignore unsupported entries safely; it must not evaluate scripts or remote code.

## Publication, download, and compatibility

1. Studio validates and normalizes inputs, verifies rights, creates unique stable IDs and versioned records, computes SHA-256, and reuses identical file blobs.
2. Upload each binary individually into a release. Use a conservative maximum of 500 assets per release; rotate releases when needed. Never bundle unrelated items together. Verify direct public HTTPS URLs, sizes, checksums and file formats before making index references.
3. Generate new immutable catalog pages, then validate the entire candidate snapshot. Publish pages and the new index atomically in one Git commit only after binaries exist. Keep the last published snapshot accessible. Retire items rather than deleting data referenced by existing projects.
4. Android downloads only the selected asset and dependencies it lacks; it should use persistent per-project pinning and a bounded cache for unused items, background jobs, atomic temporary-file replacement, bounded retry/backoff, checksum verification, and no credential in APK. Offline projects keep exact id+revision references. Enforce HTTPS host allowlist and maximum sizes, sanitize legacy identifiers, and reject hostile archives. A signed root index (public-key verification) is a required production hardening step before trusting downloads; the bootstrap index is not signed.
5. Studio should automatically regenerate changed pages and a new root without manual JSON edits. No app rebuild for new data using supported types. New renderer/physics behavior still requires app code changes.
6. The public repository contains only authorized redistributable assets and non-sensitive catalog metadata. Keep source, upload credentials, project files, and signing keys outside it. Sponsorship can be added only with transparent disclosure and proper rights.

## Validation

```sh
python -m pip install -r requirements.txt
python tools/validate.py
```

No source changes to PlanDepth V40.6 are part of this foundation.

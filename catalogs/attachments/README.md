# Attachment profiles (schema version 1)

The `attachments` collection is an additive, independently versioned metadata collection. Each record binds one exact model revision to its high-geometry file reference and SHA-256; the existing models, files, materials, category IDs and related history remain immutable. Do not apply a profile to a different high-geometry hash or model revision.

An attachment record consists of `id`, `revision`, `status`, `model: {id, revision}`, `geometry: {high: {id, revision}, sha256}`, and `attachment`. The latter uses the PlanDepth V9 SmartAttachment schema: permitted mounts, host type, accepted host types, normalized contact footprint, grid size and verified surface-height cells, optional verified sockets and front orientation, engineering dimensions and geometry evidence. A grid value of -1 means no eligible support; nonnegative values are height in thousandths of model height.

Catalog revision 7 contains a profile for each of the 286 current model IDs (95 hosts with verified support grids). The previous revision of the one updated model is retained in the original models collection. Profiles were transferred from the verified V9 asset metadata, without changing any geometry binary.

Stable model records may not be edited in-place: V9 rejects changed content for the same id and revision. New model revisions may additionally embed the `attachment` object directly in their immutable model record, which V9 already recognizes. Existing V9 uses the identical bundled profiles rather than reading this additive collection; future engine versions can synchronize independent profile revisions by exact model revision and geometry hash, preserving compatibility with existing clients and project references.

For new geometry, regenerate the physical support/footprint data, validate orientation, fit and collision, assign the precise leaf category, and publish metadata with the new model revision. Never reuse a profile from a different geometry without validation.

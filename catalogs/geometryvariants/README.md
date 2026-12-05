# Legacy geometry variants (schema version 1)

The optional `geometryvariants` collection records preferred, verified geometry alternatives without mutating immutable model revisions or existing content-addressed file records. Each entry binds an exact model ID and revision, dimensions, and high/mid/far levels. Each level has an original and preferred file reference, byte and triangle counts, sampled surface error, bounding-box drift, and whether all triangle attributes are exact.

A compatible engine must:
1. Match the model ID and revision exactly, and verify each `original` reference against the model's existing geometry file reference. Ignore a mismatched or unsupported variant.
2. Resolve the `preferred` reference through the ordinary immutable `files` collection, enforce the existing trusted-release URL and SHA-256/byte limits, and preserve stable model ID, original physical size, roles, articulated joints, materials, collision metadata and attachment-profile identity.
3. Keep the original geometry as a fallback when the replacement is unavailable or unverified. Existing projects and older clients continue to work with original files. New downloads may use preferred files once the engine supports this collection; never overwrite a cached file under another hash.
4. Retain conservative LOD error estimates (add any measured accepted deviation rather than reducing the existing LOD error).

Revision 8 includes variants for the original 146 legacy models, excluding all Istikbal/Vitra company models. Optimization is constrained by mesh attribute-preserving simplification, exact triangle checks where applicable, and bidirectional sampled point-to-triangle surface validation (1 mm maximum accepted sampled deviation). This is not a claim of pixel-identical rendering; unchanged files are retained where optimization cannot meet the quality gate.

Current V9 ignores the additive collection; the engine needs a one-time synchronization/alias choice update to consume it automatically. No current model pages or existing release binaries should be edited in-place.

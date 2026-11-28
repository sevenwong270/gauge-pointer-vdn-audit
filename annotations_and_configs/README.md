# Frozen annotations and distribution copies

`evaluation_truths_private.json` is intentionally included under its historical name: it is the owner's authorized anonymized 180-image ground truth (B/C, gauge/setting/round/position and attributes), not a private filesystem mapping. Its source bytes are preserved. `inference_rois.json` and `annotation_revision_audit.json` are also preserved byte-for-byte. All N identifiers retain their original correspondence.

The image SHA-256 values in frozen ROIs refer to the original EXIF-bearing files. They MUST NOT be replaced with the distribution-image hashes. Use `fresh180_published_vs_frozen_sha256.json` to link each N identifier's original hash to its metadata-stripped distribution hash; pixel and compressed-coding equivalence have been independently checked.

Local paths in `inference_config.json` and the manifest copy are replaced by neutral placeholders. Capture-identifying filenames/private mapping references in manifest keys are replaced with opaque source identifiers; corresponding stored digest values are preserved. No numeric inference setting, ROI, B/C coordinate or reported metric is changed. `distribution_provenance.json` at the repository root records source and published hashes and the transformations.

`manifest.sha256` is an unchanged HISTORICAL checksum of the original private manifest, and is intentionally not a checksum of the privacy-redacted `manifest.json`. Do not run it to validate the distribution copy. `manifest.published.sha256` validates the published copy; `PUBLISHED_SHA256.json` validates other published files. Original source hash records are evidence of history, not a promise that all referenced inputs are distributed.

No raw photo filenames, private mapping table, capture timestamps or unrelated work logs are shipped. The operator's attribution is normalized to Zishuo Wang in distribution copies; research dates remain method documentation.

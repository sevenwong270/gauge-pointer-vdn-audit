# Predictions

Nine small JSON files are shipped in Git (each under 20 MB; aggregate below 50 MB). The three fresh180 files are unmodified frozen predictions. The six Pointer-10K files are explicitly **prediction-only distribution extracts**, not byte-identical frozen prediction files: embedded `truth` arrays are omitted so the upstream test annotations are not redistributed, and checkpoint paths are neutralized. Every predicted coordinate, angle, score, vector, selection/order and image identifier is preserved with its exact numeric token; no inference or metric computation was performed. Source/published hashes and omissions are recorded in the root distribution provenance.

Obtain ground truth independently from the upstream Pointer-10K release under CC BY-NC-SA 4.0 to interpret or evaluate the prediction-only extracts. The original default/0.63 metrics remain separately available in `results_and_tables/`. No thresholds were reselected for this package.

# Frozen historical scripts

The 19 requested scripts/configuration/patch records are archival distribution copies. Local paths were replaced with neutral placeholders for public release; affected files are not byte-identical to the frozen originals. Exact source and distribution hashes are recorded in distribution_provenance.json. Their subdirectories mirror the research project's original layout. They are not a refactored portable package and must not be run in-place against frozen records.

Public path placeholders are `/opt/gauge_research` and `/opt/vdn_assets`; these are not runnable environment guarantees. Historical runtime: Ubuntu 22.04 / WSL, Python 3.8, PyTorch 2.0.0+cu118, torchvision 0.15.1, CUDA 11.8, NumPy 1.24.3, OpenCV 4.7.0, RTX 2060. This packaging operation does not certify rerun equivalence or install these dependencies.

Several scripts depend on upstream VDN, research manifests and companion scripts not shipped here. In particular `paper_tables_v2_20261127/generate_v2.py` expects the historical v1 `evidence.py`/`build_tables.py` and frozen number tables; the distributed final tables do not require executing it. Review imports and hard-coded paths in a separate scratch copy before adapting any script.

`prepare_eval_compat.py` writes a compatibility tree and patch files; never execute it over this archive. The supplied patch has SHA-256 `970be5f815be2fd69f3bd414733022635cc067a260b3d0fa85435a60db97e0a8`. The untouched historical compatibility manifest records `98819474b9468db8231e3935a642862eecf1b6664ed3b72486ff7f0c70220494`. These are different historical records; neither has been rewritten to conceal that discrepancy. Applying the supplied patch is a documented operation to review, not a claim that it recreates the original author's software environment.

The test entry's original v2 exact-equivalence acceptance failure remains part of the research limitations; no relaxed v3 acceptance was established. No model inference is performed by this release preparation.

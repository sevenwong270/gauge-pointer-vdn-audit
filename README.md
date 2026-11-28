# Gauge-pointer VDN audit

Research archive and descriptive evaluation of Vector Detection Network pointer-direction estimates. **No new method is proposed.** Results concern direction/keypoint estimation given dial boxes, not end-to-end reading or calibrated pressure accuracy.

## Contents

| Directory | Contents |
|---|---|
| `archived_frozen_scripts/` | 19 historical scripts/configuration/patch records with documented path redactions; read its README before attempting reuse |
| `protocols/` | Earlier 240-photo development protocol and fresh180 capture protocol |
| `annotations_and_configs/` | Fresh180 ROI/ground truth/revision records, privacy-reviewed configuration and manifest copies, original-to-published image hash linkage |
| `results_and_tables/` | Locked JSON/CSV summaries and finalized v3 tables |
| `results_and_tables/tables/main_tables_v3.md` | Main Tables 1–6 |
| `results_and_tables/tables/supp_tables_v3.md` | Supplementary Tables S1–S5 |
| `results_and_tables/predictions/` | Three unchanged fresh180 prediction files and six clearly marked Pointer-10K prediction-only extracts |
| `distribution_provenance.json` | Original source hashes, distributed file hashes and privacy transformations |
| `PUBLISHED_SHA256.json` | Repository distribution-file checksums |

Machine CSVs retain plain numbers (no display thousands separators) and use normal CSV quoting. Table values and frozen summaries were not recalculated for distribution.

## Upstream resources and compatibility patch

VDN: [DrawZeroPoint/VectorDetectionNetwork](https://github.com/DrawZeroPoint/VectorDetectionNetwork), GNU GPL v3.0. Reference: Z. Dong, Y. Gao, Y. Yan and F. Chen, *Vector Detection Network: An Application Study on Robots Reading Analog Meters in the Wild*, IEEE Transactions on Artificial Intelligence 2(5), 394–403 (2021), DOI: 10.1109/TAI.2021.3105936.

Pointer-10K must be obtained independently from the dataset links in the [upstream README](https://github.com/DrawZeroPoint/VectorDetectionNetwork#the-pointer-10k-dataset), under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Images and annotation archives are not mirrored here. ResNet18/pretrained or trained `.pth` files are not included; obtain permitted initialization files independently and train/recover weights in your own environment.

To inspect the compatibility patch, create a **separate scratch checkout**; do not run archival preparation scripts over this repository:

```sh
git clone https://github.com/DrawZeroPoint/VectorDetectionNetwork.git VDN-scratch
git -C VDN-scratch checkout 68afe1efbdb35d3196d9a6243bfac8e5c9de5ceb
# Set PATCH to the absolute path in this release archive.
PATCH=/absolute/path/gauge-pointer-vdn-audit/archived_frozen_scripts/vdn_smoke/official_eval_compat.patch
git -C VDN-scratch apply --check "$PATCH"
# If the check succeeds and you have reviewed the changes:
git -C VDN-scratch apply "$PATCH"
```

This packaging task did not execute the patch or inference. The patch adapts deprecated NumPy aliases and defers unused imports; the historical setup includes separately built mask extensions. It is not a complete cross-platform installer. Its actual SHA-256 is `970be5f815be2fd69f3bd414733022635cc067a260b3d0fa85435a60db97e0a8`; the archived patch manifest records the different historical hash `98819474b9468db8231e3935a642862eecf1b6664ed3b72486ff7f0c70220494`. Both are disclosed, not silently reconciled. Archived scripts expect the original research layout and external inputs; see `archived_frozen_scripts/README.md` for limitations and historical environment.

## Download the fresh180 distribution

The images are Release assets, **never Git-tracked files**. Download the public v1.0.0 release:

```sh
gh release download v1.0.0 --repo sevenwong270/gauge-pointer-vdn-audit --pattern fresh180_images_noexif_v1.zip --pattern release_assets_sha256.json --dir downloads
```

You can also download the assets from the GitHub release page. The asset manifest records the ZIP's exact hash and size. Validate the downloaded ZIP before extracting:

```python
from pathlib import Path
import hashlib, json, zipfile
d = Path('downloads')
m = json.loads((d / 'release_assets_sha256.json').read_text(encoding='utf-8'))
z = d / 'fresh180_images_noexif_v1.zip'
assert hashlib.sha256(z.read_bytes()).hexdigest() == m[z.name]['sha256']
with zipfile.ZipFile(z) as archive:
    records = json.loads(archive.read('fresh180_published_vs_frozen_sha256.json'))
    assert len(records) == 180
    for r in records:
        b = archive.read('fresh180_images_noexif/' + r['id'] + '.jpg')
        assert hashlib.sha256(b).hexdigest() == r['published_sha256']
        assert r['pixel_identical'] is True
```

All 180 originals have Orientation=1. The distribution removes metadata JPEG segments (including EXIF/XMP/ICC/GPS-bearing application segments and comments) without JPEG-frame re-encoding. Technical Adobe transform markers, if present, are preserved for decoding. Both OpenCV `imread(IMREAD_COLOR)` and Pillow independently compare original and published pixel arrays, and JPEG coding segments are compared byte-for-byte. The per-image manifest connects original frozen hashes to new distribution hashes. ZIP member dates are fixed release dates, not capture timestamps. Photos and original annotations: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), attribution Zishuo Wang.

## Interpretation boundaries

The early 240 photographs were development data; their original images are excluded. The fresh180 set uses three physical gauges and manually drawn boxes; one gauge's previously-unused status is operator-reported. Only crop factor 1.0 was used for fresh180; it lacks the earlier set's crop sensitivity experiment. No results, thresholds, training, selection rules or metrics were changed for this package. Raw/post-NMS identity on most test models is genuine; the full-split seed12 default exception is documented in the tables. Original/published manifest hashes differ where privacy transformations were necessary; never replace a frozen original-image hash with a stripped-file hash.

See `LICENSE` for component-specific rights and upstream exclusions. No private capture mapping, unrelated work log, credentials or unstripped photos are included.

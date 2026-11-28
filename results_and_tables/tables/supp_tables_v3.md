# Supplementary tables

## Supplementary Table S1a. Full-split training control: post-NMS test results

| Seed | Score filter | Valid/685 | Coverage (%) | FP | FN | Mean (°) | Median (°) | P95 (°) | Max (°) | >5° | >10° | >20° | Joint F1@5° | Joint F1@10° | Joint F1@20° |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20261112 | default | 623/685 | 90.95 | 93 | 62 | 2.82 | 1.77 | 8.79 | 28.87 | 97 | 20 | 4 | 0.7509 | 0.8608 | 0.8837 |
| 20261112 | 0.63 | 598/685 | 87.30 | 30 | 87 | 2.61 | 1.70 | 7.69 | 28.87 | 85 | 14 | 2 | 0.7814 | 0.8896 | 0.9078 |
| 20261113 | default | 625/685 | 91.24 | 74 | 60 | 3.08 | 1.70 | 9.00 | 118.80 | 96 | 24 | 5 | 0.7645 | 0.8685 | 0.8960 |
| 20261113 | 0.63 | 599/685 | 87.45 | 28 | 86 | 2.58 | 1.65 | 7.94 | 17.50 | 83 | 17 | 0 | 0.7866 | 0.8872 | 0.9131 |
| 20261114 | default | 629/685 | 91.82 | 79 | 56 | 3.58 | 1.78 | 8.92 | 168.42 | 86 | 25 | 8 | 0.7796 | 0.8672 | 0.8916 |
| 20261114 | 0.63 | 602/685 | 87.88 | 30 | 83 | 2.56 | 1.73 | 7.94 | 35.85 | 71 | 15 | 1 | 0.8064 | 0.8914 | 0.9127 |

The full-split training control contains 3,806 images and 5,210 instances; annotation 5673 remains excluded.

## Supplementary Table S1b. Paired test differences: full split minus deduplicated training

| Seed | Metric | Exact difference | 6 decimals | 4 decimals | 3 decimals |
|---|---|---|---|---|---|
| 20261112 | OKS AP | 0.0023046320819339 | 0.002305 | 0.0023 | 0.002 |
| 20261112 | VDS AP | 0.0209581687064884 | 0.020958 | 0.0210 | 0.021 |
| 20261112 | Joint F1@10° | 0.0189333626164461 | 0.018933 | 0.0189 | 0.019 |
| 20261113 | OKS AP | 0.0022134436869594 | 0.002213 | 0.0022 | 0.002 |
| 20261113 | VDS AP | 0.0153669571323517 | 0.015367 | 0.0154 | 0.015 |
| 20261113 | Joint F1@10° | 0.0009237383162102 | 0.000924 | 0.0009 | 0.001 |
| 20261114 | OKS AP | 0.0069354747905353 | 0.006935 | 0.0069 | 0.007 |
| 20261114 | VDS AP | -0.0073694698084701 | -0.007369 | -0.0074 | -0.007 |
| 20261114 | Joint F1@10° | 0.0063794039023505 | 0.006379 | 0.0064 | 0.006 |

The exact difference is shown with its 6-, 4- and 3-decimal roundings.

## Supplementary Table S1c. Full-split training control: official default AP and AR

| Seed | OKS AP | OKS AR | VDS AP | VDS AR |
|---|---|---|---|---|
| 20261112 | 0.9445 | 0.9543 | 0.7674 | 0.8536 |
| 20261113 | 0.9551 | 0.9601 | 0.7870 | 0.8597 |
| 20261114 | 0.9631 | 0.9693 | 0.7757 | 0.8565 |

Official AP/AR are reported separately from joint F1.

## Supplementary Table S2. Test instances with post-NMS/default error above 20 degrees

| Seed | Image ID | Instance ID | Truth angle (°) | Predicted angle (°) | Error (°) | Raw peak score | Filtered at 0.63 |
|---|---|---|---|---|---|---|---|
| 20261112 | 7815 | 177 | 221.569972 | 192.201639 | 29.368332 | 0.942993 | No |
| 20261112 | 7757 | 356 | 240.028505 | 205.986323 | 34.042182 | 0.458852 | Yes |
| 20261112 | 7832 | 404 | 153.245855 | 93.896069 | 59.349786 | 0.863584 | No |
| 20261112 | 7753 | 414 | 237.162204 | 207.664457 | 29.497747 | 0.767539 | No |
| 20261112 | 6107 | 918 | 300.692643 | 326.242461 | 25.549818 | 0.242396 | Yes |
| 20261113 | 7861 | 36 | 242.783888 | 277.346852 | 34.562963 | 0.145370 | Yes |
| 20261113 | 7846 | 62 | 86.583412 | 127.355025 | 40.771614 | 0.226402 | Yes |
| 20261113 | 7797 | 78 | 242.694495 | 217.396726 | 25.297769 | 0.563598 | Yes |
| 20261113 | 7832 | 404 | 153.245855 | 130.759389 | 22.486466 | 0.533723 | Yes |
| 20261113 | 7778 | 406 | 221.794784 | 248.483866 | 26.689082 | 0.073604 | Yes |
| 20261113 | 7872 | 430 | 246.037511 | 220.376324 | 25.661187 | 0.463302 | Yes |
| 20261114 | 7846 | 62 | 86.583412 | 128.347307 | 41.763895 | 0.265137 | Yes |
| 20261114 | 7761 | 144 | 205.127824 | 168.399923 | 36.727901 | 0.334054 | Yes |
| 20261114 | 7840 | 348 | 331.011177 | 109.069621 | 138.058444 | 0.151266 | Yes |
| 20261114 | 7772 | 378 | 228.918249 | 204.280987 | 24.637262 | 0.859473 | No |
| 20261114 | 7832 | 404 | 153.245855 | 116.607004 | 36.638851 | 0.731791 | No |
| 20261114 | 7753 | 414 | 237.162204 | 196.666633 | 40.495570 | 0.899367 | No |
| 20261114 | 1742 | 610 | 260.768192 | 237.263901 | 23.504290 | 0.012688 | Yes |
| 20261114 | 2675 | 844 | 222.692627 | 245.278111 | 22.585484 | 0.953981 | No |

Descriptive display based on locked test results; not used to adjust any setting. Repeated instances across seeds are separate events. No causal attribution is made.

## Supplementary Table S3. Annotation-quality checks for the newly acquired photographs

| Check | n | Median (°) | P95 (°) | Max (°) |
|---|---|---|---|---|
| Blind repeat: all | 30 | 0.86 | 2.06 | 2.59 |
| Blind repeat: M025 | 10 | 0.91 | 1.64 | 1.81 |
| Blind repeat: M06 | 10 | 0.75 | 1.31 | 1.39 |
| Blind repeat: M25 | 10 | 0.95 | 2.37 | 2.59 |
| Above/below interface: all | 10 | 0.65 | 1.52 | 1.59 |

Same-annotator differences and above/below-interface segment differences describe annotation variability; neither is a calibrated physical-error estimate.

## Supplementary Table S4. Earlier development photographs: mean angular error by crop scale

| Seed | Crop scale | All: MAE (°) | M06: MAE (°) | M25: MAE (°) |
|---|---|---|---|---|
| 20261112 | 0.90 | 2.61 | 1.81 | 3.37 |
| 20261112 | 0.95 | 2.65 | 1.72 | 3.53 |
| 20261112 | 1.00 | 2.14 | 1.62 | 2.64 |
| 20261112 | 1.05 | 2.23 | 1.75 | 2.68 |
| 20261112 | 1.10 | 2.03 | 1.68 | 2.37 |
| 20261113 | 0.90 | 2.55 | 1.80 | 3.26 |
| 20261113 | 0.95 | 2.22 | 1.62 | 2.78 |
| 20261113 | 1.00 | 2.04 | 1.49 | 2.57 |
| 20261113 | 1.05 | 1.89 | 1.39 | 2.36 |
| 20261113 | 1.10 | 1.78 | 1.34 | 2.21 |
| 20261114 | 0.90 | 2.12 | 2.14 | 2.10 |
| 20261114 | 0.95 | 1.98 | 1.84 | 2.12 |
| 20261114 | 1.00 | 1.92 | 1.66 | 2.17 |
| 20261114 | 1.05 | 1.93 | 1.54 | 2.30 |
| 20261114 | 1.10 | 1.89 | 1.52 | 2.25 |

The development collection contains 117 M06 and 123 M25 photographs. Scale 1.00 was primary; no best scale was selected.

## Supplementary Table S5. Pointer-10K raw-branch test results (descriptive)

| Training split | Seed | Score filter | Valid/685 | Coverage (%) | FP | FN | Mean (°) | Median (°) | P95 (°) | Max (°) | >5° | >10° | >20° | Joint F1@5° | Joint F1@10° | Joint F1@20° |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Deduplicated | 20261112 | default | 619/685 | 90.36 | 100 | 66 | 3.11 | 1.88 | 9.19 | 59.35 | 113 | 28 | 5 | 0.7208 | 0.8419 | 0.8746 |
| Deduplicated | 20261112 | 0.63 | 592/685 | 86.42 | 34 | 93 | 2.85 | 1.83 | 8.07 | 59.35 | 97 | 17 | 3 | 0.7551 | 0.8772 | 0.8986 |
| Deduplicated | 20261113 | default | 634/685 | 92.55 | 78 | 51 | 3.17 | 2.08 | 9.38 | 40.77 | 112 | 28 | 6 | 0.7473 | 0.8676 | 0.8991 |
| Deduplicated | 20261113 | 0.63 | 606/685 | 88.47 | 27 | 79 | 2.77 | 1.98 | 8.22 | 19.38 | 92 | 16 | 0 | 0.7800 | 0.8953 | 0.9196 |
| Deduplicated | 20261114 | default | 631/685 | 92.12 | 85 | 54 | 3.36 | 1.88 | 9.35 | 138.06 | 113 | 28 | 8 | 0.7395 | 0.8608 | 0.8894 |
| Deduplicated | 20261114 | 0.63 | 608/685 | 88.76 | 28 | 77 | 2.89 | 1.83 | 8.58 | 40.50 | 98 | 20 | 4 | 0.7721 | 0.8902 | 0.9145 |
| Full split | 20261112 | default | 623/685 | 90.95 | 95 | 62 | 2.82 | 1.77 | 8.79 | 28.87 | 97 | 20 | 4 | 0.7498 | 0.8596 | 0.8824 |
| Full split | 20261112 | 0.63 | 598/685 | 87.30 | 30 | 87 | 2.61 | 1.70 | 7.69 | 28.87 | 85 | 14 | 2 | 0.7814 | 0.8896 | 0.9078 |
| Full split | 20261113 | default | 625/685 | 91.24 | 74 | 60 | 3.08 | 1.70 | 9.00 | 118.80 | 96 | 24 | 5 | 0.7645 | 0.8685 | 0.8960 |
| Full split | 20261113 | 0.63 | 599/685 | 87.45 | 28 | 86 | 2.58 | 1.65 | 7.94 | 17.50 | 83 | 17 | 0 | 0.7866 | 0.8872 | 0.9131 |
| Full split | 20261114 | default | 629/685 | 91.82 | 79 | 56 | 3.58 | 1.78 | 8.92 | 168.42 | 86 | 25 | 8 | 0.7796 | 0.8672 | 0.8916 |
| Full split | 20261114 | 0.63 | 602/685 | 87.88 | 30 | 83 | 2.56 | 1.73 | 7.94 | 35.85 | 71 | 15 | 1 | 0.8064 | 0.8914 | 0.9127 |

Raw peaks are a descriptive branch; post-NMS remains the primary branch. Default and fixed-threshold columns are derived from the same locked predictions.

On the 539 test images, raw and post-NMS results are identical for all three deduplicated-training seeds and full-split seeds 20261113 and 20261114. Only full-split seed 20261112 under default decoding differs: raw has two additional false positives (95 versus 93), with corresponding differences in joint precision and F1. Threshold-0.63 results are identical for this seed as well.

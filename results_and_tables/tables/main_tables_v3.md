# Main manuscript tables

## Table 1. Pointer-10K data splits and duplicate audit

| Split | Split-referenced images | Split-referenced instances | Archive directory files |
|---|---|---|---|
| train | 3,806 | 5,211 | 3,816 |
| val | 1,083 | 1,469 | 1,085 |
| test | 539 | 685 | 539 |
| debug | 2 | 3 | 2 |
| Total split-referenced entries | 5,430 | 7,368 | 5,442 |

5,430 image and 7,368 instance entries are split-referenced entries, not unique images. The unique-image count is unconfirmed.

53 train–validation byte-duplicate images (1.39% of the original training images) were removed. The deduplicated training set has 3,753 images and 5,117 instances; annotation 5673 was excluded.

The audit reports one debug–train byte-identical group and no train–test byte-identical group. It reports 124 train–test pHash candidates; the first 12 were reviewed provisionally in report order (3 judged nearly identical, 8 possibly the same gauge or scene, 1 undecided), not as a random sample. No test-set change or population overlap-rate estimate follows.

The archive also contains 10 training and 2 validation same-directory byte-identical copies ending in (1).jpg. These are archive files rather than additional split-referenced entries.

## Table 2. Validation matching-gate sensitivity on seed 20261112

| Gate (% diagonal) | Branch | Matched/1,469 | FP | FN | Mean (°) | Median (°) | P95 (°) | Max (°) | >150° | Joint F1@10° |
|---|---|---|---|---|---|---|---|---|---|---|
| 1% | raw | 1,360/1,469 | 117 | 109 | 2.67 | 1.61 | 7.12 | 91.38 | 0 | 0.9022 |
| 1% | post-NMS | 1,360/1,469 | 115 | 109 | 2.67 | 1.61 | 7.12 | 91.38 | 0 | 0.9029 |
| 2% (primary) | raw | 1,419/1,469 | 58 | 50 | 2.74 | 1.62 | 7.44 | 91.38 | 0 | 0.9369 |
| 2% (primary) | post-NMS | 1,419/1,469 | 56 | 50 | 2.74 | 1.62 | 7.44 | 91.38 | 0 | 0.9375 |
| 3% | raw | 1,431/1,469 | 46 | 38 | 2.78 | 1.63 | 7.59 | 91.38 | 0 | 0.9430 |
| 3% | post-NMS | 1,431/1,469 | 44 | 38 | 2.78 | 1.63 | 7.59 | 91.38 | 0 | 0.9436 |
| 5% | raw | 1,438/1,469 | 39 | 31 | 3.10 | 1.63 | 7.67 | 179.57 | 2 | 0.9450 |
| 5% | post-NMS | 1,438/1,469 | 37 | 31 | 3.10 | 1.63 | 7.67 | 179.57 | 2 | 0.9457 |

The primary positional gate is 2% of the image diagonal. Matching is independent of angular error; raw and post-NMS are kept separate.

## Table 3. Pointer-10K test-set main results, post-NMS

| Seed | Score filter | Valid/685 | Coverage (%) | FP | FN | Mean (°) | Median (°) | P95 (°) | Max (°) | >5° | >10° | >20° | Joint F1@5° | Joint F1@10° | Joint F1@20° |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20261112 | default | 619/685 | 90.36 | 100 | 66 | 3.11 | 1.88 | 9.19 | 59.35 | 113 | 28 | 5 | 0.7208 | 0.8419 | 0.8746 |
| 20261112 | 0.63 | 592/685 | 86.42 | 34 | 93 | 2.85 | 1.83 | 8.07 | 59.35 | 97 | 17 | 3 | 0.7551 | 0.8772 | 0.8986 |
| 20261113 | default | 634/685 | 92.55 | 78 | 51 | 3.17 | 2.08 | 9.38 | 40.77 | 112 | 28 | 6 | 0.7473 | 0.8676 | 0.8991 |
| 20261113 | 0.63 | 606/685 | 88.47 | 27 | 79 | 2.77 | 1.98 | 8.22 | 19.38 | 92 | 16 | 0 | 0.7800 | 0.8953 | 0.9196 |
| 20261114 | default | 631/685 | 92.12 | 85 | 54 | 3.36 | 1.88 | 9.35 | 138.06 | 113 | 28 | 8 | 0.7395 | 0.8608 | 0.8894 |
| 20261114 | 0.63 | 608/685 | 88.76 | 28 | 77 | 2.89 | 1.83 | 8.58 | 40.50 | 98 | 20 | 4 | 0.7721 | 0.8902 | 0.9145 |

Deduplicated training. Angular summaries use valid matched directions; coverage retains the full ground-truth denominator. Joint scores are not AP. Raw-peak results are identical to post-NMS for all three deduplicated models on the test set (Supplementary Table S5).

## Table 4. Official-evaluator OKS and VDS metrics on Pointer-10K test set

| Model/seed | OKS AP | OKS AR | VDS AP | VDS AR |
|---|---|---|---|---|
| 20261112 | 0.9422 | 0.9521 | 0.7464 | 0.8381 |
| 20261113 | 0.9529 | 0.9591 | 0.7716 | 0.8550 |
| 20261114 | 0.9561 | 0.9654 | 0.7831 | 0.8601 |
| VDN ResNet-18 (reported in [1], Table I) | 0.953 | 0.960 | 0.776 | 0.859 |

Our models use the deduplicated training split, exclude annotation 5673, and use a compatibility copy of the author evaluator. The original-paper row is contextual, not a controlled comparison.

## Table 5. Newly acquired 180 photographs: overall direction error per seed

| Seed | Valid/180 | Coverage (%) | Mean (°) | Median (°) | P90 (°) | P95 (°) | Max (°) | >5° | >10° | >20° |
|---|---|---|---|---|---|---|---|---|---|---|
| 20261112 | 180/180 | 100.00 | 2.16 | 1.77 | 4.40 | 5.24 | 10.48 | 12 | 1 | 0 |
| 20261113 | 180/180 | 100.00 | 1.62 | 1.12 | 3.76 | 4.59 | 6.84 | 6 | 0 | 0 |
| 20261114 | 180/180 | 100.00 | 2.00 | 1.70 | 3.71 | 4.70 | 9.51 | 6 | 0 | 0 |

Crop scale = 1.0. Default decoding is shown; the fixed 0.63 threshold rejected no photograph, and the thresholded results are identical. No crop-scale sensitivity analysis was run.

## Table 6. Newly acquired 180 photographs: descriptive breakdown by gauge and nominal setting

| Gauge | Nominal setting (MPa) | n | 20261112 Mean (°) | 20261112 Median (°) | 20261112 Max (°) | 20261113 Mean (°) | 20261113 Median (°) | 20261113 Max (°) | 20261114 Mean (°) | 20261114 Median (°) | 20261114 Max (°) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| M025 | 0.025 | 15 | 4.01 | 3.62 | 10.48 | 1.51 | 0.91 | 5.36 | 3.10 | 3.37 | 7.68 |
| M025 | 0.075 | 15 | 2.52 | 2.41 | 7.64 | 3.15 | 3.30 | 5.19 | 2.59 | 2.89 | 5.27 |
| M025 | 0.125 | 15 | 1.27 | 1.17 | 3.22 | 1.53 | 0.98 | 4.59 | 1.76 | 1.85 | 4.87 |
| M025 | 0.175 | 15 | 2.22 | 1.67 | 5.27 | 1.18 | 0.64 | 3.51 | 1.68 | 1.75 | 3.40 |
| M06 | 0.06 | 15 | 2.31 | 1.77 | 5.98 | 0.65 | 0.39 | 1.74 | 1.77 | 1.66 | 3.28 |
| M06 | 0.18 | 15 | 1.53 | 1.40 | 3.41 | 1.09 | 1.36 | 2.08 | 1.50 | 1.12 | 4.65 |
| M06 | 0.30 | 15 | 1.68 | 1.55 | 3.92 | 1.07 | 0.99 | 2.55 | 1.02 | 0.83 | 2.69 |
| M06 | 0.42 | 15 | 1.02 | 0.97 | 2.66 | 0.97 | 0.77 | 2.48 | 1.92 | 1.73 | 3.87 |
| M25 | 0.25 | 15 | 3.92 | 3.69 | 7.99 | 1.94 | 2.04 | 5.01 | 2.87 | 2.27 | 9.51 |
| M25 | 0.75 | 15 | 2.38 | 2.36 | 4.63 | 3.14 | 3.54 | 6.84 | 2.60 | 2.22 | 5.34 |
| M25 | 1.25 | 15 | 1.23 | 0.78 | 4.95 | 1.57 | 1.73 | 3.96 | 1.53 | 1.25 | 4.18 |
| M25 | 1.75 | 15 | 1.83 | 1.86 | 3.95 | 1.66 | 1.08 | 5.16 | 1.63 | 1.52 | 3.49 |

Descriptive only. Three rounds of repositioning do not make the nominal settings independent samples. Liquid-interface appearance, gauge identity and pointer angle are confounded.

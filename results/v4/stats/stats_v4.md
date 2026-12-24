# Round-4 statistics over tasks (mean of task means; the paper pools by source)

## Explainers: mean over tasks [hierarchical 95% CI]

| family | mask | explainer | FC | chance | FC-chance (tasks below) | recall | AUROC | perfect runs |
|---|---|---|---|---|---|---|---|---|
| cnn | ip | DeepSHAP | 0.06 [0.00, 0.15] | 0.34 [0.17, 0.53] | -0.28 (7/7) | 0.62 [0.47, 0.77] | 0.92 [0.85, 0.98] | 4/35 |
| cnn | ip | Grad x Input | 0.13 [0.04, 0.22] | 0.34 [0.17, 0.52] | -0.21 (7/7) | 0.75 [0.67, 0.84] | 0.86 [0.80, 0.93] | 1/35 |
| cnn | ip | IG, data baseline | 0.06 [0.00, 0.13] | 0.34 [0.17, 0.53] | -0.28 (7/7) | 0.63 [0.48, 0.78] | 0.93 [0.87, 0.98] | 4/35 |
| cnn | ip | IntegratedGradients | 0.17 [0.05, 0.30] | 0.34 [0.17, 0.53] | -0.17 (7/7) | 0.75 [0.66, 0.84] | 0.88 [0.81, 0.94] | 0/35 |
| cnn | ip | KernelSHAP | 0.06 [0.00, 0.14] | 0.34 [0.17, 0.53] | -0.28 (7/7) | 0.65 [0.53, 0.79] | 0.89 [0.84, 0.94] | 4/35 |
| cnn | ip | LIME | 0.13 [0.05, 0.24] | 0.34 [0.17, 0.53] | -0.21 (7/7) | 0.75 [0.68, 0.82] | 0.81 [0.77, 0.87] | 1/35 |
| cnn | ip | Occlusion (zero field) | 0.10 [0.02, 0.21] | 0.34 [0.17, 0.54] | -0.23 (7/7) | 0.82 [0.76, 0.88] | 0.94 [0.88, 0.99] | 3/35 |
| cnn | ip | Saliency | 0.20 [0.11, 0.29] | 0.34 [0.17, 0.53] | -0.14 (3/7) | 0.73 [0.66, 0.82] | 0.61 [0.51, 0.74] | 4/35 |
| cnn | ip | SmoothGrad | 0.19 [0.09, 0.28] | 0.34 [0.16, 0.53] | -0.15 (3/7) | 0.74 [0.65, 0.83] | 0.62 [0.51, 0.75] | 4/35 |
| cnn | none | DeepSHAP | 0.22 [0.06, 0.40] | 0.51 [0.33, 0.69] | -0.29 (5/5) | 0.80 [0.64, 0.94] | 0.91 [0.85, 0.97] | 0/15 |
| cnn | none | Grad x Input | 0.30 [0.12, 0.52] | 0.51 [0.33, 0.70] | -0.20 (5/5) | 0.87 [0.78, 0.96] | 0.89 [0.81, 0.97] | 0/15 |
| cnn | none | IG, data baseline | 0.19 [0.04, 0.34] | 0.51 [0.32, 0.70] | -0.32 (5/5) | 0.75 [0.58, 0.92] | 0.92 [0.86, 0.97] | 0/15 |
| cnn | none | IntegratedGradients | 0.33 [0.14, 0.54] | 0.51 [0.33, 0.70] | -0.18 (5/5) | 0.86 [0.78, 0.95] | 0.90 [0.84, 0.96] | 0/15 |
| cnn | none | KernelSHAP | 0.10 [0.01, 0.22] | 0.51 [0.33, 0.70] | -0.40 (5/5) | 0.82 [0.73, 0.90] | 0.90 [0.84, 0.96] | 1/15 |
| cnn | none | LIME | 0.40 [0.27, 0.53] | 0.51 [0.33, 0.70] | -0.11 (3/5) | 0.79 [0.54, 0.95] | 0.84 [0.77, 0.92] | 0/15 |
| cnn | none | Occlusion (zero field) | 0.03 [0.00, 0.09] | 0.51 [0.33, 0.70] | -0.48 (5/5) | 0.71 [0.59, 0.85] | 0.95 [0.91, 0.99] | 2/15 |
| cnn | none | Saliency | 0.30 [0.14, 0.53] | 0.51 [0.33, 0.70] | -0.21 (5/5) | 0.87 [0.79, 0.95] | 0.83 [0.70, 0.95] | 1/15 |
| cnn | none | SmoothGrad | 0.29 [0.12, 0.52] | 0.51 [0.33, 0.70] | -0.22 (4/5) | 0.82 [0.68, 0.95] | 0.83 [0.70, 0.95] | 1/15 |
| rf | ip | Impurity (global) | 0.00 [0.00, 0.00] | 0.12 [0.03, 0.22] | -0.12 (4/7) | 0.65 [0.48, 0.79] | 0.96 [0.93, 1.00] | 2/35 |
| rf | ip | KernelSHAP | 0.00 [0.00, 0.00] | 0.12 [0.03, 0.22] | -0.12 (4/7) | 0.59 [0.43, 0.74] | 0.97 [0.92, 1.00] | 2/35 |
| rf | ip | LIME | 0.00 [0.00, 0.00] | 0.12 [0.03, 0.22] | -0.12 (4/7) | 0.49 [0.34, 0.60] | 0.94 [0.85, 0.99] | 0/35 |
| rf | ip | TreeSHAP interventional | 0.00 [0.00, 0.00] | 0.12 [0.03, 0.22] | -0.12 (4/7) | 0.60 [0.45, 0.74] | 0.99 [0.97, 1.00] | 2/35 |
| rf | ip | TreeSHAP path-dependent | 0.00 [0.00, 0.00] | 0.12 [0.03, 0.22] | -0.12 (4/7) | 0.62 [0.46, 0.77] | 0.99 [0.97, 1.00] | 2/35 |
| rf | none | Impurity (global) | 0.00 [0.00, 0.00] | 0.24 [0.10, 0.37] | -0.24 (4/5) | 0.73 [0.59, 0.87] | 0.97 [0.90, 1.00] | 2/15 |
| rf | none | KernelSHAP | 0.00 [0.00, 0.00] | 0.24 [0.10, 0.37] | -0.24 (4/5) | 0.69 [0.56, 0.84] | 0.98 [0.96, 1.00] | 2/15 |
| rf | none | LIME | 0.00 [0.00, 0.00] | 0.24 [0.10, 0.36] | -0.24 (4/5) | 0.57 [0.43, 0.71] | 0.89 [0.79, 0.99] | 0/15 |
| rf | none | TreeSHAP interventional | 0.00 [0.00, 0.00] | 0.24 [0.10, 0.37] | -0.24 (4/5) | 0.68 [0.53, 0.83] | 0.98 [0.95, 1.00] | 1/15 |
| rf | none | TreeSHAP path-dependent | 0.00 [0.00, 0.00] | 0.24 [0.10, 0.36] | -0.24 (4/5) | 0.70 [0.53, 0.85] | 0.95 [0.86, 1.00] | 2/15 |
| xgb | ip | Gain (global) | 0.14 [0.04, 0.25] | 0.43 [0.30, 0.55] | -0.29 (6/7) | 0.58 [0.39, 0.75] | 0.73 [0.55, 0.90] | 0/35 |
| xgb | ip | KernelSHAP | 0.02 [0.00, 0.07] | 0.43 [0.31, 0.55] | -0.41 (7/7) | 0.68 [0.55, 0.81] | 0.94 [0.89, 0.99] | 2/35 |
| xgb | ip | LIME | 0.11 [0.04, 0.19] | 0.43 [0.30, 0.55] | -0.32 (7/7) | 0.59 [0.47, 0.72] | 0.87 [0.77, 0.95] | 0/35 |
| xgb | ip | TreeSHAP interventional | 0.02 [0.00, 0.08] | 0.43 [0.31, 0.55] | -0.40 (7/7) | 0.71 [0.60, 0.82] | 0.96 [0.93, 0.99] | 2/35 |
| xgb | ip | TreeSHAP path-dependent | 0.03 [0.00, 0.08] | 0.43 [0.31, 0.56] | -0.40 (7/7) | 0.73 [0.65, 0.82] | 0.96 [0.93, 0.99] | 1/35 |
| xgb | none | Gain (global) | 0.10 [0.00, 0.22] | 0.56 [0.44, 0.70] | -0.45 (5/5) | 0.75 [0.50, 0.98] | 0.90 [0.79, 1.00] | 5/15 |
| xgb | none | KernelSHAP | 0.00 [0.00, 0.00] | 0.56 [0.44, 0.71] | -0.56 (5/5) | 0.63 [0.52, 0.78] | 0.97 [0.93, 1.00] | 2/15 |
| xgb | none | LIME | 0.01 [0.00, 0.04] | 0.56 [0.44, 0.71] | -0.55 (5/5) | 0.72 [0.53, 0.90] | 0.94 [0.89, 0.98] | 4/15 |
| xgb | none | TreeSHAP interventional | 0.04 [0.00, 0.12] | 0.56 [0.44, 0.70] | -0.52 (5/5) | 0.82 [0.66, 0.97] | 0.97 [0.94, 1.00] | 5/15 |
| xgb | none | TreeSHAP path-dependent | 0.04 [0.00, 0.13] | 0.56 [0.44, 0.71] | -0.51 (5/5) | 0.78 [0.64, 0.93] | 0.97 [0.94, 1.00] | 5/15 |

## Planned contrasts (A - B), Holm over all contrasts of one metric

| family | mask | contrast | metric | mean of tasks [CI] | tasks +/- | sign-flip p (min) | Holm | mixed p |
|---|---|---|---|---|---|---|---|---|
| cnn | ip | Saliency - IG, data baseline | fc | +0.140 [+0.080, +0.205] | 6/0 of 7 | 0.031 (0.016) | 0.750 | 1.34e-05 |
| cnn | ip | Saliency - DeepSHAP | fc | +0.135 [+0.072, +0.199] | 6/0 of 7 | 0.031 (0.016) | 0.750 | 3.2e-05 |
| cnn | ip | Saliency - KernelSHAP | fc | +0.135 [+0.069, +0.200] | 6/0 of 7 | 0.031 (0.016) | 0.750 | 0.000102 |
| cnn | ip | IntegratedGradients - IG, data baseline | fc | +0.113 [+0.018, +0.243] | 5/0 of 7 | 0.062 (0.016) | 1.000 | 0.0674 |
| cnn | ip | Saliency - IntegratedGradients | fc | +0.027 [-0.155, +0.163] | 5/2 of 7 | 0.797 (0.016) | 1.000 | 0.76 |
| cnn | ip | LIME - KernelSHAP | fc | +0.067 [-0.021, +0.151] | 6/1 of 7 | 0.188 (0.016) | 1.000 | 0.137 |
| cnn | ip | SmoothGrad - Saliency | fc | -0.009 [-0.029, +0.002] | 1/3 of 7 | 0.250 (0.016) | 1.000 | 0.232 |
| cnn | none | Saliency - IG, data baseline | fc | +0.109 [-0.065, +0.266] | 3/2 of 5 | 0.312 (0.062) | 1.000 | 0.226 |
| cnn | none | Saliency - DeepSHAP | fc | +0.079 [-0.075, +0.211] | 3/2 of 5 | 0.312 (0.062) | 1.000 | 0.304 |
| cnn | none | Saliency - KernelSHAP | fc | +0.192 [+0.015, +0.409] | 4/1 of 5 | 0.188 (0.062) | 1.000 | 0.0728 |
| cnn | none | IntegratedGradients - IG, data baseline | fc | +0.139 [+0.072, +0.221] | 5/0 of 5 | 0.062 (0.062) | 1.000 | 0.000195 |
| cnn | none | Saliency - IntegratedGradients | fc | -0.030 [-0.189, +0.117] | 3/2 of 5 | 0.750 (0.062) | 1.000 | 0.723 |
| cnn | none | LIME - KernelSHAP | fc | +0.295 [+0.175, +0.416] | 5/0 of 5 | 0.062 (0.062) | 1.000 | 1.79e-07 |
| cnn | none | SmoothGrad - Saliency | fc | -0.011 [-0.061, +0.036] | 1/3 of 5 | 0.625 (0.062) | 1.000 | 0.598 |
| rf | ip | KernelSHAP - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 7 | 1.000 (0.016) | 1.000 | - |
| rf | ip | LIME - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 7 | 1.000 (0.016) | 1.000 | - |
| rf | ip | Impurity (global) - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 7 | 1.000 (0.016) | 1.000 | - |
| rf | none | KernelSHAP - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 5 | 1.000 (0.062) | 1.000 | - |
| rf | none | LIME - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 5 | 1.000 (0.062) | 1.000 | - |
| rf | none | Impurity (global) - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 5 | 1.000 (0.062) | 1.000 | - |
| xgb | ip | KernelSHAP - TreeSHAP interventional | fc | -0.006 [-0.023, +0.000] | 0/1 of 7 | 1.000 (0.016) | 1.000 | 0.317 |
| xgb | ip | LIME - TreeSHAP interventional | fc | +0.085 [+0.000, +0.182] | 4/1 of 7 | 0.188 (0.016) | 1.000 | 0.0889 |
| xgb | none | KernelSHAP - TreeSHAP interventional | fc | -0.038 [-0.118, +0.000] | 0/1 of 5 | 1.000 (0.062) | 1.000 | 0.317 |
| xgb | none | LIME - TreeSHAP interventional | fc | -0.027 [-0.117, +0.033] | 1/1 of 5 | 1.000 (0.062) | 1.000 | 0.522 |
| cnn | ip | Saliency - IG, data baseline | auroc | -0.318 [-0.449, -0.173] | 0/7 of 7 | 0.016 (0.016) | 0.375 | 3.4e-05 |
| cnn | ip | Saliency - DeepSHAP | auroc | -0.305 [-0.447, -0.156] | 0/7 of 7 | 0.016 (0.016) | 0.375 | 0.000119 |
| cnn | ip | Saliency - KernelSHAP | auroc | -0.278 [-0.401, -0.151] | 0/7 of 7 | 0.016 (0.016) | 0.375 | 6.68e-05 |
| cnn | ip | IntegratedGradients - IG, data baseline | auroc | -0.054 [-0.088, -0.023] | 0/7 of 7 | 0.016 (0.016) | 0.375 | 0.00062 |
| cnn | ip | Saliency - IntegratedGradients | auroc | -0.264 [-0.404, -0.130] | 0/7 of 7 | 0.016 (0.016) | 0.375 | 0.000388 |
| cnn | ip | LIME - KernelSHAP | auroc | -0.078 [-0.122, -0.038] | 0/7 of 7 | 0.016 (0.016) | 0.375 | 6.66e-05 |
| cnn | ip | SmoothGrad - Saliency | auroc | +0.003 [-0.023, +0.041] | 3/3 of 7 | 0.875 (0.016) | 1.000 | 0.823 |
| cnn | none | Saliency - IG, data baseline | auroc | -0.093 [-0.208, -0.008] | 0/3 of 5 | 0.250 (0.062) | 1.000 | 0.122 |
| cnn | none | Saliency - DeepSHAP | auroc | -0.082 [-0.180, -0.010] | 0/4 of 5 | 0.125 (0.062) | 1.000 | 0.103 |
| cnn | none | Saliency - KernelSHAP | auroc | -0.070 [-0.167, -0.002] | 0/3 of 5 | 0.250 (0.062) | 1.000 | 0.152 |
| cnn | none | IntegratedGradients - IG, data baseline | auroc | -0.022 [-0.063, +0.006] | 1/2 of 5 | 0.500 (0.062) | 1.000 | 0.254 |
| cnn | none | Saliency - IntegratedGradients | auroc | -0.071 [-0.153, -0.002] | 1/3 of 5 | 0.250 (0.062) | 1.000 | 0.11 |
| cnn | none | LIME - KernelSHAP | auroc | -0.055 [-0.097, -0.018] | 0/5 of 5 | 0.062 (0.062) | 1.000 | 0.00235 |
| cnn | none | SmoothGrad - Saliency | auroc | -0.000 [-0.010, +0.013] | 1/1 of 5 | 1.000 (0.062) | 1.000 | 0.996 |
| rf | ip | KernelSHAP - TreeSHAP interventional | auroc | -0.016 [-0.060, +0.011] | 1/1 of 4 | 1.000 (0.125) | 1.000 | 0.433 |
| rf | ip | LIME - TreeSHAP interventional | auroc | -0.051 [-0.135, +0.003] | 0/3 of 4 | 0.250 (0.125) | 1.000 | 0.21 |
| rf | ip | Impurity (global) - TreeSHAP interventional | auroc | -0.022 [-0.062, +0.011] | 1/3 of 4 | 0.375 (0.125) | 1.000 | 0.16 |
| rf | none | KernelSHAP - TreeSHAP interventional | auroc | -0.002 [-0.033, +0.028] | 1/2 of 4 | 1.000 (0.125) | 1.000 | 0.902 |
| rf | none | LIME - TreeSHAP interventional | auroc | -0.093 [-0.171, -0.008] | 0/3 of 4 | 0.250 (0.125) | 1.000 | 0.039 |
| rf | none | Impurity (global) - TreeSHAP interventional | auroc | -0.017 [-0.057, +0.004] | 0/2 of 4 | 0.500 (0.125) | 1.000 | 0.248 |
| xgb | ip | KernelSHAP - TreeSHAP interventional | auroc | -0.021 [-0.068, +0.017] | 2/3 of 7 | 0.438 (0.016) | 1.000 | 0.346 |
| xgb | ip | LIME - TreeSHAP interventional | auroc | -0.095 [-0.200, -0.011] | 1/5 of 7 | 0.094 (0.016) | 1.000 | 0.0683 |
| xgb | none | KernelSHAP - TreeSHAP interventional | auroc | +0.001 [-0.023, +0.024] | 1/1 of 5 | 1.000 (0.062) | 1.000 | 0.92 |
| xgb | none | LIME - TreeSHAP interventional | auroc | -0.024 [-0.060, +0.004] | 1/3 of 5 | 0.250 (0.062) | 1.000 | 0.0843 |
| cnn | ip | Saliency - IG, data baseline | recall | +0.109 [+0.011, +0.217] | 4/1 of 7 | 0.188 (0.016) | 1.000 | 0.049 |
| cnn | ip | Saliency - DeepSHAP | recall | +0.119 [+0.020, +0.231] | 5/1 of 7 | 0.094 (0.016) | 1.000 | 0.0292 |
| cnn | ip | Saliency - KernelSHAP | recall | +0.081 [-0.022, +0.186] | 3/2 of 7 | 0.250 (0.016) | 1.000 | 0.139 |
| cnn | ip | IntegratedGradients - IG, data baseline | recall | +0.124 [+0.038, +0.217] | 4/0 of 7 | 0.125 (0.016) | 1.000 | 0.0078 |
| cnn | ip | Saliency - IntegratedGradients | recall | -0.015 [-0.084, +0.055] | 1/3 of 7 | 0.750 (0.016) | 1.000 | 0.637 |
| cnn | ip | LIME - KernelSHAP | recall | +0.098 [-0.096, +0.281] | 5/2 of 7 | 0.359 (0.016) | 1.000 | 0.326 |
| cnn | ip | SmoothGrad - Saliency | recall | +0.003 [-0.022, +0.037] | 2/2 of 7 | 0.875 (0.016) | 1.000 | 0.837 |
| cnn | none | Saliency - IG, data baseline | recall | +0.113 [+0.013, +0.218] | 3/0 of 5 | 0.250 (0.062) | 1.000 | 0.0475 |
| cnn | none | Saliency - DeepSHAP | recall | +0.070 [+0.000, +0.179] | 2/0 of 5 | 0.500 (0.062) | 1.000 | 0.191 |
| cnn | none | Saliency - KernelSHAP | recall | +0.045 [-0.049, +0.139] | 3/1 of 5 | 0.500 (0.062) | 1.000 | 0.325 |
| cnn | none | IntegratedGradients - IG, data baseline | recall | +0.107 [+0.013, +0.235] | 3/0 of 5 | 0.250 (0.062) | 1.000 | 0.0827 |
| cnn | none | Saliency - IntegratedGradients | recall | +0.006 [-0.044, +0.062] | 1/1 of 5 | 1.000 (0.062) | 1.000 | 0.834 |
| cnn | none | LIME - KernelSHAP | recall | -0.035 [-0.296, +0.156] | 3/1 of 5 | 1.000 (0.062) | 1.000 | 0.788 |
| cnn | none | SmoothGrad - Saliency | recall | -0.044 [-0.126, +0.000] | 0/2 of 5 | 0.500 (0.062) | 1.000 | 0.216 |
| rf | ip | KernelSHAP - TreeSHAP interventional | recall | -0.008 [-0.057, +0.046] | 1/3 of 7 | 0.875 (0.016) | 1.000 | 0.773 |
| rf | ip | LIME - TreeSHAP interventional | recall | -0.112 [-0.168, -0.056] | 0/6 of 7 | 0.031 (0.016) | 0.750 | 0.000125 |
| rf | ip | Impurity (global) - TreeSHAP interventional | recall | +0.050 [-0.013, +0.126] | 3/2 of 7 | 0.375 (0.016) | 1.000 | 0.176 |
| rf | none | KernelSHAP - TreeSHAP interventional | recall | +0.003 [-0.074, +0.081] | 2/2 of 5 | 1.000 (0.062) | 1.000 | 0.935 |
| rf | none | LIME - TreeSHAP interventional | recall | -0.118 [-0.335, +0.037] | 2/2 of 5 | 0.500 (0.062) | 1.000 | 0.286 |
| rf | none | Impurity (global) - TreeSHAP interventional | recall | +0.044 [+0.000, +0.096] | 3/0 of 5 | 0.250 (0.062) | 1.000 | 0.0396 |
| xgb | ip | KernelSHAP - TreeSHAP interventional | recall | -0.032 [-0.076, +0.008] | 1/4 of 7 | 0.188 (0.016) | 1.000 | 0.0855 |
| xgb | ip | LIME - TreeSHAP interventional | recall | -0.114 [-0.228, -0.007] | 1/4 of 7 | 0.125 (0.016) | 1.000 | 0.0391 |
| xgb | none | KernelSHAP - TreeSHAP interventional | recall | -0.189 [-0.354, -0.044] | 0/4 of 5 | 0.125 (0.062) | 1.000 | 0.0156 |
| xgb | none | LIME - TreeSHAP interventional | recall | -0.106 [-0.326, +0.110] | 2/2 of 5 | 0.500 (0.062) | 1.000 | 0.384 |

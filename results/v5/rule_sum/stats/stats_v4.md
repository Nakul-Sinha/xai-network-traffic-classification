# Round-4 statistics over tasks (mean of task means; the paper pools by source)

## Explainers: mean over tasks [hierarchical 95% CI]

| family | mask | explainer | FC | chance | FC-chance (tasks below) | recall | AUROC | perfect runs |
|---|---|---|---|---|---|---|---|---|
| cnn | ip | DeepSHAP | 0.06 [0.00, 0.13] | 0.31 [0.16, 0.49] | -0.25 (7/7) | 0.75 [0.62, 0.87] | 0.97 [0.93, 1.00] | 2/35 |
| cnn | ip | Grad x Input | 0.12 [0.01, 0.26] | 0.31 [0.16, 0.48] | -0.19 (7/7) | 0.86 [0.80, 0.93] | 0.96 [0.89, 1.00] | 1/35 |
| cnn | ip | IG, data baseline | 0.06 [0.00, 0.14] | 0.31 [0.16, 0.49] | -0.25 (7/7) | 0.74 [0.62, 0.85] | 0.98 [0.95, 1.00] | 1/35 |
| cnn | ip | IntegratedGradients | 0.12 [0.00, 0.27] | 0.31 [0.16, 0.49] | -0.19 (7/7) | 0.84 [0.75, 0.92] | 0.96 [0.90, 1.00] | 0/35 |
| cnn | ip | KernelSHAP | 0.04 [0.00, 0.11] | 0.31 [0.16, 0.49] | -0.26 (7/7) | 0.80 [0.73, 0.88] | 0.98 [0.95, 1.00] | 2/35 |
| cnn | ip | LIME | 0.08 [0.00, 0.24] | 0.31 [0.16, 0.49] | -0.23 (7/7) | 0.68 [0.57, 0.78] | 0.97 [0.93, 1.00] | 1/35 |
| cnn | ip | Occlusion (zero field) | 0.07 [0.01, 0.13] | 0.31 [0.16, 0.50] | -0.24 (7/7) | 0.83 [0.77, 0.88] | 0.96 [0.93, 0.99] | 3/35 |
| cnn | ip | Saliency | 0.07 [0.02, 0.12] | 0.31 [0.16, 0.49] | -0.24 (7/7) | 0.87 [0.82, 0.92] | 0.95 [0.89, 0.99] | 4/35 |
| cnn | ip | SmoothGrad | 0.12 [0.03, 0.25] | 0.31 [0.16, 0.48] | -0.19 (7/7) | 0.89 [0.84, 0.92] | 0.94 [0.88, 0.98] | 3/35 |
| cnn | none | DeepSHAP | 0.15 [0.00, 0.34] | 0.46 [0.28, 0.67] | -0.31 (5/5) | 0.77 [0.59, 0.95] | 0.98 [0.96, 0.99] | 0/15 |
| cnn | none | Grad x Input | 0.19 [0.00, 0.44] | 0.46 [0.28, 0.68] | -0.27 (5/5) | 0.84 [0.69, 0.96] | 0.98 [0.96, 1.00] | 0/15 |
| cnn | none | IG, data baseline | 0.16 [0.00, 0.34] | 0.46 [0.27, 0.68] | -0.30 (5/5) | 0.74 [0.57, 0.91] | 0.98 [0.97, 1.00] | 0/15 |
| cnn | none | IntegratedGradients | 0.17 [0.00, 0.42] | 0.46 [0.28, 0.68] | -0.29 (5/5) | 0.85 [0.73, 0.96] | 0.97 [0.94, 0.99] | 0/15 |
| cnn | none | KernelSHAP | 0.09 [0.00, 0.22] | 0.46 [0.27, 0.68] | -0.37 (5/5) | 0.84 [0.70, 0.96] | 0.99 [0.98, 1.00] | 4/15 |
| cnn | none | LIME | 0.21 [0.01, 0.44] | 0.46 [0.27, 0.68] | -0.26 (5/5) | 0.83 [0.78, 0.89] | 0.95 [0.88, 1.00] | 0/15 |
| cnn | none | Occlusion (zero field) | 0.03 [0.00, 0.09] | 0.46 [0.27, 0.68] | -0.44 (5/5) | 0.73 [0.62, 0.85] | 0.96 [0.93, 0.99] | 2/15 |
| cnn | none | Saliency | 0.20 [0.01, 0.44] | 0.46 [0.27, 0.68] | -0.26 (5/5) | 0.84 [0.72, 0.96] | 0.97 [0.94, 0.99] | 0/15 |
| cnn | none | SmoothGrad | 0.19 [0.00, 0.42] | 0.46 [0.27, 0.68] | -0.27 (5/5) | 0.81 [0.66, 0.94] | 0.96 [0.93, 0.99] | 0/15 |
| rf | ip | Impurity (global) | 0.00 [0.00, 0.00] | 0.09 [0.01, 0.19] | -0.09 (3/7) | 0.62 [0.47, 0.76] | 0.98 [0.94, 1.00] | 2/35 |
| rf | ip | KernelSHAP | 0.00 [0.00, 0.00] | 0.09 [0.01, 0.19] | -0.09 (3/7) | 0.57 [0.43, 0.72] | 0.96 [0.90, 1.00] | 2/35 |
| rf | ip | LIME | 0.00 [0.00, 0.00] | 0.09 [0.01, 0.19] | -0.09 (3/7) | 0.48 [0.35, 0.60] | 0.92 [0.82, 0.99] | 0/35 |
| rf | ip | TreeSHAP interventional | 0.00 [0.00, 0.00] | 0.09 [0.01, 0.19] | -0.09 (3/7) | 0.60 [0.45, 0.74] | 0.99 [0.97, 1.00] | 2/35 |
| rf | ip | TreeSHAP path-dependent | 0.00 [0.00, 0.00] | 0.09 [0.01, 0.19] | -0.09 (3/7) | 0.59 [0.45, 0.74] | 0.99 [0.97, 1.00] | 2/35 |
| rf | none | Impurity (global) | 0.00 [0.00, 0.00] | 0.21 [0.09, 0.34] | -0.21 (4/5) | 0.70 [0.58, 0.84] | 0.97 [0.90, 1.00] | 2/15 |
| rf | none | KernelSHAP | 0.00 [0.00, 0.00] | 0.21 [0.09, 0.34] | -0.21 (4/5) | 0.67 [0.54, 0.84] | 0.97 [0.94, 0.99] | 2/15 |
| rf | none | LIME | 0.00 [0.00, 0.00] | 0.21 [0.09, 0.34] | -0.21 (4/5) | 0.54 [0.42, 0.66] | 0.87 [0.79, 0.95] | 0/15 |
| rf | none | TreeSHAP interventional | 0.00 [0.00, 0.00] | 0.21 [0.09, 0.34] | -0.21 (4/5) | 0.66 [0.51, 0.81] | 0.98 [0.95, 1.00] | 1/15 |
| rf | none | TreeSHAP path-dependent | 0.00 [0.00, 0.00] | 0.21 [0.09, 0.34] | -0.21 (4/5) | 0.67 [0.52, 0.83] | 0.95 [0.86, 1.00] | 2/15 |
| xgb | ip | Gain (global) | 0.17 [0.07, 0.27] | 0.43 [0.30, 0.56] | -0.26 (6/7) | 0.55 [0.37, 0.72] | 0.72 [0.54, 0.88] | 0/35 |
| xgb | ip | KernelSHAP | 0.02 [0.00, 0.06] | 0.43 [0.31, 0.56] | -0.41 (7/7) | 0.67 [0.54, 0.80] | 0.94 [0.89, 0.99] | 2/35 |
| xgb | ip | LIME | 0.11 [0.04, 0.19] | 0.43 [0.30, 0.55] | -0.32 (7/7) | 0.57 [0.46, 0.69] | 0.87 [0.77, 0.95] | 0/35 |
| xgb | ip | TreeSHAP interventional | 0.02 [0.00, 0.07] | 0.43 [0.31, 0.55] | -0.40 (7/7) | 0.71 [0.60, 0.83] | 0.96 [0.93, 0.99] | 2/35 |
| xgb | ip | TreeSHAP path-dependent | 0.03 [0.00, 0.08] | 0.43 [0.30, 0.55] | -0.40 (7/7) | 0.73 [0.65, 0.82] | 0.96 [0.93, 0.99] | 1/35 |
| xgb | none | Gain (global) | 0.14 [0.04, 0.25] | 0.57 [0.45, 0.71] | -0.43 (5/5) | 0.72 [0.49, 0.94] | 0.89 [0.78, 0.98] | 3/15 |
| xgb | none | KernelSHAP | 0.00 [0.00, 0.00] | 0.57 [0.45, 0.71] | -0.57 (5/5) | 0.63 [0.52, 0.78] | 0.96 [0.93, 0.99] | 2/15 |
| xgb | none | LIME | 0.05 [0.00, 0.14] | 0.57 [0.45, 0.71] | -0.52 (5/5) | 0.69 [0.53, 0.86] | 0.93 [0.88, 0.97] | 3/15 |
| xgb | none | TreeSHAP interventional | 0.04 [0.00, 0.12] | 0.57 [0.45, 0.71] | -0.53 (5/5) | 0.84 [0.68, 0.97] | 0.97 [0.94, 1.00] | 5/15 |
| xgb | none | TreeSHAP path-dependent | 0.04 [0.00, 0.13] | 0.57 [0.45, 0.71] | -0.53 (5/5) | 0.81 [0.66, 0.94] | 0.97 [0.94, 0.99] | 5/15 |

## Planned contrasts (A - B), Holm over all contrasts of one metric

| family | mask | contrast | metric | mean of tasks [CI] | tasks +/- | sign-flip p (min) | Holm | mixed p |
|---|---|---|---|---|---|---|---|---|
| cnn | ip | Saliency - IG, data baseline | fc | +0.009 [-0.054, +0.057] | 4/1 of 7 | 0.812 (0.016) | 1.000 | 0.749 |
| cnn | ip | Saliency - DeepSHAP | fc | +0.011 [-0.034, +0.053] | 3/2 of 7 | 0.688 (0.016) | 1.000 | 0.566 |
| cnn | ip | Saliency - KernelSHAP | fc | +0.022 [-0.037, +0.068] | 4/1 of 7 | 0.375 (0.016) | 1.000 | 0.291 |
| cnn | ip | IntegratedGradients - IG, data baseline | fc | +0.058 [+0.000, +0.130] | 3/0 of 7 | 0.250 (0.016) | 1.000 | 0.0906 |
| cnn | ip | Saliency - IntegratedGradients | fc | -0.049 [-0.171, +0.034] | 2/3 of 7 | 0.688 (0.016) | 1.000 | 0.389 |
| cnn | ip | LIME - KernelSHAP | fc | +0.033 [-0.045, +0.154] | 1/1 of 7 | 1.000 (0.016) | 1.000 | 0.544 |
| cnn | ip | SmoothGrad - Saliency | fc | +0.056 [-0.001, +0.153] | 5/0 of 7 | 0.062 (0.016) | 1.000 | 0.172 |
| cnn | none | Saliency - IG, data baseline | fc | +0.045 [+0.000, +0.127] | 2/0 of 5 | 0.500 (0.062) | 1.000 | 0.205 |
| cnn | none | Saliency - DeepSHAP | fc | +0.051 [+0.000, +0.133] | 3/0 of 5 | 0.250 (0.062) | 1.000 | 0.131 |
| cnn | none | Saliency - KernelSHAP | fc | +0.115 [+0.008, +0.238] | 3/0 of 5 | 0.250 (0.062) | 1.000 | 0.0679 |
| cnn | none | IntegratedGradients - IG, data baseline | fc | +0.014 [-0.070, +0.103] | 1/1 of 5 | 1.000 (0.062) | 1.000 | 0.777 |
| cnn | none | Saliency - IntegratedGradients | fc | +0.031 [-0.011, +0.086] | 2/1 of 5 | 0.500 (0.062) | 1.000 | 0.169 |
| cnn | none | LIME - KernelSHAP | fc | +0.119 [+0.007, +0.243] | 3/0 of 5 | 0.250 (0.062) | 1.000 | 0.0714 |
| cnn | none | SmoothGrad - Saliency | fc | -0.010 [-0.041, +0.019] | 1/2 of 5 | 0.500 (0.062) | 1.000 | 0.482 |
| rf | ip | KernelSHAP - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 7 | 1.000 (0.016) | 1.000 | - |
| rf | ip | LIME - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 7 | 1.000 (0.016) | 1.000 | - |
| rf | ip | Impurity (global) - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 7 | 1.000 (0.016) | 1.000 | - |
| rf | none | KernelSHAP - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 5 | 1.000 (0.062) | 1.000 | - |
| rf | none | LIME - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 5 | 1.000 (0.062) | 1.000 | - |
| rf | none | Impurity (global) - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 5 | 1.000 (0.062) | 1.000 | - |
| xgb | ip | KernelSHAP - TreeSHAP interventional | fc | -0.006 [-0.022, +0.000] | 0/1 of 7 | 1.000 (0.016) | 1.000 | 0.317 |
| xgb | ip | LIME - TreeSHAP interventional | fc | +0.085 [-0.001, +0.181] | 4/1 of 7 | 0.188 (0.016) | 1.000 | 0.0889 |
| xgb | none | KernelSHAP - TreeSHAP interventional | fc | -0.038 [-0.117, +0.000] | 0/1 of 5 | 1.000 (0.062) | 1.000 | 0.317 |
| xgb | none | LIME - TreeSHAP interventional | fc | +0.016 [-0.104, +0.133] | 2/1 of 5 | 0.750 (0.062) | 1.000 | 0.805 |
| cnn | ip | Saliency - IG, data baseline | auroc | -0.036 [-0.077, +0.000] | 1/3 of 7 | 0.250 (0.016) | 1.000 | 0.0571 |
| cnn | ip | Saliency - DeepSHAP | auroc | -0.027 [-0.067, +0.009] | 1/3 of 7 | 0.375 (0.016) | 1.000 | 0.156 |
| cnn | ip | Saliency - KernelSHAP | auroc | -0.036 [-0.072, -0.005] | 0/4 of 7 | 0.125 (0.016) | 1.000 | 0.0289 |
| cnn | ip | IntegratedGradients - IG, data baseline | auroc | -0.020 [-0.050, +0.000] | 0/4 of 7 | 0.125 (0.016) | 1.000 | 0.143 |
| cnn | ip | Saliency - IntegratedGradients | auroc | -0.016 [-0.057, +0.021] | 3/2 of 7 | 0.500 (0.016) | 1.000 | 0.405 |
| cnn | ip | LIME - KernelSHAP | auroc | -0.013 [-0.057, +0.018] | 2/2 of 7 | 0.875 (0.016) | 1.000 | 0.518 |
| cnn | ip | SmoothGrad - Saliency | auroc | -0.011 [-0.027, +0.001] | 0/4 of 7 | 0.125 (0.016) | 1.000 | 0.0595 |
| cnn | none | Saliency - IG, data baseline | auroc | -0.018 [-0.055, +0.011] | 1/3 of 5 | 0.375 (0.062) | 1.000 | 0.332 |
| cnn | none | Saliency - DeepSHAP | auroc | -0.010 [-0.050, +0.024] | 2/2 of 5 | 0.750 (0.062) | 1.000 | 0.638 |
| cnn | none | Saliency - KernelSHAP | auroc | -0.022 [-0.059, +0.007] | 2/2 of 5 | 0.500 (0.062) | 1.000 | 0.239 |
| cnn | none | IntegratedGradients - IG, data baseline | auroc | -0.017 [-0.035, -0.004] | 0/4 of 5 | 0.125 (0.062) | 1.000 | 0.0175 |
| cnn | none | Saliency - IntegratedGradients | auroc | -0.001 [-0.048, +0.039] | 4/1 of 5 | 1.000 (0.062) | 1.000 | 0.983 |
| cnn | none | LIME - KernelSHAP | auroc | -0.039 [-0.110, +0.007] | 1/3 of 5 | 0.375 (0.062) | 1.000 | 0.253 |
| cnn | none | SmoothGrad - Saliency | auroc | -0.006 [-0.018, +0.000] | 0/2 of 5 | 0.500 (0.062) | 1.000 | 0.157 |
| rf | ip | KernelSHAP - TreeSHAP interventional | auroc | -0.021 [-0.075, +0.017] | 1/1 of 3 | 1.000 (0.250) | 1.000 | 0.443 |
| rf | ip | LIME - TreeSHAP interventional | auroc | -0.067 [-0.164, +0.004] | 0/3 of 3 | 0.250 (0.250) | 1.000 | 0.193 |
| rf | ip | Impurity (global) - TreeSHAP interventional | auroc | -0.010 [-0.055, +0.020] | 1/2 of 3 | 0.750 (0.250) | 1.000 | 0.542 |
| rf | none | KernelSHAP - TreeSHAP interventional | auroc | -0.017 [-0.055, +0.020] | 1/3 of 4 | 0.500 (0.125) | 1.000 | 0.421 |
| rf | none | LIME - TreeSHAP interventional | auroc | -0.116 [-0.176, -0.051] | 0/4 of 4 | 0.125 (0.125) | 1.000 | 0.000594 |
| rf | none | Impurity (global) - TreeSHAP interventional | auroc | -0.017 [-0.057, +0.004] | 0/2 of 4 | 0.500 (0.125) | 1.000 | 0.248 |
| xgb | ip | KernelSHAP - TreeSHAP interventional | auroc | -0.021 [-0.066, +0.017] | 2/3 of 7 | 0.438 (0.016) | 1.000 | 0.346 |
| xgb | ip | LIME - TreeSHAP interventional | auroc | -0.095 [-0.199, -0.012] | 1/5 of 7 | 0.094 (0.016) | 1.000 | 0.0647 |
| xgb | none | KernelSHAP - TreeSHAP interventional | auroc | -0.006 [-0.030, +0.021] | 1/2 of 5 | 1.000 (0.062) | 1.000 | 0.646 |
| xgb | none | LIME - TreeSHAP interventional | auroc | -0.041 [-0.083, -0.001] | 1/3 of 5 | 0.250 (0.062) | 1.000 | 0.0409 |
| cnn | ip | Saliency - IG, data baseline | recall | +0.135 [+0.030, +0.243] | 5/2 of 7 | 0.094 (0.016) | 1.000 | 0.0186 |
| cnn | ip | Saliency - DeepSHAP | recall | +0.122 [+0.016, +0.236] | 5/2 of 7 | 0.094 (0.016) | 1.000 | 0.0423 |
| cnn | ip | Saliency - KernelSHAP | recall | +0.073 [+0.007, +0.132] | 6/1 of 7 | 0.047 (0.016) | 1.000 | 0.0135 |
| cnn | ip | IntegratedGradients - IG, data baseline | recall | +0.102 [+0.012, +0.188] | 5/1 of 7 | 0.125 (0.016) | 1.000 | 0.0363 |
| cnn | ip | Saliency - IntegratedGradients | recall | +0.034 [-0.051, +0.122] | 4/3 of 7 | 0.453 (0.016) | 1.000 | 0.445 |
| cnn | ip | LIME - KernelSHAP | recall | -0.114 [-0.246, +0.019] | 3/4 of 7 | 0.188 (0.016) | 1.000 | 0.111 |
| cnn | ip | SmoothGrad - Saliency | recall | +0.014 [-0.013, +0.048] | 3/1 of 7 | 0.375 (0.016) | 1.000 | 0.261 |
| cnn | none | Saliency - IG, data baseline | recall | +0.101 [-0.046, +0.247] | 3/1 of 5 | 0.375 (0.062) | 1.000 | 0.203 |
| cnn | none | Saliency - DeepSHAP | recall | +0.077 [-0.044, +0.210] | 2/1 of 5 | 0.500 (0.062) | 1.000 | 0.286 |
| cnn | none | Saliency - KernelSHAP | recall | +0.006 [-0.157, +0.147] | 3/1 of 5 | 1.000 (0.062) | 1.000 | 0.94 |
| cnn | none | IntegratedGradients - IG, data baseline | recall | +0.107 [+0.030, +0.191] | 4/0 of 5 | 0.125 (0.062) | 1.000 | 0.00709 |
| cnn | none | Saliency - IntegratedGradients | recall | -0.007 [-0.101, +0.074] | 2/1 of 5 | 1.000 (0.062) | 1.000 | 0.888 |
| cnn | none | LIME - KernelSHAP | recall | -0.005 [-0.140, +0.134] | 2/2 of 5 | 1.000 (0.062) | 1.000 | 0.947 |
| cnn | none | SmoothGrad - Saliency | recall | -0.036 [-0.089, +0.000] | 0/2 of 5 | 0.500 (0.062) | 1.000 | 0.117 |
| rf | ip | KernelSHAP - TreeSHAP interventional | recall | -0.025 [-0.060, +0.000] | 0/3 of 7 | 0.250 (0.016) | 1.000 | 0.0888 |
| rf | ip | LIME - TreeSHAP interventional | recall | -0.119 [-0.172, -0.068] | 0/6 of 7 | 0.031 (0.016) | 0.750 | 1.02e-05 |
| rf | ip | Impurity (global) - TreeSHAP interventional | recall | +0.019 [-0.022, +0.078] | 2/3 of 7 | 0.812 (0.016) | 1.000 | 0.499 |
| rf | none | KernelSHAP - TreeSHAP interventional | recall | +0.014 [-0.047, +0.083] | 2/2 of 5 | 0.875 (0.062) | 1.000 | 0.706 |
| rf | none | LIME - TreeSHAP interventional | recall | -0.119 [-0.340, +0.034] | 2/2 of 5 | 0.500 (0.062) | 1.000 | 0.279 |
| rf | none | Impurity (global) - TreeSHAP interventional | recall | +0.042 [+0.006, +0.085] | 3/0 of 5 | 0.250 (0.062) | 1.000 | 0.045 |
| xgb | ip | KernelSHAP - TreeSHAP interventional | recall | -0.046 [-0.100, +0.005] | 1/4 of 7 | 0.188 (0.016) | 1.000 | 0.0845 |
| xgb | ip | LIME - TreeSHAP interventional | recall | -0.138 [-0.245, -0.033] | 1/5 of 7 | 0.062 (0.016) | 1.000 | 0.00817 |
| xgb | none | KernelSHAP - TreeSHAP interventional | recall | -0.207 [-0.365, -0.067] | 0/4 of 5 | 0.125 (0.062) | 1.000 | 0.00633 |
| xgb | none | LIME - TreeSHAP interventional | recall | -0.153 [-0.344, +0.029] | 1/3 of 5 | 0.375 (0.062) | 1.000 | 0.139 |

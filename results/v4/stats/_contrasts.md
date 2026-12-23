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

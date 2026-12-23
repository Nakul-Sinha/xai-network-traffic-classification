## Planned contrasts (A - B), Holm over all contrasts of one metric

| family | mask | contrast | metric | mean of tasks [CI] | tasks +/- | sign-flip p (min) | Holm | mixed p |
|---|---|---|---|---|---|---|---|---|
| cnn | ip | Saliency - IG, data baseline | fc | +0.148 [+0.082, +0.203] | 5/0 of 6 | 0.062 (0.031) | 1.000 | 2.27e-06 |
| cnn | ip | Saliency - DeepSHAP | fc | +0.143 [+0.078, +0.201] | 5/0 of 6 | 0.062 (0.031) | 1.000 | 4.14e-06 |
| cnn | ip | Saliency - KernelSHAP | fc | +0.149 [+0.084, +0.204] | 5/0 of 6 | 0.062 (0.031) | 1.000 | 2.11e-06 |
| cnn | ip | IntegratedGradients - IG, data baseline | fc | +0.096 [+0.015, +0.212] | 4/0 of 6 | 0.125 (0.031) | 1.000 | 0.0917 |
| cnn | ip | Saliency - IntegratedGradients | fc | +0.052 [-0.126, +0.173] | 5/1 of 6 | 0.594 (0.031) | 1.000 | 0.552 |
| cnn | ip | LIME - KernelSHAP | fc | +0.065 [-0.002, +0.125] | 5/1 of 6 | 0.125 (0.031) | 1.000 | 0.04 |
| cnn | ip | SmoothGrad - Saliency | fc | +0.008 [-0.024, +0.041] | 4/1 of 6 | 0.562 (0.031) | 1.000 | 0.576 |
| cnn | none | Saliency - IG, data baseline | fc | +0.210 [+0.037, +0.369] | 3/1 of 4 | 0.250 (0.125) | 1.000 | 0.0168 |
| cnn | none | Saliency - DeepSHAP | fc | +0.146 [+0.032, +0.258] | 3/0 of 4 | 0.250 (0.125) | 1.000 | 0.0111 |
| cnn | none | Saliency - KernelSHAP | fc | +0.211 [+0.085, +0.359] | 4/0 of 4 | 0.125 (0.125) | 1.000 | 0.00353 |
| cnn | none | IntegratedGradients - IG, data baseline | fc | +0.167 [+0.045, +0.315] | 4/0 of 4 | 0.125 (0.125) | 1.000 | 0.0189 |
| cnn | none | Saliency - IntegratedGradients | fc | +0.043 [-0.101, +0.171] | 3/1 of 4 | 0.625 (0.125) | 1.000 | 0.564 |
| cnn | none | LIME - KernelSHAP | fc | +0.259 [+0.183, +0.333] | 4/0 of 4 | 0.125 (0.125) | 1.000 | 3.5e-12 |
| cnn | none | SmoothGrad - Saliency | fc | -0.038 [-0.090, +0.019] | 1/3 of 4 | 0.250 (0.125) | 1.000 | 0.131 |
| rf | ip | KernelSHAP - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 6 | 1.000 (0.031) | 1.000 | - |
| rf | ip | LIME - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 6 | 1.000 (0.031) | 1.000 | - |
| rf | ip | Impurity (global) - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 6 | 1.000 (0.031) | 1.000 | - |
| rf | none | KernelSHAP - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 4 | 1.000 (0.125) | 1.000 | - |
| rf | none | LIME - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 4 | 1.000 (0.125) | 1.000 | - |
| rf | none | Impurity (global) - TreeSHAP interventional | fc | +0.000 [+0.000, +0.000] | 0/0 of 4 | 1.000 (0.125) | 1.000 | - |
| xgb | ip | KernelSHAP - TreeSHAP interventional | fc | -0.007 [-0.026, +0.000] | 0/1 of 6 | 1.000 (0.031) | 1.000 | 0.317 |
| xgb | ip | LIME - TreeSHAP interventional | fc | +0.100 [+0.001, +0.203] | 4/1 of 6 | 0.188 (0.031) | 1.000 | 0.0803 |
| xgb | none | KernelSHAP - TreeSHAP interventional | fc | -0.048 [-0.144, +0.000] | 0/1 of 4 | 1.000 (0.125) | 1.000 | 0.317 |
| xgb | none | LIME - TreeSHAP interventional | fc | -0.034 [-0.140, +0.042] | 1/1 of 4 | 1.000 (0.125) | 1.000 | 0.53 |
| cnn | ip | Saliency - IG, data baseline | auroc | -0.343 [-0.482, -0.180] | 0/6 of 6 | 0.031 (0.031) | 0.750 | 3.17e-05 |
| cnn | ip | Saliency - DeepSHAP | auroc | -0.333 [-0.473, -0.182] | 0/6 of 6 | 0.031 (0.031) | 0.750 | 4.66e-05 |
| cnn | ip | Saliency - KernelSHAP | auroc | -0.324 [-0.469, -0.173] | 0/6 of 6 | 0.031 (0.031) | 0.750 | 9.29e-05 |
| cnn | ip | IntegratedGradients - IG, data baseline | auroc | -0.058 [-0.096, -0.021] | 0/5 of 6 | 0.062 (0.031) | 1.000 | 0.00157 |
| cnn | ip | Saliency - IntegratedGradients | auroc | -0.285 [-0.435, -0.137] | 0/6 of 6 | 0.031 (0.031) | 0.750 | 0.000548 |
| cnn | ip | LIME - KernelSHAP | auroc | -0.101 [-0.160, -0.040] | 0/6 of 6 | 0.031 (0.031) | 0.750 | 0.00156 |
| cnn | ip | SmoothGrad - Saliency | auroc | -0.011 [-0.033, +0.008] | 1/4 of 6 | 0.250 (0.031) | 1.000 | 0.25 |
| cnn | none | Saliency - IG, data baseline | auroc | -0.098 [-0.238, +0.010] | 1/2 of 4 | 0.500 (0.125) | 1.000 | 0.191 |
| cnn | none | Saliency - DeepSHAP | auroc | -0.101 [-0.231, -0.002] | 0/3 of 4 | 0.250 (0.125) | 1.000 | 0.144 |
| cnn | none | Saliency - KernelSHAP | auroc | -0.095 [-0.222, +0.010] | 1/2 of 4 | 0.500 (0.125) | 1.000 | 0.187 |
| cnn | none | IntegratedGradients - IG, data baseline | auroc | -0.006 [-0.077, +0.049] | 2/1 of 4 | 1.000 (0.125) | 1.000 | 0.875 |
| cnn | none | Saliency - IntegratedGradients | auroc | -0.093 [-0.189, -0.002] | 0/3 of 4 | 0.250 (0.125) | 1.000 | 0.0707 |
| cnn | none | LIME - KernelSHAP | auroc | -0.053 [-0.096, -0.017] | 0/4 of 4 | 0.125 (0.125) | 1.000 | 0.0043 |
| cnn | none | SmoothGrad - Saliency | auroc | +0.003 [-0.010, +0.025] | 1/1 of 4 | 1.000 (0.125) | 1.000 | 0.702 |
| rf | ip | KernelSHAP - TreeSHAP interventional | auroc | -0.021 [-0.076, +0.017] | 1/1 of 3 | 1.000 (0.250) | 1.000 | 0.443 |
| rf | ip | LIME - TreeSHAP interventional | auroc | -0.067 [-0.164, +0.004] | 0/3 of 3 | 0.250 (0.250) | 1.000 | 0.193 |
| rf | ip | Impurity (global) - TreeSHAP interventional | auroc | -0.010 [-0.053, +0.019] | 1/2 of 3 | 0.750 (0.250) | 1.000 | 0.542 |
| rf | none | KernelSHAP - TreeSHAP interventional | auroc | -0.003 [-0.044, +0.036] | 1/2 of 3 | 1.000 (0.250) | 1.000 | 0.907 |
| rf | none | LIME - TreeSHAP interventional | auroc | -0.124 [-0.189, -0.033] | 0/3 of 3 | 0.250 (0.250) | 1.000 | 0.00733 |
| rf | none | Impurity (global) - TreeSHAP interventional | auroc | -0.023 [-0.070, +0.006] | 0/2 of 3 | 0.500 (0.250) | 1.000 | 0.245 |
| xgb | ip | KernelSHAP - TreeSHAP interventional | auroc | -0.024 [-0.076, +0.020] | 2/3 of 6 | 0.438 (0.031) | 1.000 | 0.347 |
| xgb | ip | LIME - TreeSHAP interventional | auroc | -0.105 [-0.222, -0.006] | 1/4 of 6 | 0.125 (0.031) | 1.000 | 0.0817 |
| xgb | none | KernelSHAP - TreeSHAP interventional | auroc | +0.004 [-0.019, +0.030] | 1/1 of 4 | 1.000 (0.125) | 1.000 | 0.747 |
| xgb | none | LIME - TreeSHAP interventional | auroc | -0.026 [-0.073, +0.008] | 1/2 of 4 | 0.500 (0.125) | 1.000 | 0.135 |
| cnn | ip | Saliency - IG, data baseline | recall | +0.133 [+0.027, +0.253] | 4/1 of 6 | 0.188 (0.031) | 1.000 | 0.0341 |
| cnn | ip | Saliency - DeepSHAP | recall | +0.125 [+0.005, +0.258] | 3/2 of 6 | 0.250 (0.031) | 1.000 | 0.0705 |
| cnn | ip | Saliency - KernelSHAP | recall | +0.097 [-0.006, +0.195] | 4/1 of 6 | 0.188 (0.031) | 1.000 | 0.0703 |
| cnn | ip | IntegratedGradients - IG, data baseline | recall | +0.152 [+0.071, +0.225] | 5/0 of 6 | 0.062 (0.031) | 1.000 | 6.73e-05 |
| cnn | ip | Saliency - IntegratedGradients | recall | -0.020 [-0.113, +0.065] | 3/2 of 6 | 0.750 (0.031) | 1.000 | 0.651 |
| cnn | ip | LIME - KernelSHAP | recall | +0.116 [-0.017, +0.249] | 4/1 of 6 | 0.188 (0.031) | 1.000 | 0.106 |
| cnn | ip | SmoothGrad - Saliency | recall | -0.025 [-0.056, +0.003] | 1/4 of 6 | 0.125 (0.031) | 1.000 | 0.0575 |
| cnn | none | Saliency - IG, data baseline | recall | +0.154 [+0.037, +0.283] | 3/0 of 4 | 0.250 (0.125) | 1.000 | 0.0249 |
| cnn | none | Saliency - DeepSHAP | recall | +0.119 [+0.017, +0.267] | 3/0 of 4 | 0.250 (0.125) | 1.000 | 0.107 |
| cnn | none | Saliency - KernelSHAP | recall | +0.133 [-0.048, +0.273] | 3/1 of 4 | 0.250 (0.125) | 1.000 | 0.112 |
| cnn | none | IntegratedGradients - IG, data baseline | recall | +0.161 [+0.056, +0.256] | 3/0 of 4 | 0.250 (0.125) | 1.000 | 0.00283 |
| cnn | none | Saliency - IntegratedGradients | recall | -0.007 [-0.089, +0.083] | 1/2 of 4 | 1.000 (0.125) | 1.000 | 0.863 |
| cnn | none | LIME - KernelSHAP | recall | +0.075 [-0.120, +0.255] | 3/1 of 4 | 0.500 (0.125) | 1.000 | 0.449 |
| cnn | none | SmoothGrad - Saliency | recall | -0.065 [-0.176, +0.000] | 0/2 of 4 | 0.500 (0.125) | 1.000 | 0.223 |
| rf | ip | KernelSHAP - TreeSHAP interventional | recall | -0.030 [-0.069, +0.000] | 0/3 of 6 | 0.250 (0.031) | 1.000 | 0.0801 |
| rf | ip | LIME - TreeSHAP interventional | recall | -0.124 [-0.185, -0.063] | 0/5 of 6 | 0.062 (0.031) | 1.000 | 8.28e-05 |
| rf | ip | Impurity (global) - TreeSHAP interventional | recall | +0.025 [-0.023, +0.091] | 2/2 of 6 | 0.750 (0.031) | 1.000 | 0.437 |
| rf | none | KernelSHAP - TreeSHAP interventional | recall | +0.032 [-0.036, +0.107] | 2/1 of 4 | 0.750 (0.125) | 1.000 | 0.418 |
| rf | none | LIME - TreeSHAP interventional | recall | -0.157 [-0.407, +0.028] | 1/2 of 4 | 0.500 (0.125) | 1.000 | 0.241 |
| rf | none | Impurity (global) - TreeSHAP interventional | recall | +0.037 [+0.000, +0.090] | 2/0 of 4 | 0.500 (0.125) | 1.000 | 0.157 |
| xgb | ip | KernelSHAP - TreeSHAP interventional | recall | -0.026 [-0.072, +0.016] | 1/3 of 6 | 0.375 (0.031) | 1.000 | 0.211 |
| xgb | ip | LIME - TreeSHAP interventional | recall | -0.133 [-0.260, -0.013] | 1/4 of 6 | 0.125 (0.031) | 1.000 | 0.0303 |
| xgb | none | KernelSHAP - TreeSHAP interventional | recall | -0.209 [-0.407, -0.033] | 0/3 of 4 | 0.250 (0.125) | 1.000 | 0.0329 |
| xgb | none | LIME - TreeSHAP interventional | recall | -0.174 [-0.409, +0.060] | 1/2 of 4 | 0.500 (0.125) | 1.000 | 0.181 |

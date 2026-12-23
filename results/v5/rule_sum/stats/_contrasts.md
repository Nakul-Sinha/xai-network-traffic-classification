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

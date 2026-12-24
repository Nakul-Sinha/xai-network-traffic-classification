## Planned contrasts (A - B), Holm over all contrasts of one metric

| family | mask | contrast | metric | mean of tasks [CI] | tasks +/- | sign-flip p (min) | Holm | mixed p |
|---|---|---|---|---|---|---|---|---|
| cnn | ip | Saliency - IG, data baseline | fc | +0.134 [+0.068, +0.198] | 6/0 of 7 | 0.031 (0.016) | 0.750 | 8.22e-05 |
| cnn | ip | Saliency - DeepSHAP | fc | +0.122 [+0.049, +0.197] | 5/1 of 7 | 0.062 (0.016) | 1.000 | 0.00145 |
| cnn | ip | Saliency - KernelSHAP | fc | +0.133 [+0.066, +0.202] | 6/0 of 7 | 0.031 (0.016) | 0.750 | 0.00016 |
| cnn | ip | IntegratedGradients - IG, data baseline | fc | +0.090 [+0.004, +0.219] | 5/0 of 7 | 0.062 (0.016) | 1.000 | 0.144 |
| cnn | ip | Saliency - IntegratedGradients | fc | +0.044 [-0.137, +0.166] | 6/1 of 7 | 0.672 (0.016) | 1.000 | 0.609 |
| cnn | ip | LIME - KernelSHAP | fc | +0.060 [-0.025, +0.135] | 6/1 of 7 | 0.219 (0.016) | 1.000 | 0.152 |
| cnn | ip | SmoothGrad - Saliency | fc | +0.007 [-0.026, +0.052] | 2/3 of 7 | 0.938 (0.016) | 1.000 | 0.713 |
| cnn | none | Saliency - IG, data baseline | fc | +0.137 [-0.008, +0.270] | 4/1 of 5 | 0.188 (0.062) | 1.000 | 0.0735 |
| cnn | none | Saliency - DeepSHAP | fc | +0.087 [-0.059, +0.210] | 3/2 of 5 | 0.312 (0.062) | 1.000 | 0.229 |
| cnn | none | Saliency - KernelSHAP | fc | +0.212 [+0.069, +0.429] | 5/0 of 5 | 0.062 (0.062) | 1.000 | 0.0291 |
| cnn | none | IntegratedGradients - IG, data baseline | fc | +0.125 [+0.048, +0.214] | 5/0 of 5 | 0.062 (0.062) | 1.000 | 0.00244 |
| cnn | none | Saliency - IntegratedGradients | fc | +0.012 [-0.129, +0.119] | 3/2 of 5 | 0.875 (0.062) | 1.000 | 0.862 |
| cnn | none | LIME - KernelSHAP | fc | +0.255 [+0.125, +0.400] | 5/0 of 5 | 0.062 (0.062) | 1.000 | 2.04e-05 |
| cnn | none | SmoothGrad - Saliency | fc | -0.011 [-0.064, +0.034] | 1/3 of 5 | 0.625 (0.062) | 1.000 | 0.598 |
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
| cnn | ip | Saliency - IG, data baseline | auroc | -0.315 [-0.447, -0.169] | 0/7 of 7 | 0.016 (0.016) | 0.375 | 5.93e-05 |
| cnn | ip | Saliency - DeepSHAP | auroc | -0.303 [-0.442, -0.157] | 0/7 of 7 | 0.016 (0.016) | 0.375 | 0.000164 |
| cnn | ip | Saliency - KernelSHAP | auroc | -0.279 [-0.406, -0.151] | 0/7 of 7 | 0.016 (0.016) | 0.375 | 6.03e-05 |
| cnn | ip | IntegratedGradients - IG, data baseline | auroc | -0.045 [-0.085, -0.007] | 1/6 of 7 | 0.078 (0.016) | 1.000 | 0.0208 |
| cnn | ip | Saliency - IntegratedGradients | auroc | -0.270 [-0.409, -0.140] | 0/7 of 7 | 0.016 (0.016) | 0.375 | 0.000177 |
| cnn | ip | LIME - KernelSHAP | auroc | -0.082 [-0.123, -0.042] | 0/7 of 7 | 0.016 (0.016) | 0.375 | 4.77e-05 |
| cnn | ip | SmoothGrad - Saliency | auroc | +0.002 [-0.025, +0.041] | 3/3 of 7 | 0.938 (0.016) | 1.000 | 0.884 |
| cnn | none | Saliency - IG, data baseline | auroc | -0.095 [-0.216, -0.011] | 0/3 of 5 | 0.250 (0.062) | 1.000 | 0.111 |
| cnn | none | Saliency - DeepSHAP | auroc | -0.082 [-0.181, -0.009] | 0/4 of 5 | 0.125 (0.062) | 1.000 | 0.104 |
| cnn | none | Saliency - KernelSHAP | auroc | -0.078 [-0.171, -0.013] | 0/3 of 5 | 0.250 (0.062) | 1.000 | 0.0834 |
| cnn | none | IntegratedGradients - IG, data baseline | auroc | -0.026 [-0.064, +0.001] | 1/3 of 5 | 0.250 (0.062) | 1.000 | 0.167 |
| cnn | none | Saliency - IntegratedGradients | auroc | -0.069 [-0.154, -0.000] | 1/3 of 5 | 0.250 (0.062) | 1.000 | 0.121 |
| cnn | none | LIME - KernelSHAP | auroc | -0.067 [-0.115, -0.018] | 0/5 of 5 | 0.062 (0.062) | 1.000 | 0.00394 |
| cnn | none | SmoothGrad - Saliency | auroc | +0.005 [-0.002, +0.016] | 2/0 of 5 | 0.500 (0.062) | 1.000 | 0.253 |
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
| cnn | ip | Saliency - IG, data baseline | recall | +0.136 [+0.038, +0.235] | 5/1 of 7 | 0.094 (0.016) | 1.000 | 0.0104 |
| cnn | ip | Saliency - DeepSHAP | recall | +0.131 [+0.029, +0.237] | 5/1 of 7 | 0.094 (0.016) | 1.000 | 0.0174 |
| cnn | ip | Saliency - KernelSHAP | recall | +0.085 [-0.010, +0.183] | 4/2 of 7 | 0.219 (0.016) | 1.000 | 0.0952 |
| cnn | ip | IntegratedGradients - IG, data baseline | recall | +0.161 [+0.069, +0.246] | 5/0 of 7 | 0.062 (0.016) | 1.000 | 0.000334 |
| cnn | ip | Saliency - IntegratedGradients | recall | -0.026 [-0.097, +0.048] | 1/4 of 7 | 0.562 (0.016) | 1.000 | 0.438 |
| cnn | ip | LIME - KernelSHAP | recall | +0.108 [-0.086, +0.281] | 5/2 of 7 | 0.297 (0.016) | 1.000 | 0.265 |
| cnn | ip | SmoothGrad - Saliency | recall | -0.006 [-0.038, +0.035] | 2/3 of 7 | 0.812 (0.016) | 1.000 | 0.709 |
| cnn | none | Saliency - IG, data baseline | recall | +0.078 [-0.068, +0.214] | 3/1 of 5 | 0.375 (0.062) | 1.000 | 0.336 |
| cnn | none | Saliency - DeepSHAP | recall | +0.035 [-0.086, +0.168] | 2/1 of 5 | 0.750 (0.062) | 1.000 | 0.636 |
| cnn | none | Saliency - KernelSHAP | recall | -0.016 [-0.157, +0.124] | 2/2 of 5 | 1.000 (0.062) | 1.000 | 0.839 |
| cnn | none | IntegratedGradients - IG, data baseline | recall | +0.121 [+0.033, +0.235] | 4/0 of 5 | 0.125 (0.062) | 1.000 | 0.0338 |
| cnn | none | Saliency - IntegratedGradients | recall | -0.044 [-0.151, +0.047] | 1/2 of 5 | 0.750 (0.062) | 1.000 | 0.454 |
| cnn | none | LIME - KernelSHAP | recall | -0.017 [-0.336, +0.194] | 4/1 of 5 | 1.000 (0.062) | 1.000 | 0.914 |
| cnn | none | SmoothGrad - Saliency | recall | -0.044 [-0.126, +0.000] | 0/2 of 5 | 0.500 (0.062) | 1.000 | 0.216 |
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

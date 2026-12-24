# Round 6: length-only explainer (masked byte CNN)

Length only: FC 0.10 (below chance on 7/7), recall 0.44, AUROC 0.87, chance 0.30
Per task FC / AUROC: iscx2 0.20/0.73, iscx_vpn_apps 0.00/0.88, iscx_nonvpn_apps 0.00/0.95, ustc2 0.72/0.48, ustc_malware 0.00/0.96, ustc_all 0.00/0.95, vnat_apps 0.07/0.92
Equal-length pairs: total 130, per run 0-10

| explainer | rule | beats length (tasks) | margin min..max |
|---|---|---|---|
| DeepSHAP | l2 | 6/7 | -0.01..+0.51 |
| DeepSHAP | max | 6/7 | -0.05..+0.49 |
| DeepSHAP | mean | 6/7 | -0.18..+0.47 |
| DeepSHAP | signed_sum | 6/7 | -0.00..+0.51 |
| DeepSHAP | sum | 7/7 | +0.04..+0.52 |
| Grad x Input | l2 | 6/7 | -0.01..+0.50 |
| Grad x Input | max | 6/7 | -0.02..+0.48 |
| Grad x Input | mean | 3/7 | -0.18..+0.46 |
| Grad x Input | signed_sum | 6/7 | -0.02..+0.51 |
| Grad x Input | sum | 7/7 | +0.03..+0.51 |
| IG, data baseline | l2 | 7/7 | +0.03..+0.50 |
| IG, data baseline | max | 6/7 | -0.02..+0.49 |
| IG, data baseline | mean | 6/7 | -0.17..+0.47 |
| IG, data baseline | signed_sum | 7/7 | +0.02..+0.49 |
| IG, data baseline | sum | 7/7 | +0.04..+0.52 |
| IntegratedGradients | l2 | 7/7 | +0.04..+0.49 |
| IntegratedGradients | max | 6/7 | -0.00..+0.48 |
| IntegratedGradients | mean | 4/7 | -0.15..+0.46 |
| IntegratedGradients | signed_sum | 6/7 | -0.00..+0.49 |
| IntegratedGradients | sum | 7/7 | +0.04..+0.51 |
| KernelSHAP | l2 | 7/7 | +0.03..+0.52 |
| KernelSHAP | max | 6/7 | -0.01..+0.49 |
| KernelSHAP | mean | 4/7 | -0.15..+0.46 |
| KernelSHAP | signed_sum | 7/7 | +0.03..+0.52 |
| KernelSHAP | sum | 7/7 | +0.03..+0.52 |
| LIME | l2 | 7/7 | +0.03..+0.41 |
| LIME | max | 5/7 | -0.04..+0.40 |
| LIME | mean | 2/7 | -0.26..+0.44 |
| LIME | signed_sum | 7/7 | +0.03..+0.42 |
| LIME | sum | 7/7 | +0.04..+0.39 |
| Occlusion (zero field) | l2 | 7/7 | +0.01..+0.51 |
| Occlusion (zero field) | max | 7/7 | +0.01..+0.51 |
| Occlusion (zero field) | mean | 7/7 | +0.01..+0.51 |
| Occlusion (zero field) | signed_sum | 7/7 | +0.01..+0.51 |
| Occlusion (zero field) | sum | 7/7 | +0.01..+0.51 |
| Saliency | l2 | 2/7 | -0.19..+0.49 |
| Saliency | max | 1/7 | -0.33..+0.49 |
| Saliency | mean | 1/7 | -0.49..+0.45 |
| Saliency | signed_sum | 3/7 | -0.18..+0.51 |
| Saliency | sum | 6/7 | -0.05..+0.52 |
| SmoothGrad | l2 | 2/7 | -0.23..+0.50 |
| SmoothGrad | max | 1/7 | -0.33..+0.49 |
| SmoothGrad | mean | 1/7 | -0.47..+0.45 |
| SmoothGrad | signed_sum | 4/7 | -0.19..+0.48 |
| SmoothGrad | sum | 5/7 | -0.05..+0.50 |

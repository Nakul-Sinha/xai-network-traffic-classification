# MLP audit (runs per task: {'iscx_nonvpn_apps': 3, 'iscx_vpn_apps': 3, 'ustc_malware': 3, 'vnat_apps': 3}); CNN on the same tasks (runs: {'iscx_nonvpn_apps': 5, 'iscx_vpn_apps': 5, 'ustc_malware': 5, 'vnat_apps': 5})

## MLP
acc 0.822  used 9.2/11.2  chance 0.18  length FC 0.00 AUROC 0.89 (below chance on 4 tasks)

| explainer | mean FC / AUROC / >len | sum FC / AUROC / >len | signed_sum FC / AUROC / >len | eq-len conc |
|---|---|---|---|---|
| Saliency | 0.25 / 0.42 / 0 | 0.09 / 0.72 / 2 | 0.10 / 0.64 / 0 | 0.89 |
| SmoothGrad | 0.25 / 0.41 / 0 | 0.09 / 0.72 / 2 | 0.10 / 0.62 / 0 | 0.89 |
| Grad x Input | 0.04 / 0.80 / 0 | 0.01 / 0.96 / 4 | 0.04 / 0.95 / 4 | 0.91 |
| IntegratedGradients | 0.05 / 0.80 / 0 | 0.01 / 0.96 / 4 | 0.03 / 0.94 / 3 | 0.91 |
| IG, data baseline | 0.03 / 0.85 / 2 | 0.00 / 0.98 / 4 | 0.02 / 0.98 / 4 | 1.00 |
| DeepSHAP | 0.03 / 0.86 / 2 | 0.00 / 0.99 / 4 | 0.00 / 0.97 / 4 | 1.00 |
| KernelSHAP | 0.03 / 0.89 / 2 | 0.00 / 0.99 / 4 | 0.00 / 0.99 / 4 | 1.00 |
| LIME | 0.09 / 0.80 / 1 | 0.00 / 0.99 / 4 | 0.02 / 0.99 / 4 | 1.00 |
| Occlusion (zero field) | 0.03 / 0.96 / 4 | 0.03 / 0.96 / 4 | 0.03 / 0.96 / 4 | 0.96 |

per task: acc, used/cand, length AUROC, saliency AUROC mean/sum, IG-data AUROC mean/sum
- iscx_nonvpn_apps: 0.709, 10.3/12.0, 0.94, 0.23/0.41, 0.85/1.00
- iscx_vpn_apps: 0.820, 9.3/12.0, 0.82, 0.50/0.87, 0.85/0.98
- ustc_malware: 0.859, 9.0/10.0, 0.94, 0.56/0.96, 0.96/1.00
- vnat_apps: 0.899, 8.3/11.0, 0.87, 0.40/0.64, 0.75/0.94

## CNN
acc 0.808  used 8.7/11.2  chance 0.23  length FC 0.02 AUROC 0.93 (below chance on 4 tasks)

| explainer | mean FC / AUROC / >len | sum FC / AUROC / >len | signed_sum FC / AUROC / >len | eq-len conc |
|---|---|---|---|---|
| Saliency | 0.20 / 0.58 / 0 | 0.04 / 0.97 / 4 | 0.11 / 0.87 / 1 | 0.97 |
| SmoothGrad | 0.21 / 0.58 / 0 | 0.06 / 0.96 / 3 | 0.11 / 0.86 / 2 | 0.97 |
| Grad x Input | 0.07 / 0.85 / 1 | 0.03 / 0.98 / 4 | 0.03 / 0.96 / 3 | 0.94 |
| IntegratedGradients | 0.07 / 0.87 / 1 | 0.02 / 0.99 / 4 | 0.02 / 0.98 / 3 | 0.96 |
| IG, data baseline | 0.03 / 0.92 / 3 | 0.00 / 0.99 / 4 | 0.00 / 0.98 / 4 | 1.00 |
| DeepSHAP | 0.05 / 0.91 / 3 | 0.00 / 0.99 / 4 | 0.00 / 0.98 / 3 | 1.00 |
| KernelSHAP | 0.04 / 0.89 / 2 | 0.00 / 1.00 / 4 | 0.00 / 0.99 / 4 | 1.00 |
| LIME | 0.14 / 0.79 / 0 | 0.00 / 1.00 / 4 | 0.05 / 0.98 / 4 | 0.99 |
| Occlusion (zero field) | 0.04 / 0.97 / 4 | 0.04 / 0.97 / 4 | 0.04 / 0.97 / 4 | 0.95 |

per task: acc, used/cand, length AUROC, saliency AUROC mean/sum, IG-data AUROC mean/sum
- iscx_nonvpn_apps: 0.719, 10.0/12.0, 0.95, 0.48/1.00, 1.00/1.00
- iscx_vpn_apps: 0.737, 9.6/12.0, 0.88, 0.54/0.91, 0.95/1.00
- ustc_malware: 0.864, 8.8/10.0, 0.96, 0.60/1.00, 0.97/1.00
- vnat_apps: 0.911, 6.4/11.0, 0.92, 0.68/0.99, 0.74/0.98

# Round-4 sensitivity (real traffic, IP masked, seven tasks; mean of source means)

## Used candidates per run under each necessity rule (CNN / RF / XGB)

| rule | CNN used/cand | RF used/cand | XGB used/cand |
|---|---|---|---|
| k2_rel0.02 | 9.0/11.3 (chance 0.21) | 11.2/11.3 (chance 0.01) | 7.6/11.3 (chance 0.33) |
| k2_rel0.05 | 8.0/11.3 (chance 0.30) | 10.5/11.3 (chance 0.07) | 6.9/11.3 (chance 0.40) |
| k2_rel0.1 | 6.8/11.3 (chance 0.40) | 8.7/11.3 (chance 0.23) | 5.4/11.3 (chance 0.52) |
| k2_rel0.2 | 4.5/11.3 (chance 0.60) | 6.7/11.3 (chance 0.41) | 4.1/11.3 (chance 0.64) |
| k3_rel0.02 | 9.0/11.3 (chance 0.21) | 11.2/11.3 (chance 0.01) | 7.6/11.3 (chance 0.33) |
| k3_rel0.05 | 8.0/11.3 (chance 0.30) | 10.5/11.3 (chance 0.07) | 6.9/11.3 (chance 0.40) |
| k3_rel0.1 | 6.8/11.3 (chance 0.40) | 8.7/11.3 (chance 0.23) | 5.4/11.3 (chance 0.52) |
| k3_rel0.2 | 4.5/11.3 (chance 0.60) | 6.7/11.3 (chance 0.41) | 4.1/11.3 (chance 0.64) |
| k4_rel0.02 | 9.0/11.3 (chance 0.21) | 11.2/11.3 (chance 0.01) | 7.6/11.3 (chance 0.33) |
| k4_rel0.05 | 8.0/11.3 (chance 0.30) | 10.5/11.3 (chance 0.07) | 6.9/11.3 (chance 0.40) |
| k4_rel0.1 | 6.8/11.3 (chance 0.40) | 8.7/11.3 (chance 0.23) | 5.4/11.3 (chance 0.52) |
| k4_rel0.2 | 4.5/11.3 (chance 0.60) | 6.7/11.3 (chance 0.41) | 4.1/11.3 (chance 0.64) |

## CNN: FC / recall / AUROC under each setting

| setting | DeepSHAP | Grad x Input | IG, data baseline | IntegratedGradients | KernelSHAP | LIME | Occlusion (zero field) | Saliency | SmoothGrad |
|---|---|---|---|---|---|---|---|---|---|
| k2_rel0.02_thr0.2 | 0.02/0.49/0.93 | 0.03/0.64/0.90 | 0.00/0.48/0.93 | 0.05/0.66/0.90 | 0.02/0.52/0.92 | 0.08/0.70/0.81 | 0.01/0.74/0.98 | 0.14/0.62/0.55 | 0.16/0.62/0.53 |
| k2_rel0.05_thr0.2 | 0.08/0.54/0.89 | 0.11/0.69/0.85 | 0.06/0.53/0.90 | 0.12/0.71/0.87 | 0.07/0.58/0.88 | 0.15/0.73/0.78 | 0.07/0.82/0.96 | 0.21/0.67/0.59 | 0.23/0.66/0.59 |
| k2_rel0.1_thr0.2 | 0.14/0.58/0.85 | 0.21/0.71/0.79 | 0.10/0.57/0.86 | 0.23/0.73/0.82 | 0.12/0.63/0.85 | 0.25/0.75/0.74 | 0.18/0.83/0.90 | 0.28/0.70/0.62 | 0.30/0.69/0.62 |
| k2_rel0.2_thr0.2 | 0.22/0.74/0.87 | 0.37/0.82/0.82 | 0.17/0.74/0.87 | 0.39/0.82/0.84 | 0.19/0.83/0.88 | 0.42/0.83/0.82 | 0.40/0.89/0.86 | 0.39/0.84/0.78 | 0.42/0.82/0.78 |
| k3_rel0.02_thr0.2 | 0.03/0.49/0.92 | 0.04/0.64/0.89 | 0.01/0.47/0.93 | 0.06/0.65/0.90 | 0.02/0.52/0.91 | 0.08/0.70/0.81 | 0.02/0.74/0.97 | 0.14/0.62/0.55 | 0.16/0.62/0.54 |
| k3_rel0.05_thr0.1 | 0.11/0.75/0.89 | 0.18/0.86/0.85 | 0.10/0.76/0.90 | 0.19/0.87/0.87 | 0.15/0.83/0.88 | 0.27/0.97/0.78 | 0.13/0.98/0.96 | 0.23/0.84/0.59 | 0.24/0.85/0.59 |
| k3_rel0.05_thr0.2 | 0.08/0.54/0.89 | 0.11/0.69/0.85 | 0.06/0.53/0.90 | 0.12/0.71/0.87 | 0.07/0.58/0.88 | 0.15/0.73/0.78 | 0.07/0.82/0.96 | 0.21/0.67/0.59 | 0.23/0.66/0.59 |
| k3_rel0.05_thr0.3 | 0.04/0.46/0.89 | 0.11/0.52/0.85 | 0.02/0.47/0.90 | 0.09/0.53/0.87 | 0.04/0.49/0.88 | 0.07/0.56/0.78 | 0.02/0.68/0.96 | 0.16/0.52/0.59 | 0.19/0.50/0.59 |
| k3_rel0.05_thr0.5 | 0.02/0.41/0.89 | 0.04/0.37/0.85 | 0.00/0.42/0.90 | 0.02/0.39/0.87 | 0.00/0.39/0.88 | 0.00/0.33/0.78 | 0.01/0.51/0.96 | 0.04/0.35/0.59 | 0.04/0.36/0.59 |
| k3_rel0.1_thr0.2 | 0.14/0.58/0.85 | 0.21/0.71/0.79 | 0.10/0.57/0.86 | 0.23/0.73/0.82 | 0.12/0.63/0.85 | 0.25/0.75/0.74 | 0.18/0.83/0.90 | 0.28/0.70/0.62 | 0.30/0.69/0.62 |
| k3_rel0.2_thr0.2 | 0.22/0.74/0.87 | 0.37/0.82/0.82 | 0.17/0.74/0.87 | 0.39/0.82/0.84 | 0.19/0.83/0.88 | 0.42/0.83/0.82 | 0.40/0.89/0.86 | 0.39/0.84/0.78 | 0.42/0.82/0.78 |
| k4_rel0.02_thr0.2 | 0.03/0.49/0.92 | 0.04/0.64/0.89 | 0.01/0.47/0.93 | 0.06/0.65/0.90 | 0.02/0.52/0.91 | 0.08/0.70/0.81 | 0.02/0.74/0.97 | 0.14/0.62/0.55 | 0.16/0.62/0.54 |
| k4_rel0.05_thr0.2 | 0.08/0.54/0.89 | 0.11/0.69/0.85 | 0.06/0.53/0.90 | 0.12/0.71/0.87 | 0.07/0.58/0.88 | 0.15/0.73/0.78 | 0.07/0.82/0.96 | 0.21/0.67/0.59 | 0.23/0.66/0.59 |
| k4_rel0.1_thr0.2 | 0.14/0.58/0.85 | 0.21/0.71/0.79 | 0.10/0.57/0.86 | 0.23/0.73/0.82 | 0.12/0.63/0.85 | 0.25/0.75/0.74 | 0.18/0.83/0.90 | 0.28/0.70/0.62 | 0.30/0.69/0.62 |
| k4_rel0.2_thr0.2 | 0.22/0.74/0.87 | 0.37/0.82/0.82 | 0.17/0.74/0.87 | 0.39/0.82/0.84 | 0.19/0.83/0.88 | 0.42/0.83/0.82 | 0.40/0.89/0.86 | 0.39/0.84/0.78 | 0.42/0.82/0.78 |

Saliency minus mean(data-baseline) per setting: FC gap, AUROC gap

- k2_rel0.02_thr0.2: FC gap +0.13, AUROC gap -0.37; chance 0.21; saliency above chance on 4/7 tasks ['iscx2', 'iscx_nonvpn_apps', 'iscx_vpn_apps', 'ustc_all']; data-baseline methods at most 0/7
- k2_rel0.05_thr0.2: FC gap +0.13, AUROC gap -0.30; chance 0.30; saliency above chance on 4/7 tasks ['iscx2', 'iscx_nonvpn_apps', 'iscx_vpn_apps', 'ustc_all']; data-baseline methods at most 0/7
- k2_rel0.1_thr0.2: FC gap +0.16, AUROC gap -0.23; chance 0.40; saliency above chance on 5/7 tasks ['iscx2', 'iscx_nonvpn_apps', 'iscx_vpn_apps', 'ustc_all', 'ustc_malware']; data-baseline methods at most 0/7
- k2_rel0.2_thr0.2: FC gap +0.20, AUROC gap -0.09; chance 0.60; saliency above chance on 1/7 tasks ['iscx2']; data-baseline methods at most 0/7
- k3_rel0.02_thr0.2: FC gap +0.13, AUROC gap -0.37; chance 0.21; saliency above chance on 4/7 tasks ['iscx2', 'iscx_nonvpn_apps', 'iscx_vpn_apps', 'ustc_all']; data-baseline methods at most 0/7
- k3_rel0.05_thr0.1: FC gap +0.11, AUROC gap -0.30; chance 0.30; saliency above chance on 5/7 tasks ['iscx2', 'iscx_nonvpn_apps', 'iscx_vpn_apps', 'ustc_all', 'ustc_malware']; data-baseline methods at most 0/7
- k3_rel0.05_thr0.2: FC gap +0.13, AUROC gap -0.30; chance 0.30; saliency above chance on 4/7 tasks ['iscx2', 'iscx_nonvpn_apps', 'iscx_vpn_apps', 'ustc_all']; data-baseline methods at most 0/7
- k3_rel0.05_thr0.3: FC gap +0.12, AUROC gap -0.30; chance 0.30; saliency above chance on 2/7 tasks ['iscx_nonvpn_apps', 'ustc_all']; data-baseline methods at most 0/7
- k3_rel0.05_thr0.5: FC gap +0.03, AUROC gap -0.30; chance 0.30; saliency above chance on 0/7 tasks []; data-baseline methods at most 0/7
- k3_rel0.1_thr0.2: FC gap +0.16, AUROC gap -0.23; chance 0.40; saliency above chance on 5/7 tasks ['iscx2', 'iscx_nonvpn_apps', 'iscx_vpn_apps', 'ustc_all', 'ustc_malware']; data-baseline methods at most 0/7
- k3_rel0.2_thr0.2: FC gap +0.20, AUROC gap -0.09; chance 0.60; saliency above chance on 1/7 tasks ['iscx2']; data-baseline methods at most 0/7
- k4_rel0.02_thr0.2: FC gap +0.13, AUROC gap -0.37; chance 0.21; saliency above chance on 4/7 tasks ['iscx2', 'iscx_nonvpn_apps', 'iscx_vpn_apps', 'ustc_all']; data-baseline methods at most 0/7
- k4_rel0.05_thr0.2: FC gap +0.13, AUROC gap -0.30; chance 0.30; saliency above chance on 4/7 tasks ['iscx2', 'iscx_nonvpn_apps', 'iscx_vpn_apps', 'ustc_all']; data-baseline methods at most 0/7
- k4_rel0.1_thr0.2: FC gap +0.16, AUROC gap -0.23; chance 0.40; saliency above chance on 5/7 tasks ['iscx2', 'iscx_nonvpn_apps', 'iscx_vpn_apps', 'ustc_all', 'ustc_malware']; data-baseline methods at most 0/7
- k4_rel0.2_thr0.2: FC gap +0.20, AUROC gap -0.09; chance 0.60; saliency above chance on 1/7 tasks ['iscx2']; data-baseline methods at most 0/7

## RF: FC / recall / AUROC under each setting

| setting | Impurity (global) | KernelSHAP | LIME | TreeSHAP interventional | TreeSHAP path-dependent |
|---|---|---|---|---|---|
| k2_rel0.02_thr0.2 | 0.00/0.58/0.95 | 0.00/0.55/1.00 | 0.00/0.46/0.86 | 0.00/0.58/1.00 | 0.00/0.57/1.00 |
| k2_rel0.05_thr0.2 | 0.00/0.63/0.98 | 0.00/0.60/0.97 | 0.00/0.50/0.93 | 0.00/0.63/0.99 | 0.00/0.63/0.99 |
| k2_rel0.1_thr0.2 | 0.01/0.76/0.96 | 0.01/0.73/0.96 | 0.00/0.61/0.89 | 0.01/0.76/0.98 | 0.01/0.76/0.97 |
| k2_rel0.2_thr0.2 | 0.07/0.92/0.92 | 0.05/0.89/0.96 | 0.04/0.74/0.91 | 0.05/0.94/0.97 | 0.05/0.94/0.97 |
| k3_rel0.02_thr0.2 | 0.00/0.58/0.95 | 0.00/0.55/1.00 | 0.00/0.46/0.86 | 0.00/0.58/1.00 | 0.00/0.57/1.00 |
| k3_rel0.05_thr0.1 | 0.00/0.83/0.98 | 0.01/0.72/0.97 | 0.00/0.64/0.93 | 0.00/0.73/0.99 | 0.01/0.73/0.99 |
| k3_rel0.05_thr0.2 | 0.00/0.63/0.98 | 0.00/0.60/0.97 | 0.00/0.50/0.93 | 0.00/0.63/0.99 | 0.00/0.63/0.99 |
| k3_rel0.05_thr0.3 | 0.00/0.49/0.98 | 0.00/0.50/0.97 | 0.00/0.36/0.93 | 0.00/0.49/0.99 | 0.00/0.50/0.99 |
| k3_rel0.05_thr0.5 | 0.00/0.31/0.98 | 0.00/0.32/0.97 | 0.00/0.21/0.93 | 0.00/0.33/0.99 | 0.00/0.35/0.99 |
| k3_rel0.1_thr0.2 | 0.01/0.76/0.96 | 0.01/0.73/0.96 | 0.00/0.61/0.89 | 0.01/0.76/0.98 | 0.01/0.76/0.97 |
| k3_rel0.2_thr0.2 | 0.07/0.92/0.92 | 0.05/0.89/0.96 | 0.04/0.74/0.91 | 0.05/0.94/0.97 | 0.05/0.94/0.97 |
| k4_rel0.02_thr0.2 | 0.00/0.58/0.95 | 0.00/0.55/1.00 | 0.00/0.46/0.86 | 0.00/0.58/1.00 | 0.00/0.57/1.00 |
| k4_rel0.05_thr0.2 | 0.00/0.63/0.98 | 0.00/0.60/0.97 | 0.00/0.50/0.93 | 0.00/0.63/0.99 | 0.00/0.63/0.99 |
| k4_rel0.1_thr0.2 | 0.01/0.76/0.96 | 0.01/0.73/0.96 | 0.00/0.61/0.89 | 0.01/0.76/0.98 | 0.01/0.76/0.97 |
| k4_rel0.2_thr0.2 | 0.07/0.92/0.92 | 0.05/0.89/0.96 | 0.04/0.74/0.91 | 0.05/0.94/0.97 | 0.05/0.94/0.97 |

## XGB: FC / recall / AUROC under each setting

| setting | Gain (global) | KernelSHAP | LIME | TreeSHAP interventional | TreeSHAP path-dependent |
|---|---|---|---|---|---|
| k2_rel0.02_thr0.2 | 0.11/0.45/0.75 | 0.01/0.58/0.93 | 0.06/0.57/0.82 | 0.02/0.65/0.97 | 0.02/0.68/0.98 |
| k2_rel0.05_thr0.2 | 0.15/0.48/0.74 | 0.02/0.64/0.94 | 0.09/0.60/0.85 | 0.02/0.71/0.97 | 0.02/0.74/0.97 |
| k2_rel0.1_thr0.2 | 0.22/0.50/0.81 | 0.03/0.75/0.98 | 0.11/0.73/0.94 | 0.04/0.84/0.98 | 0.04/0.89/0.98 |
| k2_rel0.2_thr0.2 | 0.54/0.56/0.78 | 0.12/0.89/0.98 | 0.23/0.81/0.90 | 0.14/0.98/1.00 | 0.18/0.99/0.99 |
| k3_rel0.02_thr0.2 | 0.11/0.45/0.75 | 0.01/0.58/0.93 | 0.06/0.57/0.82 | 0.02/0.65/0.97 | 0.02/0.68/0.98 |
| k3_rel0.05_thr0.1 | 0.16/0.66/0.74 | 0.04/0.80/0.94 | 0.17/0.90/0.85 | 0.04/0.84/0.97 | 0.05/0.94/0.97 |
| k3_rel0.05_thr0.2 | 0.15/0.48/0.74 | 0.02/0.64/0.94 | 0.09/0.60/0.85 | 0.02/0.71/0.97 | 0.02/0.74/0.97 |
| k3_rel0.05_thr0.3 | 0.15/0.45/0.74 | 0.01/0.50/0.94 | 0.04/0.50/0.85 | 0.03/0.55/0.97 | 0.03/0.56/0.97 |
| k3_rel0.05_thr0.5 | 0.12/0.36/0.74 | 0.00/0.30/0.94 | 0.00/0.31/0.85 | 0.00/0.26/0.97 | 0.00/0.30/0.97 |
| k3_rel0.1_thr0.2 | 0.22/0.50/0.81 | 0.03/0.75/0.98 | 0.11/0.73/0.94 | 0.04/0.84/0.98 | 0.04/0.89/0.98 |
| k3_rel0.2_thr0.2 | 0.54/0.56/0.78 | 0.12/0.89/0.98 | 0.23/0.81/0.90 | 0.14/0.98/1.00 | 0.18/0.99/0.99 |
| k4_rel0.02_thr0.2 | 0.11/0.45/0.75 | 0.01/0.58/0.93 | 0.06/0.57/0.82 | 0.02/0.65/0.97 | 0.02/0.68/0.98 |
| k4_rel0.05_thr0.2 | 0.15/0.48/0.74 | 0.02/0.64/0.94 | 0.09/0.60/0.85 | 0.02/0.71/0.97 | 0.02/0.74/0.97 |
| k4_rel0.1_thr0.2 | 0.22/0.50/0.81 | 0.03/0.75/0.98 | 0.11/0.73/0.94 | 0.04/0.84/0.98 | 0.04/0.89/0.98 |
| k4_rel0.2_thr0.2 | 0.54/0.56/0.78 | 0.12/0.89/0.98 | 0.23/0.81/0.90 | 0.14/0.98/1.00 | 0.18/0.99/0.99 |

## Rank of the field with the largest excess in each explainer's global ranking

| model | explainer | share of runs ranked 1st | share within top 2 | mean rank |
|---|---|---|---|---|
| cnn | DeepSHAP | 0.71 | 0.89 | 1.5 |
| cnn | Grad x Input | 0.43 | 0.83 | 1.7 |
| cnn | IG, data baseline | 0.69 | 0.83 | 1.6 |
| cnn | IntegratedGradients | 0.60 | 0.80 | 1.6 |
| cnn | KernelSHAP | 0.77 | 0.91 | 1.3 |
| cnn | LIME | 0.49 | 0.77 | 2.0 |
| cnn | Occlusion (zero field) | 0.57 | 0.74 | 1.7 |
| cnn | Saliency | 0.37 | 0.86 | 1.9 |
| cnn | SmoothGrad | 0.37 | 0.83 | 2.1 |
| rf | Impurity (global) | 0.60 | 0.89 | 1.7 |
| rf | KernelSHAP | 0.54 | 0.83 | 1.7 |
| rf | LIME | 0.17 | 0.29 | 3.3 |
| rf | TreeSHAP interventional | 0.60 | 0.94 | 1.5 |
| rf | TreeSHAP path-dependent | 0.71 | 0.86 | 1.4 |
| xgb | Gain (global) | 0.23 | 0.34 | 3.6 |
| xgb | KernelSHAP | 0.63 | 0.94 | 1.4 |
| xgb | LIME | 0.51 | 0.63 | 2.0 |
| xgb | TreeSHAP interventional | 0.69 | 0.97 | 1.3 |
| xgb | TreeSHAP path-dependent | 0.69 | 1.00 | 1.3 |

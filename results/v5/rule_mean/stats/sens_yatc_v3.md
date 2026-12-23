# YaTC sensitivity (4 tasks x 3 seeds, IP masked; mean of task means)

| rule | used/cand | chance | Attention | Grad x Input | IG, data baseline | IntegratedGradients | Saliency (FC/recall/AUROC) |
|---|---|---|---|---|---|---|---|
| k3_rel0 | 9.6/11.0 | 0.13 | 0.13/0.56/nan | 0.12/0.51/nan | 0.06/0.38/nan | 0.09/0.47/nan | 0.14/0.50/nan |
| k3_rel0.01 | 6.0/11.0 | 0.46 | 0.34/0.68/0.68 | 0.33/0.63/0.69 | 0.08/0.61/0.86 | 0.21/0.69/0.71 | 0.41/0.57/0.55 |
| k3_rel0.02 | 5.2/11.0 | 0.52 | 0.38/0.70/0.66 | 0.37/0.66/0.69 | 0.11/0.65/0.81 | 0.28/0.70/0.74 | 0.44/0.59/0.61 |
| k3_rel0.05 | 3.4/11.0 | 0.68 | 0.55/0.75/0.70 | 0.54/0.71/0.69 | 0.33/0.68/0.77 | 0.44/0.74/0.75 | 0.54/0.70/0.65 |
| k3_rel0.1 | 2.9/11.0 | 0.73 | 0.62/0.80/0.71 | 0.62/0.73/0.70 | 0.38/0.73/0.80 | 0.51/0.80/0.79 | 0.61/0.75/0.69 |

| explainer | max-excess field ranked 1st | within top 2 | mean rank |
|---|---|---|---|
| Attention | 0.50 | 0.50 | 2.0 |
| Grad x Input | 0.50 | 0.58 | 2.5 |
| IG, data baseline | 0.67 | 0.83 | 1.5 |
| IntegratedGradients | 0.75 | 0.75 | 1.7 |
| Saliency | 0.42 | 0.67 | 1.9 |

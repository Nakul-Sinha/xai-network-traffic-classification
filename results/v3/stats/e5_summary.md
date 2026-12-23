
## synthetic cnn (PacketDO deletion): share of oracle AOPC vs half-A audit
| explainer | share of oracle (mean, min-max) | FC half A | recall half A |
|---|---|---|---|
| DeepSHAP | 0.83 (0.59-1.00) | 0.00 | 0.64 |
| Grad x Input | 0.83 (0.58-1.00) | 0.12 | 0.55 |
| IG, data baseline | 0.83 (0.59-1.00) | 0.00 | 0.64 |
| IntegratedGradients | 0.81 (0.43-1.00) | 0.12 | 0.56 |
| KernelSHAP | 0.83 (0.58-1.00) | 0.00 | 0.64 |
| LIME | 0.83 (0.58-1.00) | 0.00 | 0.64 |
| Saliency | 0.78 (0.24-1.00) | 0.15 | 0.44 |
| SmoothGrad | 0.82 (0.58-1.00) | 0.15 | 0.44 |

Spearman(share, FC) within runs: mean -0.07, n=3 runs with variation (negative = deletion agrees with the audit)
Runs where every explainer reaches >=95% of oracle: 3/12
Kendall tau packetdo|cond_knn: mean +0.20
Kendall tau packetdo|mean_fix: mean +0.06
Kendall tau packetdo|zero_fix: mean +0.17
Kendall tau packetdo|zero_mask: mean +0.27

## synthetic rf (PacketDO deletion): share of oracle AOPC vs half-A audit
| explainer | share of oracle (mean, min-max) | FC half A | recall half A |
|---|---|---|---|
| Impurity (global) | 1.00 (1.00-1.01) | 0.00 | 0.78 |
| KernelSHAP | 0.98 (0.90-1.02) | 0.00 | 0.67 |
| LIME | 0.99 (0.92-1.02) | 0.00 | 0.67 |
| TreeSHAP interventional | 0.99 (0.91-1.02) | 0.00 | 0.67 |
| TreeSHAP path-dependent | 0.99 (0.91-1.02) | 0.00 | 0.67 |

Spearman(share, FC) within runs: mean +nan, n=0 runs with variation (negative = deletion agrees with the audit)
Runs where every explainer reaches >=95% of oracle: 10/12
Kendall tau packetdo|cond_knn: mean +0.01
Kendall tau packetdo|mean_fix: mean -0.21
Kendall tau packetdo|zero_fix: mean -0.24
Kendall tau packetdo|zero_mask: mean -0.24

## real cnn (PacketDO deletion): share of oracle AOPC vs half-A audit
| explainer | share of oracle (mean, min-max) | FC half A | recall half A |
|---|---|---|---|
| DeepSHAP | 0.87 (0.66-1.02) | 0.05 | 0.64 |
| Grad x Input | 0.82 (0.62-1.00) | 0.10 | 0.79 |
| IG, data baseline | 0.86 (0.56-1.02) | 0.04 | 0.63 |
| IntegratedGradients | 0.83 (0.64-1.01) | 0.14 | 0.81 |
| KernelSHAP | 0.92 (0.71-1.02) | 0.04 | 0.69 |
| LIME | 0.73 (0.27-1.01) | 0.13 | 0.79 |
| Saliency | 0.70 (0.26-0.99) | 0.19 | 0.76 |
| SmoothGrad | 0.71 (0.26-0.99) | 0.21 | 0.73 |

Spearman(share, FC) within runs: mean -0.55, n=11 runs with variation (negative = deletion agrees with the audit)
Runs where every explainer reaches >=95% of oracle: 1/12
Kendall tau packetdo|cond_group: mean +0.67
Kendall tau packetdo|mean_fix: mean +0.77
Kendall tau packetdo|zero_fix: mean +0.40
Kendall tau packetdo|zero_mask: mean +0.40

## real rf (PacketDO deletion): share of oracle AOPC vs half-A audit
| explainer | share of oracle (mean, min-max) | FC half A | recall half A |
|---|---|---|---|
| Impurity (global) | 0.92 (0.54-1.02) | 0.00 | 0.61 |
| KernelSHAP | 0.86 (0.44-1.02) | 0.00 | 0.56 |
| LIME | 0.67 (0.30-0.97) | 0.00 | 0.46 |
| TreeSHAP interventional | 0.92 (0.63-1.03) | 0.00 | 0.59 |
| TreeSHAP path-dependent | 0.92 (0.72-1.03) | 0.00 | 0.59 |

Spearman(share, FC) within runs: mean +nan, n=0 runs with variation (negative = deletion agrees with the audit)
Runs where every explainer reaches >=95% of oracle: 2/12
Kendall tau packetdo|cond_group: mean +0.57
Kendall tau packetdo|mean_fix: mean +0.66
Kendall tau packetdo|zero_fix: mean +0.59
Kendall tau packetdo|zero_mask: mean +0.59

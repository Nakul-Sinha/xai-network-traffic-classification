
## synthetic cnn (PacketDO deletion): share of oracle AOPC vs half-A audit
| explainer | share of oracle (mean, min-max) | FC half A | recall half A |
|---|---|---|---|
| DeepSHAP | 0.83 (0.59-1.00) | 0.00 | 0.64 |
| Grad x Input | 0.83 (0.58-1.00) | 0.12 | 0.55 |
| IG, data baseline | 0.83 (0.59-1.00) | 0.00 | 0.64 |
| IntegratedGradients | 0.81 (0.43-1.00) | 0.12 | 0.56 |
| KernelSHAP | 0.83 (0.58-1.00) | 0.04 | 0.64 |
| LIME | 0.83 (0.58-1.00) | 0.00 | 0.64 |
| Saliency | 0.78 (0.24-1.00) | 0.15 | 0.44 |
| SmoothGrad | 0.82 (0.58-1.00) | 0.15 | 0.44 |

Spearman(share, FC) within runs: mean -0.13, n=3 runs with variation (negative = deletion agrees with the audit)
Runs where every explainer reaches >=95% of oracle: 3/12
Kendall tau packetdo|cond_knn: mean +0.47
Kendall tau packetdo|mean_fix: mean +0.56
Kendall tau packetdo|zero_fix: mean +0.48
Kendall tau packetdo|zero_mask: mean +0.43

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
| DeepSHAP | 0.88 (0.45-1.02) | 0.06 | 0.60 |
| Grad x Input | 0.84 (0.57-1.00) | 0.16 | 0.75 |
| IG, data baseline | 0.86 (0.45-1.02) | 0.06 | 0.59 |
| IntegratedGradients | 0.86 (0.68-1.00) | 0.19 | 0.72 |
| KernelSHAP | 0.94 (0.77-1.03) | 0.08 | 0.64 |
| LIME | 0.77 (0.28-1.00) | 0.12 | 0.67 |
| Saliency | 0.74 (0.33-0.98) | 0.21 | 0.68 |
| SmoothGrad | 0.74 (0.34-0.99) | 0.24 | 0.68 |

Spearman(share, FC) within runs: mean -0.33, n=14 runs with variation (negative = deletion agrees with the audit)
Runs where every explainer reaches >=95% of oracle: 2/14
Kendall tau packetdo|cond_group: mean +0.46
Kendall tau packetdo|mean_fix: mean +0.68
Kendall tau packetdo|zero_fix: mean +0.35
Kendall tau packetdo|zero_mask: mean +0.37

## real rf (PacketDO deletion): share of oracle AOPC vs half-A audit
| explainer | share of oracle (mean, min-max) | FC half A | recall half A |
|---|---|---|---|
| Impurity (global) | 0.91 (0.54-1.02) | 0.00 | 0.62 |
| KernelSHAP | 0.88 (0.44-1.02) | 0.00 | 0.57 |
| LIME | 0.67 (0.30-0.97) | 0.00 | 0.47 |
| TreeSHAP interventional | 0.93 (0.63-1.03) | 0.00 | 0.60 |
| TreeSHAP path-dependent | 0.93 (0.72-1.03) | 0.00 | 0.60 |

Spearman(share, FC) within runs: mean +nan, n=0 runs with variation (negative = deletion agrees with the audit)
Runs where every explainer reaches >=95% of oracle: 2/14
Kendall tau packetdo|cond_group: mean +0.47
Kendall tau packetdo|mean_fix: mean +0.63
Kendall tau packetdo|zero_fix: mean +0.64
Kendall tau packetdo|zero_mask: mean +0.64

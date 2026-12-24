
## synthetic cnn (PacketDO deletion): share of oracle AOPC vs half-A audit
| explainer | share of oracle (mean, min-max) | FC half A | recall half A |
|---|---|---|---|
| DeepSHAP | 0.97 (0.80-1.04) | 0.15 | 0.86 |
| Grad x Input | 0.83 (0.51-1.00) | 0.23 | 0.79 |
| IG, data baseline | 0.95 (0.80-1.04) | 0.12 | 0.85 |
| IntegratedGradients | 0.80 (0.51-1.00) | 0.27 | 0.78 |
| KernelSHAP | 0.99 (0.93-1.04) | 0.12 | 0.83 |
| LIME | 0.89 (0.58-1.04) | 0.12 | 0.83 |
| Saliency | 0.62 (0.29-0.90) | 0.35 | 0.74 |
| SmoothGrad | 0.79 (0.63-1.00) | 0.37 | 0.80 |

Spearman(share, FC) within runs: mean -0.60, n=11 runs with variation (negative = deletion agrees with the audit)
Runs where every explainer reaches >=95% of oracle: 0/12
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
| DeepSHAP | 0.91 (0.68-1.02) | 0.08 | 0.76 |
| Grad x Input | 0.85 (0.52-1.00) | 0.16 | 0.84 |
| IG, data baseline | 0.91 (0.69-1.03) | 0.07 | 0.76 |
| IntegratedGradients | 0.83 (0.52-0.99) | 0.15 | 0.82 |
| KernelSHAP | 0.90 (0.68-1.03) | 0.05 | 0.82 |
| LIME | 0.70 (0.35-1.03) | 0.10 | 0.67 |
| Saliency | 0.84 (0.59-1.00) | 0.10 | 0.88 |
| SmoothGrad | 0.85 (0.64-1.00) | 0.11 | 0.88 |

Spearman(share, FC) within runs: mean -0.17, n=7 runs with variation (negative = deletion agrees with the audit)
Runs where every explainer reaches >=95% of oracle: 0/14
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


## real cnn (PacketDO deletion): share of oracle AOPC vs half-A audit
| explainer | share of oracle (mean, min-max) | FC half A | recall half A |
|---|---|---|---|
| DeepSHAP | 0.88 (0.45-1.02) | 0.08 | 0.66 |
| Grad x Input | 0.83 (0.57-1.00) | 0.19 | 0.78 |
| IG, data baseline | 0.86 (0.45-1.02) | 0.08 | 0.64 |
| IntegratedGradients | 0.85 (0.67-1.00) | 0.22 | 0.76 |
| KernelSHAP | 0.94 (0.77-1.03) | 0.08 | 0.69 |
| LIME | 0.77 (0.28-1.00) | 0.14 | 0.70 |
| Saliency | 0.74 (0.33-0.98) | 0.23 | 0.71 |
| SmoothGrad | 0.74 (0.33-0.99) | 0.23 | 0.74 |

Spearman(share, FC) within runs: mean -0.40, n=14 runs with variation (negative = deletion agrees with the audit)
Runs where every explainer reaches >=95% of oracle: 2/14
Kendall tau packetdo|cond_group: mean +0.63
Kendall tau packetdo|mean_fix: mean +0.71
Kendall tau packetdo|zero_fix: mean +0.54
Kendall tau packetdo|zero_mask: mean +0.60

## real rf (PacketDO deletion): share of oracle AOPC vs half-A audit
| explainer | share of oracle (mean, min-max) | FC half A | recall half A |
|---|---|---|---|
| Impurity (global) | 0.91 (0.54-1.02) | 0.00 | 0.64 |
| KernelSHAP | 0.87 (0.44-1.02) | 0.00 | 0.59 |
| LIME | 0.69 (0.30-0.97) | 0.00 | 0.48 |
| TreeSHAP interventional | 0.93 (0.63-1.03) | 0.00 | 0.60 |
| TreeSHAP path-dependent | 0.93 (0.72-1.03) | 0.00 | 0.62 |

Spearman(share, FC) within runs: mean +nan, n=0 runs with variation (negative = deletion agrees with the audit)
Runs where every explainer reaches >=95% of oracle: 2/14
Kendall tau packetdo|cond_group: mean +0.46
Kendall tau packetdo|mean_fix: mean +0.65
Kendall tau packetdo|zero_fix: mean +0.63
Kendall tau packetdo|zero_mask: mean +0.63

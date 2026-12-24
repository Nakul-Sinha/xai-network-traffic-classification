# Round-5 aggregation study (mean of source means; naming cut 20%)

## CNN, mask=ip: FC / chance / AUROC / recall by rule

| explainer | mean | sum |
|---|---|---|
| DeepSHAP | 0.07 / 0.35 / 0.91 / 0.62 | 0.05 / 0.35 / 0.98 / 0.82 |
| Grad x Input | 0.14 / 0.35 / 0.86 / 0.74 | 0.14 / 0.35 / 0.96 / 0.88 |
| IG, data baseline | 0.07 / 0.35 / 0.92 / 0.63 | 0.05 / 0.35 / 0.99 / 0.80 |
| IntegratedGradients | 0.17 / 0.35 / 0.87 / 0.74 | 0.17 / 0.35 / 0.97 / 0.87 |
| KernelSHAP | 0.08 / 0.35 / 0.89 / 0.64 | 0.04 / 0.35 / 0.98 / 0.84 |
| LIME | 0.18 / 0.35 / 0.80 / 0.77 | 0.09 / 0.35 / 0.98 / 0.71 |
| Occlusion (zero field) | 0.13 / 0.35 / 0.93 / 0.81 | 0.13 / 0.35 / 0.93 / 0.81 |
| Oracle (effect-proportional) | 0.00 / 0.35 / 1.00 / 0.64 | 0.00 / 0.35 / 1.00 / 0.64 |
| Saliency | 0.22 / 0.35 / 0.61 / 0.73 | 0.11 / 0.35 / 0.95 / 0.90 |
| SmoothGrad | 0.22 / 0.35 / 0.60 / 0.72 | 0.14 / 0.35 / 0.94 / 0.91 |

### mask=ip: tasks with FC below chance, top-1 rate, AUROC without payload, equal-length pairs

| explainer | mean | sum |
|---|---|---|
| DeepSHAP | 7/7 / 0.72 / 0.97 / 0.96 | 7/7 / 0.58 / 0.98 / 0.96 |
| Grad x Input | 7/7 / 0.40 / 0.94 / 0.95 | 7/7 / 0.53 / 0.96 / 0.95 |
| IG, data baseline | 7/7 / 0.68 / 0.98 / 0.99 | 7/7 / 0.52 / 0.98 / 0.99 |
| IntegratedGradients | 7/7 / 0.57 / 0.95 / 0.95 | 7/7 / 0.58 / 0.96 / 0.95 |
| KernelSHAP | 7/7 / 0.69 / 0.98 / 0.99 | 7/7 / 0.59 / 0.98 / 0.99 |
| LIME | 7/7 / 0.50 / 0.93 / 0.99 | 7/7 / 0.14 / 0.97 / 0.99 |
| Occlusion (zero field) | 7/7 / 0.55 / 0.97 / 0.95 | 7/7 / 0.55 / 0.97 / 0.95 |
| Oracle (effect-proportional) | 7/7 / 1.00 / 1.00 / 1.00 | 7/7 / 1.00 / 1.00 / 1.00 |
| Saliency | 3/7 / 0.37 / 0.71 / 0.96 | 7/7 / 0.43 / 0.95 / 0.96 |
| SmoothGrad | 3/7 / 0.40 / 0.71 / 0.96 | 7/7 / 0.43 / 0.94 / 0.96 |

length explainer AUROC (ip): 0.83; reference reused from round 4 in 0.00 of runs

## CNN, mask=none: FC / chance / AUROC / recall by rule

| explainer | mean | sum |
|---|---|---|
| DeepSHAP | 0.23 / 0.51 / 0.89 / 0.81 | 0.17 / 0.51 / 0.98 / 0.83 |
| Grad x Input | 0.30 / 0.51 / 0.88 / 0.86 | 0.19 / 0.51 / 0.97 / 0.86 |
| IG, data baseline | 0.21 / 0.51 / 0.90 / 0.77 | 0.20 / 0.51 / 0.98 / 0.80 |
| IntegratedGradients | 0.34 / 0.51 / 0.89 / 0.86 | 0.23 / 0.51 / 0.96 / 0.89 |
| KernelSHAP | 0.13 / 0.51 / 0.88 / 0.83 | 0.15 / 0.51 / 0.98 / 0.86 |
| LIME | 0.43 / 0.51 / 0.83 / 0.80 | 0.25 / 0.51 / 0.95 / 0.87 |
| Occlusion (zero field) | 0.02 / 0.51 / 0.94 / 0.69 | 0.02 / 0.51 / 0.94 / 0.69 |
| Oracle (effect-proportional) | 0.00 / 0.51 / 1.00 / 0.71 | 0.00 / 0.51 / 1.00 / 0.71 |
| Saliency | 0.28 / 0.51 / 0.82 / 0.86 | 0.19 / 0.51 / 0.97 / 0.87 |
| SmoothGrad | 0.27 / 0.51 / 0.82 / 0.83 | 0.18 / 0.51 / 0.97 / 0.84 |

### mask=none: tasks with FC below chance, top-1 rate, AUROC without payload, equal-length pairs

| explainer | mean | sum |
|---|---|---|
| DeepSHAP | 5/5 / 0.50 / 0.95 / 0.98 | 5/5 / 0.72 / 0.99 / 0.98 |
| Grad x Input | 5/5 / 0.50 / 0.93 / 0.97 | 5/5 / 0.61 / 0.97 / 0.97 |
| IG, data baseline | 5/5 / 0.61 / 0.96 / 0.98 | 5/5 / 0.83 / 0.98 / 0.98 |
| IntegratedGradients | 5/5 / 0.61 / 0.94 / 0.96 | 5/5 / 0.67 / 0.95 / 0.96 |
| KernelSHAP | 5/5 / 0.22 / 0.97 / 0.98 | 5/5 / 0.39 / 0.99 / 0.98 |
| LIME | 3/5 / 0.50 / 0.91 / 0.93 | 5/5 / 0.39 / 0.95 / 0.93 |
| Occlusion (zero field) | 5/5 / 0.67 / 0.97 / 0.99 | 5/5 / 0.67 / 0.97 / 0.99 |
| Oracle (effect-proportional) | 5/5 / 1.00 / 1.00 / 1.00 | 5/5 / 1.00 / 1.00 / 1.00 |
| Saliency | 5/5 / 0.50 / 0.91 / 0.90 | 5/5 / 0.61 / 0.97 / 0.90 |
| SmoothGrad | 4/5 / 0.56 / 0.91 / 0.90 | 5/5 / 0.61 / 0.97 / 0.90 |

length explainer AUROC (none): 0.80; reference reused from round 4 in 0.00 of runs

## References (CNN, masked): FC / AUROC; gap = Saliency - IG, data baseline (AUROC)

- mean, accuracy: used 5.0, chance 0.56, saliency 0.37/0.78, IG-data 0.19/0.87, gap -0.09
- mean, matched: used 7.4, chance 0.35, saliency 0.22/0.61, IG-data 0.07/0.92, gap -0.31
- mean, matched, equal count: used 5.0, chance 0.56, saliency 0.37/0.75, IG-data 0.20/0.87, gap -0.12
- sum, accuracy: used 5.0, chance 0.56, saliency 0.33/0.93, IG-data 0.23/0.95, gap -0.01
- sum, matched: used 7.4, chance 0.35, saliency 0.11/0.95, IG-data 0.05/0.99, gap -0.03
- sum, matched, equal count: used 5.0, chance 0.56, saliency 0.32/0.97, IG-data 0.22/0.98, gap -0.02

## RF (masked): FC / chance / AUROC / recall

- Impurity (global): 0.00 / 0.13 / 0.97 / 0.68
- KernelSHAP: 0.00 / 0.13 / 0.98 / 0.63
- LIME: 0.00 / 0.13 / 0.95 / 0.51
- Oracle (effect-proportional): 0.00 / 0.13 / 1.00 / 0.67
- TreeSHAP interventional: 0.00 / 0.13 / 0.99 / 0.63
- TreeSHAP path-dependent: 0.00 / 0.13 / 0.99 / 0.67

## XGB (masked): FC / chance / AUROC / recall

- Gain (global): 0.10 / 0.40 / 0.75 / 0.53
- KernelSHAP: 0.02 / 0.40 / 0.94 / 0.65
- LIME: 0.09 / 0.40 / 0.85 / 0.63
- Oracle (effect-proportional): 0.00 / 0.40 / 1.00 / 0.64
- TreeSHAP interventional: 0.02 / 0.40 / 0.97 / 0.70
- TreeSHAP path-dependent: 0.02 / 0.40 / 0.97 / 0.74

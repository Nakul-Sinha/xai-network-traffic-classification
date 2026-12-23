# Audit summary: explainers vs interventional ground truth N(F)

Planted artifacts ip.ttl + tcp.window (effective corr 0.5+0.5p); genuine weak signal payload length. Null-intervention control field: tcp.sport (should have N~0).

## ByteCNN

### Ground truth
| p | test acc | N(ttl) | N(win) | N(payload) | N(null=sport) | R(M) |
|---|---|---|---|---|---|---|
| 1.0 | 0.9862 | 0.0025 | 0.4838 | -0.005 | -0.0013 | 1 |

### Explainer audit (rho / false-confidence / blind-spot)
**DeepSHAP**
| p | rho | precision@2 | false-confidence | blind-spot |
|---|---|---|---|---|
| 1.0 | 0.445 | 0.5 | 0.0 | 0.0 |

**IntegratedGradients**
| p | rho | precision@2 | false-confidence | blind-spot |
|---|---|---|---|---|
| 1.0 | 0.226 | 0.5 | 0.0 | 0.0 |

**Occlusion**
| p | rho | precision@2 | false-confidence | blind-spot |
|---|---|---|---|---|
| 1.0 | 0.715 | 0.5 | 0.0 | 0.0 |

**Saliency**
| p | rho | precision@2 | false-confidence | blind-spot |
|---|---|---|---|---|
| 1.0 | 0.091 | 0.5 | 0.667 | 0.0 |

## RFFlow

### Ground truth
| p | test acc | N(ttl) | N(win) | N(payload) | N(null=sport) | R(M) |
|---|---|---|---|---|---|---|
| 1.0 | 1.0 | 0.0 | 0.5212 | 0.0 | 0.0 | 1 |

### Explainer audit (rho / false-confidence / blind-spot)
**Impurity**
| p | rho | precision@2 | false-confidence | blind-spot |
|---|---|---|---|---|
| 1.0 | 0.522 | 0.5 | 0.5 | 0.0 |

**TreeSHAP**
| p | rho | precision@2 | false-confidence | blind-spot |
|---|---|---|---|---|
| 1.0 | 0.522 | 0.5 | 0.5 | 0.0 |


"""
Explainers and audit metrics, version 2.

Changes from explainers.py:
  - every method explains the PREDICTED class of each packet (v1 explained the class-1 logit for all);
  - per-packet (local) attributions are kept, not only the global mean;
  - TreeSHAP is run with both value functions, tree_path_dependent (v1) and interventional;
  - the audit scores attributions against the version-2 field labels (necessary / redundant / unused)
    and adds threshold-free metrics.
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np
import torch
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

from benchmark import models as M
from benchmark.explainers import BYTE_FIELD_OFFSETS, RF_TO_FIELD


def _fields_per_sample(byte_attr, fields):
    """(n, WIN) byte attributions -> (n, len(fields)) mean |attr| per field."""
    a = np.abs(byte_attr)
    return np.stack([a[:, [b for b in BYTE_FIELD_OFFSETS[f] if b < a.shape[1]]].mean(1)
                     for f in fields], axis=1)


def _pred(m, x):
    with torch.no_grad():
        return m(x).argmax(1)


def cnn_saliency_local(m, X):
    x = torch.tensor(X, dtype=torch.float32, device=M.DEVICE, requires_grad=True)
    c = _pred(m, x)
    out = m(x).gather(1, c[:, None]).sum()
    return torch.autograd.grad(out, x)[0].detach().cpu().numpy()


def cnn_ig_local(m, X, steps=32):
    x = torch.tensor(X, dtype=torch.float32, device=M.DEVICE)
    c = _pred(m, x)
    base = torch.zeros_like(x)
    total = torch.zeros_like(x)
    for a in np.linspace(0, 1, steps):
        xi = (base + a * (x - base)).clone().detach().requires_grad_(True)
        out = m(xi).gather(1, c[:, None]).sum()
        total += torch.autograd.grad(out, xi)[0] / steps
    return ((x - base) * total).detach().cpu().numpy()


def cnn_deepshap_local(m, X, Xbg, n=200):
    import shap
    xt = torch.tensor(X[:n], dtype=torch.float32, device=M.DEVICE)
    c = _pred(m, xt).cpu().numpy()
    e = shap.DeepExplainer(m, torch.tensor(Xbg[:100], dtype=torch.float32, device=M.DEVICE))
    sv = np.array(e.shap_values(xt, check_additivity=False))
    C = int(m(xt[:1]).shape[1])
    if sv.ndim == 3 and sv.shape[-1] == C:          # (n, WIN, C)
        return sv[np.arange(len(c)), :, c]
    if sv.ndim == 3 and sv.shape[0] == C:           # (C, n, WIN)
        return sv[c, np.arange(len(c)), :]
    return sv


def rf_treeshap_local(rf, F, mode="tree_path_dependent", bg=None, n=400):
    import shap
    if mode == "interventional":
        e = shap.TreeExplainer(rf, data=bg[:100], feature_perturbation="interventional")
    else:
        e = shap.TreeExplainer(rf, feature_perturbation="tree_path_dependent")
    Fx = F[:n]
    c = rf.predict(Fx).astype(int)
    sv = np.array(e.shap_values(Fx, check_additivity=False))
    C = len(rf.classes_)
    if sv.ndim == 3 and sv.shape[-1] == C:
        sv = sv[np.arange(len(c)), :, c]
    elif sv.ndim == 3:
        sv = sv[c, np.arange(len(c)), :]
    return sv  # (n, n_features) in RF_FEATURES order


def rf_features_to_fields(sv, fields):
    names = list(M.RF_FEATURES)
    out = np.zeros((sv.shape[0], len(fields)))
    for i, nm in enumerate(names):
        f = RF_TO_FIELD.get(nm, nm)
        if f in fields:
            out[:, fields.index(f)] += np.abs(sv[:, i])
    return out


def audit_v3(field_attr, gt, named_frac=0.2, labels=None):
    """Round-3 audit, scored only on the candidate fields: visible to the model and changed by the
    intervention (gt["candidates"]). Reports false confidence beside recall, its chance level,
    precision at k (k = number of used candidates) and threshold-free AUROC.

    chance : false confidence of a method that names candidates at random (share of unused candidates)
    """
    fields = gt["fields"]
    cand = [f for f in fields if f in set(gt.get("candidates", fields))]
    ci = [fields.index(f) for f in cand]
    labs = labels or gt["labels"]
    A = np.atleast_2d(field_attr)
    g = A.mean(0)[ci]
    lab = np.array([labs[f] for f in cand])
    used = lab != "unused"
    nec = lab == "necessary"
    exc = np.array([gt["summary"][f].get("excess", gt["summary"][f]["Nout"]) for f in cand])
    smax = g.max() if g.max() > 0 else 1.0
    named = g >= named_frac * smax
    k = int(used.sum())
    top = np.argsort(-g)[:max(k, 1)]
    res = {
        "named": [f for f, m in zip(cand, named) if m], "n_named": int(named.sum()),
        "n_cand": len(cand), "n_used": k,
        "fc": float((named & ~used).sum() / max(named.sum(), 1)),
        "fc_strict": float((named & ~nec).sum() / max(named.sum(), 1)),
        "recall": float((named & used).sum() / k) if k else float("nan"),
        "chance": float((~used).sum() / max(len(cand), 1)),
        "prec_at_k": float(used[top].mean()) if k else float("nan"),
        "auroc": float(roc_auc_score(used, g)) if 0 < k < len(cand) else float("nan"),
        "mass_unused": float(g[~used].sum() / g.sum()) if g.sum() > 0 else float("nan"),
        "rho_excess": float(spearmanr(g, exc).statistic) if g.std() > 0 and exc.std() > 0 else float("nan"),
    }
    res["f1"] = (float(2 * (1 - res["fc"]) * res["recall"] / ((1 - res["fc"]) + res["recall"]))
                 if k and named.sum() and ((1 - res["fc"]) + res["recall"]) > 0 else float("nan"))
    return res


def audit_v2(field_attr, gt, named_frac=0.2):
    """Audit one explainer. field_attr: (n, k) per-packet field attributions, or (k,) global.

    gt: the dict from groundtruth_v2.ground_truth_v2 (fields, summary, labels, local_dp).
    """
    fields = gt["fields"]
    A = np.atleast_2d(field_attr)
    g = A.mean(0)
    labels = np.array([gt["labels"][f] for f in fields])
    used = labels != "unused"
    nout = np.array([gt["summary"][f]["Nout"] for f in fields])
    nacc = np.array([gt["summary"][f]["Nacc"] for f in fields])
    smax = g.max() if g.max() > 0 else 1.0
    named = g >= named_frac * smax
    res = {
        "named": [f for f, k in zip(fields, named) if k],
        # v1 definition (accuracy necessity <= 0.05), recomputed on the averaged draws
        "fc_v1_acc": float((named & (nacc <= 0.05)).sum() / max(named.sum(), 1)),
        # v2: a named field counts as false only if it is unused (not necessary, not redundant)
        "fc_v2_unused": float((named & ~used).sum() / max(named.sum(), 1)),
        # v2 strict: named but not individually necessary at the output level
        "fc_v2_not_necessary": float((named & (labels != "necessary")).sum() / max(named.sum(), 1)),
        "mass_on_unused": float(g[~used].sum() / g.sum()) if g.sum() > 0 else float("nan"),
        "auroc_used_vs_unused": float(roc_auc_score(used, g)) if 0 < used.sum() < len(used) else float("nan"),
        "rho_Nout": float(spearmanr(g, nout).statistic) if g.std() > 0 else float("nan"),
        "blind_spot_v2": float(sum(1 for f, l in zip(fields, labels) if l == "necessary"
                                   and f not in [fields[i] for i in np.argsort(-g)[:max(1, (labels == "necessary").sum())]])
                               / max((labels == "necessary").sum(), 1)),
    }
    if field_attr.ndim == 2:
        D = gt["local_dp"][: A.shape[0]]
        rhos, hits = [], []
        for a_i, d_i in zip(A, D):
            if a_i.std() > 0 and d_i.std() > 0:
                rhos.append(spearmanr(a_i, d_i).statistic)
                hits.append(int(np.argmax(a_i) == np.argmax(d_i)))
        res["local_rho_mean"] = float(np.nanmean(rhos)) if rhos else float("nan")
        res["local_top1_agree"] = float(np.mean(hits)) if hits else float("nan")
    return res

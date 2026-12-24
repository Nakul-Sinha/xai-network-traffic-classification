"""
Additional explainers for the version-2 audit (robustness of the explainer set).

Gradient variants on byte models (explain the predicted class, per packet):
  Grad x Input        gradient times input
  SmoothGrad          mean gradient over noisy copies (Smilkov et al., 2017)
  IG, data baseline   Integrated Gradients averaged over baselines drawn from training packets
                      (expected gradients, Erion et al., 2021), instead of the all-zero baseline

Perturbation explainers, used as practitioners use the libraries:
  KernelSHAP          shap.KernelExplainer, k-means background of 10 training inputs, nsamples="auto"
  LIME                lime_tabular; continuous bytes for byte models (discretize_continuous=False),
                      library defaults (quartile discretisation) for parsed tree features

Every function returns per-sample attributions of shape (n, n_inputs) for the predicted class; the
caller aggregates them to fields with the same map as every other explainer.
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np
import torch


def _dev(m):
    return next(m.parameters()).device


def _logit_grad(m, x, c):
    x = x.clone().detach().requires_grad_(True)
    out = m(x).gather(1, c[:, None]).sum()
    return torch.autograd.grad(out, x)[0]


def _pred(m, X):
    with torch.no_grad():
        return m(X).argmax(1)


def cnn_grad_x_input(m, X):
    x = torch.tensor(X, dtype=torch.float32, device=_dev(m))
    c = _pred(m, x)
    return (_logit_grad(m, x, c) * x).detach().cpu().numpy()


def cnn_smoothgrad(m, X, n=25, sigma=0.15, seed=0):
    g = torch.Generator(device="cpu").manual_seed(seed)
    x = torch.tensor(X, dtype=torch.float32, device=_dev(m))
    c = _pred(m, x)
    tot = torch.zeros_like(x)
    for _ in range(n):
        noise = (torch.randn(x.shape, generator=g) * sigma).to(x.device)
        tot += _logit_grad(m, x + noise, c) / n
    return tot.detach().cpu().numpy()


def cnn_ig_data_baseline(m, X, Xbg, k=32, seed=0):
    """Expected gradients: E_{x'~bg, a~U(0,1)} (x - x') * grad f(x' + a (x - x'))."""
    rng = np.random.default_rng(seed)
    x = torch.tensor(X, dtype=torch.float32, device=_dev(m))
    c = _pred(m, x)
    tot = torch.zeros_like(x)
    for _ in range(k):
        b = torch.tensor(Xbg[rng.integers(0, len(Xbg), len(X))], dtype=torch.float32, device=x.device)
        a = torch.tensor(rng.random((len(X), 1)), dtype=torch.float32, device=x.device)
        tot += (x - b) * _logit_grad(m, b + a * (x - b), c) / k
    return tot.detach().cpu().numpy()


def _proba_torch(m):
    def f(Z):
        out = []
        with torch.no_grad():
            for i in range(0, len(Z), 8192):
                zb = torch.tensor(np.asarray(Z[i:i + 8192]), dtype=torch.float32, device=_dev(m))
                out.append(torch.softmax(m(zb), 1).cpu().numpy())
        return np.concatenate(out, 0).astype(np.float64)
    return f


def _pick_class(sv, c):
    """KernelExplainer output -> (n, d) values of each sample's predicted class."""
    if isinstance(sv, list):
        sv = np.stack(sv, -1)
    sv = np.asarray(sv)
    if sv.ndim == 2:
        return sv
    return sv[np.arange(len(c)), :, c]


def kernelshap(predict_proba, X, Xbg, n_explain=100, bg_k=10, seed=0, nsamples="auto"):
    import shap
    rng = np.random.default_rng(seed)
    Xe = np.asarray(X[:n_explain], dtype=np.float64)
    pool = np.asarray(Xbg, dtype=np.float64)
    pool = pool[rng.choice(len(pool), min(500, len(pool)), replace=False)]
    bg = shap.kmeans(pool, bg_k)
    c = predict_proba(Xe).argmax(1)
    e = shap.KernelExplainer(predict_proba, bg)
    # l1_reg=False: no feature selection (the library default keeps at most 10 inputs)
    sv = e.shap_values(Xe, nsamples=nsamples, silent=True, l1_reg=False)
    return _pick_class(sv, c)


def lime(predict_proba, X, Xtr, n_explain=100, num_samples=1000, discretize=False, seed=0):
    from lime import lime_tabular
    Xe = np.asarray(X[:n_explain], dtype=np.float64)
    Xtr = np.asarray(Xtr, dtype=np.float64)
    d = Xe.shape[1]
    C = predict_proba(Xe[:1]).shape[1]
    expl = lime_tabular.LimeTabularExplainer(Xtr, feature_names=[f"f{i}" for i in range(d)],
                                             class_names=[str(i) for i in range(C)],
                                             discretize_continuous=discretize, mode="classification",
                                             random_state=seed)
    # Inputs that never vary in the training data (e.g. masked address bytes) get scale 1 from
    # LIME's scaler and would receive large noise; hold them at their constant value instead.
    const = np.where(Xtr.std(0) == 0)[0]
    if len(const):
        base_f, cval = predict_proba, Xtr[0, const].copy()

        def predict_proba(Z, _f=base_f):
            Z = np.array(Z, dtype=np.float64, copy=True)
            Z[:, const] = cval
            return _f(Z)
    c = predict_proba(Xe).argmax(1)
    out = np.zeros((len(Xe), d))
    for i, x in enumerate(Xe):
        e = expl.explain_instance(x, predict_proba, labels=(int(c[i]),), num_features=d,
                                  num_samples=num_samples)
        for j, w in e.as_map()[int(c[i])]:
            out[i, j] = w
    return out


def cnn_extras(m, X, Xbg, n_perturb=100, seed=0):
    """All extra byte-model explainers; perturbation methods on the first n_perturb samples."""
    f = _proba_torch(m)
    out = {
        "Grad x Input": cnn_grad_x_input(m, X),
        "SmoothGrad": cnn_smoothgrad(m, X, seed=seed),
        "IG, data baseline": cnn_ig_data_baseline(m, X, Xbg, seed=seed),
    }
    errs = {}
    try:
        out["KernelSHAP"] = kernelshap(f, X, Xbg, n_explain=n_perturb, seed=seed)
    except Exception as ex:
        errs["KernelSHAP"] = str(ex)[:200]
    try:
        out["LIME"] = lime(f, X, Xbg, n_explain=n_perturb, discretize=False, seed=seed)
    except Exception as ex:
        errs["LIME"] = str(ex)[:200]
    return out, errs


def tree_extras(mdl, F, Ftr, n_perturb=100, seed=0):
    f = lambda Z: mdl.predict_proba(np.asarray(Z)).astype(np.float64)
    out, errs = {}, {}
    try:
        out["KernelSHAP"] = kernelshap(f, F, Ftr, n_explain=n_perturb, seed=seed)
    except Exception as ex:
        errs["KernelSHAP"] = str(ex)[:200]
    try:
        out["LIME"] = lime(f, F, Ftr, n_explain=n_perturb, num_samples=5000, discretize=True, seed=seed)
    except Exception as ex:
        errs["LIME"] = str(ex)[:200]
    return out, errs

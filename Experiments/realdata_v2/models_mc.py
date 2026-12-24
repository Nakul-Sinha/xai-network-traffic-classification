"""
Models for the real-packet study: the version-1 ByteCNN architecture with any number of classes,
trained with mini-batches (version 1 trained full-batch for 40 steps, which is too little for
multi-class tasks), plus the RandomForest and an XGBoost model on parsed header fields.
"""
import numpy as np
import torch
import torch.nn as nn

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


class ByteCNN(nn.Module):
    def __init__(self, n_classes):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv1d(1, 32, 3, padding=1), nn.ReLU(), nn.MaxPool1d(2),
            nn.Conv1d(32, 64, 3, padding=1), nn.ReLU(), nn.AdaptiveMaxPool1d(8),
            nn.Flatten(), nn.Linear(64 * 8, 64), nn.ReLU(), nn.Linear(64, n_classes))

    def forward(self, x):
        if x.dim() == 2:
            x = x.unsqueeze(1)
        return self.net(x)


class ByteMLP(nn.Module):
    """Round 6: a second byte-level architecture with no convolution (no locality, no weight sharing):
    the 80-byte window feeds two fully connected layers. Selected with BYTE_ARCH=mlp."""
    def __init__(self, n_classes, n_in=80):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(n_in, 256), nn.ReLU(), nn.Linear(256, 128), nn.ReLU(),
                                 nn.Linear(128, n_classes))

    def forward(self, x):
        return self.net(x.reshape(len(x), -1))


def byte_model(n_classes, n_in=80):
    import os
    return ByteMLP(n_classes, n_in) if os.environ.get("BYTE_ARCH", "cnn") == "mlp" else ByteCNN(n_classes)


def train_cnn(X, y, n_classes, epochs=20, batch=256, lr=1e-3, seed=0):
    torch.manual_seed(seed)
    g = torch.Generator().manual_seed(seed)
    m = ByteCNN(n_classes).to(DEVICE)
    opt = torch.optim.Adam(m.parameters(), lr=lr)
    lf = nn.CrossEntropyLoss()
    Xt = torch.tensor(X, dtype=torch.float32)
    yt = torch.tensor(y, dtype=torch.long)
    m.train()
    for _ in range(epochs):
        perm = torch.randperm(len(Xt), generator=g)
        for i in range(0, len(Xt), batch):
            b = perm[i:i + batch]
            opt.zero_grad()
            loss = lf(m(Xt[b].to(DEVICE)), yt[b].to(DEVICE))
            loss.backward()
            opt.step()
    m.eval()
    return m


def train_cnn_es(X, y, groups, n_classes, seed=0, val_frac=0.15, max_epochs=200, patience=10, min_epochs=5,
                 batch=256, lr=1e-3):
    """Round 4: train until the loss on held-out training flows stops improving.
    A share `val_frac` of each class's training packets is held out as whole flows (so validation packets
    never share a flow with training packets); after every epoch the mean validation cross-entropy is
    computed; training stops `patience` epochs after the last improvement (at most `max_epochs`) and the
    weights with the lowest validation loss are restored. Returns (model, info)."""
    import copy
    rng = np.random.default_rng(seed + 7919)
    y = np.asarray(y); groups = np.asarray(groups)
    val = np.zeros(len(y), bool)
    for c in np.unique(y):
        idx = np.where(y == c)[0]
        flows = np.unique(groups[idx]); rng.shuffle(flows)
        target, got = val_frac * len(idx), 0
        for fl in flows[:-1]:  # keep at least one flow of each class for training
            if got >= target:
                break
            sel = idx[groups[idx] == fl]
            val[sel] = True; got += len(sel)
    tri, vai = np.where(~val)[0], np.where(val)[0]
    torch.manual_seed(seed)
    g = torch.Generator().manual_seed(seed)
    m = byte_model(n_classes, X.shape[1]).to(DEVICE)
    opt = torch.optim.Adam(m.parameters(), lr=lr)
    lf = nn.CrossEntropyLoss()
    Xt = torch.tensor(X[tri], dtype=torch.float32); yt = torch.tensor(y[tri], dtype=torch.long)
    Xv = torch.tensor(X[vai], dtype=torch.float32); yv = torch.tensor(y[vai], dtype=torch.long)
    best, best_ep, best_state, curve, bad = float("inf"), 0, None, [], 0
    for ep in range(1, max_epochs + 1):
        m.train()
        perm = torch.randperm(len(Xt), generator=g)
        for i in range(0, len(Xt), batch):
            b = perm[i:i + batch]
            opt.zero_grad()
            loss = lf(m(Xt[b].to(DEVICE)), yt[b].to(DEVICE))
            loss.backward()
            opt.step()
        m.eval()
        with torch.no_grad():
            vl, va, n = 0.0, 0.0, 0
            for i in range(0, len(Xv), 4096):
                o = m(Xv[i:i + 4096].to(DEVICE)); t = yv[i:i + 4096].to(DEVICE)
                vl += float(nn.functional.cross_entropy(o, t, reduction="sum")); va += float((o.argmax(1) == t).sum()); n += len(t)
        vl, va = vl / max(n, 1), va / max(n, 1)
        curve.append((ep, round(vl, 5), round(va, 5)))
        if vl < best - 1e-4:
            best, best_ep, best_state, bad = vl, ep, copy.deepcopy(m.state_dict()), 0
        else:
            bad += 1
            if ep >= min_epochs and bad >= patience:
                break
    m.load_state_dict(best_state)
    m.eval()
    info = {"arch": type(m).__name__, "rule": f"val loss on {val_frac:.0%} of training packets held out by flow; patience {patience}; max {max_epochs}",
            "best_epoch": best_ep, "epochs_run": curve[-1][0], "best_val_loss": best, "n_train_fit": int(len(tri)),
            "n_val": int(len(vai)), "val_flows": int(len(np.unique(groups[vai]))), "curve": curve}
    return m, info


def cnn_proba(m, X, batch=4096):
    out = []
    with torch.no_grad():
        for i in range(0, len(X), batch):
            x = torch.tensor(X[i:i + batch], dtype=torch.float32, device=DEVICE)
            out.append(torch.softmax(m(x), 1).cpu().numpy())
    return np.concatenate(out)


def train_rf(F, y, seed=0):
    from sklearn.ensemble import RandomForestClassifier
    m = RandomForestClassifier(n_estimators=200, max_depth=12, random_state=seed, n_jobs=1)
    m.fit(F, y)
    return m


def train_xgb(F, y, n_classes, seed=0):
    import xgboost as xgb
    m = xgb.XGBClassifier(n_estimators=200, max_depth=6, learning_rate=0.1, subsample=0.9,
                          random_state=seed, n_jobs=1, tree_method="hist",
                          objective="multi:softprob" if n_classes > 2 else "binary:logistic")
    m.fit(F, y)
    return m

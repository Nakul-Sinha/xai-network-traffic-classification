"""
Model zoo for the synthetic benchmark: two families whose input representations differ,
so the paper's "attribution granularity depends on representation" point is exercised.

  ByteCNN  : 1D-CNN over the raw packet-byte window (byte-level attribution).
  RFFlow   : RandomForest over named per-packet features (field-level attribution),
             the synthetic analogue of a CICFlowMeter feature vector.

Feature extraction for RFFlow reads the SAME packets, so interventions defined at the
packet layer (PacketDO) map onto both representations consistently.
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np
import torch, torch.nn as nn
from scapy.all import IP, TCP, Raw

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# Named features for the RF (field-level). Order fixed -> attribution index maps to field.
RF_FEATURES = ["ip.ttl", "ip.id", "ip.src_b3", "ip.dst_b3", "tcp.sport", "tcp.dport",
               "tcp.window", "tcp.seq_hi", "tcp.flags", "payload_len"]


def packet_to_features(pkt):
    ip = pkt[IP]
    tcp = pkt[TCP] if TCP in pkt else None
    pl = len(bytes(pkt[Raw].load)) if Raw in pkt else 0
    src_b3 = int(ip.src.split(".")[3])
    dst_b3 = int(ip.dst.split(".")[3])
    return np.array([
        ip.ttl, ip.id, src_b3, dst_b3,
        tcp.sport if tcp else 0, tcp.dport if tcp else 0,
        tcp.window if tcp else 0, (tcp.seq >> 24) if tcp else 0,
        int(tcp.flags) if tcp else 0, pl,
    ], dtype=np.float32)


class ByteCNN(nn.Module):
    def __init__(self, win, n_classes=2):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv1d(1, 32, 3, padding=1), nn.ReLU(), nn.MaxPool1d(2),
            nn.Conv1d(32, 64, 3, padding=1), nn.ReLU(), nn.AdaptiveMaxPool1d(8),
            nn.Flatten(), nn.Linear(64 * 8, 64), nn.ReLU(), nn.Linear(64, n_classes))

    def forward(self, x):
        if x.dim() == 2:
            x = x.unsqueeze(1)  # (B, 1, WIN)
        return self.net(x)


def train_cnn(X, y, epochs=40, seed=0):
    torch.manual_seed(seed)
    m = ByteCNN(X.shape[1], n_classes=max(2, int(np.max(y)) + 1)).to(DEVICE)
    opt = torch.optim.Adam(m.parameters(), lr=1e-3)
    lf = nn.CrossEntropyLoss()
    Xt = torch.tensor(X, dtype=torch.float32).to(DEVICE)
    yt = torch.tensor(y, dtype=torch.long).to(DEVICE)
    m.train()
    for _ in range(epochs):
        opt.zero_grad(); loss = lf(m(Xt), yt); loss.backward(); opt.step()
    m.eval()
    return m


def train_cnn_converge(X, y, seed=0, val_frac=0.15, max_steps=3000, patience=100, eval_every=10, lr=1e-3):
    """Full-batch Adam until the validation loss stops improving (round 3 stopping rule).

    A class-stratified `val_frac` of the training set is held out; training stops when the validation
    loss has not improved by more than 1e-4 for `patience` steps (checked every `eval_every` steps) or
    after `max_steps`, and the weights with the lowest validation loss are restored.
    Returns (model, info) with the chosen step, the step at which training stopped and the losses.
    """
    import copy
    rng = np.random.default_rng(seed)
    y = np.asarray(y)
    va = np.concatenate([rng.permutation(np.where(y == c)[0])[:max(1, int(val_frac * (y == c).sum()))]
                         for c in np.unique(y)])
    trm = np.ones(len(y), bool); trm[va] = False
    torch.manual_seed(seed)
    m = ByteCNN(X.shape[1], n_classes=max(2, int(np.max(y)) + 1)).to(DEVICE)
    opt = torch.optim.Adam(m.parameters(), lr=lr)
    lf = nn.CrossEntropyLoss()
    Xt = torch.tensor(X[trm], dtype=torch.float32).to(DEVICE); yt = torch.tensor(y[trm], dtype=torch.long).to(DEVICE)
    Xv = torch.tensor(X[va], dtype=torch.float32).to(DEVICE); yv = torch.tensor(y[va], dtype=torch.long).to(DEVICE)
    best, best_step, best_state, step = float("inf"), 0, None, 0
    while step < max_steps:
        m.train(); opt.zero_grad(); lf(m(Xt), yt).backward(); opt.step(); step += 1
        if step % eval_every == 0:
            m.eval()
            with torch.no_grad():
                vl = float(lf(m(Xv), yv))
            if vl < best - 1e-4:
                best, best_step, best_state = vl, step, copy.deepcopy(m.state_dict())
            elif step - best_step >= patience:
                break
    if best_state is not None:
        m.load_state_dict(best_state)
    m.eval()
    with torch.no_grad():
        vacc = float((m(Xv).argmax(1) == yv).float().mean())
    return m, {"best_step": best_step, "stopped_at": step, "val_loss": best, "val_acc": vacc}


def cnn_acc(m, X, y):
    with torch.no_grad():
        Xt = torch.tensor(X, dtype=torch.float32).to(DEVICE)
        pred = m(Xt).argmax(1).cpu().numpy()
    return float((pred == y).mean())


def cnn_predict(m, X):
    with torch.no_grad():
        Xt = torch.tensor(X, dtype=torch.float32).to(DEVICE)
        return m(Xt).argmax(1).cpu().numpy()


def train_rf(F, y, seed=0):
    from sklearn.ensemble import RandomForestClassifier
    m = RandomForestClassifier(n_estimators=200, max_depth=12, random_state=seed, n_jobs=-1)
    m.fit(F, y)
    return m


def rf_acc(m, F, y):
    return float((m.predict(F) == y).mean())

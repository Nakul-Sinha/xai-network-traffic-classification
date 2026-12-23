"""
YaTC traffic transformer (Zhao et al., AAAI 2023), re-implemented without the timm 0.3.2 dependency so
the released pre-trained encoder (MAE) loads into a current PyTorch and attention weights can be read.

Architecture as in models_YaTC.TrafficTransformer of github.com/NSSL-SJTU/YaTC:
  input  : 40x40 MFR matrix = 5 packets x (80 header bytes + 240 payload bytes), scaled to [-1, 1]
  packet : each 8x40 packet block -> 2x2 patches (4 x 20 = 80 tokens) + CLS, packet position
           embeddings, the 4 shared transformer blocks, then the 4 patch rows are averaged (20 tokens)
  flow   : the 5 x 21 packet tokens pass through the same 4 blocks; the five packet CLS tokens are
           averaged, normalised and classified
Parameter names match the released checkpoint (cls_token, pos_embed, patch_embed.proj, blocks.*).
"""
import argparse
import torch
import torch.nn as nn


class DropPath(nn.Module):
    def __init__(self, p=0.0):
        super().__init__()
        self.p = p

    def forward(self, x):
        if self.p == 0.0 or not self.training:
            return x
        keep = 1 - self.p
        mask = x.new_empty((x.shape[0],) + (1,) * (x.ndim - 1)).bernoulli_(keep)
        return x * mask / keep


class Attention(nn.Module):
    def __init__(self, dim, heads):
        super().__init__()
        self.heads, self.scale = heads, (dim // heads) ** -0.5
        self.qkv = nn.Linear(dim, dim * 3, bias=True)
        self.proj = nn.Linear(dim, dim)
        self.last = None  # attention weights of the last call when keep=True

    def forward(self, x, keep=False):
        B, N, C = x.shape
        qkv = self.qkv(x).reshape(B, N, 3, self.heads, C // self.heads).permute(2, 0, 3, 1, 4)
        q, k, v = qkv[0], qkv[1], qkv[2]
        a = ((q @ k.transpose(-2, -1)) * self.scale).softmax(-1)
        if keep:
            self.last = a
        return self.proj((a @ v).transpose(1, 2).reshape(B, N, C))


class Mlp(nn.Module):
    def __init__(self, dim, hidden):
        super().__init__()
        self.fc1, self.act, self.fc2 = nn.Linear(dim, hidden), nn.GELU(), nn.Linear(hidden, dim)

    def forward(self, x):
        return self.fc2(self.act(self.fc1(x)))


class Block(nn.Module):
    def __init__(self, dim, heads, mlp_ratio=4.0, drop_path=0.0):
        super().__init__()
        self.norm1 = nn.LayerNorm(dim, eps=1e-6)
        self.attn = Attention(dim, heads)
        self.drop_path = DropPath(drop_path)
        self.norm2 = nn.LayerNorm(dim, eps=1e-6)
        self.mlp = Mlp(dim, int(dim * mlp_ratio))

    def forward(self, x, keep=False):
        x = x + self.drop_path(self.attn(self.norm1(x), keep))
        return x + self.drop_path(self.mlp(self.norm2(x)))


class PatchEmbed(nn.Module):
    def __init__(self, dim=192):
        super().__init__()
        self.proj = nn.Conv2d(1, dim, kernel_size=2, stride=2)

    def forward(self, x):
        return self.proj(x).flatten(2).transpose(1, 2)


class YaTC(nn.Module):
    def __init__(self, n_classes, dim=192, depth=4, heads=16, drop_path=0.1):
        super().__init__()
        self.patch_embed = PatchEmbed(dim)
        self.cls_token = nn.Parameter(torch.zeros(1, 1, dim))
        self.pos_embed = nn.Parameter(torch.zeros(1, 401, dim))
        dpr = [x.item() for x in torch.linspace(0, drop_path, depth)]
        self.blocks = nn.ModuleList([Block(dim, heads, 4.0, dpr[i]) for i in range(depth)])
        self.fc_norm = nn.LayerNorm(dim, eps=1e-6)
        self.head = nn.Linear(dim, n_classes)
        nn.init.trunc_normal_(self.head.weight, std=2e-5)
        nn.init.zeros_(self.head.bias)
        self.packet_attn = None  # (B, 5, heads, 80) CLS->patch attention of the last packet-stage block

    def _packet(self, x, i, keep):
        B = x.shape[0]
        x = self.patch_embed(x)                                     # (B, 80, dim)
        pos = torch.cat((self.pos_embed[:, :1], self.pos_embed[:, i * 80 + 1:i * 80 + 81]), 1)
        x = torch.cat((self.cls_token.expand(B, -1, -1), x), 1) + pos
        for j, blk in enumerate(self.blocks):
            x = blk(x, keep and j == len(self.blocks) - 1)
        cls, x = x[:, :1], x[:, 1:]
        x = x.reshape(B, 4, 20, -1).mean(1)                         # average the 4 patch rows
        return torch.cat((cls, x), 1)

    def forward(self, x, keep_attention=False):
        B = x.shape[0]
        x = x.reshape(B, 1, 5, -1)
        toks, att = [], []
        for i in range(5):
            toks.append(self._packet(x[:, :, i, :].reshape(B, 1, -1, 40), i, keep_attention))
            if keep_attention:
                att.append(self.blocks[-1].attn.last[:, :, 0, 1:])   # (B, heads, 80)
        if keep_attention:
            self.packet_attn = torch.stack(att, 1)
        x = torch.cat(toks, 1)
        for blk in self.blocks:
            x = blk(x)
        x = x.reshape(B, 5, 21, -1)[:, :, 0, :].mean(1)
        return self.head(self.fc_norm(x))


def load_pretrained(model, path):
    """Load the released MAE encoder weights; returns (missing, unexpected) key lists."""
    try:
        ck = torch.load(path, map_location="cpu", weights_only=True)
    except Exception:
        torch.serialization.add_safe_globals([argparse.Namespace])
        ck = torch.load(path, map_location="cpu", weights_only=True)
    sd = ck.get("model", ck)
    own = model.state_dict()
    sd = {k: v for k, v in sd.items() if k in own and v.shape == own[k].shape}
    res = model.load_state_dict(sd, strict=False)
    return list(res.missing_keys), sorted(set(ck.get("model", ck)) - set(sd))


def param_groups(model, wd=0.05, layer_decay=0.75):
    """Layer-wise learning-rate decay as in the YaTC/MAE fine-tuning recipe."""
    n_layers = len(model.blocks) + 1
    groups = {}
    for n, p in model.named_parameters():
        if not p.requires_grad:
            continue
        if n.startswith(("cls_token", "pos_embed", "patch_embed")):
            lid = 0
        elif n.startswith("blocks."):
            lid = int(n.split(".")[1]) + 1
        else:
            lid = n_layers
        no_wd = p.ndim == 1 or n in ("cls_token", "pos_embed")
        key = (lid, no_wd)
        g = groups.setdefault(key, {"params": [], "weight_decay": 0.0 if no_wd else wd,
                                    "lr_scale": layer_decay ** (n_layers - lid)})
        g["params"].append(p)
    return list(groups.values())

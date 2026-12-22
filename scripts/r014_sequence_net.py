"""Compact temporal encoders. PatchTST-style channel-independent patching, binary head."""

import torch
from torch import nn


class Classifier(nn.Module):
    def __init__(self, name, d=16):
        super().__init__()
        self.name = name
        if name == "lstm":
            self.encoder = nn.LSTM(1, d, batch_first=True)
        elif name in ("transformer", "patchtst"):
            self.patch = 8 if name == "patchtst" else 1
            self.embed = nn.Linear(self.patch, d)
            self.position = nn.Parameter(torch.randn(1, 17 if self.patch > 1 else 68, d) * 0.02)
            self.encoder = nn.TransformerEncoderLayer(
                d, 2, 32, dropout=0.0, activation="gelu", batch_first=True, norm_first=True
            )
        else:
            raise ValueError(name)
        self.head = nn.Sequential(nn.Linear(17 * d + 4, 32), nn.GELU(), nn.Linear(32, 1))

    def encode(self, series):
        if series.ndim != 2 or series.shape[1] != 68:
            raise ValueError("Expected 68 inlet samples per wave")
        if self.name == "lstm":
            z, _ = self.encoder(series.unsqueeze(-1))
        else:
            if self.patch > 1:
                # A single inlet channel. Repeat the last sample by one stride.
                tokens = torch.cat([series, series[:, -1:].expand(-1, 4)], 1).unfold(1, 8, 4)
            else:
                tokens = series.unsqueeze(-1)
            z = self.encoder(self.embed(tokens) + self.position)
        if self.name != "patchtst":
            z = z.reshape(len(z), 17, 4, -1).mean(dim=2)
        return z.flatten(1)

    def forward(self, waves, index, geometry):
        return self.head(torch.cat([self.encode(waves)[index], geometry], 1)).squeeze(-1)

"""Red convolucional chica: mira un dibujo de 32×32 y dice cuál de los 18 tipos es."""
import gzip
from pathlib import Path

import numpy as np
import torch
from torch import nn

from .garabatos import de_entrenamiento, de_prueba
from .tipos import TIPOS

CANALES = (1, 24, 48, 96)  # site/red.js usa los mismos


class Red(nn.Module):
    def __init__(self):
        super().__init__()
        self.convs = nn.ModuleList(nn.Conv2d(a, b, 3, padding=1) for a, b in zip(CANALES, CANALES[1:]))
        self.normas = nn.ModuleList(nn.BatchNorm2d(b) for b in CANALES[1:])
        self.salida = nn.Linear(CANALES[-1] * 16, len(TIPOS))

    def forward(self, x):
        for conv, norma in zip(self.convs, self.normas):
            x = nn.functional.max_pool2d(torch.relu(norma(conv(x))), 2)
        return self.salida(nn.functional.dropout(x.flatten(1), 0.3, self.training))


def entrenar(carpeta: Path, vueltas: int = 8) -> Red:
    torch.manual_seed(7)
    x, y, xp, yp = (torch.from_numpy(a) for a in (*de_entrenamiento(carpeta), *de_prueba(carpeta)))
    red, lote = Red(), 256
    opt = torch.optim.AdamW(red.parameters(), 3e-3, weight_decay=0.01)
    ritmo = torch.optim.lr_scheduler.OneCycleLR(opt, 6e-3, total_steps=vueltas * -(-len(x) // lote))
    for v in range(vueltas):
        red.train()
        for i in torch.randperm(len(x)).split(lote):
            perdida = nn.functional.cross_entropy(red(x[i, None].float() / 255), y[i], label_smoothing=0.05)
            opt.zero_grad()
            perdida.backward()
            opt.step()
            ritmo.step()
        print(f"vuelta {v + 1}: acierto con dibujos nuevos {(predecir(red, xp).argmax(1) == yp.numpy()).mean():.3f}", flush=True)
    return redondear(red).eval()


def redondear(red: Red) -> Red:
    """Deja 15 valores posibles por canal, con la escala que menos se aleja. Va antes de medir: se mide lo que se publica."""
    for c in (*red.convs, red.salida):
        w = c.weight.data.flatten(1)[:, None]
        escala = w.abs().amax(2, keepdim=True) / 7 * torch.linspace(0.4, 1, 25)[:, None]
        q = (w / escala).round().clamp(-7, 7) * escala
        c.weight.data = q[torch.arange(len(w)), ((q - w) ** 2).sum(2).argmin(1)].view_as(c.weight)
    return red


def predecir(red: Red, x) -> np.ndarray:
    red.eval()
    with torch.no_grad():
        return torch.cat([red(p[:, None].float() / 255).softmax(1) for p in torch.as_tensor(x).split(512)]).numpy()


def exportar(red: Red, destino: Path) -> None:
    """Los pesos ya redondeados, como enteros de -7 a 7 y una escala por canal; la normalización queda incorporada."""
    reales, enteros = [], []
    capas = [(c.weight * (n.weight / (n.running_var + n.eps).sqrt())[:, None, None, None],
              n.bias + (c.bias - n.running_mean) * n.weight / (n.running_var + n.eps).sqrt())
             for c, n in zip(red.convs, red.normas)] + [(red.salida.weight, red.salida.bias)]
    for w, b in capas:
        w, b = w.detach().flatten(1).numpy(), b.detach().numpy()
        escala = np.abs(w).max(1) / 7
        reales += [escala, b]
        enteros.append(np.round(w / escala[:, None]).astype(np.int8).ravel())
    destino.write_bytes(gzip.compress(np.concatenate(reales).astype("<f4").tobytes() + np.concatenate(enteros).tobytes(), 9, mtime=0))

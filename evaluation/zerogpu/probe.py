from local import paths
import engine as e
import torch
import torch.nn.functional as F
import numpy as np

torch.set_num_threads(4)
x = ((np.arange(3 * 448**2) % 251) / 125 - 1).astype("float32").reshape(1, 3, 448, 448)
orig = F.scaled_dot_product_attention
for device in ["mps", "cpu"]:
    m = e.gpttrace.load(paths["video"], device)
    print(device, m(x), flush=True)
    F.scaled_dot_product_attention = (
        lambda q, k, v: ((q @ k.transpose(-1, -2)) * 0.125).softmax(-1) @ v
    )
    print(device, "manual", m(x), flush=True)
    F.scaled_dot_product_attention = orig
    del m

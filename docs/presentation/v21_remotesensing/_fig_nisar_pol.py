"""NISAR L-band polarizations over the training block, summer 2026 mean (2026-06-01 to 09-30), track 162, 5 m.
Panels: HH, HV, and a colour composite (R = HH, G = HV, B = HH minus HV in dB, i.e. the ratio).
Composite is a display aid; no category is carried by red vs green alone (grey panels carry the same data).
Run: python docs/presentation/v21_remotesensing/_fig_nisar_pol.py
Out: docs/presentation/v21_remotesensing/figures/nisar_polarizations_training_block.png"""
import numpy as np, rasterio, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
S = ROOT / "nisar/derived/9t/nisar_slc_lidar_5m"
def rd(pol):
    with rasterio.open(S / f"nisar_{pol}_summer_2026_track162_9t_slc_5m.tif") as r:
        return r.read(1).astype(float), r.bounds
hh, bd = rd("hh"); hv, _ = rd("hv")
def norm(a):
    lo, hi = np.nanpercentile(a, (2, 98)); return np.clip((a - lo) / (hi - lo), 0, 1)
rat = hh - hv
comp = np.dstack([norm(hh), norm(hv), norm(rat)]); comp[np.isnan(comp)] = 1
ext = [bd.left, bd.right, bd.bottom, bd.top]
fig, ax = plt.subplots(1, 3, figsize=(15, 5.4), dpi=150)
for a, im, t, kw in [(ax[0], hh, "(a) HH", dict(cmap="gray")), (ax[1], hv, "(b) HV", dict(cmap="gray")),
                     (ax[2], comp, "(c) Composite: HH, HV and their difference", {})]:
    if "cmap" in kw:
        lo, hi = np.nanpercentile(im, (2, 98)); a.imshow(im, extent=ext, vmin=lo, vmax=hi, **kw)
    else:
        a.imshow(im, extent=ext)
    a.set_title(t, loc="left", fontsize=13, family="serif"); a.set_xticks([]); a.set_yticks([])
ax[0].plot([bd.left + 150, bd.left + 1150], [bd.bottom + 150] * 2, color="white", lw=3)
ax[0].text(bd.left + 650, bd.bottom + 230, "1 km", color="white", ha="center", fontsize=11, family="serif")
plt.tight_layout(pad=0.5)
out = ROOT / "docs/presentation/v21_remotesensing/figures/nisar_polarizations_training_block.png"
fig.savefig(out, facecolor="white"); print(out)

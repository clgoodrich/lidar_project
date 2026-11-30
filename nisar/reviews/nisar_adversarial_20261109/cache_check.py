from pathlib import Path
import numpy as np, pandas as pd, rasterio, json
from scipy.ndimage import uniform_filter
R=Path(__file__).resolve().parents[2]; out={}
for area in ['9t','613590']:
 folder=R/f'nisar/derived/{area}/nisar_slc_lidar_5m'
 d=pd.read_csv(folder/f'nisar_slc_lidar_index_{area}.csv'); d=d[d.track==26]
 arr=[]
 for f in d.file:
  with rasterio.open(folder/f) as r: arr.append(np.abs(r.read(1))**2)
 p=np.stack(arr); good=(d.date!='2026-09-08').to_numpy()
 with rasterio.open(R/f'nisar/derived/{area}/nisar_features_5m/nisar_feat_spatial_{area}_slc_5m.tif') as r: saved=r.read(r.descriptions.index('sd3_hh_t026')+1)
 def calc(p):
  ok=np.all(np.isfinite(p)&(p>0),axis=0); mean=np.where(ok,p.mean(0),np.nan); v=10*np.log10(np.where(ok,mean,np.nanmedian(mean))); m=uniform_filter(v,3); return np.where(ok,np.sqrt(np.maximum(uniform_filter(v*v,3)-m*m,0)),np.nan)
 clean,dirty=calc(p[good]),calc(p)
 out[area]=dict(clean_equal=bool(np.allclose(clean,saved,equal_nan=True)),clean_max_abs=float(np.nanmax(np.abs(clean-saved))),dirty_mean_abs=float(np.nanmean(np.abs(dirty-saved))),dirty_max_abs=float(np.nanmax(np.abs(dirty-saved))))
reg={}
for area in ['9t','613590']:
 d=pd.read_csv(R/f'nisar/results/{area}/nisar_lidar_sim_match_shifts_coregabs_k010_{area}.csv'); d=d[d.block!='tile']; err=np.hypot(d.dx_east_m,d.dy_north_m)
 reg[area]=dict(n=len(d),within2p5=int((err<=2.5).sum()),within5=int((err<=5).sum()),max=float(err.max()))
out['registration']=reg
(Path(__file__).parent/'cache_check.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))

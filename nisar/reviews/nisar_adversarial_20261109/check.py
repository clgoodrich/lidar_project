from pathlib import Path
import json, hashlib
import numpy as np
import pandas as pd
import rasterio
from scipy.spatial import cKDTree
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score
ROOT=Path(__file__).resolve().parents[2]
out={}
bad={('2026-07-22',26),('2026-09-08',26)}
indices=[]
for area in ['9t','613590','mckean/mkf','warren']:
 for p in (ROOT/'data'/area/'derived').glob('nisar*/**/*index*.csv'):
  d=pd.read_csv(p)
  if not {'date','track','valid_fraction'}.issubset(d): continue
  b=np.array([(str(r.date),int(r.track)) in bad for r in d.itertuples()])
  valid=d.valid_fraction>=.5
  clean=d[valid & ~b]
  indices.append(dict(path=str(p.relative_to(ROOT)),n=len(d),valid=int(valid.sum()),clean=len(clean),tracks=d.groupby('track').size().to_dict(),clean_tracks=clean.groupby('track').size().to_dict(),dates=[d.date.min(),d.date.max()],collections=d.groupby('collection').size().to_dict() if 'collection' in d else {},duplicates=int(d.duplicated(['date','track']).sum()),bad=d[b][['date','track','valid_fraction']].to_dict('records'),granule_versions=sorted(set(d.granule.str.extract(r'_(\w\d{5})_')[0].dropna())) if 'granule' in d else []))
out['indices']=indices
samples=[]
for area,target,suffix in [('9t','pit',''),('9t','pad',''),('9t','pad','_local1500'),('613590','pit','')]:
 p=ROOT/f'nisar/derived/{area}/nisar_features_5m/nisar_{target}_samples_{area}_slc{suffix}.npz'
 z=np.load(p,allow_pickle=True); dp=z['dec_pad']; pads=np.unique(dp); xy=np.vstack([z['pad_xy'][pads],z['dec_xy']]); grp=np.r_[z['pad_block'][pads],z['dec_block']]; y=np.r_[np.ones(len(pads)),np.zeros(len(dp))]
 keys=np.c_[z['dec_ctr'],z['dec_n']]
 fold=np.zeros(len(y),int); near=[]
 for k,(tr,te) in enumerate(GroupKFold(5).split(xy,y,grp)):
  fold[te]=k
  dist=cKDTree(xy[te]).query(xy[tr])[0]; tr=tr[dist>250]
  near.append(float(cKDTree(xy[te]).query(xy[tr])[0].min()))
 mp={p:i for i,p in enumerate(pads)}
 cross=np.mean([fold[mp[p]]!=fold[len(pads)+i] for i,p in enumerate(dp)])
 _,first=np.unique(keys,axis=0,return_index=True); keep=np.r_[np.arange(len(pads)),len(pads)+np.sort(first)]; f2=np.zeros(len(keep),int)
 for k,(tr,te) in enumerate(GroupKFold(5).split(xy[keep],y[keep],grp[keep])): f2[te]=k
 # compare equivalence of group partitions independent of fold number
 guniq=np.unique(grp); gmap={g:int(fold[np.flatnonzero(grp==g)[0]]) for g in guniq}; gmap2={g:int(f2[np.flatnonzero(grp[keep]==g)[0]]) for g in guniq}
 pairs_changed=sum((gmap[a]==gmap[b]) != (gmap2[a]==gmap2[b]) for i,a in enumerate(guniq) for b in guniq[i+1:])
 samples.append(dict(path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bands=len(z['names']),unique_names=len(set(z['names'])),targets=len(pads),decoys=len(dp),positive_blocks=len(set(z['pad_block'][pads])),blocks=len(set(grp)),unique_centres=len(set(z['dec_ctr'])),unique_centre_size=len(first),decoys_with_neighbour_10m=int((cKDTree(z['dec_xy']).query(z['dec_xy'],k=2)[0][:,1]<=10).sum()),support_mismatches=int((z['pad_n'][dp]!=z['dec_n']).sum()),matched_pairs_different_folds=float(cross),minimum_retained_train_test_m=near,dedupe_changed_group_pair_relations=pairs_changed,positive_counts=pd.Series(z['pad_block'][pads]).value_counts().to_dict()))
out['samples']=samples
grids=[]
for area in ['9t','613590']:
 signatures={}; names=[]
 for p in (ROOT/f'nisar/derived/{area}/nisar_features_5m').glob(f'nisar_feat*_{area}_slc_5m.tif'):
  with rasterio.open(p) as r:
   sig=str((r.crs,r.transform,r.shape));signatures.setdefault(sig,[]).append(p.name)
   grids.append(dict(file=str(p.relative_to(ROOT)),count=r.count,nodata=str(r.nodata),missing_names=sum(n is None for n in r.descriptions),tags=r.tags()))
 out['grid_signatures_'+area]=signatures
out['feature_headers']=grids
d=pd.read_csv(ROOT/'nisar/results/613590/nisar_pit_heldout_scores_613590_slc.csv'); y=d.y.to_numpy(); a=d['rich lidar baseline'].to_numpy(); b=d['NISAR + rich baseline'].to_numpy()
auc={k:roc_auc_score(y,d[k]) for k in d.columns if k not in ['row','y','block']}
rng=np.random.default_rng(20261027); groups=d.block.unique(); groups=np.sort(groups); wh={g:np.flatnonzero(d.block==g) for g in groups}; dif=[]
for _ in range(1000):
 ix=np.concatenate([wh[g] for g in rng.choice(groups,len(groups))])
 if len(set(y[ix]))==2:dif.append(roc_auc_score(y[ix],b[ix])-roc_auc_score(y[ix],a[ix]))
positive_groups=np.unique(d.block[y==1]); jack=[]
for g in positive_groups:
 ix=d.block.to_numpy()!=g; jack.append(roc_auc_score(y[ix],b[ix])-roc_auc_score(y[ix],a[ix]))
out['heldout_saved_rerun']=dict(rows=len(d),aucs=auc,gain=auc['NISAR + rich baseline']-auc['rich lidar baseline'],paired_block_ci=np.percentile(dif,[2.5,97.5]).tolist(),leave_positive_block_out_gain_range=[min(jack),max(jack)],positive_block_counts=d[y==1].groupby('block').size().to_dict())
w=pd.read_csv(ROOT/'nisar/results/9t/nisar_pit_wet_dry_db_9t.csv'); out['wetdry']=dict(rows=len(w),pits=w.groupby('label').pit.nunique().to_dict(),dates=w[['date','track']].drop_duplicates().shape[0],bad_rows=w[[ (str(r.date),int(r.track)) in bad for r in w.itertuples()]].to_dict('records'),means=w.groupby('label').db.mean().to_dict(),pitmeans=w.groupby(['label','pit']).db.mean().reset_index().to_dict('records'))
(Path(__file__).parent/'checks.json').write_text(json.dumps(out,indent=2,default=str))
print(json.dumps({k:v for k,v in out.items() if not k.startswith('grid') and k!='feature_headers'},indent=2,default=str))

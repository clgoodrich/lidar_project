exec((__import__('pathlib').Path(__file__).parent/'check.py').read_text().split('indices=[]')[0])
import geopandas as gpd
from pyproj import Transformer
from rasterio.windows import from_bounds
w=pd.read_csv(ROOT/'nisar/results/9t/nisar_pit_wet_dry_db_9t.csv')
clean=w[~w.apply(lambda r:(r.date,r.track) in bad,axis=1)]
rat=pd.read_csv(ROOT/'data/9t/results/pit/pit_inside_wet_intensity_9t.csv')
lab=w[['pit','label']].drop_duplicates().merge(rat,left_on='pit',right_on='pit_inside_id')
out['wet_clean_means']=clean.groupby('label').db.mean().to_dict()
out['lidar_ranges']=lab.groupby('label').int_ratio.agg(['min','max','count']).to_dict()
out['lidar_ranges_without512']=lab[lab.pit!=512].groupby('label').int_ratio.agg(['min','max','count']).to_dict()
out['lidar_inventory']=dict(rows=len(rat),finite=int(rat.int_ratio.notna().sum()),below1=int((rat.int_ratio<1).sum()))
out['annotations']={}
for fn,layers in [('annotations_proj.gpkg',['plat','pit_outside']),('annotations_proj_v2.gpkg',['pit_full','pit_inside','pit_outside'])]:
 for layer in layers:
  try:
   g=gpd.read_file(ROOT/'qgis/annotations'/fn,layer=layer)
   out['annotations'][fn+':'+layer]=dict(rows=len(g),invalid=int((~g.is_valid).sum()),area_mean=float(g.area.mean()),area_median=float(g.area.median()))
  except Exception as e:out['annotations'][fn+':'+layer]=str(e)
g=gpd.read_file(ROOT/'qgis/annotations/annotations_proj_v2.gpkg',layer='pit_inside'); geom=g[g.pit_inside_id==288].geometry.iloc[0]; cx,cy=Transformer.from_crs(g.crs,32617,always_xy=True).transform(geom.centroid.x,geom.centroid.y)
files=sorted((ROOT/'nisar/derived/9t/nisar_slc_lidar_5m').glob('nisar_slc_lidar_*_9t.tif'))
arr=[]
for p in files:
 with rasterio.open(p) as r:
  a=r.read(1,window=from_bounds(cx-50,cy-50,cx+50,cy+50,r.transform),boundless=True,fill_value=0)
  a=20*np.log10(np.abs(a)+1e-9); a[a< -60]=np.nan;arr.append(a)
arr=np.array(arr); good=np.array(['20260908_t026' not in p.name for p in files]); diff=np.nanmean(arr,0)-np.nanmean(arr[good],0)
out['figure_bad_date_effect']=dict(files=len(files),bad_finite=int(np.isfinite(arr[~good]).sum()),mean_abs_db=float(np.nanmean(np.abs(diff))),max_abs_db=float(np.nanmax(np.abs(diff))))
out['registration']={}
for area in ['9t','613590']:
 p=ROOT/f'nisar/results/{area}/nisar_lidar_sim_match_shifts_coregabs_k010_{area}.csv'
 d=pd.read_csv(p);out['registration'][area]=dict(columns=d.columns.tolist(),rows=d.to_dict('records'))
out['grid_summary']={}
j=json.loads((Path(__file__).parent/'checks.json').read_text())
for area in ['9t','613590']:
 out['grid_summary'][area]=dict(signatures=len(j['grid_signatures_'+area]),files=sum(len(v) for v in j['grid_signatures_'+area].values()))
out['sample_raster_comparison']=[]
for area in ['9t','613590']:
 z=np.load(ROOT/f'nisar/derived/{area}/nisar_features_5m/nisar_pit_samples_{area}_slc.npz',allow_pickle=True)
 for prod,band in [('spatial','skew7_hh_t026'),('spatial','sd3_hh_t026'),('geometry','sim_db_t026')]:
  with rasterio.open(ROOT/f'nisar/derived/{area}/nisar_features_5m/nisar_feat_{prod}_{area}_slc_5m.tif') as r:
   a=r.read(r.descriptions.index(band)+1).ravel()
  near=z['pad_near']; v=np.where(near>=0,a[np.clip(near,0,None)],np.nan); pv=np.nanmedian(v,axis=1); pv[np.isfinite(v).sum(1)<4]=np.nan
  stored=z['pad'][list(z['names']).index(prod+':'+band)]
  out['sample_raster_comparison'].append(dict(area=area,band=prod+':'+band,equal=bool(np.allclose(pv,stored,equal_nan=True)),nan_targets=int(np.isnan(stored).sum())))
(Path(__file__).parent/'details.json').write_text(json.dumps(out,indent=2,default=str))
print(json.dumps({k:v for k,v in out.items() if k!='registration'},indent=2,default=str))
for area,d in out['registration'].items(): print(area,d['columns'],d['rows'][:1])

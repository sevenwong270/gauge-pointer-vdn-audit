import os,sys,json,math,itertools
from pathlib import Path
R=Path(__file__).resolve().parent
root=R.parent/'vdn_smoke'
setup=(root/'full_loader_probe.py').read_text().split('checks=[]')[0]
setup=setup.replace('root=Path(__file__).resolve().parent;', "root=Path('/opt/gauge_research/vdn_smoke');")
exec(setup)
from libs.core.inference import get_peaks_by_local_maximum
from libs.utils.transforms import get_affine_transform,affine_transform
from scipy.optimize import linear_sum_assignment
model=get_vdn_resnet(cfg,False).cuda().eval()
model.load_state_dict(torch.load(Path('/opt/vdn_assets/baseline_v1_20261112/epoch_200.pth'),map_location='cpu')['state_dict'])
raw=json.loads((R/'val_annotations.json').read_text())
val_dataset=val
images_by_id={x['id']:x for x in raw['images']}
rows=[]
with torch.no_grad():
 for i in range(len(val_dataset)):
  ident=int(Path(val.db[i]['image']).stem);item=images_by_id[ident]
  x,_,_,meta=val_dataset[i];oh,ov=model(x.unsqueeze(0).cuda())
  peaks,scores=get_peaks_by_local_maximum(oh[0,0].cpu().numpy().copy());field=ov[0].cpu().numpy()
  inverse=get_affine_transform(meta['center'],meta['scale'],0,np.array([96,96]),inv=1)
  predictions=[]
  for p,score in list(zip(peaks,scores))[:3]:
   u=field[:,p[1],p[0]];norm=float(np.linalg.norm(u));tip=affine_transform(p,inverse);end=affine_transform(p+100*u,inverse)
   direction=end-tip;angle=math.degrees(math.atan2(direction[1],direction[0]))%360 if norm>1e-6 else None
   predictions.append(dict(tip=tip.tolist(),angle_deg=angle,score=float(score),vector_norm=norm,raw_vector_xy=u.tolist()))
  truth=[]
  for a in raw['annotations']:
   if a['image_id']!=ident:continue
   p=a['keypoints']
   if p[6:8]==[0,0] or p[2]==0:continue
   truth.append(dict(annotation_id=a['id'],tip=p[:2],angle_deg=math.degrees(math.atan2(p[1]-p[7],p[0]-p[6]))%360,length_ratio=math.dist(p[:2],p[6:8])/math.hypot(item['width'],item['height'])))
  if i%100==0:print('validation',i,'/',len(val_dataset),flush=True)
  rows.append(dict(id=ident,diagonal=math.hypot(item['width'],item['height']),predictions=predictions,truth=truth))
summaries={}
for gate in (.01,.02,.05):
 errors=[];tp=fp=fn=invalid=0;matches=[]
 for row in rows:
  pred,gt=row['predictions'],row['truth'];n,m=len(pred),len(gt)
  # Real + dummy assignment; maximizing valid matches precedes distance minimization.
  cost=np.full((n+m,n+m),100.0);cost[n:,m:]=0;cost[:n,m:]=1;cost[n:,:m]=1
  distances=np.zeros((n,m))
  for i,p in enumerate(pred):
   for j,g in enumerate(gt):
    dist=math.dist(p['tip'],g['tip'])/row['diagonal'];distances[i,j]=dist
    if dist<=gate:cost[i,j]=dist
  pairs=[(int(i),int(j)) for i,j in zip(*linear_sum_assignment(cost)) if i<n and j<m and distances[i,j]<=gate] if n+m else []
  tp+=len(pairs);fp+=n-len(pairs);fn+=m-len(pairs)
  for i,j in pairs:
   angle=pred[i]['angle_deg'];err=abs((angle-gt[j]['angle_deg']+180)%360-180) if angle is not None else None
   if err is None:invalid+=1
   else:errors.append(err)
   matches.append(dict(image_id=row['id'],prediction_index=i,annotation_id=gt[j]['annotation_id'],tip_distance_ratio=float(distances[i,j]),error_deg=err))
 summaries[str(gate)]=dict(matched=tp,false_positive=fp,false_negative=fn,matched_invalid_direction=invalid,angle_outputs=len(errors),mae_deg=float(np.mean(errors)) if errors else None,median_deg=float(np.median(errors)) if errors else None,p90_deg=float(np.quantile(errors,.9)) if errors else None,p95_deg=float(np.quantile(errors,.95)) if errors else None,max_deg=max(errors) if errors else None,counts_over_deg={str(t):sum(e>t for e in errors) for t in (5,10,20,150)},matches=matches)
report={'scope':'Full development validation; seed20261112 epoch200; author first3 local peaks before NMS; not official AP; no test', 'matching':'max-cardinality then min original-image tip distance; angles unused; primary gate .02, sensitivity .01/.05', 'checkpoint_sha256':'b07fbd018746d316ad7925266831c2a5029319a7de7003f6f2825086aa8baa08','rows':rows,'summaries':summaries}
(R/'validation_epoch200.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:{a:b for a,b in v.items() if a!='matches'} for k,v in summaries.items()},indent=2),flush=True)

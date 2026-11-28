import json,math,copy
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
R=Path(__file__).resolve().parent
d=json.loads((R/'validation_epoch200.json').read_text());original=d['rows'];post=json.loads((R/'official_validation_epoch200/results/keypoints_val1083_diagnostic_results.json').read_text());all_reports={}
for mode in ('raw','author_post_nms'):
 rows=copy.deepcopy(original)
 if mode=='author_post_nms':
  for row in rows:
   kept=[p for p in post if p['image_id']==row['id']];row['predictions']=[p for p in row['predictions'] if any(math.dist(p['tip'],q['keypoints'][:2])<1e-3 for q in kept)]
 summaries={}
 for gate in (.01,.02,.03,.05):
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

 for v in summaries.values():
  v['joint']={}
  for threshold in (5,10,20):
   correct=sum(m['error_deg'] is not None and m['error_deg']<=threshold for m in v['matches']);ngt=v['matched']+v['false_negative'];npred=v['matched']+v['false_positive'];v['joint'][str(threshold)]={'correct':correct,'precision':correct/npred,'recall':correct/ngt,'f1':2*correct/(npred+ngt)}
 all_reports[mode]=summaries
(R/'raw_postnms_joint_comparison.json').write_text(json.dumps(all_reports,indent=2))
print(json.dumps({mode:{k:{a:b for a,b in v.items() if a!='matches'} for k,v in report.items()} for mode,report in all_reports.items()},indent=2))

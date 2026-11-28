"""Frozen multi-instance entry. Test inference requires separate explicit authorization; no threshold search."""
from pathlib import Path
import os,sys,json,math,copy,ast,hashlib,argparse,traceback,zipfile
from types import SimpleNamespace as S
D=Path(__file__).resolve().parent;P=D.parent;root=P/'vdn_smoke';COMPAT=root/'eval_compat'
sys.path.insert(0,str(COMPAT))
import numpy as np,torch,torchvision,cv2
from torchvision import transforms
from libs.dataset.PointerDataset import PointerDataset
from libs.models.vdn_model import get_vdn_resnet
from libs.core.inference import get_peaks_by_local_maximum
from libs.utils.transforms import get_affine_transform,affine_transform
from compiled.pycocotools.pycocotools.coco import COCO
from scipy.optimize import linear_sum_assignment
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def save(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
cfg=S(OUTPUT_DIR=str(root),DATASET=S(DATA_FORMAT='jpg',SCALE_FACTOR=.02,ROT_FACTOR=90,SELECT_DATA=False),MODEL=S(NUM_JOINTS=1,IMAGE_SIZE=np.array([384,384]),STYLE='pytorch',INIT_WEIGHTS=True,PRETRAINED='/opt/vdn_assets/resnet18-5c106cde.pth',EXTRA=S(TARGET_TYPE='gaussian',HEATMAP_SIZE=np.array([96,96]),SIGMA=3,NUM_LAYERS=18,DECONV_WITH_BIAS=False,NUM_DECONV_LAYERS=3,NUM_DECONV_FILTERS=[256]*3,NUM_DECONV_KERNELS=[4]*3,FINAL_CONV_KERNEL=1)),TEST=S(NMS_THRE=1.,IMAGE_THRE=0.,OKS_THRE=.9,IN_VIS_THRE=.2,COCO_BBOX_FILE=None,USE_GT_BBOX=True))
tf=transforms.Compose([transforms.ToTensor(),transforms.Normalize([.485,.456,.406],[.229,.224,.225])])

def forward_rows(model,val_dataset,raw,label):
 images_by_id={x["id"]:x for x in raw["images"]}
 rows=[]
 with torch.no_grad():
  for i in range(len(val_dataset)):
   ident=int(Path(val_dataset.db[i]['image']).stem);item=images_by_id[ident]
   x,_,_,meta=val_dataset[i];oh,ov=model(x.unsqueeze(0).cuda())
   assert torch.isfinite(oh).all() and torch.isfinite(ov).all(), 'nonfinite_model_output'
   peaks,scores=get_peaks_by_local_maximum(oh[0,0].cpu().numpy().copy());field=ov[0].cpu().numpy()
   inverse=get_affine_transform(meta['center'],meta['scale'],0,np.array([96,96]),inv=1)
   predictions=[]
   for p,score in list(zip(peaks,scores))[:3]:
    u=field[:,p[1],p[0]];norm=float(np.linalg.norm(u));tip=affine_transform(p,inverse);end=affine_transform(p+100*u,inverse)
    direction=end-tip;angle=math.degrees(math.atan2(direction[1],direction[0]))%360 if norm>1e-6 else None
    predictions.append(dict(peak_xy=p.tolist(),author_order=len(predictions),tip=tip.tolist(),angle_deg=angle,score=float(score),vector_norm=norm,raw_vector_xy=u.tolist()))
   truth=[]
   for a in raw['annotations']:
    if a['image_id']!=ident:continue
    p=a['keypoints']
    if p[6:8]==[0,0] or p[2]==0:continue
    truth.append(dict(annotation_id=a['id'],tip=p[:2],angle_deg=math.degrees(math.atan2(p[1]-p[7],p[0]-p[6]))%360,length_ratio=math.dist(p[:2],p[6:8])/math.hypot(item['width'],item['height'])))
   if i%100==0:print('forward',label,i,'/',len(val_dataset),flush=True)
   rows.append(dict(id=ident,diagonal=math.hypot(item['width'],item['height']),predictions=predictions,truth=truth))
 return rows

def angle_metrics(rows):
 summaries={}
 for gate in (.02,):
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
 v=summaries['0.02'];matches=v.pop('matches');v['joint']={}
 for t in (5,10,20):
  correct=sum(m['error_deg'] is not None and m['error_deg']<=t for m in matches);ngt=v['matched']+v['false_negative'];npred=v['matched']+v['false_positive']
  v['joint'][str(t)]={'correct':correct,'precision':correct/npred if npred else None,'recall':correct/ngt if ngt else None,'f1':2*correct/(npred+ngt) if npred+ngt else None}
 v['n_truth']=v['matched']+v['false_negative'];v['coverage']=v['angle_outputs']/v['n_truth'] if v['n_truth'] else None
 v['n_valid']=v['angle_outputs'];v['n_invalid_direction']=v['matched_invalid_direction'];v['n_unmatched_truth']=v['false_negative']
 if v['n_valid']<10:
  for k in ['mae_deg','median_deg','p90_deg','p95_deg']:v[k]=None
 return v

def official_metrics(raw,rows,out):
 ann=copy.deepcopy(raw);ids={r["id"] for r in rows};d={"rows":rows}
 ann['images']=[i for i in ann['images'] if i['id'] in ids]
 ann['annotations']=[a for a in ann['annotations'] if a['image_id'] in ids and a['keypoints'][6:8]!=[0,0]]
 out.mkdir(exist_ok=False)
 gt=out/'val1083_annotations.json';gt.write_text(json.dumps(ann))
 dataset=PointerDataset.__new__(PointerDataset);dataset.coco=COCO(str(gt));dataset.coco_vds=dataset.generate_vds()
 dataset.in_vis_thre=.2;dataset.oks_thre=.9;dataset.max_joint_num=3;dataset.max_instance_num=3;dataset.classes=['__background__','pointer'];dataset._class_to_coco_ind={'pointer':1};dataset.image_set='val1083_diagnostic'
 # Execute the author's vector->pseudo-keypoint conversion function unchanged.
 p=COMPAT/'libs/utils/utils.py';tree=ast.parse(p.read_text());node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='vector_components_to_deg');ns={'np':np};exec(compile(ast.Module(body=[node],type_ignores=[]),str(p),'exec'),ns)
 
 # Original author box convention: square aspect correction +1.25 crop context.
 box_by_id={}
 for item in ann['images']:
  a=next(a for a in ann['annotations'] if a['image_id']==item['id'] and a['area']>0);x,y,w,h=a['bbox'];x1=max(0,x);y1=max(0,y);x2=min(item['width']-1,x1+max(0,w-1));y2=min(item['height']-1,y1+max(0,h-1));w=x2-x1;h=y2-y1;side=max(w,h)*1.25
  box_by_id[item['id']]=[x1+w/2,y1+h/2,side/200,side/200,side*side,1]
 kps=[];vds=[];boxes=[];paths=[]
 for row in d['rows']:
  for pred in row['predictions'][:3]:
   if pred['angle_deg'] is None:raise ValueError('Undefined direction requires original vector data')
   kp=np.zeros((3,3));kp[0,:2]=pred['tip'];kp[0,2]=pred['score'];kps.append(kp)
   cmp=np.zeros((1,3,2));cmp[0,0]=pred['raw_vector_xy'];vds.append(ns['vector_components_to_deg'](cmp)[0])
   boxes.append(box_by_id[row['id']]);paths.append(f"{row['id']:012d}.jpg")
 metrics=dataset.evaluate(None,np.array(kps),np.array(vds),str(out),np.array(boxes),paths)
 save(out/'metrics.json',{'metrics':metrics})
 return metrics,read(out/'results/keypoints_val1083_diagnostic_results.json')

def fixed_metrics(rows,post):
 result={};selections={}
 for branch in ('raw','post_nms'):
  decoded=copy.deepcopy(rows)
  if branch=='post_nms':
   for row in decoded:
    kept=[p for p in post if p['image_id']==row['id']]
    row['predictions']=[p for p in row['predictions'] if any(math.dist(p['tip'],q['keypoints'][:2])<1e-3 for q in kept)]
  for mode,threshold in (('default',None),('threshold063',.63)):
   filtered=[dict(r,predictions=[p for p in r['predictions'] if threshold is None or p['score']>=threshold]) for r in decoded]
   key=branch+'/'+mode;result[key]=angle_metrics(filtered)
   selections[key]=[{'image_id':r['id'],'author_orders':[p.get('author_order',i) for i,p in enumerate(r['predictions'])],'tips':[p['tip'] for p in r['predictions']]} for r in filtered]
 return result,selections
def verify_environment():
 expected=read(P/'fresh_capture_20261117/total_freeze_20261122/environment_verified.json')
 actual={'torch':torch.__version__,'torchvision':torchvision.__version__,'numpy':np.__version__,'opencv':cv2.__version__,'cuda':torch.version.cuda,'gpu':torch.cuda.get_device_name(0)}
 for k,v in actual.items():assert v==expected[k],(k,v,expected[k])
 return actual
def infer_one(spec,split,out,data):
 assert not out.exists(),out
 assert sha(spec['path'])==spec['sha256']
 out.mkdir(parents=True,exist_ok=False)
 raw=read(data/'annotations'/('ann_'+split+'_pointer.json'))
 dataset=PointerDataset(cfg,str(data),split+'_pointer',False,tf)
 assert len(dataset)==len(raw['images'])
 model=get_vdn_resnet(cfg,False).cuda().eval();model.load_state_dict(torch.load(spec['path'],map_location='cpu')['state_dict'])
 rows=forward_rows(model,dataset,raw,str(spec['seed'])+'/'+spec['group'])
 save(out/'predictions.json',{'model':spec,'split':split,'rows':rows});digest=sha(out/'predictions.json')
 (out/'predictions.sha256').write_text(digest+'  predictions.json\n')
 del model
 assert sha(out/'predictions.json')==digest
 ap,post=official_metrics(raw,rows,out/'official_default')
 metrics,selection=fixed_metrics(rows,post)
 save(out/'metrics.json',{'fixed_branches':metrics,'official_default_AP':ap});save(out/'selections.json',selection)
 return rows,ap,post,metrics
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--split',required=True,choices=['val','test']);parser.add_argument('--authorization',type=Path);args=parser.parse_args()
 if args.split=='test':
  # Gate occurs before archive extraction, test image access, and any model construction.
  if not args.authorization:raise PermissionError('TEST SEALED: explicit user 授权运行 and frozen-manifest authorization required')
  auth=read(args.authorization);assert auth['user_statement']=='授权运行' and auth['manifest_sha256']==sha(D/'freeze_manifest.json')
  freeze=read(D/'freeze_manifest.json');assert freeze['validation_acceptance_passed'] is True
  for path,digest in freeze['files'].items():assert sha(P/path)==digest,path
  data=D/'authorized_test_input';data.mkdir(exist_ok=False);(data/'annotations').mkdir();(data/'images/test_pointer').mkdir(parents=True)
  ann=read(D/'test_annotations_snapshot.json');save(data/'annotations/ann_test_pointer.json',ann)
  hashes=read(D/'test_image_expected_sha256.json')
  with zipfile.ZipFile(P/'datasets/Pointer-10K.zip') as z:
   for im in ann['images']:
    name=f"{im['id']:012d}.jpg";b=z.read('Database/Done/pointer_10k/images/test_pointer/'+name)
    assert hashlib.sha256(b).hexdigest()==hashes[name];(data/'images/test_pointer'/name).write_bytes(b)
  results=D/'authorized_test_results'
 else:data=Path('/opt/vdn_assets/development_v1');results=D/'validation_entry_run_v2'
 verify_environment();results.mkdir(exist_ok=False)
 for spec in read(D/'models.json'):
  infer_one(spec,args.split,results/(spec['group']+'_'+str(spec['seed'])),data)
if __name__=='__main__':
 try:main()
 except BaseException:
  traceback.print_exc();raise

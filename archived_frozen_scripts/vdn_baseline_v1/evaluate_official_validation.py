import sys,json,zipfile,ast
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parent;root=base.parent/'vdn_smoke'
sys.path.insert(0,str(root/'eval_compat'))
from libs.dataset.PointerDataset import PointerDataset
from compiled.pycocotools.pycocotools.coco import COCO
d=json.loads((base/'validation_epoch200.json').read_text())
ids={r['id'] for r in d['rows']}
with zipfile.ZipFile(root.parent/'datasets/Pointer-10K.zip') as z:ann=json.loads(z.read('Database/Done/pointer_10k/annotations/ann_val_pointer.json'))
ann['images']=[i for i in ann['images'] if i['id'] in ids]
ann['annotations']=[a for a in ann['annotations'] if a['image_id'] in ids and a['keypoints'][6:8]!=[0,0]]
out=base/'official_validation_epoch200';out.mkdir(exist_ok=True)
gt=out/'val1083_annotations.json';gt.write_text(json.dumps(ann))
dataset=PointerDataset.__new__(PointerDataset);dataset.coco=COCO(str(gt));dataset.coco_vds=dataset.generate_vds()
dataset.in_vis_thre=.2;dataset.oks_thre=.9;dataset.max_joint_num=3;dataset.max_instance_num=3;dataset.classes=['__background__','pointer'];dataset._class_to_coco_ind={'pointer':1};dataset.image_set='val1083_diagnostic'
# Execute the author's vector->pseudo-keypoint conversion function unchanged.
p=root/'eval_compat/libs/utils/utils.py';tree=ast.parse(p.read_text());node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='vector_components_to_deg');ns={'np':np};exec(compile(ast.Module(body=[node],type_ignores=[]),str(p),'exec'),ns)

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
(out/'metrics.json').write_text(json.dumps({'scope':'author evaluation methods with compatibility patch; exported raw peaks first3 and original vector components; val1083 only, not full eval.py reproduction','valid_images':len(ids),'detections_before_nms':len(kps),'metrics':metrics},indent=2))
print(metrics)

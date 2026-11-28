import sys,json,zipfile,random,time,hashlib,copy,math
from pathlib import Path
from types import SimpleNamespace as S
import numpy as np,torch
from torchvision import transforms
root=Path(__file__).resolve().parent;sys.path.insert(0,str(root/'eval_compat'))
from libs.dataset.PointerDataset import PointerDataset
from libs.models.vdn_model import get_vdn_resnet
base=root.parent/'vdn_baseline_v1';data=Path('/opt/vdn_assets/development_v1');(data/'annotations').mkdir(parents=True,exist_ok=True)
inventory=json.loads((root.parent/'pointer10k_audit/file_hashes_and_decode_2026-11-12.json').read_text(encoding='utf-8'));hashes={x['path']:x['sha256'] for x in inventory['members']}
with zipfile.ZipFile(root.parent/'datasets/Pointer-10K.zip') as z:
 for split in ('train','val'):
  ann=json.loads((base/f'{split}_annotations.json').read_text(encoding='utf-8'))
  (data/'annotations'/f'ann_{split}_pointer.json').write_text(json.dumps(ann))
  folder=data/'images'/f'{split}_pointer';folder.mkdir(parents=True,exist_ok=True)
  for im in ann['images']:
   member=f"Database/Done/pointer_10k/images/{split}_pointer/{im['file_name']}";p=folder/im['file_name']
   if not p.exists():p.write_bytes(z.read(member))
   assert hashlib.sha256(p.read_bytes()).hexdigest()==hashes[member]
print('Extracted and verified train/val images only',flush=True)
cfg=S(OUTPUT_DIR=str(root),DATASET=S(DATA_FORMAT='jpg',SCALE_FACTOR=.02,ROT_FACTOR=90,SELECT_DATA=False),MODEL=S(NUM_JOINTS=1,IMAGE_SIZE=np.array([384,384]),STYLE='pytorch',INIT_WEIGHTS=True,PRETRAINED='/opt/vdn_assets/resnet18-5c106cde.pth',EXTRA=S(TARGET_TYPE='gaussian',HEATMAP_SIZE=np.array([96,96]),SIGMA=3,NUM_LAYERS=18,DECONV_WITH_BIAS=False,NUM_DECONV_LAYERS=3,NUM_DECONV_FILTERS=[256]*3,NUM_DECONV_KERNELS=[4]*3,FINAL_CONV_KERNEL=1)),TEST=S(NMS_THRE=1.,IMAGE_THRE=0.,OKS_THRE=.9,IN_VIS_THRE=.2,COCO_BBOX_FILE=None,USE_GT_BBOX=True))
tf=transforms.Compose([transforms.ToTensor(),transforms.Normalize([.485,.456,.406],[.229,.224,.225])])
train=PointerDataset(cfg,str(data),'train_pointer',True,tf);val=PointerDataset(cfg,str(data),'val_pointer',False,tf)
checks=[]
# Independent reproduction of the former wrapper's db building, fixed first16 IDs.
ann=json.loads((base/'train_annotations.json').read_text());idx={int(Path(r['image']).stem):i for i,r in enumerate(train.db)}
for im in sorted(ann['images'],key=lambda x:x['id'])[:16]:
 anns=[a for a in ann['annotations'] if a['image_id']==im['id']];bbox=next(a['bbox'] for a in anns if a['area']>0)
 x,y,w,h=bbox;x1=max(0,x);y1=max(0,y);x2=min(im['width']-1,x1+max(0,w-1));y2=min(im['height']-1,y1+max(0,h-1));w=x2-x1;h=y2-y1
 record=copy.deepcopy(train.db[idx[im['id']]])
 record['center']=np.array([x1+w/2,y1+h/2],np.float32);record['scale']=np.array([max(w,h)/200]*2,np.float32)*1.25
 vectors=[[a['keypoints'][0],a['keypoints'][1],a['keypoints'][6],a['keypoints'][7],a['keypoints'][2]] for a in anns];vectors += [[0]*5]*(3-len(vectors));record['joints_xyv']=np.array([vectors],np.float32)
 wrapper=copy.copy(train);wrapper.db=[record]
 random.seed(20261112);np.random.seed(20261112);a=train[idx[im['id']]]
 random.seed(20261112);np.random.seed(20261112);b=wrapper[0]
 diff=[float((u-v).abs().max()) for u,v in zip(a[:3],b[:3])];checks.append(dict(image_id=im['id'],max_abs_image_heatmap_vectormap=diff));assert all(d==0 for d in diff)
(root/'full_loader_parity.json').write_text(json.dumps(checks,indent=2));print('16 loader parity cases passed',flush=True)
random.seed(20261112);np.random.seed(20261112);torch.manual_seed(20261112)
model=get_vdn_resnet(cfg,True).cuda();opt=torch.optim.Adam(model.parameters(),lr=.001)
torch.cuda.reset_peak_memory_stats();report={'scope':'Full development dataset one-epoch throughput probe; not model selection or paper performance','seed':20261112,'batch':8,'vector_weight':0.,'phases':{}}
for phase,ds in [('train',train),('val',val)]:
 loader=torch.utils.data.DataLoader(ds,batch_size=8,shuffle=phase=='train',num_workers=0);model.train(phase=='train');start=time.perf_counter();tot=np.zeros(2);seen=0
 for step,(x,hm,vm,meta) in enumerate(loader):
  x=x.cuda();hm=hm.cuda();vm=vm.squeeze(1).cuda()
  with torch.set_grad_enabled(phase=='train'):
   oh,ov=model(x);hl=(oh-hm).square().mean();vl=(ov-vm).square().mean();loss=hl+0*vl
   assert torch.isfinite(loss)
   if phase=='train':opt.zero_grad(set_to_none=True);loss.backward();opt.step()
  tot+=np.array([float(hl.detach()),float(vl.detach())])*len(x);seen+=len(x)
  if step%100==0:print(phase,step,'samples',seen,flush=True)
 torch.cuda.synchronize();elapsed=time.perf_counter()-start
 report['phases'][phase]={'samples':seen,'batches':len(loader),'elapsed_seconds':elapsed,'samples_per_second':seen/elapsed,'heatmap_mse':tot[0]/seen,'vector_mse':tot[1]/seen};print(json.dumps(report['phases'][phase]),flush=True)
report['peak_allocated_MiB']=torch.cuda.max_memory_allocated()/2**20
(root/'full_loader_probe.json').write_text(json.dumps(report,indent=2))

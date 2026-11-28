import json,sys,hashlib,math,platform
from pathlib import Path
from types import SimpleNamespace as S
import numpy as np,cv2,torch
from PIL import Image
from torchvision import transforms
R=Path(__file__).resolve().parent;P=R.parent
sys.path.insert(0,str(P/'vdn_smoke/eval_compat'))
from libs.models.vdn_model import get_vdn_resnet
from libs.utils.transforms import get_affine_transform,affine_transform
from libs.core.inference import get_peaks_by_local_maximum

def geometry(b,w,h,f):
    b=np.asarray(b,float);center=(b[:2]+b[2:])/2;half=(b[2:]-b[:2])*f/2
    lo=np.maximum(0,center-half);hi=np.minimum([w,h],center+half)
    assert np.all(hi>lo)
    center=((lo+hi)/2).astype(np.float32);scale=np.array([max(hi-lo)/200]*2,np.float32)*1.25
    return get_affine_transform(center,scale,0,np.array([384,384])),get_affine_transform(center,scale,0,np.array([96,96]),inv=1)

def main():
    freeze=json.loads((R/'run_freeze.json').read_text())
    for rel,digest in freeze['files'].items():assert hashlib.sha256((R/rel).read_bytes()).hexdigest()==digest,rel
    checks=json.loads((R/'pipeline_checks/input_and_overlap_checks.json').read_text());assert checks['own_images']==240
    O=R/'results_v3';O.mkdir(exist_ok=False)
    rois=json.loads((R/'roi_confirmation/received_exports/82092f4eed40/roi_normalized.json').read_text())['items']
    cfg=S(MODEL=S(NUM_JOINTS=1,STYLE='pytorch',INIT_WEIGHTS=False,PRETRAINED='',EXTRA=S(NUM_LAYERS=18,DECONV_WITH_BIAS=False,NUM_DECONV_LAYERS=3,NUM_DECONV_FILTERS=[256]*3,NUM_DECONV_KERNELS=[4]*3,FINAL_CONV_KERNEL=1)))
    tf=transforms.Compose([transforms.ToTensor(),transforms.Normalize([.485,.456,.406],[.229,.224,.225])])
    environment=dict(python=platform.python_version(),torch=torch.__version__,opencv=cv2.__version__,numpy=np.__version__,device=torch.cuda.get_device_name(0),cuda=torch.version.cuda)
    for seed in (20261112,20261113,20261114):
        ck=Path(f'/opt/vdn_assets/baseline_v1_{seed}/epoch_200.pth');digest=hashlib.sha256(ck.read_bytes()).hexdigest();assert digest==freeze['checkpoints'][str(seed)]
        torch.manual_seed(seed);torch.cuda.manual_seed_all(seed);np.random.seed(seed)
        torch.backends.cudnn.benchmark=False
        model=get_vdn_resnet(cfg,False).cuda().eval();model.load_state_dict(torch.load(ck,map_location='cpu')['state_dict'])
        rows=[]
        with torch.no_grad():
          for i,r in enumerate(sorted(rois,key=lambda x:x['id'])):
            im=cv2.imread(str(P/'outputs/new_capture_annotation_2026-11-09/images'/f"{r['id']}.jpg"),cv2.IMREAD_COLOR|cv2.IMREAD_IGNORE_ORIENTATION)
            assert im is not None and im.shape[:2]==(r['height'],r['width'])
            for factor in (1.,.90,.95,1.05,1.10):
                forward,inverse=geometry(r['bbox'],r['width'],r['height'],factor)
                assert abs(np.linalg.norm(forward[:,0])-np.linalg.norm(forward[:,1]))<1e-8
                patch=cv2.warpAffine(im,forward,(384,384),flags=cv2.INTER_LINEAR)
                heat,vec=model(tf(Image.fromarray(patch)).unsqueeze(0).cuda())
                assert torch.isfinite(heat).all() and torch.isfinite(vec).all()
                peaks,scores=get_peaks_by_local_maximum(heat[0,0].cpu().numpy().copy());field=vec[0].cpu().numpy();pred=[]
                for order,(p,score) in enumerate(list(zip(peaks,scores))[:3]):
                    raw=field[:,p[1],p[0]];norm=float(np.linalg.norm(raw));d=inverse[:,:2]@raw
                    angle=float(math.degrees(math.atan2(d[1],d[0]))%360) if norm>1e-6 else None
                    pred.append(dict(author_order=order,peak_xy=p.tolist(),tip_xy=affine_transform(p,inverse).tolist(),raw_vector_xy=raw.tolist(),vector_norm=norm,angle_deg=angle,score=float(score)))
                rows.append(dict(id=r['id'],factor=factor,coordinate_frame='original_image_xy',conversion_status='passed',isotropic_resize_check=True,predictions=pred))
            if (i+1)%40==0:print('seed',seed,'images',i+1,'/240',flush=True)
        target=O/f'predictions_{seed}.json';target.write_text(json.dumps(dict(seed=seed,checkpoint_sha256=digest,environment=environment,rows=rows),indent=2),encoding='utf-8')
        del model
        print('saved',target.name,len(rows),flush=True)
if __name__=='__main__':main()

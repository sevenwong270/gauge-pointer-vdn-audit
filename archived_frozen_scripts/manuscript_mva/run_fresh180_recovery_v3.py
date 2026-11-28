"""Fresh180 fixed inference/evaluation. Never accesses Pointer-10K images or labels."""
from pathlib import Path
import argparse, csv, hashlib, json, math, sys, traceback, datetime, shutil
from fresh180_reporting import make_detail, summarize_groups

P=Path(__file__).resolve().parent.parent
R=P/'fresh_capture_20261117'
F=R/'total_freeze_20261122'
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d): p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--confirmed-config-sha256',required=True,help='Use only after user confirms the pre-inference freeze.')
    args=parser.parse_args()
    assert args.confirmed_config_sha256==sha(F/'inference_config.json')
    freeze=read(F/'manifest.json')
    for rel,digest in freeze['files'].items(): assert sha(P/rel)==digest,rel
    config=read(F/'inference_config.json')
    assert config['crop_factors']==[1.0]
    assert config['seeds']==[20261112,20261113,20261114]
    rois=read(F/'inference_rois.json')
    assert len(rois)==180 and len({r['id'] for r in rois})==180
    for r in rois: assert sha(R/'annotation180/images'/f"{r['id']}.jpg")==r['image_sha256']
    import cv2,numpy as np,torch,torchvision
    from PIL import Image
    from types import SimpleNamespace as S
    sys.path.insert(0,str(P/'crossdataset_vdn_v1'))
    # Original module has no main side effects; imports exact legacy geometry and decoder.
    from run_cross_inference import geometry,get_vdn_resnet,get_peaks_by_local_maximum,affine_transform
    from cross_core import choose,angle_error
    expected=read(F/'environment_verified.json')
    assert torch.__version__==expected['torch'] and torchvision.__version__==expected['torchvision']
    assert np.__version__==expected['numpy'] and cv2.__version__==expected['opencv']
    assert torch.version.cuda==expected['cuda'] and torch.cuda.get_device_name(0)==expected['gpu']
    for seed in config['seeds']:
        ck=config['checkpoints'][str(seed)]
        assert sha(Path(ck['path']))==ck['sha256']
    out=R/'fixed_inference_results_v3'
    out.mkdir(exist_ok=False)  # Never overwrite previous predictions or retry silently.
    save(out/'run_record.json',{'configuration_sha256':args.confirmed_config_sha256,'total_freeze_manifest_sha256':sha(F/'manifest.json'),'environment':expected,'Pointer10K_test_accessed':False,'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'state':'running'})
    previous=R/'fixed_inference_results_v1'
    seed12=previous/'predictions_20261112.json'
    assert sha(seed12)==(previous/'predictions_20261112.sha256').read_text().split()[0]
    assert len(read(seed12)['rows'])==180 and read(seed12)['checkpoint_sha256']==config['checkpoints']['20261112']['sha256']
    shutil.copy2(seed12,out/seed12.name)
    shutil.copy2(previous/'predictions_20261112.sha256',out/'predictions_20261112.sha256')
    print('raw_predictions_reused_verified 20261112',sha(seed12),flush=True)
    cfg=S(MODEL=S(NUM_JOINTS=1,STYLE='pytorch',INIT_WEIGHTS=False,PRETRAINED='',EXTRA=S(NUM_LAYERS=18,DECONV_WITH_BIAS=False,NUM_DECONV_LAYERS=3,NUM_DECONV_FILTERS=[256]*3,NUM_DECONV_KERNELS=[4]*3,FINAL_CONV_KERNEL=1)))
    tf=torchvision.transforms.Compose([torchvision.transforms.ToTensor(),torchvision.transforms.Normalize([.485,.456,.406],[.229,.224,.225])])
    for seed in config['seeds']:
        if seed==20261112:
            continue
        torch.manual_seed(seed);torch.cuda.manual_seed_all(seed);np.random.seed(seed)
        torch.backends.cudnn.benchmark=False
        model=get_vdn_resnet(cfg,False).cuda().eval()
        ck=config['checkpoints'][str(seed)]
        model.load_state_dict(torch.load(ck['path'],map_location='cpu')['state_dict'])
        rows=[]
        with torch.no_grad():
            for i,r in enumerate(rois):
                print('forward_start',seed,r['id'],flush=True)
                im=cv2.imread(str(R/'annotation180/images'/f"{r['id']}.jpg"),cv2.IMREAD_COLOR|cv2.IMREAD_IGNORE_ORIENTATION)
                assert im is not None and im.shape[:2]==(r['height'],r['width'])
                forward,inverse=geometry(r['bbox'],r['width'],r['height'],1.)
                assert abs(np.linalg.norm(forward[:,0])-np.linalg.norm(forward[:,1]))<1e-8
                patch=cv2.warpAffine(im,forward,(384,384),flags=cv2.INTER_LINEAR)
                heat,vec=model(tf(Image.fromarray(patch)).unsqueeze(0).cuda())
                preds=[];failure=None
                if not (torch.isfinite(heat).all() and torch.isfinite(vec).all()):
                    failure='nonfinite_model_output'
                    print('TECHNICAL_FAILURE',seed,r['id'],failure,'retained as invalid; no retry',flush=True)
                else:
                    peaks,scores=get_peaks_by_local_maximum(heat[0,0].cpu().numpy().copy())
                    field=vec[0].cpu().numpy()
                    for order,(p,score) in enumerate(list(zip(peaks,scores))[:3]):
                        raw=field[:,p[1],p[0]];norm=float(np.linalg.norm(raw));v=inverse[:,:2]@raw
                        angle=float(math.degrees(math.atan2(v[1],v[0]))%360) if norm>1e-6 else None
                        preds.append(dict(author_order=order,peak_xy=p.tolist(),tip_xy=affine_transform(p,inverse).tolist(),raw_vector_xy=raw.tolist(),vector_norm=norm,angle_deg=angle,score=float(score)))
                rows.append(dict(id=r['id'],factor=1.,coordinate_frame='original_image_xy',predictions=preds,failure_reason=failure))
                if (i+1)%30==0:print('seed',seed,'images',i+1,'/180',flush=True)
        target=out/f'predictions_{seed}.json'
        save(target,dict(seed=seed,checkpoint_sha256=ck['sha256'],rows=rows))
        digest=sha(target)
        (out/f'predictions_{seed}.sha256').write_text(digest+'  '+target.name+'\n',encoding='utf-8')
        print('raw_predictions_saved_and_hashed',seed,digest,flush=True)
        del model
    # Only now load B/C and group labels for scoring. No re-selection using truth.
    truths={r['id']:r for r in read(F/'evaluation_truths_private.json')}
    zoom={r['id']:r for r in read(F/'evaluation_zoom_metadata.json')}
    details=[]
    for seed in config['seeds']:
        prediction_file=out/f'predictions_{seed}.json'
        assert sha(prediction_file)==(out/f'predictions_{seed}.sha256').read_text().split()[0]
        for row in read(prediction_file)['rows']:
            t=truths[row['id']]
            for mode,threshold in config['modes'].items():
                details.append(make_detail(row,t,seed,mode,threshold,choose,angle_error,zoom[row['id']]))
    summaries=summarize_groups(details,config['seeds'],config['modes'],config['evaluation']['meter_settings'])
    assert len(details)==1080 and len(summaries)==2016
    save(out/'per_image_evaluation.json',details);save(out/'summary.json',summaries)
    with (out/'summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(summaries[0]));writer.writeheader()
        for row in summaries:writer.writerow(dict(row,failure_reasons=json.dumps(row['failure_reasons'])))
    record=read(out/'run_record.json')
    record.update(state='completed',finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),forward_passes=360,unique_prediction_rows=540,reused_seed12_rows=180,attempt='recovery_v3',prior_attempt='fixed_inference_results_v1',technical_nonfinite_images=sum(r['failure_reason']=='nonfinite_model_output' for seed in config['seeds'] for r in read(out/f'predictions_{seed}.json')['rows']))
    save(out/'run_record.json',record)
    save(out/'output_sha256.json',{p.name:sha(p) for p in out.iterdir() if p.is_file()})
    print('Completed recovery-v3 Fresh180 inference and evaluation. Pointer-10K test untouched.',flush=True)

if __name__=='__main__':
    try:
        main()
    except BaseException as exc:
        traceback.print_exc()
        failure=R/'fixed_inference_results_v3'/'technical_failure.json'
        if failure.parent.exists() and not failure.exists():
            save(failure,{'state':'failed_no_automatic_retry','time_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'exception':repr(exc),'traceback':traceback.format_exc()})
        raise

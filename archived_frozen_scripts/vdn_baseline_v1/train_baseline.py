"""Development baseline training; author loader/model/targets, transparent wrapper."""
import os,sys,json,time,hashlib,traceback
from pathlib import Path
R=Path(__file__).resolve().parent
seed=int(sys.argv[1]) if len(sys.argv)>1 else 20261112
run=R/f'run_{seed}';run.mkdir(exist_ok=True)
resume_path=sys.argv[2] if len(sys.argv)>2 else None
if (run/'status.json').exists() and not resume_path:raise RuntimeError('Existing run; explicit recovery required')
def status(value):
 tmp=run/'status.tmp';tmp.write_text(json.dumps(value,indent=2));tmp.replace(run/'status.json')
try:
 source=R.parent/'vdn_smoke/full_loader_probe.py'
 # Reuse verified setup only, without running the parity or one-epoch probe.
 setup=source.read_text().split('checks=[]')[0]
 setup=setup.replace('root=Path(__file__).resolve().parent;',"root=Path('/opt/gauge_research/vdn_smoke');")
 exec(setup)
 # setup defines root as vdn_smoke; run/R remain the baseline artifact directory.
 random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
 model=get_vdn_resnet(cfg,True).cuda();opt=torch.optim.Adam(model.parameters(),lr=.001)
 scheduler=torch.optim.lr_scheduler.MultiStepLR(opt,[140,190],gamma=.1)
 train_loader=torch.utils.data.DataLoader(train,batch_size=8,shuffle=True,num_workers=0)
 val_loader=torch.utils.data.DataLoader(val,batch_size=8,shuffle=False,num_workers=0)
 checkpoint_dir=Path('/opt/vdn_assets')/f'baseline_v1_{seed}';checkpoint_dir.mkdir(exist_ok=True)
 assert len(train)==3753 and len(val)==1083
 start_epoch=0
 if resume_path:
  checkpoint=Path(resume_path)
  digest=hashlib.sha256(checkpoint.read_bytes()).hexdigest()
  pause=json.loads((R/'pause_manifest.json').read_text())
  assert digest==pause['sha256'], 'Resume checkpoint hash mismatch'
  saved=torch.load(checkpoint,map_location='cpu')
  assert saved['seed']==seed
  start_epoch=saved['epoch_zero_based']+1
  assert start_epoch==pause['resume_from_epoch_zero_based']
  rows=[json.loads(s) for s in (run/'epochs.jsonl').read_text().splitlines() if s.strip()]
  assert [r['epoch_zero_based'] for r in rows]==list(range(start_epoch)), 'Epoch history mismatch'
  model.load_state_dict(saved['state_dict']);opt.load_state_dict(saved['optimizer']);scheduler.load_state_dict(saved['scheduler'])
  torch.set_rng_state(saved['torch_rng']);torch.cuda.set_rng_state_all(saved['cuda_rng'])
  np.random.set_state(saved['numpy_rng']);random.setstate(saved['python_rng'])
  event={'checkpoint':str(checkpoint),'sha256':digest,'start_epoch_zero_based':start_epoch,'seed':seed,'lr':opt.param_groups[0]['lr'],'restored':['model','optimizer','scheduler','torch_rng','cuda_rng','numpy_rng','python_rng']}
  with (run/'resume_events.jsonl').open('a') as f:f.write(json.dumps(event)+'\n')
  print('RESUME '+json.dumps(event),flush=True)
 torch.cuda.reset_peak_memory_stats();started=time.time()
 for epoch in range(start_epoch,200):
  row={'epoch_zero_based':epoch,'seed':seed,'lr':opt.param_groups[0]['lr'],'vector_weight':epoch/200}
  for phase,loader in [('train',train_loader),('val',val_loader)]:
   model.train(phase=='train');tot=np.zeros(2);seen=0;begin=time.time()
   for step,(x,hm,vm,meta) in enumerate(loader):
    x=x.cuda();hm=hm.cuda();vm=vm.squeeze(1).cuda()
    with torch.set_grad_enabled(phase=='train'):
     oh,ov=model(x);hl=(oh-hm).square().mean();vl=(ov-vm).square().mean();loss=hl+epoch/200*vl
     assert torch.isfinite(loss)
     if phase=='train':opt.zero_grad(set_to_none=True);loss.backward();opt.step()
    tot+=np.array([float(hl.detach()),float(vl.detach())])*len(x);seen+=len(x)
    if step%100==0:status({'state':'running','seed':seed,'epoch_zero_based':epoch,'phase':phase,'batch':step,'samples':seen,'elapsed_seconds':time.time()-started})
   row[phase]={'samples':seen,'heatmap_mse':tot[0]/seen,'vector_mse':tot[1]/seen,'seconds':time.time()-begin}
   if phase=='train':scheduler.step()
  print(json.dumps(row),flush=True)
  with (run/'epochs.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
  if (epoch+1)%10==0:
   p=checkpoint_dir/f'epoch_{epoch+1:03d}.pth';tmp=p.with_suffix('.tmp')
   torch.save({'state_dict':model.state_dict(),'optimizer':opt.state_dict(),'scheduler':scheduler.state_dict(),'epoch_zero_based':epoch,'seed':seed,'torch_rng':torch.get_rng_state(),'cuda_rng':torch.cuda.get_rng_state_all(),'numpy_rng':np.random.get_state(),'python_rng':random.getstate()},tmp);tmp.replace(p)
   with (run/'checkpoints.jsonl').open('a') as f:f.write(json.dumps({'epoch':epoch+1,'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})+'\n')
 status({'state':'complete','seed':seed,'epochs':200,'elapsed_seconds':time.time()-started,'peak_allocated_MiB':torch.cuda.max_memory_allocated()/2**20,'final_checkpoint':str(p)})
except BaseException:
 status({'state':'failed','seed':seed,'error':traceback.format_exc()});raise

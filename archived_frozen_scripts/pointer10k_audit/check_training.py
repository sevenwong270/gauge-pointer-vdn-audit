import json,zipfile,collections,random,itertools
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parent
inventory=json.loads((R/'file_hashes_and_decode_2026-11-12.json').read_text(encoding='utf-8'))
rows=[x for x in inventory['members'] if 'decoded' in x]
def split(p): return p.split('/images/')[1].split('/')[0] if '/images/' in p else 'other'
groups=collections.defaultdict(list)
for x in rows:groups[x['sha256']].append(x['path'])
exact=[v for v in groups.values() if len({split(p) for p in v})>1]
report={'image_directory_counts':dict(collections.Counter(split(x['path']) for x in rows)),'cross_split_exact_groups':exact}
with zipfile.ZipFile(R.parent/'datasets/Pointer-10K.zip') as z:
 base='Database/Done/pointer_10k/'
 # Read train only; other split references come from previous metadata inventory.
 train=json.loads(z.read(base+'annotations/ann_train_pointer.json'))
 referenced={f"{s}_pointer/{i:012d}.jpg" for s,d in inventory['splits'].items() for i in d['image_ids']}
 report['unreferenced_image_paths']=[x['path'] for x in rows if '/images/' in x['path'] and x['path'].split('/images/')[1] not in referenced]
 dims={x['id']:(x['width'],x['height']) for x in train['images']}
 vis=[collections.Counter() for _ in range(3)];outside=[0,0,0];mid=[]
 for a in train['annotations']:
  p=np.array(a['keypoints']).reshape(3,3);w,h=dims[a['image_id']]
  for j in range(3):
   vis[j][int(p[j,2])]+=1
   outside[j]+=int(not(0<=p[j,0]<w and 0<=p[j,1]<h))
  mid.append(float(np.linalg.norm(p[1,:2]-(p[0,:2]+p[2,:2])/2)))
 report['training']={'v_counts':[dict(v) for v in vis],'out_of_bounds_instances_by_point':outside,'midpoint_deviation_px':{'median':float(np.median(mid)),'max':max(mid),'within_1px':sum(v<=1 for v in mid)},'instances_per_image':dict(collections.Counter(collections.Counter(a['image_id'] for a in train['annotations']).values()))}
 chosen=random.Random(20261112).sample(sorted(train['images'],key=lambda x:x['id']),50)
 sheet=np.full((10*220,5*300,3),255,np.uint8)
 for k,item in enumerate(chosen):
  im=cv2.imdecode(np.frombuffer(z.read(base+'images/train_pointer/'+item['file_name']),np.uint8),1)
  sc=min(300/im.shape[1],190/im.shape[0]);im=cv2.resize(im,None,fx=sc,fy=sc)
  for a in train['annotations']:
   if a['image_id']!=item['id']:continue
   p=np.array(a['keypoints']).reshape(3,3)[:,:2]*sc;p=np.rint(p).astype(int)
   cv2.arrowedLine(im,tuple(p[2]),tuple(p[0]),(255,0,255),1,tipLength=.2)
   for j,c in enumerate(((0,0,255),(0,180,0),(255,0,0))):cv2.circle(im,tuple(p[j]),3,c,-1)
  y,x=(k//5)*220,(k%5)*300;sheet[y:y+im.shape[0],x:x+im.shape[1]]=im
  cv2.putText(sheet,str(item['id']),(x+5,y+210),0,.5,(0,0,0),1)
 cv2.imencode('.jpg',sheet)[1].tofile(R/'training_50_annotations.jpg')
 report['visualization']={'seed':20261112,'ids':[x['id'] for x in chosen],'legend':'red tip; green midpoint; blue tail; magenta arrow tail to tip'}
 hashes=[]
 for x in rows:
  im=cv2.imdecode(np.frombuffer(z.read(x['path']),np.uint8),0)
  d=cv2.dct(cv2.resize(im,(32,32)).astype(np.float32))[:8,:8].flatten();bits=d>np.median(d[1:]);bits[0]=False
  hashes.append(sum(int(v)<<i for i,v in enumerate(bits)))
 near=[]
 for i,x in enumerate(rows):
  for j in range(i):
   if split(x['path'])==split(rows[j]['path']):continue
   distance=(hashes[i]^hashes[j]).bit_count()
   if distance<=4:near.append({'a':rows[j]['path'],'b':x['path'],'hamming':distance,'exact':x['sha256']==rows[j]['sha256']})
 report['phash']={'algorithm':'32x32 grayscale DCT top8x8 median; DC bit cleared','threshold':4,'candidate_pairs':near,'note':'Candidates require visual confirmation; not automatic duplicates.'}
(R/'training_and_overlap_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k not in ('phash','cross_split_exact_groups','visualization')},ensure_ascii=False));print('exact cross-split groups',len(exact),'near candidates',len(near))

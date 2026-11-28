import shutil,re,difflib,json,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent;source=root/'VectorDetectionNetwork-master';target=root/'eval_compat'
shutil.copytree(source,target,dirs_exist_ok=True)
patch='';changed=[]
for path in [target/'compiled/pycocotools/pycocotools/cocoeval.py',target/'libs/dataset/PointerDataset.py',target/'compiled/keypoints/nms/nms.py',target/'compiled/pycocotools/pycocotools/_mask.pyx',target/'compiled/pycocotools/pycocotools/coco.py']:
 old=path.read_text();new=re.sub(r'\bnp\.float\b','float',old)
 if path.name=='_mask.pyx':
  new=new.replace('# distutils: sources = ../common/maskApi.c','# maskApi.c supplied explicitly by build_author_mask.py')
 if path.name=='coco.py':
  imports=['import matplotlib.pyplot as plt','from matplotlib.collections import PatchCollection','from matplotlib.patches import Polygon']
  for line in imports:new=new.replace(line+'\n','')
  new=new.replace('    def showAnns(self, anns):','    def showAnns(self, anns):\n'+''.join('        '+line+'\n' for line in imports))
 if path.name=='nms.py':
  new=new.replace('from .cpu_nms import cpu_nms','def cpu_nms(*args, **kwargs):\n    from .cpu_nms import cpu_nms as implementation\n    return implementation(*args, **kwargs)')
  new=new.replace('from .gpu_nms import gpu_nms','def gpu_nms(*args, **kwargs):\n    from .gpu_nms import gpu_nms as implementation\n    return implementation(*args, **kwargs)')
 if old!=new:
  rel=str(path.relative_to(target)).replace('\\','/');path.write_text(new)
  patch+=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel));changed.append(rel)
(root/'official_eval_compat.patch').write_text(patch)
(root/'official_eval_compat_manifest.json').write_text(json.dumps({'commit':'68afe1efbdb35d3196d9a6243bfac8e5c9de5ceb','changed':changed,'patch_sha256':hashlib.sha256(patch.encode()).hexdigest(),'scope':'np.float builtin alias replacement; defer unused CPU/GPU bbox NMS imports; OKS NMS/evaluation formulas unchanged'},indent=2))

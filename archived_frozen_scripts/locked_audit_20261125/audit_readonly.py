"""Read locked JSON only; never imports model code or writes source results.
Output directory must be new. Matching enumerates <=3 predictions, using the
frozen maximum-cardinality/minimum-distance objective; ties fail explicitly.
"""
from pathlib import Path
import json, hashlib, math, argparse
from decimal import Decimal, ROUND_HALF_UP
P=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);args=ap.parse_args()
O=Path(args.output).resolve();O.mkdir(exist_ok=False)
sources={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(n):
 p=P/n;sources[str(p)]=sha(p);return json.loads(p.read_text(encoding='utf-8-sig'))
def txt(n):
 p=P/n;sources[str(p)]=sha(p);return p.read_text(encoding='utf-8-sig')
def save(n,x):(O/n).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
def rnd(v,d):return format(Decimal(str(v)).quantize(Decimal(1).scaleb(-d),rounding=ROUND_HALF_UP),'f')
def table(n,title,rows):
 keys=list(rows[0]) if rows else []
 text=title+'\n\n'+'| '+' | '.join(keys)+' |\n| '+' | '.join('---' for _ in keys)+' |\n'
 text+='\n'.join('| '+' | '.join(str(r[k]).replace('|','/') for k in keys)+' |' for r in rows)
 (O/n).write_text(text+'\n',encoding='utf-8')
A='pointer10k_final_confirmation_20261124';C=A+'/completed_report'
# Protect all existing test artifacts, including report hashes, not just inputs.
protected={str(p):sha(p) for p in (P/A).rglob('*') if p.is_file()}
checks=read(C+'/completion_checks.json');fm=read(C+'/fixed_metrics.json');aps=read(C+'/official_default_AP_AR.json')
report=txt(C+'/固定测试结果报告.md');flow=read('pointer10k_entry_freeze_20261123/test_instance_flow.json')
assert flow['images']==539 and flow['raw_instances']==flow['angle_evaluation_instances']==685
assert all(flow[k]==0 for k in ['missing_tail_first_removed','then_visibility_removed'])
assert '原始539图685实例' in report
integrity=[];events=[];match_checks=[]
def matches(row,preds):
 gt=row['truth']; choices=[]
 def walk(i,used,pairs,total):
  if i==len(preds):choices.append(((-len(pairs),total),pairs));return
  walk(i+1,used,pairs,total)
  for j,g in enumerate(gt):
   d=math.dist(preds[i]['tip'],g['tip'])/row['diagonal']
   if j not in used and d<=.02:walk(i+1,used|{j},pairs+[(i,j)],total+d)
 walk(0,set(),[],0.);choices.sort(key=lambda x:x[0]);best=choices[0]
 assert sum(c[0]==best[0] for c in choices)==1,('ambiguous matching',row['id'])
 return best[1]
for ch in checks['models']:
 seed=ch['seed'];role=ch['role'];group='dedup_primary' if role=='主表：去重' else 'fullsplit_optional_pending_confirmation'
 folder=A+'/test_results/'+group+'_'+str(seed);pn=folder+'/predictions.json';raw=read(pn);sel=read(folder+'/selections.json');metrics=read(folder+'/metrics.json')
 actual=sources[str(P/pn)];side=txt(folder+'/predictions.sha256').split()[0]
 ni=len(raw['rows']);nt=sum(len(r['truth']) for r in raw['rows'])
 assert ni==len({r['id'] for r in raw['rows']})==ch['images']==539
 assert nt==ch['truth_instances']==685 and actual==side==ch['raw_prediction_sha256']
 assert raw['split']=='test' and raw['model']['seed']==seed
 assert sum(len(r['predictions']) for r in raw['rows'])==ch['decoded_peaks']
 assert {g['annotation_id'] for r in raw['rows'] for g in r['truth']}==set(flow['official_area_ranges']['OKS']['all']['annotation_ids'])
 for branch,m in metrics['fixed_branches'].items():
  f=next(x for x in fm if x['seed']==seed and x['role']==role and x['branch']==branch)
  assert all(f[k]==v for k,v in m.items()) and m['matched']+m['false_negative']==685
  if branch.startswith('post_nms/'):
   line=f"|{seed}|{branch.split('/')[1]}|{m['n_valid']}/685|{100*m['coverage']:.4f}|{m['matched']}/{m['false_positive']}/{m['false_negative']}|{m['n_invalid_direction']}|"+'|'.join(f"{m[k]:.6f}" for k in ['mae_deg','median_deg','p90_deg','p95_deg','max_deg'])+'|'+'/'.join(str(m['counts_over_deg'][k]) for k in ['5','10','20'])+'|'
   assert line in report
 a=next(x for x in aps if x['seed']==seed and x['role']==role)
 assert a['OKS']==metrics['official_default_AP'][0] and a['VDS']==metrics['official_default_AP'][1]
 assert f"|{role}|{seed}|{a['OKS']['AP']:.6f}|{a['VDS']['AP']:.6f}|{a['OKS']['AR']:.6f}|{a['VDS']['AR']:.6f}|" in report
 integrity.append(dict(role=role,seed=seed,images=ni,instances=nt,SHA256=actual,path=str(P/pn),status='PASS'))
 if group!='dedup_primary':continue
 sd={x['image_id']:x for x in sel['post_nms/default']};st={x['image_id']:x for x in sel['post_nms/threshold063']};errors=[];nmatch=0
 for row in raw['rows']:
  preds=[p for p in row['predictions'] if p['author_order'] in sd[row['id']]['author_orders']]
  assert [p['tip'] for p in preds]==sd[row['id']]['tips']
  for i,j in matches(row,preds):
   p=preds[i];g=row['truth'][j];nmatch+=1
   e=abs((p['angle_deg']-g['angle_deg']+180)%360-180);errors.append(e)
   if e>20:
    filtered=p['author_order'] not in st[row['id']]['author_orders'];assert filtered==(p['score']<.63)
    events.append(dict(seed=seed,image_id=row['id'],instance_id=g['annotation_id'],truth_angle_deg=g['angle_deg'],prediction_angle_deg=p['angle_deg'],absolute_circular_error_deg=e,raw_peak_score=p['score'],filtered_in_063=filtered,author_order=p['author_order'],source=str(P/pn)))
 m=metrics['fixed_branches']['post_nms/default']
 assert nmatch==m['matched']==m['n_valid'] and max(errors)==m['max_deg']
 assert abs(sum(errors)/len(errors)-m['mae_deg'])<1e-12
 assert all(sum(e>int(k) for e in errors)==v for k,v in m['counts_over_deg'].items())
 assert 2*sum(e<=10 for e in errors)/(685+m['matched']+m['false_positive'])==m['joint']['10']['f1']
 match_checks.append(dict(seed=seed,matched=nmatch,count_over20=sum(e>20 for e in errors),count_over90=sum(e>90 for e in errors)))
save('01_integrity.json',dict(models=integrity,flow=flow,report_consistent=True))
table('01_完整性核对.md','# Pointer-10K 完整性核对：6/6通过。实际文件名为各模型目录 predictions.json。',integrity)
notice='基于已锁定测试结果的描述性展示，不用于调整任何设置'
sets=[{(e['image_id'],e['instance_id']) for e in events if e['seed']==s} for s in [20261112,20261113,20261114]]
stats=dict(notice=notice,per_seed=match_checks,unique_images=len({e['image_id'] for e in events}),unique_instances=len(set.union(*sets)),intersection_instances=sorted(set.intersection(*sets)),intersection_count=len(set.intersection(*sets)),over90_total=sum(e['absolute_circular_error_deg']>90 for e in events))
assert [x['count_over20'] for x in match_checks]==[5,6,8]
save('02_over20_instances.json',dict(summary=stats,instances=events));save('02_over90_instances.json',[e for e in events if e['absolute_circular_error_deg']>90])
table('02_大误差实例.md','# '+notice+'\n\n'+json.dumps(stats,ensure_ascii=False),events)
diff=[]
def adddiff(split,seed,metric,left,right,source,keys):
 v=Decimal(str(left))-Decimal(str(right));diff.append(dict(split=split,seed=seed,metric=metric,full=str(left),dedup=str(right),difference_exact=str(v),d6=rnd(v,6),d4=rnd(v,4),d3=rnd(v,3),source=str(P/source),keys=keys))
for seed in [20261112,20261113,20261114]:
 for metric in ['OKS','VDS']:
  x=[next(a for a in aps if a['seed']==seed and a['role']==role)[metric]['AP'] for role in ['补充：完整划分','主表：去重']]
  adddiff('test',seed,metric+' AP',*x,C+'/official_default_AP_AR.json',f'[seed={seed},role].{metric}.AP')
 x=[next(a for a in fm if a['seed']==seed and a['role']==role and a['branch']=='post_nms/default')['joint']['10']['f1'] for role in ['补充：完整划分','主表：去重']]
 adddiff('test',seed,'Joint F1@10',*x,C+'/fixed_metrics.json',f'[seed={seed},role,branch=post_nms/default].joint.10.f1')
for metric in ['OKS','VDS','Joint F1@10']:
 vals=[a[metric]['AP'] for a in aps if a['role']=='主表：去重'] if metric!='Joint F1@10' else [a['joint']['10']['f1'] for a in fm if a['role']=='主表：去重' and a['branch']=='post_nms/default']
 adddiff('test_range_max_minus_min','three seeds',metric,max(vals),min(vals),C+('/official_default_AP_AR.json' if metric!='Joint F1@10' else '/fixed_metrics.json'),'dedup max - min; full/dedup columns here mean max/min')
pairpath='vdn_fullsplit_v1/evaluation_three_seed/paired_results.json'
for i,r in enumerate(read(pairpath)['rows']):
 for metric in ['OKS','VDS']:adddiff('validation/'+r['group'],r['seed'],metric+' AP',r['fullsplit_'+metric],r['dedup_'+metric],pairpath,f'rows[{i}].fullsplit_{metric} - dedup_{metric}')
save('03_training_split_differences.json',diff);table('03_训练划分差值.md','# 完整划分−去重；十进制已保存数值相减，ROUND_HALF_UP。极差行=最大−最小。验证种子12曾恢复训练。',diff)
trace=[]
def tr(label,value,path,key,unit,decimals=2):trace.append(dict(item=label,exact=str(value),rounded=rnd(value,decimals),unit=unit,source=str(P/path),key=key))
vp='vdn_baseline_v1/raw_postnms_joint_comparison.json';v=read(vp)
txt('vdn_baseline_v1/compare_postnms.py');txt('vdn_baseline_v1/evaluate_validation.py')
for b in ['raw','author_post_nms']:
 for gate in ['0.01','0.03']:
  val=v[b][gate]['joint']['10']['f1'];tr('validation seed12 '+b+' gate='+gate,val,vp,f'{b}.{gate}.joint.10.f1','fraction',6);tr('validation seed12 '+b+' gate='+gate,Decimal(str(val))*100,vp,f'100 * {b}.{gate}.joint.10.f1','%',1)
for seed in [20261112,20261113,20261114]:
 rows={a['branch']: (i,a) for i,a in enumerate(fm) if a['seed']==seed and a['role']=='主表：去重'}
 i,d=rows['post_nms/default'];j,t=rows['post_nms/threshold063']
 for metric in ['joint','coverage']:
  key='joint.10.f1' if metric=='joint' else 'coverage';dv=d['joint']['10']['f1'] if metric=='joint' else d['coverage'];tv=t['joint']['10']['f1'] if metric=='joint' else t['coverage']
  for idx,val in [(i,dv),(j,tv)]:tr(f'test {seed} {metric} '+('default' if idx==i else '0.63'),val,C+'/fixed_metrics.json',f'[{idx}].{key}','fraction',6)
  tr(f'test {seed} {metric} 0.63-default',(Decimal(str(tv))-Decimal(str(dv)))*100,C+'/fixed_metrics.json',f'100 * ([{j}].{key} - [{i}].{key})','percentage points')
fp='fresh_capture_20261117/fixed_inference_results_v3/summary.json'
for i,r in enumerate(read(fp)):
 if r['mode']=='default' and r['level']=='all' and r['stratum_field']=='none':
  assert r['n_valid']==180
  for k in ['median_deg','max_deg']:tr('fresh180 '+str(r['seed'])+' '+k,r[k],fp,f'[{i}].{k}','degrees')
qp='fresh_capture_20261117/annotation_quality_20261122/results.json';q=read(qp);assert q['repeat_summary']['valid_n']==30
tr('blind repeat30 median',q['repeat_summary']['median_deg'],qp,'repeat_summary.median_deg','degrees')
save('04_abstract_provenance.json',trace);table('04_摘要数字溯源.md','# 摘要数字溯源\n\n90.2%→94.3% 对应 raw；post-NMS 为90.3%→94.4%。百分点变化不是相对百分比。',trace)
assert all(sha(Path(p))==s for p,s in protected.items())
assert all(sha(Path(p))==s for p,s in sources.items())
save('source_sha256.json',sources);save('source_preservation.json',dict(all_unchanged=True,protected_files=len(protected),read_sources=len(sources)))
save('output_sha256.json',{p.name:sha(p) for p in O.iterdir() if p.is_file()})
print(json.dumps(dict(integrity='6/6 PASS',events=stats,trace=trace),ensure_ascii=False))

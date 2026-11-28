from pathlib import Path
import sys,json,csv,io,hashlib,re,copy
from decimal import Decimal,ROUND_HALF_UP
sys.dont_write_bytecode=True
P=Path('/opt/gauge_research'); OLD=P/'paper_tables_and_audit_20261127'; OUT=Path(__file__).parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
before={}
def read(p):
 p=Path(p);k=str(p)
 if k not in before:before[k]=sha(p)
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==before[k]
 return b.decode('utf-8-sig')
def load(p):return json.loads(read(p),parse_int=str,parse_float=str)
oldledger=json.loads(read(OLD/'source_before.json'))
for p,h in oldledger.items():
 before[p]=sha(p);assert before[p]==h,('old source changed',p)
for p in OLD.iterdir():
 if p.is_file():before[str(p)]=sha(p)
sys.path.insert(0,str(OLD))
import evidence as E
import build_tables
tables=copy.deepcopy(E.TABLES)
fixedp=P/'pointer10k_final_confirmation_20261124/completed_report/fixed_metrics.json'
rawp=fixedp.parent/'raw描述分支.md'
comparisonp=P/'fresh_capture_20261117/seed12_consistency_20261123/comparison.json'
summaryp=P/'fresh_capture_20261117/fixed_inference_results_v3/summary.json'
fixed=load(fixedp);rawtext=read(rawp);comparison=load(comparisonp);summary=load(summaryp)
def source(p,path,value):return dict(file=str(p),json_path=path,exact=value,sha256=before[str(p)])
def leaves(x,path=''):
 if isinstance(x,dict):
  for k,v in x.items():yield from leaves(v,path+'['+json.dumps(k,ensure_ascii=False)+']')
 elif isinstance(x,list):
  for i,v in enumerate(x):yield from leaves(v,path+'['+str(i)+']')
 else:yield path,x
checks=[];diffs=[];raw_md_checks=[]
for role in ['主表：去重','补充：完整划分']:
 for seed in E.SEEDS:
  for mode in ['default','threshold063']:
   ii=[i for i,r in enumerate(fixed) if r['role']==role and r['seed']==seed and r['branch']=='raw/'+mode]
   jj=[i for i,r in enumerate(fixed) if r['role']==role and r['seed']==seed and r['branch']=='post_nms/'+mode]
   assert len(ii)==len(jj)==1
   i,j=ii[0],jj[0];a=dict(leaves(fixed[i]));b=dict(leaves(fixed[j]));assert a.keys()==b.keys()
   changed=[]
   for k in a:
    if k=='["branch"]':continue
    if a[k]!=b[k]:
     changed.append(k);diffs.append(dict(role=role,seed=seed,mode=mode,field=k,raw=source(fixedp,'$['+str(i)+']'+k,a[k]),post_nms=source(fixedp,'$['+str(j)+']'+k,b[k])))
   checks.append(dict(role=role,seed=seed,mode=mode,raw_index=i,post_nms_index=j,fields_compared=len(a)-1,all_fields_equal=not changed,differing_fields=changed))
   matches=[(n,l) for n,l in enumerate(rawtext.splitlines(),1) if l.startswith('|'+role+'|'+seed+'|raw/'+mode+'|')];assert len(matches)==1
   n,l=matches[0];parts=l.strip('|').split('|');r=fixed[i]
   expect=[role,seed,r['branch'],r['n_valid']+'/'+r['n_truth'],E.rnd(r['coverage'],4,'100'),'/'.join(r[k] for k in ['matched','false_positive','false_negative']),r['n_invalid_direction']]+[E.rnd(r[k],6) for k in ['mae_deg','median_deg','p90_deg','p95_deg','max_deg']]+['/'.join(r['counts_over_deg'][k] for k in ['5','10','20'])]
   raw_md_checks.append(dict(line=n,json_index=i,match=parts==expect,original=l,expected=expect))
assert all(c['all_fields_equal'] for c in checks if not(c['role']=='补充：完整划分' and c['seed']=='20261112' and c['mode']=='default'))
special=next(c for c in checks if not c['all_fields_equal'])
assert fixed[special['raw_index']]['false_positive']=='95' and fixed[special['post_nms_index']]['false_positive']=='93'
assert all(x['match'] for x in raw_md_checks)
repeat=[]
for key,kid in [('angle_different_count','K0868'),('score_different_count','K0869')]:
 e=E.CAT[kid];assert comparison[key]==e['exact'];repeat.append(dict(field=key,original=source(comparisonp,'$["'+key+'"]',comparison[key]),core=e,identical=True))
position_exact_level=[i for i,r in enumerate(summary) if r.get('level')=='position']
positions=[(i,r) for i,r in enumerate(summary) if r.get('stratum_field')=='position' and r.get('meter')=='all' and r.get('setting')=='all']
liquid_all=[(i,r) for i,r in enumerate(summary) if r.get('stratum_field')=='needle_crosses_interface' and r.get('meter') in ['all','M025','M25']]
liquid=[(i,r) for i,r in liquid_all if r.get('setting')=='all']
assert len([r for i,r in positions if r['mode']=='default'])==15
fields=['seed','mode','level','meter','setting','stratum_field','stratum_value','n_truth','n_valid','mae_deg','median_deg']
def extraction(items):return [dict(**{k:r.get(k) for k in fields},source_file=str(summaryp),row_json_path='$['+str(i)+']',mae_json_path='$['+str(i)+']["mae_deg"]',median_json_path='$['+str(i)+']["median_deg"]',source_sha256=before[str(summaryp)]) for i,r in items]
extract=extraction(positions+liquid)
outputs={}
def jput(name,x):outputs[name]=json.dumps(x,ensure_ascii=False,indent=2)+'\n'
def cput(name,headers,rows):
 s=io.StringIO(newline='');w=csv.writer(s);w.writerow(headers);w.writerows(rows);outputs[name]='\ufeff'+s.getvalue()
def esc(x):return str(x).replace('|','\\|').replace('\n','<br>')
def mt(headers,rows):return '\n'.join(['| '+' | '.join(map(esc,headers))+' |','|'+'|'.join(['---']*len(headers))+'|']+['| '+' | '.join(map(esc,r))+' |' for r in rows])
def compact_ref(p):return str(p)+'\n\nSHA-256: `'+before[str(p)]+'`'
note=['# 原始数值核实回执','',
 '## 1. raw 与 post-NMS 分支','',
 '对 fixed_metrics.json 全部六模型、两种模式逐叶字段核对；仅排除必然不同的 branch 标签，保留 role、seed 及全部指标字段。11 组完全一致；唯一有差异的组是完整划分种子 20261112 的 default。FP 为 raw 95、post-NMS 93；此外 joint 的 precision 和 f1 随之不同，不能说“只有 FP 字段不同”。全部差异精确值如下。','',compact_ref(fixedp),'',
 mt(['模型组','种子','模式','比较字段数','全部字段一致'],[[c[k] for k in ['role','seed','mode','fields_compared','all_fields_equal']] for c in checks]),'',
 mt(['字段','raw 精确值','post-NMS 精确值','raw JSON 路径','post-NMS JSON 路径'],[[d['field'],d['raw']['exact'],d['post_nms']['exact'],d['raw']['json_path'],d['post_nms']['json_path']] for d in diffs]),'',
 'raw描述分支.md 的全部 12 行及所有已显示列，与 JSON 直接一次舍入一致。该 Markdown 未显示 joint P/R/F1，不能用它单独证明全部字段相同。Table S5 的 12 行均由 raw 分支原始字段生成；与 post-NMS 相同的去重行并非误填。','',compact_ref(rawp),'',
 '## 2. 种子12重跑非零差异张数','',compact_ref(comparisonp),'',
 mt(['字段','JSON 路径','原字段精确值','核心表编号','核心表精确值','一致'],[[r['field'],r['original']['json_path'],r['original']['exact'],r['core']['id'],r['core']['exact'],r['identical']] for r in repeat]),'',
 compact_ref(P/E.CORE_S),'',
 '上述 90 / 47 直接读取汇总字段，不重新对逐图差异计数。','',
 '## 3. 五机位与跨液面分层精确值','',compact_ref(summaryp),'',
 '原文件中 level="position" 的记录数为 '+str(len(position_exact_level))+'。五机位实际编码为 level="all"、stratum_field="position"、meter="all"、setting="all"；下表保留原字段，没有改写源数据。跨液面正文备查取 setting="all" 的总体及 M025/M25 分表；两个 mode 都保留。包含各设置的全部匹配记录另见 needle_crosses_interface_all_rows.csv。null 为原字段缺值，不补算。','',
 mt(fields+['mae / median JSON 路径'],[[r.get(k) for k in fields]+[r['mae_json_path']+' / '+r['median_json_path']] for r in extract]),'',
 '完整逐叶比较、Markdown 行号及字段精确值见 verification_details.json；所有被读取源文件前后哈希见 source_preservation.json。']
outputs['verification_note.md']='\n'.join(note)+'\n'
jput('verification_details.json',dict(branch_checks=checks,all_field_differences=diffs,raw_markdown_checks=raw_md_checks,repeat_checks=repeat,position_level_literal_matches=position_exact_level,extracted_summary=extract))
for name,data in [('position_and_interface_exact.csv',extract),('needle_crosses_interface_all_rows.csv',extraction(liquid_all))]:cput(name,list(data[0]),[[r[k] for k in data[0]] for r in data])

# Table S1c was generated in the v1 finalizer, not build_tables.py.
tables.append(dict(name='Table_S1c',title='Full-split training control: official default AP and AR',headers=['Seed','OKS AP','OKS AR','VDS AP','VDS AR'],rows=[[E.label(seed,[E.official(seed,'OKS AP','补充：完整划分')])]+[E.cell(E.official(seed,m,'补充：完整划分'),4) for m in ['OKS AP','OKS AR','VDS AP','VDS AR']] for seed in E.SEEDS],footnotes=[('Official AP/AR are reported separately from joint F1.',[])],main=False))
for t in tables:
 if t['name']=='Table_4':t['rows'][-1]=[t['rows'][-1][0]]+[E.cell(E.CAT[k]) for k in ['K0019','K0020','K0021','K0022']]
 if t['name']=='Table_1':
  t['rows'][-1][0]['display']='Total split-referenced entries'
  t['footnotes']=[(s.replace('B=3, C=8, U=1','3 judged nearly identical, 8 possibly the same gauge or scene, 1 undecided'),refs) for s,refs in t['footnotes']]
 if t['name']=='Table_S1a':t['footnotes']=[(s.replace(' Supplementary role was fixed before testing.',''),refs) for s,refs in t['footnotes']]
 if t['name']=='Table_S4':t['footnotes']=[(s.replace(' PG-G is not included.',''),refs) for s,refs in t['footnotes']]
 if t['name']=='Table_S5':
  t['footnotes'].append(('On the 539 test images, raw and post-NMS results are identical for all three deduplicated-training seeds and full-split seeds 20261113 and 20261114. Only full-split seed 20261112 under default decoding differs: raw has two additional false positives (95 versus 93), with corresponding differences in joint precision and F1. Threshold-0.63 results are identical for this seed as well.',[dict(file=str(fixedp),sha256=before[str(fixedp)],checks=checks,differences=diffs)]))

def group_int(v):return format(int(v),',')
count_heads={'Split-referenced images','Split-referenced instances','Archive directory files','FP','FN','n','>150°','>5°','>10°','>20°'}
provenance=[]
for main,name in [(True,'main_tables_v2.md'),(False,'supp_tables_v2.md')]:
 chunks=['# '+('Main manuscript tables' if main else 'Supplementary tables'),'']
 for t in sorted([t for t in tables if t['main']==main],key=lambda t:t['name']):
  displayrows=[];machinerows=[]
  heads=[re.sub(r'(?<=/)\d{4,}',lambda m:group_int(m.group()),h) for h in t['headers']]
  for i,row in enumerate(t['rows']):
   dr=[];mr=[]
   for h,c in zip(t['headers'],row):
    v=c['display'];machine=v
    if h in count_heads and re.fullmatch(r'\d+',v):v=group_int(v)
    elif (h.startswith('Matched/') or h.startswith('Valid/')) and re.fullmatch(r'\d+/\d+',v):v='/'.join(group_int(z) for z in v.split('/'))
    dr.append(v);mr.append(machine)
    provenance.append(dict(table=t['name'],row=i+1,column=h,display=v,machine_display=machine,source=c['source'],format=c['format'],thousands_separator='count columns only; never seed/image/instance identifiers'))
   displayrows.append(dr);machinerows.append(mr)
  cput(t['name']+'.csv',heads,displayrows);cput(t['name']+'_machine.csv',t['headers'],machinerows)
  chunks+=['## '+t['name'].replace('_',' ')+'. '+t['title'],'',mt(heads,displayrows),'']
  for i,(foot,refs) in enumerate(t['footnotes']):
   # Footnote count values only; annotation IDs, seeds and model identifiers remain untouched.
   foot=re.sub(r'(?<!\d)(3753|3806|5117|5210|5211|5430|7368|5442|3816|1085|1469|1083)(?!\d)',lambda m:group_int(m.group()),foot)
   chunks +=[foot,''];provenance.append(dict(table=t['name'],footnote=i+1,display=foot,source=refs))
 outputs[name]='\n'.join(chunks)
jput('table_cell_provenance_v2.json',dict(rounding='Decimal ROUND_HALF_UP from original exact strings; paper reference retains original 3 decimals',cells_and_footnotes=provenance))
outputs['执行记录.md']='# 执行单04记录\n\n仅使用 Python 标准库读取源字段和旧版构表函数；禁止字节码写入。未调用模型或推理库，未重算误差指标。全部新产出位于本目录。\n\nCSV 使用标准 csv.writer 引号转义及 UTF-8 BOM；含千位逗号的字段均按 CSV 规则引用。每张论文表另有 *_machine.csv，不含计数千位逗号；种子与图像/实例 ID 从未加逗号。\n\nS5 唯一不同的模型/模式除 FP 外，joint precision/F1 也不同，已完整列出，不写成仅 FP 字段不同。五机位源结构实际使用 stratum_field=position，而不是 level=position；备查使用原字段与路径，未修改源定义。\n\n哈希范围：全部实际读取源、旧构表脚本及旧输出目录所有文件；不是声称对整个研究目录中未读取的所有大文件做了全盘扫描。所有这些文件均保持只读。output_sha256.json 不含自身。\n'
assert next(t for t in tables if t['name']=='Table_4')['rows'][-1][1]['display']=='0.953'
assert len(next(t for t in tables if t['name']=='Table_S5')['rows'])==12
assert 'Generated from immutable' not in outputs['main_tables_v2.md']
assert not any(re.search(r'20,261,11[234]',outputs[n]) for n in ['main_tables_v2.md','supp_tables_v2.md'])
after={p:sha(p) for p in before};assert after==before
jput('source_preservation.json',dict(all_unchanged=True,scope='all read sources and all pre-existing v1 output directory files',files=[dict(path=p,before_sha256=h,after_sha256=after[p],unchanged=True) for p,h in before.items()]))
print(json.dumps(dict(branch_pairs=len(checks),identical_pairs=sum(c['all_fields_equal'] for c in checks),different_fields=len(diffs),raw_markdown_all_match=all(c['match'] for c in raw_md_checks),repeat_counts=[r['original']['exact'] for r in repeat],position_rows=len(positions),interface_aggregate_rows=len(liquid),all_sources_unchanged=len(before),outputs=len(outputs)),ensure_ascii=False))
if '--write' in sys.argv:
 for n in list(outputs)+['output_sha256.json']:assert not (OUT/n).exists(),n
 for n,s in outputs.items():
  with (OUT/n).open('x',encoding='utf-8',newline='') as f:f.write(s)
 assert {p:sha(p) for p in before}==before
 with (OUT/'output_sha256.json').open('x',encoding='utf-8') as f:json.dump({p.name:sha(p) for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='output_sha256.json'},f,ensure_ascii=False,indent=2)

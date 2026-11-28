import json,math,hashlib,collections
from pathlib import Path
import numpy as np
from cross_core import angle_error,association,choose,stats,auc
R=Path(__file__).resolve().parent;P=R.parent;O=R/'results_v3'

def bootstrap(rows):
    groups=sorted({r['cluster'] for r in rows})
    if len(groups)<10:return dict(clusters=len(groups),ci=None,reason='fewer_than_10_clusters')
    rng=np.random.RandomState(20261114);by={g:[r for r in rows if r['cluster']==g] for g in groups};vals=[]
    for _ in range(2000):
        sampled=[r for idx in rng.randint(0,len(groups),len(groups)) for r in by[groups[idx]]]
        e=[r['error_deg'] for r in sampled if r['error_deg'] is not None]
        vals.append([len(e)/len(sampled),float(np.mean(e)) if e else np.nan,sum(v<=10 for v in e)/len(sampled)])
    a=np.array(vals)
    return dict(clusters=len(groups),resamples=2000,seed=20261114,ci={k:np.nanquantile(a[:,i],[.025,.975]).tolist() for i,k in enumerate(('coverage','mae','output_correct10_fraction'))},scope='pressure-setting variation within these two meters only')

def summaries(rows,confidence=False):
    s=stats(rows);s['failure_reasons']=dict(collections.Counter(r['reason'] for r in rows if r['error_deg'] is None))
    s['association_error_2x2']=dict(collections.Counter(('associated' if r.get('associated') else 'not_associated')+('_le10' if r['error_deg']<=10 else '_gt10') for r in rows if r['error_deg'] is not None))
    if confidence:s['score_auroc']=auc(rows)
    return s

def main():
    freeze=json.loads((R/'run_freeze.json').read_text())
    for rel,digest in freeze['files'].items():assert hashlib.sha256((R/rel).read_bytes()).hexdigest()==digest,rel
    gt=json.loads((P/'outputs/new_capture_results_2026-11-09/human_labels_frozen.json').read_text())
    mapping={r['annotation_id']:r for r in json.loads((P/'outputs/new_capture_annotation_2026-11-09/private_mapping.json').read_text())}
    boxes={r['id']:r['bbox'] for r in json.loads((R/'roi_confirmation/received_exports/82092f4eed40/roi_normalized.json').read_text())['items']}
    truths={}
    for r in gt['items']:
        assert r['id'] not in truths
        if r['status']!='confirmed':continue
        B,C=r['points'][1:3];v=np.array(C)-B
        assert np.isfinite(v).all() and np.linalg.norm(v)>0
        truths[r['id']]=dict(B=B,C=C,angle=float(math.degrees(math.atan2(v[1],v[0]))%360))
    assert len(truths)==240 and set(truths)==set(mapping)==set(boxes)
    base={ident:dict(id=ident,scale=m['scale'],pressure=m['nominal_group'],cluster=m['scale']+'|'+m['nominal_group'],position=m['position'],view='frontal' if m['position'] in ('0',"0'") else 'nominal_tilt') for ident,m in mapping.items()}
    all_details=[];reports={}
    for seed in (20261112,20261113,20261114):
        raw=json.loads((O/f'predictions_{seed}.json').read_text());seen=set();details=[]
        for row in raw['rows']:
            ident=row['id'];factor=row['factor'];assert (ident,factor) not in seen;seen.add((ident,factor))
            assert row['coordinate_frame']=='original_image_xy' and row['conversion_status']=='passed' and row['isotropic_resize_check'] is True
            truth=truths[ident];bbox=boxes[ident]
            for mode,threshold in (('default',None),('threshold063',.63)):
                pred,reason=choose(row['predictions'],threshold)
                assoc=association(pred,truth['B'],truth['C'],bbox,.03) if pred else {}
                details.append(dict(**base[ident],seed=seed,factor=factor,mode=mode,error_deg=angle_error(pred['angle_deg'],truth['angle']) if pred else None,score=pred['score'] if pred else None,angle_deg=pred['angle_deg'] if pred else None,reason=reason,**assoc))
            if factor==1:
                for gate in (.015,.03,.06):
                    eligible=[]
                    for pred in row['predictions']:
                        assoc=association(pred,truth['B'],truth['C'],bbox,gate)
                        if assoc['associated']:eligible.append((assoc['perp_px'],-pred['score'],pred['author_order'],pred))
                    pred=min(eligible,key=lambda x:x[:3])[3] if eligible else None
                    error=angle_error(pred['angle_deg'],truth['angle']) if pred and pred['angle_deg'] is not None else None
                    details.append(dict(**base[ident],seed=seed,factor=1.,mode='gt_assisted_'+str(gate),error_deg=error,score=pred['score'] if pred else None,angle_deg=pred['angle_deg'] if pred else None,reason=None if error is not None else 'no_associated_valid_direction',associated=bool(pred)))
        assert len(seen)==1200
        report={}
        for factor in (1.,.90,.95,1.05,1.10):
          for mode in ('default','threshold063'):
            rows=[r for r in details if r['factor']==factor and r['mode']==mode];assert len(rows)==240
            key=f'{factor}_{mode}';entry={'all':summaries(rows,mode=='default'), 'by_scale':{s:summaries([r for r in rows if r['scale']==s],mode=='default') for s in ('0.6','2.5')}}
            if factor==1:
                entry['bootstrap_all']=bootstrap(rows)
                entry['bootstrap_by_scale']={s:bootstrap([r for r in rows if r['scale']==s]) for s in ('0.6','2.5')}
                for field in ('position','cluster','view'):
                    entry['by_'+field]={v:summaries([r for r in rows if r[field]==v]) for v in sorted({r[field] for r in rows})}
                entry['by_scale_view']={s+'|'+v:summaries([r for r in rows if r['scale']==s and r['view']==v]) for s in ('0.6','2.5') for v in ('frontal','nominal_tilt')}
                export=[dict(id=r['id'],angle_deg=r['angle_deg'],coordinate_frame='original_image_xy',conversion_status='passed',isotropic_resize_check=True,failure_stage=r['reason']) for r in rows]
                (O/f'eval_input_{seed}_{mode}.json').write_text(json.dumps(export,indent=2))
            report[key]=entry
        for gate in (.015,.03,.06):
            mode='gt_assisted_'+str(gate);rows=[r for r in details if r['mode']==mode]
            report[mode]={'all':summaries(rows),'by_scale':{s:summaries([r for r in rows if r['scale']==s]) for s in ('0.6','2.5')}}
        reports[str(seed)]=report;all_details.extend(details)
        print('evaluated',seed,flush=True)
    portable=json.loads((P/'outputs/portable_relocation_test_2026-11-11/results.json').read_text())['results']
    historical={r['id']:r for r in json.loads((P/'outputs/automatic_candidate_gate_2026-11-10/per_image.json').read_text()) if r['arm']=='PG'}
    pgg=[]
    for row in portable:
        ident=row['id'];p=row['PG-G'];assert row['image_sha256']==mapping[ident]['sha256']
        output=p['reading'] is not None and p['reason'] is None
        assert output==historical[ident]['after_output']
        error=angle_error(p['predicted_angle_original'],truths[ident]['angle']) if output else None
        pgg.append(dict(**base[ident],error_deg=error,reason=p['reason'] if not output else None))
    reference={s:stats([r for r in pgg if r['scale']==s]) for s in ('0.6','2.5')}
    paired={};pggmap={r['id']:r for r in pgg}
    for seed in (20261112,20261113,20261114):
      for mode in ('default','threshold063'):
       for s in ('0.6','2.5'):
        rows=[r for r in all_details if r['seed']==seed and r['mode']==mode and r['factor']==1 and r['scale']==s and r['error_deg'] is not None and pggmap[r['id']]['error_deg'] is not None]
        paired[f'{seed}_{mode}_{s}']=dict(n=len(rows),vdn_mae=float(np.mean([r['error_deg'] for r in rows])) if rows else None,pgg_mae=float(np.mean([pggmap[r['id']]['error_deg'] for r in rows])) if rows else None)
    report=dict(scope='development evaluation on two meters; PG-G is development-biased reference, not fair-training comparator',seeds=reports,pgg_reference=reference,pgg_common_output=paired)
    (O/'evaluation_details.json').write_text(json.dumps(all_details,indent=2))
    (O/'evaluation_summary.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    plot(all_details)
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in O.iterdir() if f.is_file()}
    (O/'output_hashes.json').write_text(json.dumps(hashes,indent=2))
    print(json.dumps({seed:{mode:reports[seed]['1.0_'+mode]['by_scale'] for mode in ('default','threshold063')} for seed in reports},indent=2),flush=True)

def plot(rows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,3,figsize=(12,7),sharex=True,sharey=True)
    for col,seed in enumerate((20261112,20261113,20261114)):
      for row,s in enumerate(('0.6','2.5')):
        ax=axes[row,col]
        for view,color in (('frontal','#1b9e77'),('nominal_tilt','#d95f02')):
            subset=[r for r in rows if r['seed']==seed and r['factor']==1 and r['mode']=='default' and r['scale']==s and r['view']==view and r['error_deg'] is not None]
            ax.scatter([r['score'] for r in subset],[r['error_deg'] for r in subset],s=16,c=color,label=view,alpha=.65)
        ax.axvline(.63,color='gray',ls='--');ax.axhline(10,color='gray',ls=':');ax.set_title(f'Meter {s}; seed {seed}');ax.set_xlabel('Absolute heatmap peak score');ax.set_ylabel('Directed error (degrees)')
    axes[0,0].legend();fig.tight_layout();fig.savefig(O/'score_error_scatter.png',dpi=180);fig.savefig(O/'score_error_scatter.pdf');plt.close(fig)

if __name__=='__main__':main()

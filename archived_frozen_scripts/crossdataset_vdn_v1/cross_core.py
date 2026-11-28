import math
import numpy as np

def angle_error(a,b):
    return abs((a-b+180.)%360.-180.)

def association(pred,B,C,bbox,gate):
    tip=np.asarray(pred['tip_xy'],float); B=np.asarray(B,float); u=np.asarray(C,float)-B
    u=u/np.linalg.norm(u); delta=tip-B
    axial=float(delta@u);perp=float(abs(delta[0]*u[1]-delta[1]*u[0]))
    x,y,a,b=bbox
    return dict(associated=bool(x<=tip[0]<=a and y<=tip[1]<=b and axial>=0 and perp<=gate*math.hypot(a-x,b-y)),perp_px=perp,axial_px=axial)

def choose(preds,threshold=None):
    if not preds:return None,'no_peak'
    p=max(enumerate(preds),key=lambda t:(t[1]['score'],-t[0]))[1]
    if p['angle_deg'] is None:return None,'invalid_vector'
    if threshold is not None and p['score']<threshold:return None,'score_rejection'
    return p,None

def stats(rows):
    errors=[r['error_deg'] for r in rows if r['error_deg'] is not None]
    n=len(rows); k=len(errors)
    return dict(n=n,outputs=k,coverage=k/n if n else None,
        mae=float(np.mean(errors)) if k else None,median=float(np.median(errors)) if k else None,
        p90=float(np.quantile(errors,.9)) if k else None,p95=float(np.quantile(errors,.95)) if k else None,
        maximum=max(errors) if k else None,
        over={str(t):sum(e>t for e in errors) for t in (5,10,20,150)},
        output_and_correct={str(t):dict(count=sum(e<=t for e in errors),fraction=sum(e<=t for e in errors)/n if n else None) for t in (5,10,20)})

def auc(rows):
    from scipy.stats import rankdata
    valid=[r for r in rows if r['error_deg'] is not None]
    y=np.array([r['error_deg']>10 for r in valid]);p=int(y.sum());n=len(y)-p
    value=None
    if p>=10 and n>=10:
        ranks=rankdata([-r['score'] for r in valid]);value=float((ranks[y].sum()-p*(p+1)/2)/(p*n))
    return dict(positives=p,negatives=n,auroc=value,minimum_each_class=10)

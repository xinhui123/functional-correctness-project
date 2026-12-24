"""Development only. Fixed stability prior versus a learned correction on the same grid."""
from itertools import product
from collections import defaultdict
import math
import numpy as np

from search_extensions import BASE, ARCHIVE, frozen, campaign, native, prepare_ordered
from mechanism_search import movement_program
from machine_estimator import car_features, digest
from search_results import BFSOL

STUDY=BASE/"n4"


def feature(tree):
    # Longitudinal bearing positions relative to root. Skip unmodelled attachments.
    signed={0:0}
    side={0:0}
    layers=defaultdict(int)
    stacks={}
    for i,b in enumerate(tree[1:],1):
        par=b.get("parent")
        if par not in signed:
            continue
        k=int(b['id'])
        mount=b["bp_id"]
        if k in (1,41,63) and ((par==0 and mount in (0,1)) or (par!=0 and mount==0)):
            sign=side[par] if par else 1-2*mount
            signed[i]=signed[par]+sign*(2+(k==63))
            side[i]=sign
        if k==2:
            if par in stacks:
                pos=stacks[par]
            elif par==0:
                pos=0
            else:
                length=2+(int(tree[par]['id'])==63)
                pos=signed[par]+side[par]*((mount-1)%length+1-length)
            stacks[i]=pos
            layers[pos]+=1
            signed[i]=pos
            side[i]=0
    f=max(layers,default=0)
    r=min(layers,default=0)
    width=(sum(layers.values())/max(1,len(layers)))/2
    base=f-r
    _,n,v=car_features(tree)
    return [float(x) for x in v]+[base,abs(r+f),width, width**2, width/max(1,base),
           layers[0] if 0 in layers else 0, sum(b["id"]=="63" for b in tree)]


def evidence():
    rows=[]
    # Historical development labels. Require exact input and native result material.
    for job in native.read(BFSOL)["jobs"]:
        if job["task"] not in {f'car/car_level{i}' for i in range(1,5)}:
            continue
        for rev in job["revisions"]:
            if rev.get("analysis"):
                rows.append((int(job["task"][-1]),job['task']+'-'+rev['id'],rev))
    for f in ("r1","cars"):
        for entry in native.read(BASE/f/'plan.json')['entries']:
            if entry['setting'].startswith("movement_") and 'skip' not in entry:
                r=native.read(BASE/f/entry['slot']/"receipt.json")
                if r['status']=='scored':
                    rows.append((int(entry['setting'][-1]),r['job']['id'],r['job']))
    data=[]
    for lv,name,j in rows:
        a=j['analysis']
        from pathlib import Path
        folder=Path(j["capture_dir"])
        if (native.digest(j['prepared_bsg'])!=j['prepared_sha256'] or
            native.read(folder/'analysis.json')["score"]!=a['score'] or not (folder/'outcome.json').is_file()):
            raise ValueError(name)
        data.append(dict(level=lv,id=name,y=float(a['score']),x=feature(j['program']),
                         geometry=car_features(j['program'])[0]))
    return data


def learn(data,level):
    # Separate task intercepts and partially pooled effects on log displacement.
    def xform(X,labels):
        z=np.clip((np.array(X)-center)/scale,-3.,3.)
        return np.column_stack([z,z*np.asarray(labels)[:,None],np.asarray(labels)*2])
    X=np.array([d['x'] for d in data])
    center=X.mean(0)
    scale=X.std(0)
    scale[scale<1e-6]=1
    A=xform(X,[d['level']==level for d in data])
    y=np.log1p([r['y'] for r in data])
    w=np.linalg.solve(A.T@A+6*np.eye(A.shape[1]),A.T@(y-y.mean()))
    def predict(mats):
        return np.expm1(y.mean()+xform(mats,[True]*len(mats))@w)
    return predict


def generate():
    # Axle separation is set by beam length, station, and number of extensions.
    for k,n,k2,n2 in product((1,41,63),(1,2),(1,41,63),(1,2)):
        a=2+int(k==63)
        b=2+int(k2==63)
        if abs(n*a-n2*b)>2:
            continue
        for f,r in product(range(2,7),repeat=2):
            if abs(f-r)>1:
                continue
            for mid,attachment in product(sorted({0,min(f,r),max(1,min(f,r)-1)}),(0,15,16)):
                yield (k,k2,n,n2,a,b,f,r,mid,attachment)


def mechanical(p,level):
    k,k2,n,n2,a,b,f,r,mid,attachment=p
    span=n*a+n2*b
    torque=(f+r)/2
    rough=level in (2,3,4)
    desired=5 if level==1 else 4
    speed=math.exp(-.145*(torque-desired)**2)
    pitch=math.exp(-.10*(span-(6 if rough else 5))**2-.12*(f-r)**2-.055*(a*n-b*n2)**2)
    grip=(1+.08*rough) if mid else (1.05 if not rough else .97)
    return speed*pitch*grip/(1+.035*(n+n2-2)+.04*(attachment!=0))


def choose(pool,level,predict,learned):
    scores=predict([x for _,x in pool])
    stand=np.maximum(.1,scores)/max(1,np.mean(scores))
    ordered=[]
    for i,(p,x) in enumerate(pool):
        h=mechanical(p,level)
        v=h*stand[i]**.8 if learned else h
        ordered.append(dict(params=list(p),priority=float(v),heuristic=h,estimate=float(scores[i])))
    seen=set()
    result=[]
    for c in sorted(ordered,key=lambda r:-r["priority"]):
        a,b,n,n2,f,r,p,q,mid,attachment=c["params"]
        family=(n*f+n2*r,bool(mid),attachment,max(p,q))
        if family in seen:
            continue
        seen.add(family)
        result.append(c)
        if len(result)==80:
            break
    return result


def prepare():
    STUDY.mkdir(parents=True,exist_ok=True)
    data=evidence()
    frozen(STUDY/'train.json',data)
    blocked={r['geometry'] for r in data}
    exclude=STUDY/'exclude.json'
    frozen(exclude,dict(keys=[],geometries=sorted(blocked)))
    pool=[]
    for p in generate():
        tree=movement_program(p)
        if len(tree)<=80 and car_features(tree)[0] not in blocked:
            pool.append((p,feature(tree)))
    frozen(STUDY/'protocol.json',dict(method=native.digest(__file__),pool_size=len(pool),
            pool=digest(pool),budget_per_arm=8,training=native.digest(STUDY/'train.json'),
            scope="development on Movement 1–4 with all earlier exact geometries excluded",
            arms=dict(h="mechanical stability",l="stability with learned distance correction"),
            secondary="root direction, turnover, stationary end, native trigger"))
    for level in range(1,5):
        predict=learn(data,level)
        for arm in ('h','l'):
            folder=STUDY/f'm{level}{arm}'
            folder.mkdir(exist_ok=True)
            choices=choose(pool,level,predict,arm=='l')
            frozen(folder/'predictions.json',choices)
            props=[dict(params=r['params'],priority=r['priority']) for r in choices]
            prepare_ordered(folder,"movement_"+str(level),props,exclusions=exclude)


if __name__=='__main__':
    prepare()

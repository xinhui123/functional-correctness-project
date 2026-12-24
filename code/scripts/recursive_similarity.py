"""Separate pose audit of prepared BSGs. Includes near matches with the same part inventory."""
from collections import defaultdict
from pathlib import Path
import csv
import math
import numpy as np
from scipy.optimize import linear_sum_assignment
import xml.etree.ElementTree as ET
from scipy.spatial.transform import Rotation

from recursive_trials import ROOT, HISTORY, DOC, ALLOWED, read, sha, csv_text, write
from recursive_experiment import roster
from machine_estimator import geometry, vec


def describe(receipt):
    j=read(ROOT/receipt)['job']
    f=Path(j['prepared_bsg'])
    if sha(f)!=j['prepared_sha256']:
        raise ValueError('Altered BSG '+receipt)
    pose,kinds,centers,up,ends=geometry(f)
    parts=ET.parse(f).findall('./Blocks/Block')
    q=Rotation.from_quat([vec(b.find('Transform/Rotation'),'xyzw') for b in parts])
    # Include both orthogonal orientation axes and connector end vectors.
    features=np.column_stack([centers-centers.mean(0),up,q.apply([0.,0.,1.]),ends])
    return dict(pose=pose,inventory=tuple(sorted(map(int,kinds))),kinds=kinds,
                features=features,receipt=receipt)


def gap(a,b):
    if a['inventory']!=b['inventory']:
        raise ValueError('Different inventories')
    d=np.sum((a['features'][:,None,:]-b['features'][None,:,:])**2,axis=2)
    d[a['kinds'][:,None]!=b['kinds'][None,:]]=np.inf
    i,j=linear_sum_assignment(d)
    diff=a['features'][i]-b['features'][j]
    return math.sqrt(float(d[i,j].mean())),float(np.linalg.norm(diff[:,:3],axis=1).max())


def run():
    with (HISTORY/'overlap.csv').open(encoding='utf-8-sig') as src:
        previous=list(csv.DictReader(src))
    records=[]
    for family in ALLOWED:
        history=defaultdict(list)
        prefix='lift_' if family=='lift' else 'delivery/'
        for h in previous:
            if h['setting'].startswith(prefix):
                z=describe(h['receipt'])
                history[z['inventory']].append(z)
        seen={}
        for block in range(12):
            for row in roster(family,block):
                a=describe(row['receipt'])
                comparable=history[a['inventory']]
                matches=[r for r in comparable if r['pose']==a['pose']]
                measures=[(*gap(a,b),b['receipt']) for b in comparable]
                dist,offset,nearest=min(measures) if measures else ('','','')
                earlier=seen.setdefault(a['pose'],a['receipt'])
                records.append(dict(family=family,level=row['level'],block=block,slot=row['slot'],
                    receipt=a['receipt'],pose=a['pose'],parts=len(a['kinds']),
                    prior_identical_pose=len(matches),earlier_target=earlier if earlier!=a['receipt'] else '',
                    same_inventory=len(comparable),nearest=nearest,pose_rms=dist,
                    maximum_center_shift=offset))
        print(family,'historical files',sum(map(len,history.values())))
        for stage in (0,1):
            q=[r for r in records if r['family']==family and int(r['block']>=4)==stage]
            print('calibration' if stage==0 else 'test',len(q),
                  'previous pose',sum(bool(r['prior_identical_pose']) for r in q),
                  'in study',sum(bool(r['earlier_target']) for r in q),
                  'same inventory',sum(bool(r['same_inventory']) for r in q))
    write(DOC/'similarity.csv',csv_text(records))


if __name__=='__main__':
    run()

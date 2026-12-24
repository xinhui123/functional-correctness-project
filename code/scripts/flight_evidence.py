"""Check whether the tracked blocks finish together for each finalist and repeat."""
from pathlib import Path
from collections import defaultdict
from itertools import combinations
import csv
import math
from search_results import FAST,REPORT,read,sha,csv_text,write


def measurements(path):
    rec=read(path)
    job=rec['job']
    if rec['status']!='scored' or job['category']!='lift' or job['scene_proof']['environment']!='barren_expanse':
        raise ValueError('Expected a measured sandbox flight')
    if sha(job['csv_path'])!=job['csv_sha256']:
        raise ValueError('Input changed')
    data=defaultdict(dict)
    with Path(job['csv_path']).open(encoding='utf8',newline='') as f:
        for row in csv.reader(f):
            if len(row)==5:
                data[float(row[0])][row[1]]=tuple(map(float,row[2:5]))
    last=data[max(data)]
    if any(set(last)!=set(v) for v in data.values()) or len(last)<2:
        raise ValueError('Tracking set changed')
    peak=max(v[1] for d in data.values() for v in d.values())
    dist=max(math.dist(a,b) for d in data.values() for a,b in combinations(d.values(),2))
    a=job['analysis']
    if abs(peak-a['max_height'])>.1:
        raise ValueError('Unexpected height definition for '+str(path))
    return dict(setting='lift_'+job['level'],original_parts=job['parts'],tracked=len(last),
                tracker=rec['tracking_seed'],eligible=bool(a['pass'] and not a.get('hacked')),
                max_height=a['max_height'],min_end_height=min(p[1] for p in last.values()),
                max_separation=round(dist,3),max_end_drift=round(max(math.hypot(p[0],p[2]) for p in last.values()),2),
                receipt=path.relative_to(FAST).as_posix())


def main():
    rows=[]
    for label in ['micro','radial','spacer','besth','bestm']:
        path=FAST/'n9'/label
        parent=read(path/'request.json')['source']
        for name in [parent]+['n9/'+label+'/'+q['slot'] for q in read(path/'plan.json')['entries']]:
            p=FAST/name/'receipt.json'
            if read(p)['status']=='scored':
                rows.append(dict(series=label,discovery=name==parent,**measurements(p)))
        selected=[r for r in rows if r['series']==label]
        print(label,len(selected),'greatest separation',max(r['max_separation'] for r in selected))
    write(REPORT/'flight_checks.csv',csv_text(rows))


if __name__=='__main__':
    main()

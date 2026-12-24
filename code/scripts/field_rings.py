"""Audit progress-based ring wins with sampled motion. This never modifies the native score."""
from pathlib import Path
from xml.etree import ElementTree as ET
import math
import json
import field_extensions as e
import field_release
from search_results import REPORT,ROOT,write,csv_text


def centers(setting):
    src=setting['source_level']
    if e.f.native.digest(src)!=setting['level_sha256']:
        raise ValueError('Different scenario')
    positions=[q.find('Position') for q in ET.parse(src).findall('./Objects/Object[@Prefab="10003"]')]
    points=sorted([(float(q.get('z')),float(q.get('x')),float(q.get('y'))) for q in positions])
    if len(points)!=(2 if setting['level']==11 else 1):
        raise ValueError('Ring centers unavailable')
    return points


def crossing(samples,points):
    """Use only observed brackets. Report radial error in each upright ring plane."""
    found=[]
    previous=-1.
    for z,x,y in points:
        for a,b in zip(samples,samples[1:]):
            if not (a[2]<z<=b[2] and b[3]>a[3]):
                continue
            f=(z-a[2])/(b[2]-a[2])
            time=a[3]+f*(b[3]-a[3])
            if time<=previous:
                continue
            gap=math.hypot(a[0]+f*(b[0]-a[0])-x,a[1]+f*(b[1]-a[1])-y)
            found.append((time,gap))
            previous=time
            break
        else:
            break
    return found


def inspect(setting,row):
    path=e.ROOT/row['source']
    job=e.read(path)['job']
    p=field_release.load(row)
    if len(p)<2:
        raise ValueError('Missing projectile trace')
    folder=Path(job['capture_dir'])
    events=[json.loads(v) for v in (folder/'events.jsonl').read_text(encoding='utf-8-sig').splitlines() if v]
    win=[q for q in events if q['event']=='native_level_won']
    progress=[q for q in events if q['event']=='native_progress']
    if bool(win)!=bool(row['won']):
        raise ValueError('Native event mismatch '+row['source'])
    rings=centers(setting)
    hits=crossing(p,rings)
    return dict(level=setting['level'],source=path.relative_to(ROOT).as_posix(),series=row['series'],
                native_win=row['won'],progress_ticks='|'.join(str(q['tick']) for q in progress),
                win_tick=win[0]['tick'] if win else None,furthest_z=round(float(max(p[:,2])),3),
                intended_z='|'.join(str(v[0]) for v in rings),planes=len(hits),required=len(rings),
                radial_errors='|'.join('%.3f'%v[1] for v in hits),
                planes_reached=len(hits)==len(rings),
                within_5m=len(hits)==len(rings) and max(v[1] for v in hits)<=5)


def report():
    rows=[]
    cat=e.f.w.catalog()
    for level in (9,10,11):
        key='catapult/catapult_level'+str(level)
        for q in e.catalog_history(key):
            rows.append(inspect(cat[key],q))
    write(REPORT/'rings.csv',csv_text(rows))
    for q in rows:
        if q['native_win']:
            print(q['level'],q['source'].split('/')[-3:-1],q['progress_ticks'],q['furthest_z'],q['radial_errors'])


if __name__=='__main__':
    report()

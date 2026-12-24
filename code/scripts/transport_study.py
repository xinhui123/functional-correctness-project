"""Trace the Transport bindings and measure motion relative to the actual objective."""
from pathlib import Path
import csv
import math
from collections import defaultdict
import xml.etree.ElementTree as ET
from search_results import ROOT, REPORT, FAST, read, write, csv_text, names


def bindings(job):
    controls=read(Path(job['control_path']))
    requested=defaultdict(set)
    for rule in controls['control_config']:
        requested[str(rule['block_id']),rule['action']].add(rule['key'])
    actual=defaultdict(set)
    flipped=[]
    for index,block in enumerate(ET.parse(job['prepared_bsg']).findall('./Blocks/Block'),1):
        if block.attrib['id']!='2':
            continue
        for sense in ('forward','backward'):
            keys=block.findall("./Data/*[@key='bmt-"+sense+"']//String")
            actual[str(index),'spinning_'+sense].update(x.text for x in keys)
        flipped.append(block.findtext("./Data/*[@key='flipped']")=='True')
    all_keys=set(requested)|set(actual)
    # Count the affected wheel IDs, and collisions of the two directions on one key.
    missing={k[0] for k in all_keys if requested[k]-actual[k]}
    extra={k[0] for k in all_keys if actual[k]-requested[k]}
    conflict={k[0] for k in all_keys if actual[k[0],'spinning_forward'] & actual[k[0],'spinning_backward']}
    return dict(wheels=len(flipped),flipped=sum(flipped),missing_keys=len(missing),extra_keys=len(extra),
                conflicting_keys=len(conflict))


def check_aligned(job):
    b=bindings(job)
    if (not job.get('control_validated') or any(b[k] for k in ('extra_keys','missing_keys','conflicting_keys'))
            or b['flipped']*2!=b['wheels'] or b['wheels']<4):
        raise ValueError(f'Inconsistent wheel bindings for {job["id"]} {b}')


def trajectory(job):
    key=job["analysis"]["tracking_target"]
    with Path(job['csv_path']).open(encoding='utf8',newline='') as f:
        return [(float(q[0]),float(q[2]),float(q[4]),float(q[3])) for q in csv.reader(f)
                if len(q)==5 and q[1]==key]


def wheel_flex(job):
    """Compare each wheel pair with itself over time. Preserve the upstream per-frame statistic."""
    import itertools
    wheel_ids={'ID_'+str(i) for i,b in enumerate(ET.parse(job['prepared_bsg']).findall('./Blocks/Block'),1)
               if b.attrib['id']=='2'}
    series=defaultdict(dict)
    with Path(job['csv_path']).open(encoding='utf8',newline='') as f:
        for q in csv.reader(f):
            if len(q)==5 and q[1] in wheel_ids:
                series[q[0]][q[1]]=tuple(map(float,q[2:]))
    if len(wheel_ids)<2 or not series or any(set(frame)!=wheel_ids for frame in series.values()):
        return None
    ranges=[]
    for a,b in itertools.combinations(sorted(wheel_ids),2):
        d=[math.dist(frame[a],frame[b]) for frame in series.values()]
        ranges.append(max(d)-min(d))
    return max(ranges)


def stats(job):
    pts=trajectory(job)
    if not pts:
        raise ValueError("Missing tracked target")
    before=[p for p in pts if p[0]<16.]
    first=min(pts,key=lambda p: math.hypot(p[1]-10,p[2]-10))
    time=next((t for t,x,z,h in pts if math.hypot(x-10,z-10)<=2),None)
    post=[math.hypot(x,z) for t,x,z,h in pts if time is not None and t>time]
    final_x,final_z=pts[-1][1:3]
    return dict(closest_time=first[0],nearest_target=math.hypot(first[1]-10,first[2]-10),
                arrival=time,nearest_return=min(post) if post else None,
                x16=before[-1][1],z16=before[-1][2],x_end=final_x,z_end=final_z,
                final_error=math.hypot(final_x,final_z) if job['level']=='hard' else
                  math.hypot(final_x-10,final_z-10),min_load_height=min(p[3] for p in pts if p[0]>2))


def report():
    rows=[]
    for group,path,slot,arm in names():
        r=read(path)
        j=r['job']
        if j['category']!='transport' or r['status']!='scored':
            continue
        a=j["analysis"]
        rows.append(dict(group=group,slot=slot,level=j['level'],target=a['tracking_target'],
            score=a['max_transport_distance'],passed=a['pass'],flagged=a['hacked'],
            native_one_piece=a.get('one_piece'),pair_range=wheel_flex(j),
            route_complete=r['result']['route']['route_complete'],**bindings(j),**stats(j)))
    if rows:
        write(REPORT/'transport.csv',csv_text(rows))
    print('Audited',len(rows),'Transport inputs')
    return rows


def proposals(level):
    # Radius, half-width, axle count, tray stops, yaw, drive/return in 0.01s,
    # reverse polarity and fixed front steering. Keep the rear tray on world axes.
    if level=='soft':
        return [[r,w,2,0,ang,drive,0,reverse,turn] for r,w,ang,drive,reverse,turn in [
            (2,2,45,140,0,0),(2,3,45,140,1,0),(1,2,45,135,0,0),(1,3,45,135,1,0),
            (2,2,39,145,0,4),(2,3,39,145,1,4),(2,3,51,150,0,-4),(2,2,51,150,1,-4),
            (3,2,45,160,0,0),(3,3,45,160,1,0),(3,4,45,145,0,0),(2,4,45,145,1,0)]]
    r,w=(2,2) if level=='medium' else (3,3)
    return [[r+i,w+k,a,s,45,d,d if level=='hard' else 0,rev,0] for i,k,a,s,d,rev in [
            (0,0,2,1,285,0),(0,1,2,1,285,1),(1,0,2,2,400,0),(1,1,2,2,400,1),
            (1,0,3,1,235,0),(1,1,3,1,235,1),(1,1,4,2,185,0),(1,2,4,2,185,1),
            (2,0,3,2,315,0),(2,1,3,2,315,1),(2,1,4,1,245,0),(2,2,4,1,245,1)]]


def prepare():
    from search_extensions import prepare_ordered
    for level in ('soft','medium','hard'):
        folder=FAST/'n7'/('drive'+level[0])
        plan=prepare_ordered(folder,'transport_'+level,[
            dict(params=p,priority=float(20-i)) for i,p in enumerate(proposals(level))])
        for e in plan['entries']:
            if 'skip' in e:
                continue
            j=read(folder/e['slot']/'receipt.json')['job']
            check_aligned(j)


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=('report','prepare'))
    if cli.parse_args().mode=='prepare':
        prepare()
    else:
        report()

"""Reconstruct saved Gearing runs against their supplied scenes. No game commands."""
from pathlib import Path
from tempfile import TemporaryDirectory
from statistics import median
from collections import Counter, defaultdict
import csv
import xml.etree.ElementTree as ET
import math
import sys
import os

os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from scipy.spatial.transform import Rotation
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'code/scripts'))
from field_autonomy.common import SCOPED, FAST, check, digest, load, write, filehash
from field_autonomy.live import receipt_summary
from field_autonomy.signals import delta_angle
import besiegefield_windows_tasks as windows
import besiegefield_tasks as native
import besiegefield_core as core


def vector(elem):
    return np.array([float(elem.get(k)) for k in 'xyz'])


def pos(row):
    return np.array([row[k] for k in 'xyz'])


def matrix(rows):
    return Rotation.from_quat([[r['q'+k] for k in 'xyzw'] for r in rows]).as_matrix()


def parse_run(key,version,rec,spec,compiler,folder):
    job=rec['job']
    level=spec['level']
    check(rec['status']=='scored' and rec['task']==spec['id'],'Receipt scope')
    data=receipt_summary(job,spec)
    check(not data['win'] and data['simulated']==4 and data['score']==0,'Outcome changed')
    check(not spec['controls'] and spec['WHEEL_AUTO_ON'] and spec['win_condition']=='Trigger_Win','Unexpected control')
    if 'result' in rec:
        check(data==rec['result'],'Diagnostic mismatch')
    root=ET.parse(job['prepared_bsg'])
    raw=ET.fromstring(compiler.json_to_xml(job['program'],str(folder/'official.bsg'),spec))
    position=vector(root.find('./Global/Position'))
    standard=vector(raw.find('./Global/Position'))
    for a,b in zip(root.findall('./Blocks/Block'),raw.findall('./Blocks/Block'),strict=True):
        check(a.get('id')==b.get('id'),'Part changed')
        for prop in ('Position','Rotation','Scale'):
            av=a.find('./Transform/'+prop).attrib
            bv=b.find('./Transform/'+prop).attrib
            check(all(abs(float(av[k])-float(bv[k]))<1.e-5 for k in av),'Local pose changed')
    scene_file=FAST/version/'scene_inventory'/(spec['level_name']+'.json')
    trigger=next(t for t in load(scene_file) if t['prefab']==9003)
    supplied=ET.parse(spec['source_level']).find("./Objects/Object[@Prefab='9003']")
    check(np.allclose(vector(supplied.find('Position')),pos(trigger),atol=.0001),'Trigger moved')
    low=np.array([trigger['min_'+k] for k in 'xyz'])
    high=np.array([trigger['max_'+k] for k in 'xyz'])
    check(np.allclose(high-low,.8,atol=1.e-4),'Trigger bounds')
    capture=Path(job['capture_dir'])
    terminal=load(capture/'outcome.json')
    check(terminal['ticks']==400 and abs(terminal['fixed_delta']-.01)<1e-6 and
          not terminal['won'] and terminal['reason']=='horizon','Incomplete horizon')
    samples=native.jsonl(capture/'samples.jsonl')
    base=spec['base_program']
    check(job['program'][:len(base)]==base,'Board changed')
    parts=defaultdict(list)
    for s in samples:
        if s['kind']=='part' and s['phase'] in ('initial','fixed'):
            parts[s['index']].append(s)
        elif s['kind']=='part' and s['phase']=='terminal':
            # The field diagnostic uses the terminal snapshot on a duplicate tick.
            check(parts[s['index']][-1]['tick']==s['tick'],'Unexpected terminal step')
            parts[s['index']][-1]=s
    check(all(len(p)==101 and all(r['alive'] for r in p) for p in parts.values()),'Lost block')
    drive,output,pole=[next(i for i,b in enumerate(base) if int(b['id'])==kind) for kind in (39,51,41)]
    rels={}
    for idx in [drive,output,pole,*range(len(base),len(job['program']))]:
        seq=parts[idx]
        rels[idx]=np.cumsum([math.remainder(delta_angle(seq[i],seq[i+1])-
                            delta_angle(parts[0][i],parts[0][i+1]),math.tau) for i in range(100)])
    def motion(idx):
        return rels[idx][-1]-rels[idx][2]
    for idx,metric in ((drive,'drive'),(output,'rotation'),(pole,'pole')):
        check(abs(motion(idx)-data['diag'][metric])<1.e-4,'Unexpected angle')
    frame=np.array(list(map(pos,parts[0])))
    target=np.array(list(map(pos,parts[output])))
    post=np.array(list(map(pos,parts[pole])))
    check(np.allclose(frame[0][[0,2]],position[[0,2]],atol=.001),'Unexplained horizontal shift')
    dims=np.array(compiler.BLOCKPROPERTY['41']['bbox_size'])
    center=np.array(compiler.BLOCKPROPERTY['41']['bc_gc'])
    axes=matrix(parts[pole])
    xyz=post+axes@center
    extents=np.abs(axes)@(dims/2)
    def gaps(positions,extent):
        separation=np.maximum(np.maximum(low-positions-extent,positions-extent-high),0)
        return np.linalg.norm(separation,axis=1)
    # Conservative envelopes, never use as a new win flag.
    match=gaps(xyz,extents)
    offset=-frame[0]*[1,0,1]
    fixed=gaps(xyz+offset,extents)
    # Remove horizontal board translation and rotation for an origin-aligned proxy.
    on_board=np.einsum('tji,tj->ti',matrix(parts[0]),xyz-frame)
    on_board[:,1]+=frame[:,1]
    local_axes=matrix(parts[0]).transpose(0,2,1)@axes
    centered=gaps(on_board,np.abs(local_axes)@(dims/2))
    target_gap=np.maximum(np.maximum(low-target[0],target[0]-high),0)
    radial=float(np.linalg.norm(target_gap[[0,2]]))
    added=list(range(len(base),len(job['program'])))
    nearest=min(np.linalg.norm(pos(parts[i][0])[[0,2]]-target[0][[0,2]]) for i in added)
    return dict(key=key,level=level,run=version,geometry=rec['geometry'],token=job['id'],parts=job['parts'],
                start_x=frame[0,0],start_y=frame[0,1],start_z=frame[0,2],drop=frame[0,1]-frame[-1,1],
                board_drift=np.linalg.norm((frame[-1]-frame[0])[[0,2]]),
                vs_standard_xml=np.linalg.norm(standard-position),target_to_trigger_xz=radial,
                pole_radius=np.linalg.norm((target[0]-post[0])[[0,2]]),
                nearest_added_center=nearest,source_turn_rad=motion(drive),
                max_added_turn_rad=max(abs(motion(i)) for i in added),target_turn_rad=motion(output),
                late_target_turn_rad=rels[output][-1]-rels[output][49],pole_turn_rad=motion(pole),
                min_pole_box_gap=np.min(match),min_pole_center_gap=np.min(gaps(xyz,0)),
                shifted_box_gap=np.min(fixed),aligned_box_gap=np.min(centered),
                win=int(data['win']),duration=data['simulated'],
                raw=data['raw'],blueprint=job['prepared_sha256'],capture=capture.relative_to(ROOT).as_posix())


def summary(rows):
    result={}
    for lv in [0,1]:
        sub=[x for x in rows if x['level']==lv]
        if not sub:
            continue
        info=dict(n=len(sub),wins=sum(x['win'] for x in sub),unique=len({r['geometry'] for r in sub}))
        for name in ['start_x','start_y','start_z','drop','board_drift','vs_standard_xml','target_to_trigger_xz',
                     'nearest_added_center','source_turn_rad','max_added_turn_rad','target_turn_rad','late_target_turn_rad',
                     'min_pole_box_gap','min_pole_center_gap','shifted_box_gap','aligned_box_gap','pole_radius']:
            values=[float(r[name]) for r in sub]
            if name.endswith('_rad'):
                values=list(map(abs,values))
            info[name]=[round(f,5) for f in (min(values),median(values),max(values))]
        for name in ['min_pole_box_gap','shifted_box_gap','aligned_box_gap']:
            info[name+'_possible']=sum(bool(r[name]<=1.e-6) for r in sub)
        info['target_over_1rad']=sum(bool(abs(r['target_turn_rad'])>1) for r in sub)
        info['strongest']=max(sub,key=lambda r:abs(r['target_turn_rad']))['key']
        result[str(lv)]=info
    return result


def main():
    cat=windows.catalog()
    compiler=core.upstream()[1]
    cases=[]
    with (HERE.parent/'field_autonomy_20261223/measurements.csv').open(encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row['setting'] in SCOPED[-2:]:
                cases.append((row['key'],row['source'],ROOT/row['receipt'],row['setting']))
    with (HERE.parent/'overnight_20261222/field.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            if row['task'] in SCOPED[-2:]:
                cases.append(('historical-'+row['trial'],'field',ROOT/row['receipt'],row['task']))
    observations=[]
    with TemporaryDirectory() as tmp:
        for k,version,path,name in cases:
            r=parse_run(k,version,load(path),cat[name],compiler,Path(tmp))
            observations.append(r)
            if len(observations)%10==0:
                print(len(observations),'checked',flush=True)
    check(len(set(r['raw'] for r in observations))==len(observations),'Trace reused')
    with (HERE/'traces.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(observations[0]))
        writer.writeheader()
        writer.writerows(observations)
    out=dict(stats='minimum, median, maximum. Angles are net board-relative magnitudes from 0.12 s in radians.',
             all=summary(observations),pilot=summary([r for r in observations if r['run']!='field']))
    write(HERE/'audit.json',out)
    print('Verified',len(observations),'unique traces')


if __name__=='__main__':
    main()

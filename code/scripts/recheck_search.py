"""Independent local replay of raw numerical captures. No simulation, no scoring patches."""
from contextlib import chdir,redirect_stdout
from pathlib import Path
import importlib
import json
import csv
import io
import math
import argparse

from search_results import ROOT,REPORT,names,collect,read,write,sha,csv_text
import machine_campaign as m


def match(a,b):
    if isinstance(a,(int,float)) and isinstance(b,(int,float)):
        return math.isclose(a,b,abs_tol=1.e-6,rel_tol=1.e-8)
    return a==b


def check_ba(job):
    t=job['category']
    level=job['level']
    image_proof=None
    proof=job['scene_proof']
    if proof['environment']!=m.scenes.required_environment(t,level):
        raise ValueError('Wrong scene')
    m.scenes.check_physics(proof['observed'])
    m.scenes.check_cannons(job['prepared_bsg'],proof['observed'])
    if t=='support':
        src=m.ROOT/'baseline/BuildArena/asset'/('support_'+level+'.blv')
        if sha(src)!=proof['blv_sha256']:
            raise ValueError('Level hash')
        m.scenes.check_entities(proof['observed'],src)
        from PIL import Image
        import support_bounds
        b=job.get('support_bounds',{})
        if (b.get('authored_disabled') is not True or b.get('enabled_after') is not True or
                b.get('blv_sha256')!=proof['blv_sha256'] or not b.get('scene_request')):
            raise ValueError('No evidence of the authored bounds')
        # A redraw can obscure the first screenshot. The second was taken after
        # arming the same machine, still before the simulation click.
        for name in ('verified_bounds.png','game_stopped.png'):
            path=Path(job['directory'])/name
            with Image.open(path) as im:
                try:
                    on=support_bounds.selected(im)
                except RuntimeError:
                    if name=='verified_bounds.png':
                        continue
                    raise
            if not on:
                raise ValueError('Free Build not selected in the pre-launch capture')
            image_proof=path
            break
    data=Path(job['capture_dir'])/'raw_telemetry.txt'
    if sha(data)!=job['raw_sha256'] or sha(job['csv_path'])!=job['csv_sha256']:
        raise ValueError('Modified telemetry')
    rows,_=m.native.original_physics.validate_and_extract(data.read_text(encoding='utf8'),job)
    out=io.StringIO(newline='')
    csv.writer(out).writerows(rows)
    if out.getvalue().splitlines()!=Path(job['csv_path']).read_text(encoding='utf8').splitlines():
        raise ValueError('Raw reconstruction differs from scored trace')
    with chdir(m.native.BASE),redirect_stdout(io.StringIO()):
        mod=importlib.import_module('analyze.sim_'+t)
        kw={'machine_dir':job['simulation_dir'],'verbose':True}
        if t=='transport':
            kw['sim_round']=1
        new=getattr(mod,'analyze_simulation_'+t)(**kw)
    metrics={'lift':['max_height','effective_propulsion_force','elevation_change','water_cannon_active'],
             'support':['ballast_max_weight_at_threshold','hold_time_above_threshold','ballast_min_height'],
             'transport':['max_transport_distance','tracking_target']}[t]
    if bool(new['pass'])!=bool(job['analysis']['pass']) or bool(new.get('hacked'))!=bool(job['analysis'].get('hacked')):
        raise ValueError('Changed pass or flag')
    for field in metrics:
        if not match(new.get(field),job['analysis'].get(field)):
            raise ValueError('Different '+field)
    return sha(data),image_proof


def check_bf(job,setting):
    import besiegefield_tasks as tasks
    import besiegefield_windows_tasks as windows
    folder=Path(job['capture_dir'])
    if sha(setting['source_level'])!=setting['level_sha256']:
        raise ValueError('Different level')
    if read(folder/'outcome.json')['capture_profile']!=windows.CAPTURE_PROFILE:
        raise ValueError('Capture profile')
    recomputed=windows.score(folder,setting,tasks.analyze(folder,job,setting))
    for k in ('native_scene_win','score','terminal_reason','simulated_seconds','parts_alive_at_end'):
        if not match(recomputed[k],job['analysis'][k]):
            raise ValueError('Different '+k)
    return sha(folder/'samples.jsonl')


def sources():
    for label,p,slot,arm in names():
        r=read(p)
        if r['status']!='scored':
            continue
        collect(label,p,slot,arm)
        j=r['job']
        task=('car/car_level'+str(j['level'])) if j['category']=='movement' else None
        yield label,p,task,j
    for p in sorted((ROOT/'outputs/fast/field').glob('*/*/receipt.json')):
        r=read(p)
        if r['status']=='scored':
            plan=read(p.parents[1]/'plan.json')
            yield "field/"+(plan.get("series") or "initial"),p,r['task'],r['job']


def audit(label=None,output='recheck'):
    m.native.bootstrap_core()
    import besiegefield_windows_tasks as windows
    catalog=windows.catalog()
    rows=[]
    for group,path,task,j in sources():
        if label and not any(group.startswith(k) for k in label):
            continue
        if sha(j['prepared_bsg'])!=j['prepared_sha256']:
            raise ValueError('Modified export '+str(path))
        try:
            proof,frame=(check_bf(j,catalog[task]),None) if task else check_ba(j)
        except Exception as exc:
            raise RuntimeError(str(path)) from exc
        rows.append(dict(group=group,receipt=path.relative_to(ROOT).as_posix(),verified=True,
                         blueprint=j['prepared_sha256'],trace=proof,
                         bounds_capture=frame.name if frame else None,
                         bounds_sha256=sha(frame) if frame else None))
    if not rows:
        raise RuntimeError('No completed receipts')
    dest=REPORT/(output+'.csv')
    write(dest,csv_text(rows))
    print('Verified',len(rows),'records',flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--groups',nargs='+')
    ap.add_argument('--output',choices=('recheck','interim'),default='recheck')
    args=ap.parse_args()
    audit(args.groups,args.output)

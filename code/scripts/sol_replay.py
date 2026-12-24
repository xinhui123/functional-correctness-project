"""Matched local controls from archived final GPT-6.1 Sol JSON. No generation, no model calls."""
import argparse
from contextlib import chdir,redirect_stdout
from pathlib import Path
from uuid import uuid4
import json
import time

import machine_campaign as m
from search_results import SOL, FAST
from search_comparison import frozen, TRACKING

MODEL="openai/gpt-6.1-sol"
POLICY="archived_sol_reconstruction"
DEST=FAST/"n8"


def references(setting):
    history=m.native.read(SOL)
    row=next(i for i in history["settings"] if i["category"]+"_"+i["level"]==setting)
    if history["model"]!=MODEL or row["model"]!=MODEL:
        raise ValueError("Unexpected reference model")
    for ref in row['designs']:
        run=(m.ROOT/'outputs'/ref['run'].replace('\\','/').split('/outputs/')[-1]).resolve()
        if not run.is_relative_to(m.ROOT/'outputs/buildarena_observer'):
            raise ValueError("Unexpected reference location")
        manifest=m.native.read(run/'manifest.json')
        rev=manifest["revisions"][-1]
        if (manifest['model']!=MODEL or manifest["category"]+"_"+manifest["level"]!=setting or
                rev['model']!=MODEL):
            raise ValueError("Incorrect manifest")
        src=run/'revisions'/('r%02d'%rev["index"])/'design.json'
        record=dict(slot='sol'+str(ref['design']),setting=setting,archive=src.relative_to(m.ROOT).as_posix(),
                    original_indicator=ref['final_indicator'],manifest_sha256=m.native.digest(run/'manifest.json'))
        if not ref['final_physics_scored']:
            if rev['status']!='construction_failed':
                raise ValueError("Unexpected missing final score")
            yield dict(record,skip="Archived construction failure"),None
            continue
        if rev['status']!='evaluated' or ref['final_parts']!=rev['parts']:
            raise ValueError("Missing or substituted final design")
        design=m.native.read(src)
        yield dict(record,parts=ref['final_parts'],archive_sha256=m.native.digest(src),
                   design_key=m.digest(design)),design


def build(folder,record,design):
    slot=record["slot"]
    task,level=record["setting"].split("_")
    path=folder/slot/'receipt.json'
    if path.exists():
        r=m.native.read(path)
        if r["design_key"]!=record["design_key"] or r["tracking_seed"]!=TRACKING:
            raise ValueError("Different control in existing folder")
        return r
    start=time.perf_counter()
    ident="mc"+uuid4().hex[:14]
    work=folder/slot/ident
    work.mkdir(parents=True)
    project=folder/"machines"/(record["setting"]+"_sol_native_0_sim")
    job=dict(id=ident,index=slot,machine_id=ident,category=task,level=level,directory=str(work),
             machine_project=str(project))
    m.native.write(work/"design.json",design)
    m.native.bootstrap_core()
    m.native.generation.parse_response(json.dumps(design),task,level)
    with chdir(m.native.BASE),(work/'build.log').open('w',encoding='utf8') as log,redirect_stdout(log):
        job.update(m.native.generation.execute_design(design,job,work))
    if (job['status']!='ready_for_simulation' or job['parts']!=record['parts'] or
        not job['declared_part_count_matches'] or task=='transport' and not job['control_validated']):
        raise ValueError("Unmatched reconstruction "+str(work))
    m.native.prepare_physics(folder,{**job,"tracking_seed":TRACKING},job)
    r=dict(design_key=record['design_key'],tracking_seed=TRACKING,status=job['status'],job=job,
           seconds=time.perf_counter()-start)
    m.native.write(path,r)
    return r


def verify(folder,data):
    setting,=data['request']['settings']
    if folder.resolve()!=(DEST/setting).resolve() or data['request']['seed']!=TRACKING:
        raise ValueError("Invalid control group")
    if data['request']['summary_sha256']!=m.native.digest(SOL):
        raise ValueError("Changed source summary")
    for (ref,design),row in zip(references(setting),data["entries"],strict=True):
        if any(row[k]!=v for k,v in ref.items()) or ('skip' in row)!=(design is None):
            raise ValueError("Changed final reference or substituted controls")
        if design is None:
            continue
        j=m.native.read(folder/row['slot']/'receipt.json')['job']
        if m.native.read(Path(j['directory'])/'design.json')!=design:
            raise ValueError("Changed construction input")


def prepare(setting):
    folder=DEST/setting
    folder.mkdir(parents=True,exist_ok=True)
    records=list(references(setting))
    request=dict(policy=POLICY,settings=[setting],seed=TRACKING,summary_sha256=m.native.digest(SOL),
                 count=sum(d is not None for _,d in records),sources=m.native.sources())
    frozen(folder/'request.json',request)
    entries=[]
    for record,design in records:
        if design is None:
            entries.append(record)
            continue
        r=build(folder,record,design)
        j=r["job"]
        raw=Path(j["machine_bsg"])
        geometry=m.build_features(raw,j['category'],j['level'])[0]
        entries.append(dict(record,geometry=geometry,arm='archived GPT-6.1 Sol',raw=raw.relative_to(folder).as_posix(),
                            prepared_sha256=j['prepared_sha256'],build_seconds=r['seconds']))
        print(setting,record['slot'],j['parts'],flush=True)
    frozen(folder/'plan.json',dict(request=request,entries=entries))
    m.verified(folder)
    print("Verified",setting,request['count'],flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("settings",nargs='+')
    args=cli.parse_args()
    for key in args.settings:
        prepare(key)

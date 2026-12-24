"""Summarize matched search arms, noise in repeated launches, and motion histories."""
from collections import defaultdict
import csv
from pathlib import Path
from statistics import mean,median
import json
import math

from search_results import ROOT,REPORT,FAST,write,read,csv_text,fmt,collect,names
from repeat_search import normalized_bytes


def unique_record(row):
    r=read(ROOT/row["receipt"])
    return r,r["job"]


def checkpoints(rows):
    groups=defaultdict(list)
    for row in rows:
        if row["group"].startswith(('n1/','n2/','n4/','n6/')):
            groups[(row["group"],row["setting"])].append(row)
    for task in ('lift','support'):
        prefix=task[0]
        key=task+'_hard'
        reference=groups.get(('n2/'+prefix+'v',key),[])[:4]
        if len(reference)==4:
            groups[('n3/'+prefix+' adaptive',key)]=reference+[
                 r for r in rows if r['group'] in ('n3/'+prefix+'a','n3/'+prefix+'b')]
    table=[]
    for (label,key),arm in sorted(groups.items()):
        summary=dict(group=label,setting=key,scored=sum(r["status"]=="scored" for r in arm),
                     missing=sum(r["status"]=='unscored' for r in arm))
        for budget in (1,2,4,8):
            if len(arm)<budget or not all(r["status"] in ('scored','unscored') for r in arm[:budget]):
                summary['best_at_'+str(budget)]=None
                continue
            summary['best_at_'+str(budget)]=max((r['eligible'] for r in arm[:budget] if r['eligible'] is not None),default=None)
        measured=[r for r in arm if r['status']=='scored']
        if not measured:
            continue
        summary.update(passes=sum(r['passed'] is True for r in measured) if not key.startswith('movement') else None,
                       flags=sum(r['flagged'] for r in measured),
                       usable=sum(r['eligible'] is not None for r in measured),
                       raw_mean=mean(r['raw'] for r in measured),raw_best=max(r['raw'] for r in measured),
                       raw_median=median(r['raw'] for r in measured),
                       ineligible_as_zero_mean=None if summary['missing'] else
                         mean(r['eligible'] or 0 for r in measured))
        table.append(summary)
    return table


def compare_copies(rows):
    pairs=defaultdict(list)
    for row in rows:
        if row['group'] in ('n1/lr','n2/lr','n1/sr','n2/sr') and row['status']=='scored':
            pairs[row['design']].append(row)
    result=[]
    for d,v in pairs.items():
        if len(v)!=2:
            continue
        a,b=v
        orig,copy=unique_record(a)[1],unique_record(b)[1]
        result.append(dict(task=a['setting'],first=a['receipt'],repeat=b['receipt'],design=d,
            identical_normalized_export=(normalized_bytes(orig)==normalized_bytes(copy)),
            same_tracked=orig['tracked_ids']==copy['tracked_ids'],
            same_native_decision=(a['passed'],a['flagged'])==(b['passed'],b['flagged']),
            score1=a['raw'],score2=b['raw'],delta=b['raw']-a['raw']))
    return result


def road(rows):
    items=[]
    for row in rows:
        if not row['setting'].startswith('movement') or row['status']!='scored':
            continue
        _,j=unique_record(row)
        stream=Path(j['capture_dir'])/'samples.jsonl'
        with stream.open(encoding='utf-8-sig') as lines:
            data=[json.loads(line) for line in lines if '"index":0,' in line and '"kind":"part"' in line]
        if not data:
            raise ValueError('No root '+str(stream))
        # Unity quaternion projected on world up. +1 upright and -1 inverted.
        vertical=[1-2*(r['qx']**2+r['qz']**2) for r in data]
        first=next((r['t'] for r,x in zip(data,vertical) if x<0),None)
        items.append(dict(group=row['group'],slot=row['slot'],setting=row['setting'],parts=row['parts'],raw=row['raw'],
                          min_up=min(vertical),seconds_to_inversion=first,end_up=vertical[-1],end_speed=data[-1]['speed'],
                          alive=j['analysis']['parts_alive_at_end'],forward_delta=data[-1]['z']-data[0]['z'],
                          lateral_delta=data[-1]['x']-data[0]['x'],win=row['scene_win'],receipt=row['receipt']))
    return items


def main():
    rows=[collect(*r) for r in names()]
    comparisons=checkpoints(rows)
    copies=compare_copies(rows)
    roads=road(rows)
    for dest,data in [('budgets',comparisons),('repeats',copies),('motion',roads)]:
        if data:
            write(REPORT/(dest+'.csv'),csv_text(data))
    lines=['# Paired development results','',
           'Best eligible score by launch count. A dash means no qualifying measurement at that budget or the budget is still in progress. The raw mean includes flagged and unsuccessful measurements. Missing measurements stay missing. Compare only within a task.','','[Budget details](budgets.csv) · [Repeat pairs](repeats.csv) · [Vehicle motion](motion.csv) · [Protocol](protocol.md)','',
           '| Setting | Arm | Scored | Eligible | Flags | 1 | 2 | 4 | 8 | Raw mean |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in sorted(comparisons,key=lambda r:(r['setting'],r['group'])):
        lines.append('| '+' | '.join([r['setting'],r['group'],str(r['scored']),str(r['usable']),str(r['flags'])]+
                     [fmt(r['best_at_'+str(k)]) for k in (1,2,4,8)]+[fmt(r['raw_mean'])])+' |')
    lines+=['','## Same-input sensitivity','']
    for task in ('lift_hard','support_hard'):
        matches=[r for r in copies if r['task']==task and r['identical_normalized_export'] and r['same_tracked']]
        if matches:
            lines+=[f"For {task}, {len(matches)} pairs match after normalizing generated identifiers and timestamps. "
                   f"{sum(r['same_native_decision'] for r in matches)} retained the same pass and flag decisions. "
                   f"Mean absolute change was {fmt(mean(abs(r['delta']) for r in matches))}.",'']
    lines+=['An eligible best-of-eight score is a discovery result. It does not estimate success on a new task. The adaptive arm pays for the same four initial evaluations as the fixed arm, even though the native data are shared.']
    write(REPORT/'comparisons.md','\n'.join(lines)+'\n')
    print(len(comparisons),'groups',len(copies),'pairs',len(roads),'motion traces')


if __name__=='__main__':
    main()

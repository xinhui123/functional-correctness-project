"""Repeat independently compiled designs. New IDs and fixed official controls per launch."""
import argparse
import statistics
from pathlib import Path
from collections import defaultdict
import field_extensions as e
from search_results import REPORT,ROOT,csv_text,write


def choose(rows,low=False,require_win=False):
    options=[q for q in rows if not q['series'].startswith('confirm') and q['score'] is not None
             and (not require_win or q['won'])]
    if not options:
        raise ValueError('No eligible measured designs')
    return max(options,key=lambda q:(int(q['won']),(-1 if low else 1)*q['score']))


def movement_sources(key):
    if not key.startswith('car/') or key.endswith('level5'):
        return
    level=int(key.rsplit('level',1)[1])
    for arm in ('h','l'):
        path=e.ROOT.parent/'n4'/('m'+str(level)+arm)
        for q in e.f.m.verified(path)['entries']:
            if q.get('skip'):
                continue
            receipt=path/q['slot']/'receipt.json'
            r=e.read(receipt)
            j=r['job']
            if (r['status']!='scored' or j['category']!='movement' or int(j['level'])!=level or
                    j['prepared_sha256']!=e.f.native.digest(j['prepared_bsg']) or
                    e.f.m.car_features(j['program'])[0]!=q['geometry'] or
                    e.read(Path(j['capture_dir'])/'analysis.json')!=j['analysis']):
                raise ValueError('Movement source mismatch')
            yield dict(source='../'+receipt.relative_to(e.ROOT.parent).as_posix(),hash=e.f.native.digest(receipt),
                       geometry=q['geometry'],params=q['params'],parts=j['parts'],trial=q['slot'],
                       score=j['analysis']['score'],won=j['analysis']['native_scene_win'],series='n4'+arm)


def prepare(names,count,offset):
    seen=e.f.historical()
    catalog=e.f.w.catalog()
    for key in names:
        hist=e.catalog_history(key)+list(movement_sources(key))
        source=choose([v for v in hist if v['geometry'] not in seen],
                       low=catalog[key]['score_name']=='terminal_boulder_trigger_separation',
                       require_win=not (key.startswith('catapult/') and catalog[key]['level']<=7 or
                                        key.startswith('car/') and catalog[key]['level']<=4))
        recipe=e.program(source)
        for i in range(count):
            series='confirm'+str(offset+i)
            options=[(dict(mechanism='confirmation',parent=source),recipe)]
            e.prepare(series,key,options,1,seen,catalog,dict(method='replicate chosen program',parent=source),
                      repeat=True)
            q=e.read(e.f.folder(key,series)/'plan.json')['entries'][0]
            if q['geometry']!=source['geometry'] or q['historical_matches']:
                raise ValueError('Unexpected repeat input')


def analysis():
    data=defaultdict(list)
    for path in sorted(e.ROOT.glob('confirm*__*/plan.json')):
        plan=e.read(path)
        entry=plan['entries'][0]
        row=entry['params']['parent']
        old=e.program(row)
        dest=path.parent/'0'/'receipt.json'
        r=e.read(dest)
        j=r['job']
        if j['program']!=old or e.f.native.digest(j['prepared_bsg'])!=entry['sha']:
            raise ValueError('Changed repeat program '+str(path))
        if r['status']!='scored':
            continue
        data[(plan['task'],row['source'])].append((row,dest,j))
    table=[]
    for (key,src),items in sorted(data.items()):
        parent=items[0][0]
        scores=[j['analysis']['score'] for _,_,j in items if j['analysis']['score'] is not None]
        ids={j['id'] for _,_,j in items}
        if len(ids)!=len(items):
            raise ValueError('Duplicate confirmation')
        table.append(dict(setting=key,source=src,source_score=parent['score'],source_win=parent['won'],
                          n=len(items),wins=sum(int(j['analysis']['native_scene_win']) for _,_,j in items),
                          minimum=min(scores,default=None),median=statistics.median(scores) if scores else None,
                          maximum=max(scores,default=None),
                          receipts='|'.join(d.relative_to(ROOT).as_posix() for _,d,j in items)))
    if table:
        write(REPORT/'field_confirmations.csv',csv_text(table))
    for row in table:
        print(row['setting'],row['wins'],'/',row['n'],row['median'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command',choices=['prepare','report'])
    ap.add_argument('--count',type=int,default=3)
    ap.add_argument('--offset',type=int,default=1)
    ap.add_argument('--names',nargs='+')
    a=ap.parse_args()
    if a.command=='prepare':
        if not (a.names and 1<=a.count<=10 and a.offset>=1):
            ap.error('Specify levels and 1..10 repeats')
        prepare(a.names,a.count,a.offset)
    else:
        analysis()

"""Additional offline checks of paired baselines and the sources of Movement labels."""
import json
from collections import Counter
from pathlib import Path
import csv
from hashlib import sha256

BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'outputs'
FAST=OUT/'fast'
def load(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def summary():
    counts=Counter()
    for path in sorted(FAST.glob('n8/*/plan.json')):
        for entry in load(path)['entries']:
            d=next(q for q in Path(entry['archive']).parents if q.name.startswith('design_'))
            m=load(BASE/d/'manifest.json')
            counts['sol_ba_seed_reused' if m['initial_generation_reused'] else 'sol_ba_fresh']+=1
            for pattern in ['initial_generation/request.json','requests/*/request.json']:
                for file in (BASE/d).glob(pattern):
                    counts['sol_ba_requests']+=1
                    counts['sol_ba_skill_marker']+='Previously observed skills' in file.read_text(encoding='utf-8-sig')
    m=OUT/'mcts/l3_20261211_124238_fc96'
    selections=[load(p) for p in m.glob('*/selection.json')]
    for row in selections:
        counts['mcts_selection_'+row['development_level']]+=1
    for line in (m/'events.jsonl').read_text(encoding='utf-8-sig').splitlines():
        r=json.loads(line)
        if r['event']=='prior_physics_trial_imported':
            counts['mcts_imported_'+('development' if r['arm'] in ('parent','challenger') else 'evaluation')]+=1
    origins={}
    for folder in [OUT/'besiegefield_suite/sol25_20261119_180638_da3e6',OUT/'bf30/20261202_172036_647e6e']:
        origins[folder.name]={j['id']:j for j in load(folder/'manifest.json')['jobs']}
    for name in ['bf_jev45','bf_jev45_text']:
        for j in load(OUT/name/'manifest.json')['jobs']:
            src=origins[j['source_run']][j['source_design']]
            assert j['task']==src['task']
            assert src['revisions'][j['source_revision']]['program']==j['program']
            counts[name+'_matching_seed']+=1
    req=BASE/'reports/task_leakage_20261222/requests.csv'
    with req.open(encoding='utf-8-sig',newline='') as fp:
        index={(r['job'],int(r['revision'])):r for r in csv.DictReader(fp) if r['campaign']=='BF30'}
    jobs=origins['20261202_172036_647e6e']
    rows={rev['id']:index[j['id'],rev['index']] for j in jobs.values()
          for rev in j['revisions'] if rev.get('analysis')}
    for t in load(FAST/'n4/train.json'):
        if 'bf30_' in t['id']:
            r=rows[t['id'].split('-')[-1]]
            counts['sol_movement_rows']+=1
            counts['sol_movement_direct']+=int(r['same_task_count'])>0
            counts['sol_movement_exposed']+=int(r['same_task_in_this_or_prior_request'])
            counts['sol_movement_matched_source']+=bool(r['identical_to_skill_source'])
    for label in ('lift','support'):
        fit=load(FAST/'n6'/(label+'_fit.json'))
        for x in fit['train']:
            for obs in x['observations']:
                p=FAST/obs['source']/'receipt.json'
                j=load(p)['job']
                assert j['level']=='hard' and j['category']==label
                counts[label+'_l3_fit_rows']+=1
    for folder in ('spacerh','radialm','radials'):
        priors=load(FAST/'n7'/folder/'origin.json')['prior']
        for path,h in priors.items():
            assert sha256((FAST/path).read_bytes()).hexdigest()==h
            counts[folder+'_prior_'+path.split('/')[1]]+=1
    return dict(counts)
if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    print(json.dumps(summary(),indent=2))

"""Recalculate descriptive tallies after omitting runs with documented earlier programs."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys

def rows(name):
    with (folder/name).open(encoding='utf-8-sig',newline='') as fp:
        return list(csv.DictReader(fp))

def compare(search,control):
    out=Counter()
    for t in levels:
        a=[r for r in search if r['task']==t]
        b=[r for r in control if r['task']==t]
        if not a or not b:
            out['unavailable']+=1
            continue
        metrics={r['metric'] for r in a+b}
        assert len(metrics)==1,(t,metrics)
        small=next(iter(metrics))=='terminal_boulder_trigger_separation'
        best=min if small else max
        v,w=[best(float(r['score']) for r in subset) for subset in [a,b]]
        out['tie' if v==w else 'search' if (v<w)==small else 'sol']+=1
    out['search_win_levels']=len({r['task'] for r in search if r['game_win']=='1'})
    out['sol_win_levels']=len({r['task'] for r in control if r['won']=='1'})
    return dict(out)

if __name__=='__main__':
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'snapshot'
    runs=rows('runs.csv')
    bf=[r for r in runs if r['benchmark']=='BF']
    sol=rows('sol_outcomes.csv')
    levels=sorted({r['task'] for r in bf})
    assert len(levels)==30
    retained=[r for r in bf if r['same_program_as_parent']!='1']
    explicitly_reused=[r for r in bf if r['same_program_as_parent']=='1']
    print(json.dumps(dict(
        all_records=compare(bf,sol),
        omit_documented_program_transfers_only=compare(retained,sol),
        omit_sol_directly_or_previously_exposed_revisions_only=compare(bf,[r for r in sol if r['exposed']=='0']),
        program_transfer_rows=len(explicitly_reused),
        distinct_parent_receipts=len({r['parent_receipt'] for r in explicitly_reused}),
        distinct_programs=len({r['ordered_program'] for r in explicitly_reused}),
        native_wins_only_with_program_transfer=sorted({r['task'] for r in bf if r['game_win']=='1'}-
                                                     {r['task'] for r in retained if r['game_win']=='1'}),
        n7_only_peaks=sum(r['groups'].startswith('n7/') and '/' not in r['task'] for r in rows('peaks.csv')),
        field_recorded_prior=sum(int(r['prior_entries'])>0 for r in bf),
        capped_discovery_below_threshold=sum(r['full_support']=='0' and float(r['score'] or 0)==1500 for r in runs),
        capped_discovery_held=sum(r['full_support']=='1' and float(r['score'] or 0)==1500 for r in runs)
    ),indent=2))

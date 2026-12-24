"""Generate an offline 39-setting review, with distinct native outcomes and search utilities."""
import csv
from collections import Counter
from html import escape
import math
from pathlib import Path
from statistics import mean
from search_results import ROOT,REPORT,sha,csv_text,write
from package_study import as_csv


def val(x):
    return float(x) if x not in (None,'') else None


def fmt(x):
    return '–' if val(x) is None else f'{float(x):,.2f}'


def link(path,label):
    if not path:
        return escape(label)
    if not (ROOT/path).resolve().is_relative_to(ROOT) or not (ROOT/path).is_file():
        raise ValueError('Unresolved blueprint '+path)
    return '<a href="../../'+escape(path,quote=True)+'">'+escape(label)+'</a>'


def describe(v):
    family,num=v.rsplit('_level',1)
    return {'car':'Movement','cogplate':'Gearing'}.get(family,family.capitalize())+' L'+num


def compare():
    all_ba=as_csv('best')
    all_field=as_csv('field_best')
    trials=as_csv('trials')
    field=as_csv('field')
    audit=as_csv('recheck')
    repeats=as_csv('field_confirmations')
    rings=as_csv('rings')
    unlaunched=[q for q in trials+field if q['status']=='prepared']
    if any(q.get('group') not in ('n5/ls','n5/adj-90') or q.get('started') for q in unlaunched):
        raise ValueError('Unexpected unlaunched input')
    if unlaunched:
        write(REPORT/'unused_pilots.csv',csv_text(unlaunched))
    trials=[q for q in trials if q['status']!='prepared']
    if any(r['status'] not in ('scored','unscored') for r in trials+field):
        raise ValueError('Outstanding launches')
    paths={r['receipt'] for r in trials+field if r['status']=='scored'}
    good={r['receipt'] for r in audit if r['verified']=='True'}
    if paths!=good or len(good)!=len(audit) or len(paths)!=sum(r['status']=='scored' for r in trials+field):
        raise ValueError('Missing or duplicate validation')
    check={q['receipt']:q['blueprint'] for q in audit}
    for q in trials+field:
        if q['status']=='scored' and check[q['receipt']]!=q.get('blueprint_sha256',q.get('blueprint')):
            raise ValueError('Hash mismatch '+q['receipt'])
    benchmarks=[]
    details=[]
    paper=[1.8,890.6,86.5,211.4,44.5,7.1,34.9,6.8,21.5]
    names=[t+'_'+d for t in ['lift','support','transport'] for d in ['soft','medium','hard']]
    ref=dict(zip(names,paper))
    for row in all_ba:
        key=row['setting']
        scores=[r for r in trials if r['setting']==key and r['group'].split('/')[0] in ('n1','n2','n3','n5','n6','n7')
                and r['group'] not in ('n3/bridgecheck','n3/softcheck','n3/bridgebox','n7/ranges')]
        if len(scores)!=int(row['launches']):
            raise ValueError('Mixed groups '+key)
        count=len(scores)
        raw=[val(r['raw']) for r in scores if r['raw']]
        utility=[val(r['eligible']) or 0. for r in scores]
        peak=val(row['best'])
        if max(utility)!=peak:
            raise ValueError(key)
        benchmarks.append(dict(setting=key,launches=count,unscored=count-len(raw),passed=int(row['passed']),
          flags=int(row['flagged']),eligible=int(row['eligible']),raw_mean=mean(raw),utility_mean=mean(utility),
          best_eligible=peak,sol_final_valid=row['sol_eligible'],sol_best=row['sol_best'],paper_best_mean_n64=ref[key],
          route_completions=row['route_passes'],stops=row['route_ends_in_zone']))
        note=row['eligible']+'/'+str(count)+' eligible'
        if key.startswith('transport'):
            note+=' · '+link(row['endpoint_bsg'],row['route_ends_in_zone']+' stops')
        if key.startswith('support'):
            note+=' · peak hold '+fmt(row['peak_hold_s'])+' s'
        details.append(('BuildArena',key,row['metric'],count,link(row['bsg'],fmt(peak)),fmt(row['sol_best']),note,
                        'build',False))
    write(REPORT/'study_means.csv',csv_text(benchmarks))
    wins=ctrl_wins=score_only=better=equal=worse=review=0
    by_family=Counter()
    for row in all_field:
        key=row['setting']
        trial=key.split('/')[-1]
        won=int(row['wins'])>0
        by_family[key.split('/')[0]]+=int(won)
        has_trigger=row['trigger']!='score only'
        wins+=int(won)
        ctrl_wins+=int(int(row['sol_samples_with_win'])>0)
        score_only+=int(not has_trigger)
        peak=val(row['peak'])
        sol=val(row['sol_peak'])
        low=row['lower_is_better']=='True'
        if peak is not None and sol is not None:
            if math.isclose(peak,sol):
                equal+=1
            elif (peak<sol)==low:
                better+=1
            else:
                worse+=1
        reviewed=False
        if won and key.startswith('catapult/') and int(key.rsplit('level',1)[1])>8:
            reviewed=not any(int(q['level'])==int(key.rsplit('level',1)[1]) and q['within_5m']=='True'
                         and q['native_win']=='True' and not q['series'].startswith('confirm') for q in rings)
            review+=int(reviewed)
        badge='check' if reviewed else 'won' if won else 'missing' if has_trigger else 'score'
        text=link(row['win_bsg'],row['wins']+' native wins') if won else 'Unsolved' if has_trigger else 'Score only'
        if reviewed:
            text+=' · review ring path'
        if row['confirmations']!='0':
            rep=next(q for q in repeats if q['setting']==key)
            text+=' · '+(rep['wins']+'/'+rep['n']+' reruns won' if has_trigger else 'replay median '+fmt(rep['median']))
        if int(row['with_archive_overlap']):
            text+=' · archive overlap'
        details.append(('BesiegeField',trial,row['metric'],row['attempts'],link(row['bsg'],fmt(peak)),fmt(sol),text,badge,low))
    if len(details)!=39:
        raise ValueError('Incomplete suite')
    print('Verified',len(good),'missing',len(trials)+len(field)-len(good),'BF native',wins,'vs',ctrl_wins,
          'score only',score_only,'peak +/-/=',better,worse,equal,'ring review',review,'families',by_family)
    print('BA discovery',sum(q['launches'] for q in benchmarks),'BF discovery',sum(int(q['attempts']) for q in all_field))
    print('BF confirmations',len(repeats),sum(int(q['n']) for q in repeats))
    return details,len(good),wins,ctrl_wins,review


def capped_note(row, full_status):
    if row['goal']=='score only':
        return 'Score only','score'
    us,sol=(int(row[k+'_goal_hits']) for k in ('search','sol'))
    if row['benchmark']=='BuildArena':
        kind='completed routes' if row['goal']=='eligible route' else 'eligible trials'
        return f'{us} vs {sol} {kind}','build'
    status=('check' if full_status=='check' else 'won') if us else 'missing'
    warning=' &middot; review ring path' if status=='check' else ''
    return f'{us} vs {sol} native wins'+warning,status


def html():
    details,count,wins,ctrl,review=compare()
    limits=as_csv('capped')
    by_task={(r['benchmark'],r['setting'].split('/')[-1]):r for r in limits}
    if len(limits)!=len(details) or len(by_task)!=len(details):
        raise ValueError('Incomplete comparison')
    field=[r for r in limits if r['benchmark']=='BesiegeField']
    arena=[r for r in limits if r['benchmark']=='BuildArena']
    split=Counter(q['peak_leader'] for q in arena)
    total_cap=sum(int(r['cap_each']) for r in limits)
    eligible_cap=sum(bool(r['search_best']) for r in arena)
    wc,sc=(sum(int(r[key+'_goal_hits'] or 0)>0 for r in field) for key in ('search','sol'))
    body=[]
    capped=[]
    for bench,key,metric,n,peak,sol,note,status,low in details:
        name=describe(key) if bench=='BesiegeField' else key.split('_')[0].capitalize()+' L'+str(1+['soft','medium','hard'].index(key.split('_')[1]))
        body.append(f'<tr class="{status}" data-c="{status}"><td>{name}</td><td>{bench}</td>'
                    f'<td>{metric.replace("_"," ")} {"↓" if low else "↑"}</td><td>{n}</td><td>{peak}</td>'
                    f'<td>{sol}</td><td>{note}</td></tr>')
        r=by_task[(bench,key)]
        note,tag=capped_note(r,status)
        capped.append(f'<tr class="{tag}" data-c="{tag}"><td>{name}</td><td>{bench}</td>'
                      f'<td>{metric.replace("_"," ")} {"&darr;" if low else "&uarr;"}</td><td>{r["cap_each"]}</td>'
                      f'<td>{fmt(r["search_best"])}</td><td>{fmt(r["sol_best"])}</td><td>{note}</td></tr>')
    head="""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Besiege search results</title><style>
:root{font:16px/1.5 system-ui,sans-serif;color:#17334b;background:#f3f7fa}
main{max-width:1290px;margin:3rem auto;padding:0 2%} h1{letter-spacing:-.04em;font-size:2.1rem;line-height:1.15}
p{max-width:91ch} a{color:#076d88;text-underline-offset:3px}
nav{display:flex;gap:1.25rem;flex-wrap:wrap} .stats{display:flex;flex-wrap:wrap;gap:1rem;margin:1.5rem 0}
.stats>div{padding:1rem;flex:1;min-width:155px;background:white;border-radius:8px;border:1px solid #d5e1e9}
b{display:block;font-size:1.65rem;color:#103a58} #search,select{border:1px solid #9db4c3;border-radius:5px;padding:.65rem;font-size:1rem}
table{background:white;border-collapse:collapse;width:100%;font-size:.88rem;font-variant-numeric:tabular-nums}
td,th{padding:.68rem;text-align:left;border-bottom:1px solid #e0e9ef}td:nth-child(1){white-space:nowrap;font-weight:650}
th{position:sticky;top:0;background:#17334b;color:white;white-space:nowrap}td:nth-child(n+4):nth-child(-n+6){text-align:right}
tr.won td:first-child{border-left:4px solid #198363}tr.missing td:first-child,tr.check td:first-child{border-left:4px solid #cf743d}
tr:hover{background:#eef7fa}.table{max-height:74vh;overflow:auto;margin:1rem 0}small{color:#456478;font-size:.85rem}
[hidden]{display:none!important}
#budget{background:#103a58;color:white;border:0;font-weight:600;margin:1.3rem 0 .15rem 0}
#scope,#search{margin:.25rem 0;max-width:100%}.count{padding-left:1rem;white-space:nowrap}
</style><main><nav><a href="machines.zip">Download machines</a><a href="README.md">Study notes</a>
<a href="capped.csv">Equal trial counts</a><a href="first_use.csv">First use only</a><a href="study_means.csv">BuildArena means</a><a href="confirmations.csv">BuildArena repeats</a>
<a href="field_confirmations.csv">Field repeats</a><a href="rings.csv">Ring checks</a><a href="recheck.csv">Audit</a></nav>
<h1>Besiege search results</h1><small>22–23 December 2026 · Local development runs · Windows 1.90-25333</small>"""
    qualified=sum(bool(r['best']) for r in as_csv('best'))
    head+=f"""<div><label for="budget">Comparison </label><select id="budget">
<option value="all">All discovery trials</option><option value="limited">Equal scored trials per setting</option></select></div>
<section data-view="limited" hidden>
<div class="stats"><div><b>{total_cap:,}</b>Scored trials per method</div>
<div><b>{eligible_cap} / 9</b>BuildArena settings with eligible results</div>
<div><b>{wc} / 19</b>Field settings with a native win</div>
<div><b>{sc} / 19</b>Sol settings with a native win</div></div>
<p>At this budget the search led on {split['search']} BuildArena settings, Sol led on {split['sol']} and neither side qualified on {split['neither']}.
Trial counts apply to each side. Outcome counts show our search first, then Sol. Three Field ring settings require trajectory review.</p>
<p>For each setting take the earliest scored attempts up to the smaller available count. The order includes uniform pilots.
Sol uses final BuildArena inputs and Field samples in revision order. Training and development costs differ.
A down arrow means lower is better. <a href="capped.csv">Inspect the included trials</a>.</p></section>
<section data-view="all"><section class="stats"><div><b>{count:,}</b>Scores checked</div>
<div><b>{qualified} / 9</b>BuildArena settings with eligible results</div>
<div><b>{wins} / 19</b>Field settings with a native win</div>
<div><b>{ctrl} / 19</b>Sol settings with a native win</div></section>
<p>Each peak links to its measured blueprint. A native win links to a winning Field trial. {review} ring settings need extra review.
Eleven Field levels have no win trigger. A small distance to the target is better on the rows marked ↓.</p>
<p>BuildArena shows unflagged passing peaks. Field peaks include failed attempts. Use the outcome column for goal completion.
Sol uses reconstructed final BuildArena inputs and archived Field revisions. The search had more attempts and used development feedback.</p>
<p>Counting only the first use of each layout across levels and excluding archival matches leaves every BuildArena peak unchanged and 7 Field settings with a win. See <a href="overlap.csv">layout history</a> for the exact matches.</p></section>
<input id="search" type="search" placeholder="Find a task or metric" aria-label="Search results">
<select id="scope" aria-label="Filter results"><option value="">All 39 settings</option>
<option value="build">BuildArena</option><option value="field">BesiegeField</option><option value="won">Native wins without a ring warning</option>
<option value="check">Review ring path</option><option value="missing">Unsolved</option><option value="score">Score only</option></select>
<small class="count" aria-live="polite" id="count"></small>
<div class="table"><table><thead><tr><th>Task</th><th>Benchmark</th><th>Measure</th><th>Trials</th>
<th>Search peak</th><th>Sol peak</th><th>Outcome</th></tr></thead><tbody data-view="all">"""
    tail="""</tbody></table></div><p>Support hits the 1,500 load cap before the end of the run. A peak can precede collapse.
Transport reports maximum displacement. Stops use a 2 m endpoint tolerance and require a return on L3.</p>
<script>
const s=document.querySelector('#search'),c=document.querySelector('#scope')
const budget=document.querySelector('#budget')
function filter(){
let shown=0
document.querySelectorAll('[data-view]').forEach(v=>v.hidden=v.dataset.view!==budget.value)
document.querySelectorAll('tbody tr').forEach(r=>{
let group=c.value
r.hidden=!r.textContent.toLowerCase().includes(s.value.trim().toLowerCase())||
(group!=='' && (group==='field'?r.dataset.c==='build':group!==r.dataset.c))
if(!r.hidden && !r.parentElement.hidden)shown++
})
document.querySelector('#count').textContent=shown+' of 39 settings'
document.querySelector('.table').scrollTop=0
}
budget.addEventListener('change',filter)
s.addEventListener('input',filter)
c.addEventListener('change',filter)
filter()
</script></main></html>"""
    write(REPORT/'review.html',head+'\n'.join(body)+'</tbody><tbody data-view="limited" hidden>'+'\n'.join(capped)+tail)


if __name__=='__main__':
    html()

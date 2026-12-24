"""Transfer a verified stayed deck to shorter spans and test material reductions."""
from search_extensions import BASE, prepare_ordered, frozen, native, campaign, TRACKING
from mechanism_search import GAPS, support_program


def sources():
    rows=[]
    for name in ('n1/su','n1/sr'):
        folder=BASE/name
        for e in campaign.verified(folder)['entries']:
            if 'skip' in e:
                continue
            path=folder/e['slot']/'receipt.json'
            r=native.read(path)
            if r['status']!='scored' or r['tracking_seed']!=TRACKING:
                raise ValueError('Prefix changed')
            j=r['job']
            if (j['scene_proof']['environment']!='support_hard' or native.digest(j['csv_path'])!=j['csv_sha256'] or
                    not j['support_bounds']['enabled_after']):
                raise ValueError("Unverified input")
            row=campaign.observed(r)
            if row['eligible'] and e['params'][1]<=3 and e['params'][6]==0:
                rows.append(dict(source=path.relative_to(BASE).as_posix(),hash=native.digest(path),
                                 score=row['score'],params=e['params']))
    return sorted(rows,key=lambda x:-x['score'])


def options(level,parent):
    # Bound depth so the structure does not need contact with the ground below the span.
    half=GAPS[level]//2
    radius,height,n,style,width,lanes,top,spacing,chord=parent['params']
    for ext,h,w,k,step,density in [(2,height,width,lanes,spacing,1),(2,2,3,3,1,1),
        (2,3,2,2,1,1),(2,2,2,2,1,1),(2,2,1,1,1,1),(2,3,1,1,1,1),
        (3,2,2,2,1,1),(2,1,2,2,1,1),(2,2,3,3,2,2),(2,3,3,3,2,2),
        (3,3,3,3,1,1),(3,3,2,2,1,1),(2,3,2,2,1,2)]:
        r=half+ext
        p=[r,h,max(2,round(r*n/radius/density)),style,w,k,top,step,chord]
        if p!=parent['params'] and len(support_program(p)['nodes'])<=400:
            yield p


def prepare(level):
    parents=sources()
    folder=BASE/'n7'/('scaled'+level[0])
    folder.mkdir(exist_ok=True,parents=True)
    proposals=[]
    for p in options(level,parents[0]):
        if not any(prop['params']==p for prop in proposals):
            proposals.append(dict(params=p,priority=100.-len(proposals),source=parents[0]['source']))
    frozen(folder/'origin.json',dict(method="guided transfer of the strongest eligible shallow L3 truss",
                                     measured=parents,task=level))
    prepare_ordered(folder,'support_'+level,proposals)


if __name__=='__main__':
    for level in ('medium','soft','hard'):
        prepare(level)

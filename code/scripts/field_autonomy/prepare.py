"""Produce and validate outcome-independent candidate pools without opening Besiege."""
from .common import CFG, ROOT, FAST, SCOPED, check, digest, load, write
from .designs import archived, build_pool


def prepare(run):
    import besiegefield_windows_tasks as w
    from machine_estimator import car_features
    cat=w.catalog()
    seen,wins=archived()
    # Store only the exclusion fingerprint, not archive outcomes.
    blocked=digest(sorted(seen))
    result={}
    poses=set()
    for n,name in enumerate(SCOPED):
        folder=run/'pools'/str(n)
        if name in wins:
            result[name]={'retired':True}
            continue
        path=folder/'pool.json'
        groups=load(path) if path.exists() else build_pool(cat[name],seen.copy(),folder)
        check(len(groups)<=16,'Group overflow')
        count=0
        for idx,g in enumerate(groups):
            for row in ([g['parent']] if g['parent'] else [])+g['pool']:
                key=row['geometry']
                check(key not in seen and key==car_features(row['tree'])[0],'Duplicate or edited candidate')
                check(row['pose'] not in poses,'Pose repeated across pools')
                poses.add(row['pose'])
                seen.add(key)
                count+=1
        result[name]=dict(groups=len(groups),candidate_count=count,sha=digest(groups),
                          level=cat[name]['level_sha256'],signature=digest(cat[name]))
        print('Checked',name,result[name],flush=True)
    write(run/'inventory.json',dict(blocked=blocked,settings=result))


if __name__=='__main__':
    prepare(FAST/'fa1')

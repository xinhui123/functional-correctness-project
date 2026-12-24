"""Tune braking and steering by measured stop error, preserving the native protocol."""
from math import atan2, degrees, hypot, sqrt
from transport_study import FAST, read, stats, check_aligned, trajectory
from search_extensions import prepare_ordered, campaign, frozen, native, TRACKING


def parents(level):
    folder=FAST/'n7'/('drive'+level[0])
    plan=campaign.verified(folder)
    data=[]
    for e in plan['entries']:
        if 'skip' in e:
            continue
        path=folder/e['slot']/'receipt.json'
        r=read(path)
        j=r['job']
        if (r['status']!='scored' or r['tracking_seed']!=TRACKING or
            j['scene_proof']['environment']!='barren_expanse' or native.digest(j['csv_path'])!=j['csv_sha256']):
            raise ValueError('Incomplete or inconsistent input '+str(path))
        check_aligned(j)
        info=stats(j)
        if (not campaign.observed(r)['eligible'] or sum((info['x16'],info['z16']))<10 or
               level!='soft' and info['min_load_height']<2 or level=='soft' and not e['params'][-1]):
            continue
        loss=info['nearest_target']+hypot(info['x16']-10,info['z16']-10)
        if level=='hard':
            loss+=info['final_error']
        data.append(dict(source=path.relative_to(FAST).as_posix(),sha256=native.digest(path),
                         params=e['params'],measurements=info,loss=loss))
    if len(data)<2:
        raise ValueError('Need two functioning parents')
    return sorted(data,key=lambda r:r['loss'])


def edit(parent,level,d_yaw,d_out,d_back):
    p=parent['params'].copy()
    q=parent['measurements']
    x,z=q['x16'],q['z16']
    length=hypot(x,z)
    # End-to-end travel includes coasting. Scale the hold time after estimating
    # the first-order response, with a small correction for initial acceleration.
    target=sqrt(200.)
    delay=0 if level=='soft' else 22
    p[4]=round(p[4]+45-degrees(atan2(x,z))+d_yaw,1)
    p[5]=round(delay+(p[5]-delay)*target/length+d_out)
    if level=='hard':
        reverse=hypot(x-q['x_end'],z-q['z_end'])
        p[6]=round(delay+(p[6]-delay)*target/reverse+d_back)
    return p


def prepare(level):
    data=parents(level)
    folder=FAST/'n7'/('brake'+level[0])
    folder.mkdir(exist_ok=True,parents=True)
    frozen(folder/'parents.json',dict(level=level,parents=data,
        goal='Stop at the destination and, on hard, return the payload to the origin.'))
    props=[]
    for yaw,out,back in [(0,0,0),(-1,-5,-5),(1,5,5),(-.4,0,4),(.4,0,-4),(-2,10,0),(2,-10,0)]:
        for p in data[:2]:
            params=edit(p,level,yaw,out,back)
            props.append(dict(params=params,priority=20.-len(props),source=p['source']))
    return prepare_ordered(folder,'transport_'+level,props)


if __name__=='__main__':
    for level in ('soft','medium','hard'):
        prepare(level)

"""Pilot beam layouts and initial engine variants for previously unserved settings."""
from search_extensions import BASE, frozen, native, prepare_ordered

ROOT=BASE/'n5'


def initial(key):
    if key=="lift_soft":
        return [(1,175,0,0,0),(2,185,0,0,0),(2,170,0,0,0),(1,180,0,0,0),
                (2,175,5,4,1),(2,175,0,0,1),(1,165,0,0,0),(1,175,-5,-4,0)]
    if key=="lift_medium":
        return [(pairs,stride,(pairs-1)*stride//2+1,ties,175,shift,cant)
                for pairs,stride,ties,shift,cant in (
                (4,2,-2,-4,-3),(5,2,-2,-4,-3),(5,2,-1,0,0),(6,2,-2,4,3),
                (3,2,-2,-4,-3),(4,2,-1,4,3),(5,2,-2,0,0),(4,4,-1,0,0),
                (3,4,-1,0,0),(6,2,-1,-5,-4))]
    variants=[
        (0,0,0,0,4,1),(0,1,0,0,-5,0),(1,0,0,1,8,1),(0,0,1,0,-6,1),
        (1,1,0,0,5,0),(0,1,1,0,9,1),(1,0,1,0,-5,0),(1,1,1,0,7,0),
        (2,1,0,0,-4,1),(1,2,1,1,8,0),(0,2,0,0,-4,1),(1,2,0,0,7,0)]
    radius,width,axles,stops,drive={
        "transport_soft":(1,1,2,0,26),"transport_medium":(2,3,2,1,52),
        "transport_hard":(4,4,2,1,58)}[key]
    return [(radius+i,width+j,axles+k,stops+side if stops else 0,turn,drive,rev)
            for i,j,k,side,turn,rev in variants]


def prepare(key):
    folder=ROOT/(key[0]+key.split('_')[1][0])
    proposals=[dict(params=list(p),priority=float(20-i)) for i,p in enumerate(initial(key))]
    folder.mkdir(parents=True,exist_ok=True)
    exclude=folder/'exclude.json'
    old=[r for plan in ['sky1','r1','flight','n5/testls','n5/testts','n5/pm','n5/ph']
         for r in native.read(BASE/plan/'plan.json')['entries'] if 'skip' not in r and r['setting']==key]
    frozen(exclude,dict(keys=sorted({r['design_key'] for r in old}),geometries=sorted({r['geometry'] for r in old})))
    return prepare_ordered(folder,key,proposals,count=8,exclusions=exclude)


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("keys",nargs="+",choices=["lift_soft","lift_medium","transport_soft","transport_medium","transport_hard"])
    args=cli.parse_args()
    for key in args.keys:
        prepare(key)

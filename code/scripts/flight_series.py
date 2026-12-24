"""Mechanical follow-ups to the compact flight screen. No optimization of tracking or scores."""
from math import sin,radians
from search_extensions import BASE, native, frozen, prepare_ordered
import argparse


def params(label):
    if label=='fineh':
        # One degree stabilizes the launch but can separate both rails after ~10 s.
        for cant in (.05,-.05,.10,-.10,.20,-.20,.4,-.4,.6,-.6,.8,-.8):
            yield [2,2,1,1,175,0,cant]
    elif label=='height':
        for sep in (177,173,178,172,180,170,182,168,185,165):
            yield [2,2,1,1,sep,0,0]
    elif label=='struts':
        for ties in (3,5,2):
            for cant in (.25,-.25,1,-1,2,-2):
                yield [2,2,1,ties,175,round(75*sin(radians(cant))),cant]
    elif label=='longh':
        for stride in (4,2):
            for cant in (.15,-.15,.5,-.5,1,-1,2,-2,3,-3):
                yield [3,stride,stride,1,175,round(75*sin(radians(cant)),1),cant]
    elif label=='integral':
        for mast in (1,2):
            for cant in (0,.1,-.1,1,-1,2,-2,3):
                yield [2,mast,0,-3,175,round(75*sin(radians(cant)),1),cant]
    elif label=='shorter':
        # A stacked heater leaves no need for the lateral torch clearance of the old rail.
        for pairs in (2,3,4):
            for c in (0,.15,-.15,1.):
                yield [pairs,2,pairs-1,-1,175,round(75*sin(radians(c)),1),c]
    elif label=='microh':
        for h,c in [(175,0),(170,0),(180,0),(165,0),(190,0),(175,.05),(175,-.05),
                    (175,.15),(175,-.15),(175,-.4)]:
            yield [1,2,0,1,h,0,c]
    elif label in ('radialm','radialh'):
        for h,c in [(175,0),(170,0),(180,0),(175,.05),(175,-.05),(175,.15),(175,-.15),
                    (175,.33),(175,-.33),(165,0),(185,0)]:
            yield [0,1,0,1,h,0,c]
    elif label=='spacerh':
        for h in [189,191,188,192,185,195,187,193,186,194]:
            yield [1,2,0,1,h,0,0]
    elif label=='spacerm':
        for h in [169,171,168,172,165,174,167,173,166,164]:
            yield [0,1,0,1,h,0,0]
    elif label in ('axish','tightenh'):
        for h in ([185,190,188,192,186,195,184,187,193,189] if label=='axish' else
                  [184,186,183,182,181,184.5,185.5,183.5,186.5,182.5]):
            yield [0,1,0,1,h,0,0] if label=='axish' else [1,2,0,1,h,0,0]
    elif label=='tunem':
        for h in (169.5,170.5,170.25,169.75,171.5,168.5,172.5,171.25,169.25,168.75):
            yield [0,1,0,1,h,0,0]
    elif label=='radials':
        for h in [170,175,165,180]:
            yield [0,1,0,1,h,0,0]
    else:
        raise ValueError(label)


def prepare(label):
    root=BASE/"n7"/label
    root.mkdir(exist_ok=True,parents=True)
    medium=label in ('integral','shorter','radialm','spacerm','tunem')
    obs=BASE/"n5"/"eng" if medium else BASE/"n7"/"compacth"
    if label in ('spacerm','radials'):
        obs=BASE/'n7'/'radialm'
    if label=='spacerh':
        obs=BASE/'n7'/'microh'
    if label in ('axish','tightenh','tunem'):
        obs=BASE/'n7'/('spacerm' if label=='tunem' else 'spacerh')
    data=native.read(obs/"plan.json")
    inputs={}
    for item in data["entries"]:
        if 'skip' in item:
            continue
        path=obs/item['slot']/'receipt.json'
        if native.read(path)['status']!='scored':
            raise ValueError("Missing diagnostic observation")
        inputs[path.relative_to(BASE).as_posix()]=native.digest(path)
    options=list(params(label))
    frozen(root/'origin.json',dict(series=label,reason="Maintain near-vertical thrust without breaking the upper frame",
            prior=inputs,params=options))
    task="lift_soft" if label=='radials' else "lift_medium" if medium else "lift_hard"
    return prepare_ordered(root,task,[dict(params=p,priority=100.-i) for i,p in enumerate(options)],
                           count=min(8,len(options)))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("labels",nargs='+')
    for label in cli.parse_args().labels:
        prepare(label)

"""Independent series on three spans. Compare the same deck motifs under different loads."""
from search_extensions import prepare_ordered, BASE, frozen, native
from mechanism_search import GAPS, support_program


def prepare(level):
    half=GAPS[level]//2
    options=[]
    for style,h,width,lanes,stations,spacing,chord in [
            (3,3,1,1,2,2,1),(4,3,1,1,2,1,0),(3,2,2,2,3,1,1),
            (4,2,2,2,2,2,1),(3,4,3,3,3,1,0),(4,4,2,2,2,1,0),
            (3,3,3,3,4,2,1),(4,3,2,2,3,2,1),(3,4,2,2,4,1,1),
            (4,2,1,1,2,2,0),(3,2,3,2,3,2,1),(3,4,1,1,2,1,0)]:
        r=half+2
        p=[r,h,min(stations,r-1),style,width,lanes,max(1,half//2),spacing,chord]
        if len(support_program(p)['nodes'])<=400:
            options.append(dict(params=p,priority=1./(1+len(options))))
    folder=BASE/'n7'/('bearing'+level[0])
    folder.mkdir(exist_ok=True,parents=True)
    frozen(folder/'hypothesis.json',dict(scope="guided development on already inspected spans",
        idea="Carry the central load through three or more braced rows directly to both banks.",
        seed=20261222,selection="same interleaved structural variants",options=options))
    prepare_ordered(folder,'support_'+level,options,count=8)


if __name__=='__main__':
    for level in ('hard','medium','soft'):
        prepare(level)

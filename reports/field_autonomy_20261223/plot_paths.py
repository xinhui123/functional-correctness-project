"""Draw a reproducible scientific figure from the measurements table and native traces."""
from pathlib import Path
from collections import defaultdict
import csv
import json
import math
import xml.etree.ElementTree as ET
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LEVELS=ROOT/'baseline/BesiegeField/environments/env_files'
SPEC={'delivery/delivery_level9':'Delivery L9','fly/fly_level1':'Fly L1','fly/fly_level2':'Fly L2'}
NAVY='#182942'
BLUE='#2651B4'
ORANGE='#B74D13'
RED='#A10D46'
LIGHT='#ABBAD0'


def paths(records,task):
    level=ET.parse(LEVELS/(task+'.blv'))
    dest=level.find("./Objects/Object[@Prefab='9003']/Position").attrib
    target=tuple(float(dest[k]) for k in 'xyz')
    delivery=task.startswith('delivery/')
    if delivery:
        payload=level.find("./Objects/Object[@Prefab='7014']").get('ID')
    def project(p):
        x,y,z=p
        return (x,z) if delivery else (math.hypot(x-target[0],z-target[2]),y)
    for r in records:
        job=json.loads((ROOT/r['receipt']).read_text(encoding='utf-8-sig'))['job']
        selected=[]
        with (Path(job['capture_dir'])/'samples.jsonl').open(encoding='utf-8-sig') as f:
            for line in f:
                if delivery and '"kind":"entity"' not in line:
                    continue
                if not delivery and '"index":0,' not in line:
                    continue
                p=json.loads(line)
                if not p['alive'] or (p['entity_id']!=payload if delivery else
                                       p['kind']!='part' or p['index']!=0):
                    continue
                selected.append(tuple(p[k] for k in 'xyz'))
        r['score']=float(r['score'])
        r['win']=int(r['native_win'])
        r['path']=list(map(project,selected))
        r['distance']=min(math.dist(p,target) for p in selected)
        r['near']=project(min(selected,key=lambda p:math.dist(p,target)))
        r['peak']=project(selected[-1] if delivery else max(selected,key=lambda p:p[1]))
    return project(target)


def main():
    data=defaultdict(list)
    with (HERE/'measurements.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            data[row['setting']].append(row)
    plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
                          'axes.spines.bottom':False,'text.color':NAVY,'font.size':10,
                          'xtick.color':NAVY,'ytick.color':NAVY,'axes.labelcolor':NAVY,'font.family':'DejaVu Sans'})
    fig,axes=plt.subplots(1,3,figsize=(13.6,5.9))
    fig.subplots_adjust(left=.065,right=.975,bottom=.265,top=.765,wspace=.33)
    fig.text(.035,.94,'Recorded paths and target positions',fontsize=19,fontweight='bold')
    fig.text(.035,.885,'Delivery follows the ball from above. Flight shows height against horizontal distance from the target axis.',fontsize=11.2)
    entries=[]
    for ax,(task,title) in zip(axes,SPEC.items()):
        group=data[task]
        delivery=task.startswith('delivery')
        dest=paths(group,task)
        best=max(group,key=lambda r:r['score'])
        nearest=min(group,key=lambda r:r['distance'])
        ax.set_axisbelow(True)
        ax.grid(color='#D9E0ED',lw=.6)
        ax.tick_params(axis='both',length=0,pad=5)
        ax.set_xlabel('X position (m)' if delivery else 'Horizontal offset (m)',labelpad=6)
        ax.set_ylabel('Z position (m)' if delivery else 'Height (m)',labelpad=5)
        ax.set_title(f"{title}    ·    {len(group)} trials",loc='left',fontsize=12,fontweight='bold',pad=12,color=NAVY)
        for r in group:
            if r not in (best,nearest):
                ax.plot(*zip(*r['path']),lw=.8,alpha=.46,color=LIGHT)
        for r,color,style,point in [(best,BLUE,'-','peak'),(nearest,ORANGE,'--','near')]:
            ax.plot(*zip(*r['path']),color=color,lw=1.8 if point=='peak' else 1.5,ls=style,zorder=3)
            ax.scatter(*r[point],s=37,color=color,zorder=4,edgecolor='white',linewidth=.55)
        if not delivery:
            ax.axhline(dest[1],lw=.9,linestyle=':',color=RED,zorder=2)
        ax.scatter(*dest,color=RED,marker='X',s=100,zorder=5,edgecolors='white',linewidths=.6)
        ax.margins(.065,.09)
        ax.text(.01,-.26,f"Top score  {best['score']:.2f} m",color=BLUE,transform=ax.transAxes,fontsize=10.6,fontweight='bold')
        ax.text(.01,-.34,f"Nearest sample  {nearest['distance']:.2f} m",color=ORANGE,transform=ax.transAxes,fontsize=10.6)
        entries.append({'task':task,'top':best['key'],'closest':nearest['key'],'distance':nearest['distance']})
    handles=[Line2D([0],[0],color=c,lw=2,ls=s,label=l) for c,s,l in
             [(BLUE,'-','Highest score'),(ORANGE,'--','Closest approach'),(LIGHT,'-','Other trials')]]
    handles.append(Line2D([0],[0],color=RED,lw=0,marker='X',markersize=8,label='Trigger position'))
    fig.legend(handles=handles,ncol=4,frameon=False,loc='lower right',bbox_to_anchor=(.983,.003))
    fig.text(.035,.025,'Nearest sample uses 3D distance. The game determines entry.',fontsize=9.2)
    fig.savefig(HERE/'paths.png',dpi=138)
    plt.close(fig)
    (HERE/'paths.json').write_text(json.dumps(entries,indent=2)+'\n',encoding='utf8')
    print(entries)


if __name__=='__main__':
    main()

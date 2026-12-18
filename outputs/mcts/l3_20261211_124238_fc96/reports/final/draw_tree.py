"""Render the two measured rollouts and the winner's cargo trace from analyze.py."""
import json
import math
import os
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
os.environ.setdefault("MPLCONFIGDIR", str(HERE.parents[3] / "buildarena/matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Polygon
from matplotlib.lines import Line2D
from PIL import Image

FACE = dict(east=(1,0,0), west=(-1,0,0), north=(0,1,0), south=(0,-1,0), up=(0,0,1), down=(0,0,-1))
CAMERA = (.797, -.368, .479)
INK, SUBTLE, ACCENT, BACK = "#192e35", "#4e6269", "#117066", "#fbfbf7"


def project(p):
    x, y, z = p
    return .419*x + .908*y, -.435*x + .201*y + .878*z


def geometry(candidate):
    centers, parts, ordered = {}, [], []
    for node in candidate["nodes"]:
        index = node["id"]
        parent = node.get("parent")
        face = node.get("face")
        kind = {"Powered Wheel":"wheel", "Small Wooden Block":"wood", None:"root"}[node.get("block")]
        centers[index] = tuple(a+b for a,b in zip(centers[parent], FACE[face])) if parent else (0,0,0)
        center = centers[index]
        parts.append(dict(kind=kind, parent=parent, face=face, screen=project(center)))

        def facet(points, value):
            world = [tuple(a+b for a,b in zip(p, center)) for p in points]
            depth = sum(sum(a*b for a,b in zip(p, CAMERA)) for p in world) / len(world)
            ordered.append((depth, index, [project(p) for p in world], value))

        if kind != "wheel":
            h = .46
            facet([(h,-h,-h),(h,h,-h),(h,h,h),(h,-h,h)], 50)
            facet([(-h,-h,-h),(h,-h,-h),(h,-h,h),(-h,-h,h)], 65)
            facet([(-h,-h,h),(h,-h,h),(h,h,h),(-h,h,h)], 27)
        else:
            radius, half_width, segments = .68, .235, 24
            rim = [(radius*math.cos(i*2*math.pi/segments), radius*math.sin(i*2*math.pi/segments))
                   for i in range(segments)]
            for j,(y,z) in enumerate(rim):
                yy,zz = rim[(j+1) % segments]
                if CAMERA[1]*(y+yy)+CAMERA[2]*(z+zz) > 0:
                    facet([(-half_width,y,z),(half_width,y,z),(half_width,yy,zz),(-half_width,yy,zz)],78)
            for scale,x,tone in [(1.,half_width,71),(.69,half_width+.006,43),(.24,half_width+.012,86)]:
                facet([(x,scale*y,scale*z) for y,z in rim], tone)
    return {"parts":parts, "faces":sorted(ordered,key=lambda v:v[0]), "depth":candidate["depth"]}


def install_viewer(branches):
    payload=[]
    for b in branches:
        # Convert the Cartesian projection to the SVG top-down screen coordinates once.
        parts=[{**p,"screen":[round(p["screen"][0],3),round(-p["screen"][1],3)]} for p in b["parts"]]
        points=[(a,-v) for _,_,polygon,_ in b["faces"] for a,v in polygon]
        xs,ys=zip(*points)
        pad=.85
        limits=(min(xs)-pad,min(ys)-pad,max(xs)-min(xs)+2*pad,max(ys)-min(ys)+2*pad)
        faces=[[idx," ".join(f"{x:.3f},{-y:.3f}" for x,y in poly),tone] for _,idx,poly,tone in b["faces"]]
        payload.append(dict(parts=parts,facets=faces,depth=b["depth"],viewBox=" ".join(f"{n:.3f}" for n in limits)))
    path=HERE/"winning-transport.html"
    text=path.read_text(encoding="utf-8")
    pattern=r'(<script type="application/json" id="ba-construction-data">).*?(</script>)'
    packed=json.dumps(payload,separators=(",",":"))
    replaced,n=re.subn(pattern,lambda m:m[1]+packed+m[2],text,flags=re.S)
    assert n==1 and len(replaced.encode("utf-8"))<1_000_000
    path.write_text(replaced,encoding="utf-8")


def tint(kind, value):
    base={"root":(23,121,111),"wood":(168,114,52),"wheel":(34,51,62)}[kind]
    weight=value/100 if kind!="root" else .25+.75*value/100
    return tuple((255*(1-weight)+v*weight)/255 for v in base)


def draw_machine(ax, branch, count):
    coords=[]
    for _,index,poly,value in branch["faces"]:
        if index>count:
            continue
        coords.extend(poly)
        ax.add_patch(Polygon(poly,facecolor=tint(branch["parts"][index-1]["kind"],value),
                             edgecolor="#39484a",linewidth=.52,joinstyle="round"))
    xs,ys=zip(*coords)
    cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2
    w,h=max(max(xs)-min(xs)+.36,2.15),max(max(ys)-min(ys)+.36,1.9)
    ax.set(xlim=(cx-w/2,cx+w/2),ylim=(cy-h/2,cy+h/2),aspect="equal")
    ax.set_axis_off()
    ax.set_facecolor("none")


def figure(data, branches):
    first,second=data["candidates"]
    fig=plt.figure(figsize=(13.2,9.3),facecolor=BACK)
    def label(x,y,text,size=11,color=INK,bold=False,align="left"):
        fig.text(x,y,text,fontsize=size,color=color,fontweight="bold" if bold else "normal",
                 ha=align,va="center",family="DejaVu Sans")
    def line(x1,y1,x2,y2):
        fig.add_artist(Line2D([x1,x2],[y1,y2],transform=fig.transFigure,color="#c2cfcc",lw=.8))
    def arrow(x1,y1,x2,y2,retained):
        fig.add_artist(FancyArrowPatch((x1,y1),(x2,y2),transform=fig.transFigure,
            arrowstyle="-|>",mutation_scale=11,lw=1.25,color=ACCENT if retained else "#758885",
            linestyle="-" if retained else (0,(2,2)),shrinkA=0,shrinkB=0))
    def node(branch,count,x,y,w,h,title,detail):
        draw_machine(fig.add_axes([x-w/2,y-h/2,w,h]),branch,count)
        label(x,y-h/2-.014,title,11,INK,True,"center")
        label(x,y-h/2-.039,detail,9,SUBTLE,False,"center")

    label(.044,.951,"One search, two Transport machines",23,INK,True)
    label(.045,.912,"BuildArena L3  /  Cycle 4  /  Evolved learning rule",12,SUBTLE)
    line(.045,.882,.955,.882)
    label(.045,.853,"Growth from the starting block",13,INK,True)
    arrow(.480,.853,.507,.853,True);label(.516,.853,"Retained tree edge",9,SUBTLE)
    arrow(.724,.853,.751,.853,False);label(.760,.853,"Sampled rollout",9,SUBTLE)

    node(branches[0],1,.089,.665,.081,.083,"1 part","Starting block")
    node(branches[0],2,.252,.665,.117,.100,"2 parts","Wood on east face")
    node(branches[0],13,.469,.732,.137,.105,"13 parts","Three east-side wheels")
    node(branches[0],20,.666,.732,.140,.105,"20 parts","First west-side wheel")
    node(branches[0],26,.869,.732,.160,.12,"26 parts · native pass","Trial 1")
    node(branches[1],3,.470,.511,.121,.09,"3 parts","Wood north of root")
    node(branches[1],14,.762,.511,.164,.10,"14 parts · native fail","Trial 2")
    arrow(.133,.665,.187,.665,True)
    arrow(.314,.680,.394,.728,False)
    arrow(.543,.731,.588,.731,False)
    arrow(.741,.731,.779,.731,False)
    arrow(.305,.646,.398,.524,True)
    arrow(.539,.512,.669,.512,False)
    line(.045,.409,.955,.409)

    label(.045,.378,"Trial 1 in Besiege",14,INK,True)
    image_ax=fig.add_axes([.045,.058,.210,.298])
    with Image.open(first["screenshot"]) as source:
        image_ax.imshow(source.crop((121,125,645,685)))
    image_ax.set_axis_off()
    label(.271,.308,"26 designed parts",14,INK,True)
    label(.271,.265,"1 starting block",10,SUBTLE)
    label(.271,.237,"21 wooden blocks",10,SUBTLE)
    label(.271,.209,"4 powered wheels",10,SUBTLE)
    label(.271,.153,"Besiege added the cargo",10,INK)
    label(.271,.127,"above the chassis.",10,INK)

    label(.507,.378,"Where the cargo actually went",14,INK,True)
    ax=fig.add_axes([.528,.090,.217,.257],facecolor="none")
    pts=first["points"];x=[s[1] for s in pts];y=[s[2] for s in pts]
    ax.add_patch(Circle((0,0),10,fill=False,lw=1,edgecolor="#7e8d91",ls=(0,(3,3))))
    ax.add_patch(Circle((10,10),2,facecolor="#e8e0c3",edgecolor="#8b743d",lw=1.1))
    ax.plot(x,y,color=ACCENT,lw=2)
    ax.scatter([0],[0],marker="o",s=28,c="white",edgecolors=INK,zorder=4)
    ax.scatter([x[-1]],[y[-1]],marker="s",s=28,c=ACCENT,zorder=4)
    ax.plot([10],[10],marker="+",color="#6d5a29",ms=7)
    ax.set(xlim=(-15,14),ylim=(-15,14),aspect="equal",xlabel="East (game units)",ylabel="North (game units)",
           xticks=[-10,0,10],yticks=[-10,0,10])
    ax.tick_params(labelsize=8,colors=SUBTLE,length=3);ax.xaxis.label.set_size(9);ax.yaxis.label.set_size(9)
    ax.spines[["top","right"]].set_visible(False)
    for side in ("left","bottom"):ax.spines[side].set_color("#8da29f")
    label(.776,.306,f"{first['native_distance']:.2f} units",14,ACCENT,True)
    label(.776,.277,"Farthest from origin",10,SUBTLE)
    label(.776,.236,"10-unit pass threshold (dashed)",9,SUBTLE)
    label(.776,.201,"Target disk within 2 units of (10, 10)",9,SUBTLE)
    label(.776,.145,f"Closest to target  {first['closest_to_goal']:.2f} units",10,INK)
    label(.776,.114,f"Finish at ({x[-1]:.2f}, {y[-1]:.2f})".replace("-","−"),10,INK)
    label(.045,.025,"Partial machines show the attachment grid. Only the two completed machines received physics scores.",9,SUBTLE)
    fig.savefig(HERE/"transport-tree.png",dpi=165,facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__=="__main__":
    data=json.loads((HERE/"winning-search.json").read_text(encoding="utf-8"))
    branches=[geometry(c) for c in data["candidates"]]
    install_viewer(branches)
    figure(data,branches)

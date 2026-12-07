"""Publication figures for the selective replanning draft. Scenario values are projections."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np

OUT = Path(__file__).resolve().parent
INK, TEAL, AMBER, GRAY = "#22343e", "#086675", "#aa572e", "#62727a"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "pdf.fonttype": 42,
                     "axes.labelcolor": INK, "axes.edgecolor": "#aab5b8",
                     "xtick.color": INK, "ytick.color": INK})

# Each panel occupies one step in the deployed decision, left to right.
fig = plt.figure(figsize=(7, 1.98))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 504), ylim=(0, 143))
ax.axis("off")

def block(x, y, w, h, title, lines, edge, fill):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=.1,rounding_size=3",
                               lw=.8,edgecolor=edge,facecolor=fill))
    ax.text(x+5,y+h-8,title,va="center",color=edge,fontsize=8.5,weight="bold")
    for i,line in enumerate(lines):
        ax.text(x+5,y+h-20-10*i,line,va="center",color=INK,fontsize=7.5)

def arrow(a,b):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=8,lw=.95,
                                color=GRAY,shrinkA=0,shrinkB=0))

for x,t in [(2,"Propose"),(124,"Choose a visit"),(255,"Choose an action"),(412,"Advance")]:
    ax.text(x,136,t,va="center",fontsize=9.4,weight="bold",color=INK)
block(1,61,100,43,"Base planner",["Current history","Short lookahead"],TEAL,"#edf5f5")
block(123,56,108,53,"Spend one call?",["Random visits,","fixed calendar or","observable state"],TEAL,"#edf5f5")
block(254,91,135,32,"Keep the proposal",["No review call"],GRAY,"#f4f5f5")
block(254,42,135,40,"Review the proposal",["Deeper planning or LLM","Log the executed action"],AMBER,"#fcf1e9")
block(412,58,90,49,"Next visit",["Update dose budget,","history and calls left"],TEAL,"#edf5f5")
arrow((101,82),(122,82))
for y in (107,62):
    ax.plot([231,241,241],[82,82,y],c=GRAY,lw=.9)
    arrow((241,y),(253,y))
    ax.plot([389,400,400],[y,y,82],c=GRAY,lw=.9)
arrow((400,82),(411,82))
ax.plot([1,502],[32,32],c="#cbd4d5",lw=.8)
ax.text(2,20,"Offline evaluator",weight="bold",fontsize=8.3,color=INK,va="center")
ax.text(88,20,"At most K changes to the base policy; exact value across all 16 visits.",fontsize=8,color=INK,va="center")
ax.text(88,8,"Paired rollouts score the realized return and elapsed time of each online policy.",fontsize=8,color=INK,va="center")
fig.savefig(OUT/"replanning_pipeline.pdf")
plt.close(fig)

def style(ax,axis="y"):
    ax.spines[["top","right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis=axis,color="#e1e6e7",lw=.7)
    ax.tick_params(length=2.5)

# Assumed finite-intervention headroom for the projected three-visit base.
# Gain units: 1e-3 reps/s per episode. Zero is an exact identity.
k=np.array([0,1,2,4,16])
ceil=np.array([0,.23,.35,.435,.48])
fig,(curve,bars)=plt.subplots(1,2,figsize=(7,2.04),gridspec_kw={"width_ratios":[1.1,1]})
fig.subplots_adjust(left=.095,right=.96,bottom=.25,top=.79,wspace=.44)
style(curve)
positions=np.arange(len(k))
curve.plot(positions,ceil,color=TEAL,marker="o",lw=1.7,ls="--",ms=4)
for x,y in zip(positions[1:],ceil[1:]):
    curve.annotate(f"{y:.3f}".rstrip("0"),(x,y),xytext=(0,6),textcoords="offset points",
                   ha="center",fontsize=7.3,color=TEAL)
curve.set(xlim=(-.18,4.22),ylim=(-.015,.57),xticks=positions,xticklabels=k,yticks=[0,.2,.4],
          xlabel="Allowed changes K (discrete settings)",ylabel="Gain over base")
curve.set_title("A   Opportunity by review budget",loc="left",weight="bold",fontsize=9)
style(bars,"x")
bars.tick_params(axis="y",length=0)
labels=["Random visits","Fixed calendar","State trigger","Offline ceiling"]
vals=[.082,.165,.270,.350]
for i,(lab,v) in enumerate(zip(labels,vals)):
    color=[GRAY,"#638999",TEAL,"#9d7953"][i]
    bars.barh(i,v,height=.43,color=color)
    bars.text(v+.008,i,f"{v:.3f}",va="center",fontsize=7.7,color=INK)
bars.set(xlim=(0,.419),ylim=(-.55,3.6),yticks=range(4),yticklabels=labels,
         xticks=[0,.1,.2,.3,.4],xlabel="Gain over base")
bars.set_title("B   Where to spend two calls",loc="left",weight="bold",fontsize=9)
fig.text(.96,.965,"PROJECTED SCENARIO",ha="right",fontsize=7,color=AMBER,weight="bold")
fig.savefig(OUT/"replanning_opportunity.pdf")
plt.close(fig)

# State/fixed/random timing from the same illustrative scenario as the main tables.
fig,ax=plt.subplots(figsize=(3.40,2.10))
fig.subplots_adjust(left=.18,right=.97,top=.78,bottom=.24)
style(ax)
for name,series,c,m,ls in [
    ("State",[.150,.270,.350],TEAL,"o","-"),("Fixed",[.090,.165,.247],"#496887","s","--"),
    ("Random",[.041,.082,.151],GRAY,"^",":")]:
    ax.plot([1,2,4],series,label=name,marker=m,color=c,ls=ls,lw=1.5,ms=4)
ax.set(xlim=(.8,4.2),ylim=(0,.39),xticks=[1,2,4],yticks=[0,.1,.2,.3],
       xlabel="Calls per 16-visit episode",ylabel="Episode gain")
ax.legend(frameon=False,fontsize=7.1,ncol=3,loc="upper center",bbox_to_anchor=(.49,1.26),columnspacing=1.2,handlelength=1.3)
fig.text(.97,.97,"PROJECTED",ha="right",va="top",fontsize=7,color=AMBER,weight="bold")
fig.savefig(OUT/"replanning_timing.pdf")
plt.close(fig)

# Identical frozen histories for the left panel. Own-policy paths for the right panel.
fig,(fixed,closed)=plt.subplots(1,2,figsize=(7,2.04),gridspec_kw={"width_ratios":[1.1,1]})
fig.subplots_adjust(left=.155,right=.95,top=.76,bottom=.23,wspace=.26)
for ax in (fixed,closed):
    style(ax,"x")
    ax.tick_params(axis="y",length=0)
    ax.set_ylim(-.65,2.6)
names=["Deeper planner","Qwen reviewer","Llama reviewer"]
ys=[2,1,0]
fixed.set_yticks(ys,labels=names)
for y,parts in zip(ys,[(68,30,2),(54,42,4),(48,41,11)]):
    offset=0
    for j,v in enumerate(parts):
        fixed.barh(y,v,left=offset,height=.43,color=[TEAL,"#dce4e6",AMBER][j])
        if v>=10:
            fixed.text(offset+v/2,y,str(v),ha="center",va="center",fontsize=7,color="white" if j!=1 else INK)
        offset+=v
fixed.set(xlim=(0,100),xticks=[0,25,50,75,100],xlabel="Share of common visits (%)")
fixed.set_title("A   Same visits: action value",loc="left",fontsize=9,weight="bold")
for y,v in zip(ys,[.270,.210,.120]):
    closed.barh(y,v,height=.43,color=TEAL)
    closed.text(v+.009,y,f"{v:.3f}",va="center",fontsize=8)
closed.set(xlim=(0,.35),xticks=[0,.1,.2,.3],yticks=[],xlabel="Paired episode gain")
closed.set_title("B   Own paths: two calls",loc="left",fontsize=9,weight="bold")
fig.legend([plt.Rectangle((0,0),1,1,fc=c) for c in [TEAL,"#dce4e6",AMBER]],
           ["Better","Equal","Worse"],loc="upper left",bbox_to_anchor=(.13,1.02),ncol=3,fontsize=7.3,frameon=False)
fig.text(.97,.97,"PROJECTED SCENARIO",ha="right",fontsize=7,color=AMBER,weight="bold")
fig.savefig(OUT/"replanning_reviewers.pdf")
plt.close(fig)

# Illustrative latency frontier. Standalone full planning bypasses the base and trigger.
fig, ax = plt.subplots(figsize=(3.38, 2.57))
fig.subplots_adjust(left=.17,right=.98,bottom=.22,top=.87)
style(ax)
frontier=[(.10,0),(.15,.270),(.35,.410)]
ax.plot(*zip(*frontier),color=TEAL,lw=1,ls="--",zorder=1)
points = [
    (.10,0,"Base",3,5,TEAL,"o"),(.15,.270,"Deeper, 2",1,8,TEAL,"o"),
    (.35,.410,"Full planner",-15,7,TEAL,"o"),(.42,.380,"Deeper, 16",3,-10,GRAY,"s"),
    (.91,.210,"Qwen, 2",0,7,AMBER,"D"),(1.01,.120,"Llama, 2",2,-11,AMBER,"D"),
    (6.50,.240,"Qwen, 16",-32,7,AMBER,"D"),(7.30,.045,"Llama, 16",-33,5,AMBER,"D")]
for sec,gain,name,dx,dy,color,marker in points:
    ax.plot(sec,gain,marker=marker,ms=3.9,mfc=color,mec=color)
    ax.annotate(name,(sec,gain),xytext=(dx,dy),textcoords="offset points",fontsize=7,color=INK)
ax.set_xscale("log")
ax.set(xlim=(.086,9.5),ylim=(-.026,.475),xticks=[.1,.3,1,3,8],
       xticklabels=["0.1","0.3","1","3","8"],yticks=[0,.1,.2,.3,.4],
       xlabel="Total seconds per episode (log scale)",ylabel="Episode gain")
ax.tick_params(axis="x",which="minor",bottom=False)
fig.text(.98,.97,"PROJECTED SCENARIO",ha="right",va="top",fontsize=7,color=AMBER,weight="bold")
fig.savefig(OUT/"replanning_latency.pdf")
plt.close(fig)

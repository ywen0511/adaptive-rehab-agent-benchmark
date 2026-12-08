"""Pipeline diagram for the selective replanning paper (no data). Result figures: plot_measured.py."""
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
# Measured result figures are drawn by plot_measured.py from paper/generated/measured.json.

"""Draw the favorable, constructed single-case trajectory for the supplement."""
from itertools import accumulate
from math import isclose
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from replay_supplement import CALL_LIMIT, RETENTION, VISITS, oracle, rollout, score

BUDGET = 44
CALENDAR = "#98603b"
STATE = "#006879"
INK = "#20343c"
GRAY = "#687779"
MODES = [("base", "Base only", GRAY), ("calendar", "Fixed calendar", CALENDAR),
         ("state", "State trigger", STATE)]


def visit_outcomes(rows):
    """Performance observed through each visit, using the zero-noise case."""
    latent = 0.0
    values = []
    for _, _, _, _, _, _, dose in rows:
        values.append(latent + 0.5 * dose**0.3)
        latent = RETENTION * (latent + dose**0.5)
    assert isclose(sum(values) / VISITS, score(rows), abs_tol=1e-12)
    return values


def draw(path):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8,
                         "pdf.fonttype": 42, "text.color": INK, "axes.labelcolor": INK,
                         "axes.edgecolor": "#a9b6b9", "xtick.color": GRAY, "ytick.color": GRAY})
    fig = plt.figure(figsize=(7.0, 3.62))
    fig.text(.012, .965, "A   Dose executed at each visit", fontsize=10, weight="bold", va="top")
    fig.text(.987, .964, "PROJECTED EXAMPLE  /  ONE CONSTRUCTED CASE", ha="right",
             va="top", fontsize=7.4, color="#885333", weight="bold")

    rows = {mode: rollout(mode, BUDGET) for mode, _, _ in MODES}
    timeline = fig.add_axes((.006, .556, .987, .305), xlim=(-2.85, 16.57), ylim=(-.45, 2.91))
    timeline.axis("off")
    for t in range(1, VISITS + 1):
        timeline.text(t, 2.65, str(t), ha="center", va="center", fontsize=7.2, color=GRAY)
    timeline.text(-2.64, 2.65, "Visit", fontsize=7.2, color=GRAY, va="center")
    for y, (mode, label, color) in zip([2, 1, 0], MODES):
        timeline.text(-2.64, y, label, va="center", weight="bold", color=color, fontsize=8)
        for t, _, _, proposal, _, review, dose in rows[mode]:
            text = f"{proposal}→{dose}" if review else str(dose)
            timeline.add_patch(FancyBboxPatch((t-.455, y-.34), .91, .68,
                               boxstyle="round,pad=0,rounding_size=0.08", lw=.6,
                               ec=color if review else "#dce3e5", fc=color if review else "#f2f5f5"))
            timeline.text(t, y, text, ha="center", va="center", fontsize=7,
                          weight="bold" if review else "normal", color="white" if review else INK)
    fig.text(.012,.526,"Filled cell = review call. The arrow shows the base proposal and the executed dose.",
             color=GRAY,fontsize=7.2)
    left=fig.add_axes((.078,.145,.365,.275))
    right=fig.add_axes((.571,.145,.350,.275))
    for ax in [left,right]:
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",lw=.52,color="#dfe5e6")
        ax.tick_params(length=2.4)
        ax.set_axisbelow(True)
        ax.axhline(0,lw=.8,color="#97a5a8")
        ax.set(xlim=(1,16.25),xticks=[1,4,8,12,16],xlabel="Visit")
    left.set_title("B   Dose budget after acting",loc="left",fontsize=9,weight="bold",pad=8)
    right.set_title("C   Gain realized through each visit",loc="left",fontsize=9,weight="bold",pad=8)
    left.set(ylim=(-4.45,.65),yticks=[-4,-3,-2,-1,0],ylabel="Units vs. base")
    right.set(ylim=(-.01,.25),yticks=[0,.1,.2],ylabel="Return vs. base")
    ref = rows["base"]
    base_obs = visit_outcomes(ref)
    for mode,label,color in MODES[1:]:
        path_rows = rows[mode]
        times=[r[0] for r in path_rows]
        diff=[(r[1]-r[-1])-(b[1]-b[-1]) for r,b in zip(path_rows,ref)]
        obs=visit_outcomes(path_rows)
        gain=list(accumulate((v-u)/VISITS for v,u in zip(obs,base_obs)))
        assert diff[-1]==0 and sum(r[5] for r in path_rows)==CALL_LIMIT
        assert isclose(gain[-1], score(path_rows)-score(ref), abs_tol=1e-12)
        line="--" if mode=="calendar" else "-"
        left.step(times,diff,where="post",lw=1.8,ls=line,color=color)
        right.plot(times,gain,lw=1.8,ls=line,color=color)
        right.plot(16,gain[-1],"o",ms=3,color=color)
        right.annotate(f"+{gain[-1]:.4f}",(16,gain[-1]),xytext=(4,0),textcoords="offset points",
                       fontsize=7,color=color,va="center",annotation_clip=False)
        print(label, "calls", [r[0] for r in path_rows if r[5]], "paired gain",f"{gain[-1]:.9f}")
    fig.text(.012,.018,"Both policies use two calls to the same eight-visit planner and spend 44 dose units.",
             fontsize=7.7,color=INK)
    fig.savefig(path)
    plt.close(fig)
    print("Two-change ceiling",f"{oracle(1,BUDGET,CALL_LIMIT,False)-score(ref):.9f}")


if __name__=="__main__":
    draw(Path(__file__).with_name("projected_trace.pdf"))

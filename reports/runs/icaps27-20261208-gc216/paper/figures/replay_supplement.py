"""Replay the constructed 16-visit supplement example. Run with Python 3."""
from functools import lru_cache

VISITS = 16
INITIAL_BUDGET = 32
DOSES = (1, 2, 3, 4)
RETENTION = 0.85
CALL_LIMIT = 2
CALENDAR = (4, 8)
MARGIN_THRESHOLD = 0.015


def feasible(visit, budget):
    return [dose for dose in DOSES if budget - dose >= VISITS - visit]


@lru_cache(maxsize=None)
def contribution(visit, dose):
    carryover = sum(RETENTION ** lag for lag in range(1, VISITS - visit + 1))
    return (0.5 * dose ** 0.3 + carryover * dose ** 0.5) / VISITS


@lru_cache(maxsize=None)
def uniform_tail(visit, budget):
    if visit > VISITS:
        return 0.0
    target = budget / (VISITS - visit + 1)
    dose = min(feasible(visit, budget), key=lambda u: (abs(u - target), u))
    return contribution(visit, dose) + uniform_tail(visit + 1, budget - dose)


@lru_cache(maxsize=None)
def window_value(visit, budget, depth):
    if visit > VISITS:
        return 0.0
    if depth == 0:
        return uniform_tail(visit, budget)
    return max(contribution(visit, a) + window_value(visit + 1, budget - a, depth - 1)
               for a in feasible(visit, budget))


@lru_cache(maxsize=None)
def proposal(visit, budget, depth):
    candidates = [(contribution(visit, a) + window_value(visit + 1, budget - a, depth - 1), a)
                  for a in feasible(visit, budget)]
    candidates.sort(key=lambda item: (-round(item[0], 12), item[1]))
    margin = candidates[0][0] - candidates[1][0] if len(candidates) > 1 else None
    return candidates[0][1], margin


def rollout(policy, initial_budget=INITIAL_BUDGET):
    budget, calls = initial_budget, CALL_LIMIT
    rows = []
    for visit in range(1, VISITS + 1):
        base, margin = proposal(visit, budget, 3)
        if policy == "calendar":
            review = visit in CALENDAR
        elif policy == "state":
            must_spend = VISITS - visit + 1 == calls
            review = calls > 0 and (must_spend or (margin is not None and margin <= MARGIN_THRESHOLD))
        else:
            assert policy == "base"
            review = False
        dose = proposal(visit, budget, 8)[0] if review else base
        rows.append((visit, budget, calls, base, margin, review, dose))
        calls -= int(review)
        budget -= dose
        assert budget >= VISITS - visit and calls >= 0
    assert budget == 0 and (policy == "base" or calls == 0)
    return rows


@lru_cache(maxsize=None)
def oracle(visit, budget, calls, restricted):
    if visit > VISITS:
        return 0.0
    base = proposal(visit, budget, 3)[0]
    allowed = [base] if not calls else feasible(visit, budget)
    if calls and restricted:
        allowed = {base, proposal(visit, budget, 8)[0]}
    return max(contribution(visit, a) + oracle(visit + 1, budget-a, calls-int(a != base), restricted)
               for a in allowed)


def score(rows):
    return sum(contribution(row[0], row[-1]) for row in rows)


def plot_effects(path):
    """Draw the optional figure from the same action ledger used for the table."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 1, figsize=(3.38, 2.26), sharex=True, sharey=True)
    fig.subplots_adjust(left=.15, right=.98, top=.90, bottom=.23, hspace=.65)
    base = rollout("base")
    for ax, policy, title in zip(axes, ("calendar", "state"), ("Fixed calendar", "State rule")):
        rows = rollout(policy)
        delta = [contribution(row[0], row[-1]) - contribution(ref[0], ref[-1])
                 for row, ref in zip(rows, base)]
        ax.axhline(0, color="#788890", linewidth=.7)
        for row, change in zip(rows, delta):
            visit = row[0]
            if abs(change) > 1e-12:
                ax.bar(visit, change, width=.55, color="#146779" if change > 0 else "#a64f30")
            if row[5]:
                ax.plot(visit, .122, marker="v", ms=4, color="#283740", clip_on=False)
        ax.set_title(title, loc="left", fontsize=8.5, weight="bold", pad=2)
        ax.set(xlim=(.45,16.55),ylim=(-.12,.14),yticks=[-.1,0,.1])
        ax.spines[["top","right"]].set_visible(False)
        ax.tick_params(labelsize=7, length=2)
    axes[-1].set(xticks=[1,2,4,7,8,12,16], xlabel="Visit")
    axes[-1].xaxis.label.set_size(8)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    for policy in ("base", "calendar", "state"):
        records = rollout(policy)
        print(policy, "visit, budget, calls, proposal, margin, called, dose")
        for record in records:
            print(*record, sep=", ")
        print(f"Return = {score(records):.9f}")
    base_return = score(rollout("base"))
    assert abs(base_return - oracle(1, INITIAL_BUDGET, 0, False)) < 1e-11
    for restricted in (False, True):
        ceiling = oracle(1, INITIAL_BUDGET, CALL_LIMIT, restricted) - base_return
        print(f"Two-change ceiling (restricted={restricted}) = {ceiling:.9f}")

    import sys
    from pathlib import Path
    if "--plot" in sys.argv:
        plot_effects(Path(__file__).with_name("supplement_trace.pdf"))

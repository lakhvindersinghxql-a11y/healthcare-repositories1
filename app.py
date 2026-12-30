# %% Healthcare Operations Dashboard
# In VS Code: click "Run All" (or "Run Cell" above this line). Needs healthcare.sql in the same folder.
import io, math, sqlite3
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import ipywidgets as widgets
from IPython.display import display, Image, Markdown

try:
    BASE = Path(__file__).parent
except NameError:
    BASE = Path.cwd()

db = sqlite3.connect(":memory:")
db.executescript((BASE / "healthcare.sql").read_text(encoding="utf-8"))
q = lambda sql: pd.read_sql(sql, db)

def show(fig):
    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png", dpi=100)
    plt.close(fig)
    display(Image(buf.getvalue()))

def title(text):
    display(Markdown(text))

# ---------- 1. Patient journey ----------
def journey(optimise=False):
    df = q("SELECT * FROM journey").drop(columns="patient_id")
    avg = df.mean()
    worst = avg.idxmax()
    title(f"### Patient journey\nAverage visit **{avg.sum():.0f} min**. Bottleneck: **{worst}**.")
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.5))
    if optimise:
        new = avg.copy(); new[worst] *= 0.7
        pd.DataFrame({"Current": avg, "What-if": new}).plot.bar(ax=ax[0], title="Minutes per stage")
        title(f"What-if: cutting {worst} time by 30% gives **{new.sum():.0f} min** per visit.")
    else:
        avg.plot.bar(ax=ax[0], title="Average minutes per stage")
    ax[1].hist(df.sum(axis=1), bins=15); ax[1].set_title("Total visit time")
    show(fig)

# ---------- 2. Appointment gaps ----------
def gaps(optimise=False):
    df = q("SELECT * FROM appointments")
    t = pd.crosstab(df.doctor, df.status)
    used = (df.status == "attended").mean()
    title(f"### Appointment gaps\nSlot utilisation **{used:.0%}**, unused slots **{(df.status != 'attended').sum()}**.")
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.5))
    t.plot.bar(stacked=True, ax=ax[0], title="Slots by doctor")
    lost = df[df.status != "attended"].groupby("slot").size()
    lost.plot.bar(ax=ax[1], title="Unused slots by time slot")
    show(fig)
    if optimise:
        fill = (t.get("open", 0) * 0.8 + t.get("noshow", 0) * 0.5).round().astype(int)
        title("**Plan (assumed rates):** waitlist fills 80% of open slots; reminders and standby patients recover 50% of no-shows.")
        display(pd.DataFrame({"extra_patients": fill}))

# ---------- 3 & 4. Fleet and route optimiser ----------
def dist(a, b):
    return math.dist(a, b)

def length(route, pts):
    path = [(0, 0)] + [pts[i] for i in route] + [(0, 0)]
    return sum(dist(a, b) for a, b in zip(path, path[1:]))

def build_trips(order, demand, fleet):
    trips, i, k = [], 0, 0
    while i < len(order):
        v = fleet[k % len(fleet)]; load, route = 0, []
        while i < len(order) and load + demand[order[i]] <= v["capacity"]:
            load += demand[order[i]]; route.append(order[i]); i += 1
        if route:
            trips.append((v, route, load))
        k += 1
    return trips

def improve(route, pts):
    best, changed = route[:], True
    while changed:
        changed = False
        for i in range(len(best) - 1):
            for j in range(i + 2, len(best) + 1):
                new = best[:i] + best[i:j][::-1] + best[j:]
                if length(new, pts) < length(best, pts) - 1e-9:
                    best, changed = new, True
    return best

def plan(optimised):
    d = q("SELECT * FROM deliveries")
    fleet = q("SELECT * FROM vehicles").to_dict("records")
    pts = {r.id: (r.x, r.y) for r in d.itertuples()}
    demand = dict(zip(d.id, d.demand))
    order = list(d.id)
    if optimised:  # sweep by angle, then 2-opt each trip
        order.sort(key=lambda i: math.atan2(pts[i][1], pts[i][0]))
    trips = build_trips(order, demand, fleet)
    if optimised:
        trips = [(v, improve(r, pts), load) for v, r, load in trips]
    return trips, pts

def table(trips, pts):
    return pd.DataFrame([{"trip": n, "vehicle": v["id"], "stops": len(r), "load": load,
        "load_%": round(100 * load / v["capacity"]), "km": round(length(r, pts), 1),
        "cost_Rs": round(length(r, pts) * v["cost_per_km"])} for n, (v, r, load) in enumerate(trips, 1)])

def fleet(optimise=False):
    t = table(*plan(optimise))
    title(f"### Logistics fleet ({'optimised' if optimise else 'current'})\nDistance **{t.km.sum():.0f} km**, cost **Rs {t.cost_Rs.sum():,}**.")
    display(t)
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.5))
    t.plot.bar(x="trip", y="load_%", ax=ax[0], title="Capacity used (%)", legend=False)
    t.groupby("vehicle").cost_Rs.sum().plot.pie(ax=ax[1], autopct="%1.0f%%", title="Cost share", ylabel="")
    show(fig)

def routes(optimise=False):
    trips, pts = plan(optimise)
    base = table(*plan(False)).km.sum(); now = table(trips, pts).km.sum()
    title(f"### Delivery routes\n**{now:.0f} km**" + (f" vs {base:.0f} km current ({1 - now / base:.0%} saved)." if optimise else " in order received."))
    fig, ax = plt.subplots(figsize=(8, 5))
    for n, (v, r, _) in enumerate(trips, 1):
        x, y = zip(*([(0, 0)] + [pts[i] for i in r] + [(0, 0)]))
        ax.plot(x, y, marker="o", label=f"Trip {n} {v['id']}")
    ax.plot(0, 0, "ks", ms=10); ax.legend(fontsize=8); ax.set_title("Routes (square = depot)")
    show(fig)

# ---------- 5. Supply chain ----------
def supply(optimise=False):
    d = q("SELECT * FROM inventory")
    d["days_left"] = (d.stock / d.daily_use).round(1)
    d["reorder_point"] = d.daily_use * (d.lead_days + 3)  # 3 days safety stock
    low = d.stock < d.reorder_point
    title(f"### Supply chain\n**{low.sum()}** items are below reorder point.")
    fig, ax = plt.subplots(figsize=(10, 3.5))
    d.plot.bar(x="item", y=["stock", "reorder_point"], ax=ax, title="Stock vs reorder point")
    show(fig)
    if optimise:
        d["order_qty"] = ((2 * d.daily_use * 365 * d.order_cost / d.holding_cost) ** 0.5).round().astype(int)
        title("**Order now** (quantity = economic order quantity):")
        display(d.loc[low, ["item", "supplier", "days_left", "lead_days", "order_qty"]])
    else:
        display(d[["item", "stock", "days_left", "reorder_point", "supplier"]])

# ---------- 6. Bill of materials ----------
def materials(optimise=False):
    d = q("""SELECT b.item, SUM(b.qty*k.demand) AS required, i.stock, i.unit_cost
             FROM bom b JOIN kit_demand k USING(kit) JOIN inventory i USING(item) GROUP BY b.item""")
    d["shortage"] = (d.required - d.stock).clip(lower=0)
    cost = q("""SELECT b.kit, SUM(b.qty*i.unit_cost) AS cost_Rs FROM bom b JOIN inventory i USING(item) GROUP BY b.kit""")
    title("### Bill of materials")
    display(q("SELECT * FROM bom"))
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.5))
    cost.plot.bar(x="kit", y="cost_Rs", ax=ax[0], title="Material cost per kit", legend=False)
    d.plot.bar(x="item", y=["required", "stock"], ax=ax[1], title="Required vs stock")
    show(fig)
    if optimise:
        d["buy_cost_Rs"] = d.shortage * d.unit_cost
        title(f"**Purchase plan:** total Rs {d.buy_cost_Rs.sum():,.0f}")
        display(d[d.shortage > 0])

# ---------- Dashboard buttons ----------
MODULES = {"Patient journey": journey, "Appointment gaps": gaps, "Fleet": fleet,
           "Route optimiser": routes, "Supply chain": supply, "Bill of materials": materials}

pick = widgets.ToggleButtons(options=list(MODULES), description="Module:")
b1 = widgets.Button(description="Analyse", button_style="info")
b2 = widgets.Button(description="Optimise", button_style="success")
b3 = widgets.Button(description="Show all charts", button_style="warning")
b4 = widgets.Button(description="Clear")
out = widgets.Output()

def run(funcs, optimise):
    out.clear_output(wait=True)
    with out:
        for f in funcs:
            f(optimise)

b1.on_click(lambda _: run([MODULES[pick.value]], False))
b2.on_click(lambda _: run([MODULES[pick.value]], True))
b3.on_click(lambda _: run(MODULES.values(), False))
b4.on_click(lambda _: out.clear_output())

display(widgets.VBox([pick, widgets.HBox([b1, b2, b3, b4]), out]))
run(MODULES.values(), False)

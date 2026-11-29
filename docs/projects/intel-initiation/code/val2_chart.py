# Run from the project root folder.
import json, csv, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill
V=json.load(open('05_Valuation_Scenarios_Risks/valuation_results.json'))
rows=[r for r in csv.DictReader(open('04_Quant_Analysis/weekly_prices_2023-01_to_2026-04-24.csv')) if r["Date"]>="2025-04-25"]
lo52=min(float(r["INTC"]) for r in rows)
price=82.55; PT=55
bars=[("DCF: perpetuity growth",V["dcf"]["BEAR"]["per_share"],V["dcf"]["BULL"]["per_share"],V["dcf"]["BASE"]["per_share"]),
("DCF: exit multiple (9-15x EBITDA)",V["exit_dcf"]["BEAR"]["per_share"],V["exit_dcf"]["BULL"]["per_share"],V["exit_dcf"]["BASE"]["per_share"]),
("Sum-of-the-parts",V["sotp"]["BEAR"]["per_share"],V["sotp"]["BULL"]["per_share"],V["sotp"]["BASE"]["per_share"]),
("P/E 25-35x on FY2027E EPS",V["pe27"]["BEAR"]["low"],V["pe27"]["BULL"]["high"],(V["pe27"]["BASE"]["low"]+V["pe27"]["BASE"]["high"])/2),
("Street price targets (Apr 24, 2026)",45,111,None),
("52-week trading range",lo52,price,None)]
fig,ax=plt.subplots(figsize=(8.5,4.2),dpi=200)
plt.rcParams.update({"font.family":"DejaVu Sans"})
for s in ["top","right"]: ax.spines[s].set_visible(False)
ax.spines["left"].set_color("#c2c2c2"); ax.spines["bottom"].set_color("#c2c2c2")
yp=np.arange(len(bars))[::-1]
for y,(l,a,b,base) in zip(yp,bars):
    ax.barh(y,b-a,left=a,height=0.5,color="#257de0" if base is not None else "#9c9c9c")
    ax.annotate(f"${a:.0f}",(a,y),xytext=(-4,0),textcoords="offset points",ha="right",va="center",fontsize=8,color="#191919")
    ax.annotate(f"${b:.0f}",(b,y),xytext=(4,0),textcoords="offset points",ha="left",va="center",fontsize=8,color="#191919")
    if base is not None: ax.plot([base,base],[y-0.25,y+0.25],color="#191919",lw=2)
ax.set_ylim(-0.6,len(bars)-0.1); ax.axvline(price,color="#ec4647",lw=1.5,ls="--"); ax.annotate(f"Price ${price:.2f}",(price,len(bars)-0.4),xytext=(4,0),textcoords="offset points",fontsize=8,color="#191919")
ax.axvline(PT,color="#191919",lw=1.5,ls=":"); ax.annotate(f"Target ${PT}",(PT,len(bars)-0.4),xytext=(-4,0),textcoords="offset points",ha="right",fontsize=8,color="#191919")
ax.set_yticks(yp); ax.set_yticklabels([b[0] for b in bars],fontsize=8.5,color="#666666")
ax.tick_params(axis="x",colors="#666666"); ax.grid(axis="x",color="#e7e7e7",lw=0.6); ax.set_axisbelow(True)
ax.set_xlim(-5,125); ax.set_xlabel("Value per share ($)",color="#666666")
fig.suptitle("Almost every method values Intel below its $82.55 share price",x=0.01,ha="left",fontsize=11,color="#191919")
fig.text(0.01,0.005,"Bars: bear to bull case; black tick = base case. Our calculations as of Apr 24, 2026; Street targets per 24/7 Wall St.",fontsize=7,color="#666666")
fig.tight_layout(rect=(0,0.03,1,0.95)); fig.savefig('05_Valuation_Scenarios_Risks/chart_v1_football_field.png'); plt.close()

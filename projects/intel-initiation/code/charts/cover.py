# Run from the project root folder.
import csv, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.dates as mdates
from datetime import datetime
rows=[r for r in csv.DictReader(open('04_Quant_Analysis/weekly_prices_2023-01_to_2026-04-24.csv')) if r["Date"]>="2024-04-26"]
d=[datetime.strptime(r["Date"],"%Y-%m-%d") for r in rows]; p=np.array([float(r["INTC"]) for r in rows]); s=np.array([float(r["SPX"]) for r in rows])
rel=(p/p[0])/(s/s[0])*100
plt.rcParams.update({"font.family":"Liberation Sans","font.size":7,"axes.edgecolor":"#9c9c9c","xtick.color":"#444444","ytick.color":"#444444","axes.linewidth":0.6})
fig,ax=plt.subplots(figsize=(3.3,2.0),dpi=300)
ax.plot(d,p,color="#1f3864",lw=1.1,label="Price (US$, LHS)")
ax2=ax.twinx(); ax2.plot(d,rel,color="#9c9c9c",lw=0.9,label="Relative to S&P 500 (RHS)")
ax.axhline(55,color="#c00000",lw=0.7,ls="--"); ax.text(d[2],57,"Target $55",color="#c00000",fontsize=6.5)
ax.set_ylim(0,100); ax2.set_ylim(0,250)
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[4,10])); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b-%y"))
for a in (ax,ax2): a.tick_params(length=2,width=0.5)
ax.grid(axis="y",color="#e7e7e7",lw=0.5)
h1,l1=ax.get_legend_handles_labels(); h2,l2=ax2.get_legend_handles_labels()
ax.legend(h1+h2,l1+l2,loc="upper left",fontsize=6,frameon=False)
fig.tight_layout(pad=0.3); fig.savefig('06_Charts/cover_price.png')
print(p.max(),p.min(),d[np.argmax(p)],d[np.argmin(p)])

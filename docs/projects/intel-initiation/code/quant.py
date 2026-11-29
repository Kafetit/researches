# Run from the project root folder.
import csv, json, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.dates as mdates
from datetime import datetime
OUT="04_Quant_Analysis/"
rows=list(csv.DictReader(open(OUT+"weekly_prices_2023-01_to_2026-04-24.csv")))
d=[datetime.strptime(r["Date"],"%Y-%m-%d") for r in rows]
S={k:np.array([float(r[k]) for r in rows]) for k in rows[0] if k!="Date"}
lr=lambda x: np.diff(np.log(x))
y=lr(S["INTC"]); m=lr(S["SPX"]); s=lr(S["SOX"]); t=np.diff(S["TNX"]); dx=lr(S["DXY"]); o=lr(S["OIL"])
def ols(y,X):
    Z=np.column_stack([np.ones(len(y))]+X); b,*_=np.linalg.lstsq(Z,y,rcond=None); e=y-Z@b
    s2=e@e/(len(y)-Z.shape[1]); se=np.sqrt(np.diag(s2*np.linalg.inv(Z.T@Z))); r2=1-e@e/((y-y.mean())@(y-y.mean()))
    return b,b/se,r2,e
_,_,_,sres=ols(s,[m])
res={}
for name,mask in [("full",slice(None)),("pre_stake",np.array([x<datetime(2025,8,22) for x in d[1:]])),("post_stake",np.array([x>=datetime(2025,8,22) for x in d[1:]]))]:
    b,tt,r2,_=ols(y[mask],[m[mask],sres[mask],t[mask],dx[mask],o[mask]])
    res[name]={"n":int(np.sum(np.ones(len(y))[mask])),"coef":dict(zip(["alpha","SPX","SOX_excess","dTNX_pp","DXY","OIL"],np.round(b,3).tolist())),"t":dict(zip(["alpha","SPX","SOX_excess","dTNX_pp","DXY","OIL"],np.round(tt,2).tolist())),"r2":round(float(r2),3)}
json.dump(res,open(OUT+"weekly_factor_regression.json","w"),indent=1)
print(json.dumps(res,indent=1))
# ---- charts ----
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.edgecolor":"#c2c2c2","axes.labelcolor":"#666666","xtick.color":"#666666","ytick.color":"#666666","axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.color":"#e7e7e7","grid.linewidth":0.6})
C1,C2,C3,RED,TXT="#257de0","#f47230","#00b894","#ec4647","#191919"
# 1 indexed
fig,ax=plt.subplots(figsize=(8,4.2),dpi=200)
for k,c,l in [("INTC",C1,"Intel"),("SOX",C2,"Semiconductor index (SOX)"),("SPX",C3,"S&P 500")]:
    v=S[k]/S[k][0]*100; ax.plot(d,v,color=c,lw=2,label=l); ax.annotate(f"{l.split(' (')[0]} {v[-1]:.0f}",(d[-1],v[-1]),xytext=(4,0),textcoords="offset points",fontsize=8,color=TXT,va="center")
ax.axhline(100,color="#c2c2c2",lw=1); ax.set_ylabel("Indexed to 100 (Jan 6, 2023)")
ax.set_title("Intel lagged chip stocks for two years, then caught up in 2026",loc="left",fontsize=11,color=TXT)
ax.legend(frameon=False,loc="upper left",fontsize=8); ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1,7])); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
fig.text(0.01,0.005,"Source: Yahoo Finance weekly closes, Jan 2023 to Apr 24, 2026. Total-return adjusted.",fontsize=7,color="#666666")
fig.tight_layout(rect=(0,0.03,0.95,1)); fig.savefig(OUT+"chart_q1_indexed_performance.png"); plt.close()
# 2 rolling beta
roll=json.load(open("07_Build_Scripts/charts/roll.json"))
rd=[datetime.strptime(r[0],"%Y-%m-%d") for r in roll]
fig,axs=plt.subplots(1,2,figsize=(9,3.6),dpi=200)
axs[0].plot(rd,[r[1] for r in roll],color=C1,lw=2); axs[0].axhline(1,color="#c2c2c2",lw=1)
axs[0].set_title("Rolling 1-year beta vs S&P 500",loc="left",fontsize=10,color=TXT)
axs[1].plot(rd,[r[3]*100 for r in roll],color=C1,lw=2); axs[1].set_title("Rolling 1-year volatility (%, annualized)",loc="left",fontsize=10,color=TXT)
for a in axs:
    a.axvline(datetime(2025,8,22),color="#666666",lw=1,ls="--"); a.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1,7])); a.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
axs[0].annotate("US stake\nAug 22, 2025",(datetime(2025,8,22),1.05),xytext=(4,0),textcoords="offset points",fontsize=7,color="#666666")
fig.text(0.01,0.005,"Source: Yahoo Finance daily data; our calculations (252-day windows, month-end values).",fontsize=7,color="#666666")
fig.tight_layout(rect=(0,0.04,1,1)); fig.savefig(OUT+"chart_q2_rolling_beta_vol.png"); plt.close()
# 3 event study
ev=json.load(open("07_Build_Scripts/charts/events.json"))
ev=sorted(ev,key=lambda e:e["date"])
fig,ax=plt.subplots(figsize=(8,5.2),dpi=200)
labels=[f'{e["date"]}  {e["event"]}' for e in ev]; vals=[e["AR0"] for e in ev]
ypos=np.arange(len(ev))[::-1]
ax.barh(ypos,vals,color=[C1 if v>=0 else RED for v in vals],height=0.6)
for yy,v,e in zip(ypos,vals,ev):
    sig="*" if abs(e["t0"])>=2 else ""
    ax.annotate(f"{v:+.1f}%{sig}",(v,yy),xytext=(4 if v>=0 else -4,0),textcoords="offset points",ha="left" if v>=0 else "right",va="center",fontsize=7.5,color=TXT)
ax.set_yticks(ypos); ax.set_yticklabels(labels,fontsize=7.5); ax.axvline(0,color="#c2c2c2",lw=1)
ax.set_xlabel("Abnormal return on the event day (%), after removing the market's move")
fig.suptitle("Markets rewarded commercial wins and earnings far more than government money",x=0.01,ha="left",fontsize=10.5,color=TXT)
ax.set_xlim(-34,30); ax.grid(axis="y",visible=False)
fig.text(0.01,0.005,"* statistically significant (|t| ≥ 2). Market model vs S&P 500, estimated over trading days -280 to -30. Source: Yahoo Finance; our calculations.",fontsize=6.5,color="#666666")
fig.tight_layout(rect=(0,0.03,1,1)); fig.savefig(OUT+"chart_q3_event_study.png"); plt.close()
# 4 volatility
vol={"Intel":66.3,"AMD":60.4,"TSMC (ADR)":35.0,"Nvidia":34.6,"SOX index":33.1,"S&P 500":12.5}
fig,ax=plt.subplots(figsize=(7,3.2),dpi=200)
k=list(vol); v=list(vol.values()); yp=np.arange(len(k))[::-1]
ax.barh(yp,v,color=[C1 if x=="Intel" else "#9c9c9c" for x in k],height=0.6)
for yy,vv in zip(yp,v): ax.annotate(f"{vv:.0f}%",(vv,yy),xytext=(4,0),textcoords="offset points",va="center",fontsize=8,color=TXT)
ax.set_yticks(yp); ax.set_yticklabels(k); ax.grid(axis="y",visible=False)
ax.set_title("Intel is the most volatile of its peers (annualized daily volatility, last 12 months)",loc="left",fontsize=9.5,color=TXT)
fig.text(0.01,0.005,"Apr 25, 2025 to Apr 23, 2026. Source: Yahoo Finance; our calculations.",fontsize=7,color="#666666")
fig.tight_layout(rect=(0,0.04,1,1)); fig.savefig(OUT+"chart_q4_volatility.png"); plt.close()

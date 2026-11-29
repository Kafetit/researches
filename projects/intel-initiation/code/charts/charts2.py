# Run from the project root folder.
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from openpyxl import load_workbook
wb=load_workbook('02_Financial_Model/Intel_Financial_Model_2026-04-24.xlsx',data_only=True)
OUT="06_Charts/"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"axes.edgecolor":"#c2c2c2","axes.labelcolor":"#666666","xtick.color":"#666666","ytick.color":"#666666","axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.color":"#e7e7e7","grid.linewidth":0.6,"axes.axisbelow":True})
C=["#257de0","#f47230","#00b894","#f2a600"]; RED="#ec4647"; TXT="#191919"; GRY="#9c9c9c"
def get(sheet,label):
    ws=wb[sheet]
    for r in range(1,ws.max_row+1):
        if ws.cell(r,1).value==label: return [ws.cell(r,c).value for c in range(2,8)]
    raise KeyError(label)
yrs=["FY24A","FY25A","FY26E","FY27E","FY28E","FY29E","FY30E"]
H=wb["Historicals"]
def hist(row,col): return H.cell(row,col).value/1000
ccg=[hist(21,3)]+get("Proj_Base","CCG revenue"); dcai=[hist(22,3)]+get("Proj_Base","DCAI revenue")
oth=[hist(24,3)]+get("Proj_Base","All Other revenue"); ext=[53.101-33.346-16.125-3.601]+get("Proj_Base","External foundry revenue")
def foot(fig,t): fig.text(0.01,0.005,t,fontsize=6.5,color="#666666")
# c1 stacked revenue
fig,ax=plt.subplots(figsize=(8,3.8),dpi=200); x=np.arange(len(yrs)); bot=np.zeros(len(yrs))
for v,c,l in [(ccg,C[0],"Client (CCG)"),(dcai,C[1],"Data Center & AI (DCAI)"),(oth,C[2],"All Other"),(ext,C[3],"External foundry")]:
    v=np.array(v); ax.bar(x,v,bottom=bot,color=c,width=0.6,label=l,edgecolor="white",linewidth=1); bot+=v
for xi,t in zip(x,bot): ax.annotate(f"${t:.1f}B",(xi,t),xytext=(0,3),textcoords="offset points",ha="center",fontsize=7.5,color=TXT)
ax.set_xticks(x); ax.set_xticklabels(yrs); ax.set_ylabel("Revenue ($B)"); ax.grid(axis="x",visible=False)
ax.legend(frameon=False,ncol=4,fontsize=7.5,loc="upper left"); ax.set_ylim(0,max(bot)*1.18)
fig.suptitle("Data center drives the growth; PCs stay flat (base case)",x=0.01,ha="left",fontsize=10.5,color=TXT)
foot(fig,"FY24-25 actual (segments recast); FY26-30 our base-case estimates. Source: Intel filings; our estimates.")
fig.tight_layout(rect=(0,0.03,1,0.94)); fig.savefig(OUT+"exh_revenue_mix.png"); plt.close()
# c2 segment operating income
ccgoi=[hist(25,3)]+get("Proj_Base","CCG operating income"); dcoi=[hist(26,3)]+get("Proj_Base","DCAI operating income"); fdoi=[hist(27,3)]+get("Proj_Base","Intel Foundry operating income")
fig,ax=plt.subplots(figsize=(8,3.8),dpi=200); w=0.26
for i,(v,c,l) in enumerate([(ccgoi,C[0],"Client (CCG)"),(dcoi,C[1],"Data Center & AI"),(fdoi,RED,"Intel Foundry")]):
    ax.bar(x+(i-1)*w,v,width=w,color=c,label=l)
ax.axhline(0,color="#c2c2c2",lw=1); ax.set_xticks(x); ax.set_xticklabels(yrs); ax.set_ylabel("Operating income ($B)"); ax.grid(axis="x",visible=False)
ax.legend(frameon=False,ncol=3,fontsize=7.5,loc="lower right")
for xi,v in zip(x,fdoi): ax.annotate(f"{v:+.1f}",(xi+w,v),xytext=(0,-9 if v<0 else 3),textcoords="offset points",ha="center",fontsize=7,color=TXT)
fig.suptitle("The foundry is the hole: about $10B of losses a year, closing only slowly",x=0.01,ha="left",fontsize=10.5,color=TXT)
foot(fig,"FY24-25 actual; FY26-30 base-case estimates. Source: Intel filings; our estimates.")
fig.tight_layout(rect=(0,0.03,1,0.94)); fig.savefig(OUT+"exh_segment_profit.png"); plt.close()
# c3 FCF
yrs3=["FY23A","FY24A","FY25A","FY26E","FY27E","FY28E","FY29E","FY30E"]
simple=[-14.279,-16.834,-7.975]+get("Proj_Base","Simple FCF (OCF - gross capex)")[1:]
adj=[None,-2.228,-1.612]+get("Proj_Base","Adjusted FCF (company-style)")[1:]
x3=np.arange(len(yrs3)); fig,ax=plt.subplots(figsize=(8,3.6),dpi=200)
ax.bar(x3-0.18,simple,width=0.36,color=[RED if v<0 else C[0] for v in simple],label="Simple FCF (cash from operations - capex)")
ax.bar(x3[1:]+0.18,adj[1:],width=0.36,color=GRY,label="Intel's 'adjusted FCF' (adds partner and government money)")
ax.axhline(0,color="#c2c2c2",lw=1); ax.set_xticks(x3); ax.set_xticklabels(yrs3); ax.set_ylabel("$B"); ax.grid(axis="x",visible=False)
for xi,v in zip(x3,simple): ax.annotate(f"{v:.1f}",(xi-0.18,v),xytext=(0,-9 if v<0 else 3),textcoords="offset points",ha="center",fontsize=7,color=TXT)
ax.legend(frameon=False,fontsize=7.5,loc="upper left")
fig.suptitle("Intel has burned ~$39B of cash in three years; partners and the government filled the gap",x=0.01,ha="left",fontsize=10,color=TXT)
foot(fig,"Simple FCF = operating cash flow + gross capex. FY23-25 actual; FY26-30 base-case estimates. Source: Intel filings; our estimates.")
fig.tight_layout(rect=(0,0.03,1,0.94)); fig.savefig(OUT+"exh_fcf.png"); plt.close()
# c4 EPS scenarios
yrs4=["FY25A","FY26E","FY27E","FY28E","FY29E","FY30E"]; fig,ax=plt.subplots(figsize=(7,3.5),dpi=200)
for sc,c,l in [("Bull",C[2],"Bull"),("Base",C[0],"Base"),("Bear",RED,"Bear")]:
    v=get("Proj_"+sc,"Adjusted EPS ($)"); ax.plot(yrs4,v,color=c,lw=2,marker="o",ms=4,label=l)
    ax.annotate(f"{l} ${v[-1]:.2f}",(5,v[-1]),xytext=(6,0),textcoords="offset points",va="center",fontsize=7.5,color=TXT)
ax.set_ylabel("Adjusted EPS ($)"); ax.legend(frameon=False,fontsize=7.5,loc="upper left"); ax.set_xlim(-0.3,5.9)
fig.suptitle("Earnings recover in every scenario; the question is how fast",x=0.01,ha="left",fontsize=10.5,color=TXT)
foot(fig,"Adjusted EPS excludes stock compensation and restructuring, consistent with Intel's non-GAAP EPS. Source: our estimates.")
fig.tight_layout(rect=(0,0.03,1,0.94)); fig.savefig(OUT+"exh_eps_scenarios.png"); plt.close()
# c5 margin gap
fig,ax=plt.subplots(figsize=(7,3.0),dpi=200)
names=["TSMC (Q1'26)","Intel (Q1'26, non-GAAP)","Intel (FY25, non-GAAP)","Intel (FY23, non-GAAP)"]; vals=[66.2,41.0,36.7,43.6]
yp=np.arange(len(names))[::-1]; ax.barh(yp,vals,color=[GRY,C[0],C[0],C[0]],height=0.55)
for yy,v in zip(yp,vals): ax.annotate(f"{v:.1f}%",(v,yy),xytext=(4,0),textcoords="offset points",va="center",fontsize=8,color=TXT)
ax.set_yticks(yp); ax.set_yticklabels(names); ax.grid(axis="y",visible=False); ax.set_xlim(0,75); ax.set_xlabel("Gross margin (%)")
fig.suptitle("A 25-point gross margin gap to TSMC",x=0.01,ha="left",fontsize=10.5,color=TXT)
foot(fig,"Source: Intel and TSMC quarterly results; Manufacturing Dive (Apr 17, 2026).")
fig.tight_layout(rect=(0,0.04,1,0.92)); fig.savefig(OUT+"exh_margin_gap.png"); plt.close()
print("ok")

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
ax.axvline(PT,color="#191919",lw=1.5,ls=":"); ax.annotate(f"Draft target ${PT}",(PT,len(bars)-0.4),xytext=(-4,0),textcoords="offset points",ha="right",fontsize=8,color="#191919")
ax.set_yticks(yp); ax.set_yticklabels([b[0] for b in bars],fontsize=8.5,color="#666666")
ax.tick_params(axis="x",colors="#666666"); ax.grid(axis="x",color="#e7e7e7",lw=0.6); ax.set_axisbelow(True)
ax.set_xlim(-5,125); ax.set_xlabel("Value per share ($)",color="#666666")
fig.suptitle("Almost every method values Intel below its $82.55 share price",x=0.01,ha="left",fontsize=11,color="#191919")
fig.text(0.01,0.005,"Bars: bear to bull case; black tick = base case. Our calculations as of Apr 24, 2026; Street targets per 24/7 Wall St.",fontsize=7,color="#666666")
fig.tight_layout(rect=(0,0.03,1,0.95)); fig.savefig('05_Valuation_Scenarios_Risks/chart_v1_football_field.png'); plt.close()
# ---------- Excel valuation tab ----------
P="02_Financial_Model/Intel_Financial_Model_2026-04-24.xlsx"
wb=load_workbook(P)
for n in ["Valuation"]:
    if n in wb.sheetnames: del wb[n]
ws=wb.create_sheet("Valuation")
T=lambda **k: Font(name="Times New Roman",**k); HDR=PatternFill("solid",fgColor="1F3864")
r=1
def put(label,val=None,fmt=None,bold=False,src=""):
    global r
    ws.cell(r,1,label).font=T(bold=bold)
    if val is not None:
        c=ws.cell(r,2,val); c.font=T(bold=bold,color="0000FF" if not (isinstance(val,str) and val.startswith("=")) else "000000")
        if fmt: c.number_format=fmt
    if src: ws.cell(r,3,src).font=T(italic=True,size=9)
    r+=1; return r-1
def hdr(t,cols=()):
    global r
    ws.cell(r,1,t).font=T(bold=True,color="FFFFFF"); ws.cell(r,1).fill=HDR
    for i,c in enumerate(cols): x=ws.cell(r,2+i,c); x.font=T(bold=True,color="FFFFFF"); x.fill=HDR
    r+=1
ws.cell(r,1,"Valuation as of April 24, 2026 (price $82.55)").font=T(bold=True,size=13); r+=2
hdr("WACC")
rf=put("Risk-free rate (10-yr Treasury, Apr 24, 2026)",0.0431,"0.00%",src="Yahoo Finance ^TNX close")
rb=put("Raw beta vs S&P 500",1.90,"0.00",src="Step 4: 1.84 daily 3y, 1.88 weekly 2y, 2.09 daily 1y")
ab=put("Adjusted (Blume) beta = 0.67 x raw + 0.33",f"=0.67*B{rb}+0.33","0.00")
erp=put("Equity risk premium",0.05,"0.00%",src="Assumption")
ke=put("Cost of equity",f"=B{rf}+B{ab}*B{erp}","0.00%",True)
kd=put("Pre-tax cost of debt",0.058,"0.00%",src="Assumption: BBB-range yields")
tx=put("Tax rate",0.15,"0.0%")
E=put("Market value of equity ($B)",f"=82.55*5.023","#,##0.0")
D=put("Debt ($B) incl. $6.5B Fab 34 debt",f"=45.031+6.5","#,##0.0")
w=put("WACC",f"=B{E}/(B{E}+B{D})*B{ke}+B{D}/(B{E}+B{D})*B{kd}*(1-B{tx})","0.00%",True)
r+=1
hdr("DCF (base case)",["FY2026E*","FY2027E","FY2028E","FY2029E","FY2030E"])
uf=r; ws.cell(r,1,"Unlevered FCF ($B), from DCF_Inputs").font=T()
for i,col in enumerate("BCDEF"):
    c=ws.cell(r,2+i,f"=DCF_Inputs!{col}12*{0.75 if i==0 else 1}"); c.number_format='#,##0.0;(#,##0.0)'; c.font=T()
r+=1; tt=r; ws.cell(r,1,"Years from Apr 24, 2026 (mid-period)").font=T()
for i,v in enumerate([0.35,1.19,2.19,3.19,4.19]): ws.cell(r,2+i,v).font=T(color="0000FF")
r+=1; pvr=r; ws.cell(r,1,"Present value").font=T()
for i,col in enumerate("BCDEF"):
    c=ws.cell(r,2+i,f"={col}{uf}/(1+$B${w})^{col}{tt}"); c.number_format='#,##0.0;(#,##0.0)'; c.font=T()
r+=1
g=put("Terminal growth",0.03,"0.0%"); ro=put("Return on new invested capital (RONIC)",0.12,"0.0%")
nop=put("FY2030E NOPAT ($B)","=DCF_Inputs!F6","#,##0.0")
tv=put("Terminal value ($B) = NOPAT x (1+g) x (1 - g/RONIC) / (WACC - g)",f"=B{nop}*(1+B{g})*(1-B{g}/B{ro})/(B{w}-B{g})","#,##0.0")
pvtv=put("PV of terminal value",f"=B{tv}/(1+B{w})^4.69","#,##0.0")
ev=put("Enterprise value ($B)",f"=SUM(B{pvr}:F{pvr})+B{pvtv}","#,##0.0",True)
nd=put("Less: pro forma net debt (Q1 $12.2B + $14.2B Fab 34)",-26.442,"#,##0.0")
nc=put("Less: non-controlling interests (estimate)",-7.0,"#,##0.0",src="Estimate: Arizona partner + Mobileye minority")
ei=put("Plus: equity investments (book, incl. 49% Altera)",8.512,"#,##0.0")
eqv=put("Equity value ($B)",f"=B{ev}+B{nd}+B{nc}+B{ei}","#,##0.0",True)
ps=put("Value per share ($), 5,090M diluted shares",f"=B{eqv}/5.09","0.00",True)
r+=1
ws.cell(r,1,"*FY2026E counts 75% of the year's UFCF (Q1 already reported). Perpetuity terminal value implies only ~9x NOPAT; see exit-multiple cross-check below.").font=T(italic=True,size=9); r+=2
hdr("DCF sensitivity: value per share (WACC down, terminal growth across)",["2.0%","2.5%","3.0%","3.5%","4.0%"])
for k,vals in V["sens"].items():
    ws.cell(r,1,"WACC "+k).font=T()
    for i,v in enumerate(vals.values()): c=ws.cell(r,2+i,v); c.number_format="0.0"; c.font=T()
    r+=1
r+=1
hdr("Exit-multiple DCF cross-check (EV/EBITDA on FY2030E)",["Bear","Base","Bull"])
for lab,key in [("FY2030E EBITDA ($B)","ebitda30"),("Exit multiple (x)","mult"),("Enterprise value ($B)","ev"),("Value per share ($)","per_share")]:
    ws.cell(r,1,lab).font=T()
    for i,sc in enumerate(["BEAR","BASE","BULL"]): ws.cell(r,2+i,V["exit_dcf"][sc][key]).font=T()
    r+=1
ws.cell(r,1,f"Exit multiple needed to justify $82.55 (base case): {V['implied_exit_mult']}x FY2030E EBITDA").font=T(bold=True); r+=2
hdr("Trading comparables (FY2025 reported results; prices Apr 24, 2026)",["Mkt cap $B","EV $B","EV/Sales","EV/EBITDA","EV/EBIT","P/E","Op. margin"])
for k,c in V["comps"].items():
    ws.cell(r,1,k).font=T(bold=k.startswith("INTC"))
    for i,key in enumerate(["mktcap","ev","ev_sales","ev_ebitda","ev_ebit","pe","op_margin"]):
        v=c[key]; x=ws.cell(r,2+i,v if v is not None else "n/m"); x.font=T(); 
        if key=="op_margin" and v is not None: x.number_format="0.0%"
    r+=1
ws.cell(r,1,"TSM/UMC converted at 31.5 TWD/USD. QCOM FY25 EPS depressed by a one-off tax charge. AMD GAAP EPS depressed by acquisition amortization. Source: Yahoo Finance.").font=T(italic=True,size=9); r+=2
hdr("Sum-of-the-parts (FY2027E)",["Bear","Base","Bull"])
s0=r
labs=["Products EBIT FY27E net of $3B corporate costs ($B)","EV/EBIT multiple (x)","Products value ($B)","Intel Foundry value ($B)","Mobileye stake + 49% Altera ($B)","Less: net debt pro forma + minorities ex-Mobileye ($B)","Equity value ($B)","Value per share ($)"]
for j,l in enumerate(labs): ws.cell(s0+j,1,l).font=T(bold=j==7)
for i,(sc,m,fv) in enumerate([("Bear",14,0),("Base",18,50),("Bull",22,105)]):
    col="BCD"[i]
    ws.cell(s0,2+i,f"=Proj_{sc}!D10+Proj_{sc}!D11-3").number_format="0.00"
    c=ws.cell(s0+1,2+i,m); c.font=T(color="0000FF")
    ws.cell(s0+2,2+i,f"={col}{s0}*{col}{s0+1}").number_format="0.0"
    c=ws.cell(s0+3,2+i,fv); c.font=T(color="0000FF")
    c=ws.cell(s0+4,2+i,10.2); c.font=T(color="0000FF")
    c=ws.cell(s0+5,2+i,-31.442); c.font=T(color="0000FF")
    ws.cell(s0+6,2+i,f"={col}{s0+2}+{col}{s0+3}+{col}{s0+4}+{col}{s0+5}").number_format="0.0"
    x=ws.cell(s0+7,2+i,f"={col}{s0+6}/5.09"); x.number_format="0.00"; x.font=T(bold=True)
r=s0+8
pwrow=r; ws.cell(r,1,"Probability weights (bear / base / bull)").font=T()
for i,p in enumerate([0.25,0.5,0.25]): c=ws.cell(r,2+i,p); c.font=T(color="0000FF"); c.number_format="0%"
r+=1; ws.cell(r,1,"Probability-weighted value per share ($)").font=T(bold=True); x=ws.cell(r,2,f"=SUMPRODUCT(B{s0+7}:D{s0+7},B{pwrow}:D{pwrow})"); x.number_format="0.00"; x.font=T(bold=True)
r+=1
ws.cell(r,1,"Foundry: bear $0 (losses offset asset value), base ~0.5x net PP&E ($50B), bull ~1x net PP&E ($105B) if 14A wins a major customer.").font=T(italic=True,size=9); r+=2
hdr("Football field and draft price target ($/share)",["Low","Base","High"])
for l,a,b,base in bars:
    ws.cell(r,1,l).font=T(); ws.cell(r,2,round(a,1)).font=T(); ws.cell(r,3,round(base,1) if base else "").font=T(); ws.cell(r,4,round(b,1)).font=T(); r+=1
put("12-month price target",55,"0.00",True,"Anchored on SOTP; cross-checked with exit DCF and P/E.")
ws.column_dimensions["A"].width=62
for c in "BCDEFGH": ws.column_dimensions[c].width=11
wb.save(P); print("saved", lo52)

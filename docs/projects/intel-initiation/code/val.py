# Run from the project root folder.
import numpy as np, json
from datetime import date
# ---------- inputs ----------
price=82.55; sh=5.090  # bn diluted
rf=0.0431; erp=0.05; raw_beta=1.90; beta=0.67*raw_beta+0.33
ke=rf+beta*erp
kd_pre=0.058; tax=0.15; kd=kd_pre*(1-tax)
E=price*5.023; D=45.031+6.5
wd=D/(E+D); we=1-wd
wacc=we*ke+wd*kd
netdebt_pf=12.242+14.2      # Q1 net debt + Fab 34 buyback
nci=7.0                      # est. remaining minority interests (Arizona SCIP partner + Mobileye minority)
eq_inv=8.512                 # book equity investments incl. 49% Altera (Dec 2025)
bridge=-netdebt_pf-nci+eq_inv
ufcf={"BEAR":None,"BASE":[-0.17,3.45,6.27,8.65,11.34],"BULL":None}
# pull scenario UFCF from recalculated model
from openpyxl import load_workbook
wb=load_workbook('02_Financial_Model/Intel_Financial_Model_2026-04-24.xlsx',data_only=True)
def scen(sc):
    ws=wb["Proj_"+sc.title()]
    lab={ws.cell(r,1).value:r for r in range(1,ws.max_row+1)}
    g=lambda name:[ws.cell(lab[name],c).value for c in range(3,8)]
    ebit=g("Operating income ex-restructuring (EBIT)"); da=g("D&A"); cap=g("Gross capex"); off=g("Partner / government offsets"); wc=g("Working capital investment"); rs=g("Restructuring cash cost")
    t=[.11,.12,.13,.14,.15]
    nopat=[e*(1-tt) for e,tt in zip(ebit,t)]
    u=[n+d+c+o+w+r for n,d,c,o,w,r in zip(nopat,da,cap,off,wc,rs)]
    return u,nopat
times=[0.35,1.19,2.19,3.19,4.19]   # mid-period from Apr 24, 2026 (FY26 = remaining ~3 quarters)
def dcf(u,nopat,w,g=0.03,ronic=0.12,stub=0.75):
    flows=[u[0]*stub]+u[1:]
    pv=sum(f/(1+w)**t for f,t in zip(flows,times))
    tfcf=nopat[-1]*(1+g)*(1-g/ronic)
    tv=tfcf/(w-g); pvtv=tv/(1+w)**4.69
    ev=pv+pvtv; eq=ev+bridge
    return dict(pv_fcf=pv,tv=tv,pv_tv=pvtv,ev=ev,equity=eq,per_share=eq/sh,tv_share=pvtv/ev)
res={}
for sc in ["BEAR","BASE","BULL"]:
    u,n=scen(sc); res[sc]=dict(ufcf=[round(x,2) for x in u],nopat=[round(x,2) for x in n],**{k:round(v,3) for k,v in dcf(u,n,wacc).items()})
# bear: subtract dilution effect -> per share uses more shares
res["BEAR"]["per_share"]=round(res["BEAR"]["equity"]/(sh+0.182)+10/(sh+0.182)*0,2)
u,n=scen("BASE")
sens={}
for w in [0.095,0.105,0.115,0.125,0.135]:
    sens[f"{w:.1%}"]={f"{g:.1%}":round(dcf(u,n,w,g)["per_share"],1) for g in [0.02,0.025,0.03,0.035,0.04]}
# reverse DCF: scale FY27-30 NOPAT (and UFCF proportionally) to hit price
def implied(scale):
    uu=[u[0]]+[x*scale for x in u[1:]]; nn=[n[0]]+[x*scale for x in n[1:]]
    return dcf(uu,nn,wacc)["per_share"]
lo,hi=1,20
for _ in range(60):
    mid=(lo+hi)/2
    if implied(mid)<price: lo=mid
    else: hi=mid
rev_scale=mid
# alternative reverse: terminal growth needed
def g_needed():
    lo,hi=0.0,wacc-0.001
    for _ in range(60):
        m=(lo+hi)/2
        if dcf(u,n,wacc,g=m,ronic=0.12)["per_share"]<price: lo=m
        else: hi=m
    return m
# ---------- comps (FY2025 reported, prices Apr 24, 2026) ----------
fx=31.5
peers={ # price, shares(bn), revenue, ebitda, ebit, eps, cash, debt  (USD bn; TSM/UMC converted)
"AMD":[347.81,1.636,34.639,7.275,3.694,2.65,10.552,3.847],
"NVDA":[208.27,24.514,215.938,144.552,130.387,4.90,62.556,11.04],
"QCOM":[148.85,1.105,44.284,14.929,12.355,5.01,10.155,14.811],
"TXN":[277.14,0.913,17.682,8.252,6.14,5.45,4.881,14.048],
"TSM (ADR)":[402.46,5.186,3809.054/fx,2742.122/fx,1936.096/fx,327.35/fx,3128.068/fx,1064.583/fx],
"GFS":[61.79,0.558,6.791,2.275,0.797,1.59,3.103,1.707],
"UMC (ADR)":[12.28,2.469,237.553/fx,108.87/fx,43.659/fx,16.35/fx,128.365/fx,59.782/fx],
}
comps={}
for k,(p,s,rv,eb,ei,eps,c,d) in peers.items():
    mc=p*s; ev=mc+d-c
    comps[k]=dict(mktcap=round(mc,1),ev=round(ev,1),ev_sales=round(ev/rv,1),ev_ebitda=round(ev/eb,1),ev_ebit=round(ev/ei,1),pe=round(p/eps,1),op_margin=round(ei/rv,3))
intc_ev=price*5.023+45.031-32.789
comps["INTC (GAAP)"]=dict(mktcap=round(price*5.023,1),ev=round(intc_ev,1),ev_sales=round(intc_ev/52.853,1),ev_ebitda=round(intc_ev/(-2.214+11.706),1),ev_ebit=None,pe=None,op_margin=round(-2.214/52.853,3))
comps["INTC (adjusted)"]=dict(mktcap=round(price*5.023,1),ev=round(intc_ev,1),ev_sales=round(intc_ev/52.853,1),ev_ebitda=round(intc_ev/(2.916+11.706),1),ev_ebit=round(intc_ev/2.916,1),pe=round(price/0.42,1),op_margin=round(2.916/52.853,3))
# ---------- SOTP (base, FY2027E) ----------
prod_ebit27={"BEAR":None}
def sotp(ccg_oi,dcai_oi,corp,mult,foundry_val,mobileye=5.9,altera=4.3):
    prod=(ccg_oi+dcai_oi+corp)*mult
    ev=prod+foundry_val+mobileye+altera
    eq=ev-netdebt_pf-(nci-2.0)   # Mobileye NCI excluded since we value Intel's share directly
    return dict(products=round(prod,1),foundry=foundry_val,other=round(mobileye+altera,1),equity=round(eq,1),per_share=round(eq/sh,1))
def get27(sc):
    ws=wb["Proj_"+sc.title()]; lab={ws.cell(r,1).value:r for r in range(1,ws.max_row+1)}
    return ws.cell(lab["CCG operating income"],4).value, ws.cell(lab["DCAI operating income"],4).value
sot={}
for sc,mult,fv in [("BEAR",14,0.0),("BASE",18,50.0),("BULL",22,105.0)]:
    c,dd=get27(sc); sot[sc]=sotp(c,dd,-3.0,mult,fv)
    sot[sc]["ebit27_products_net"]=round(c+dd-3.0,2); sot[sc]["multiple"]=mult
# P/E on FY2027E EPS
pe27={}
for sc in ["BEAR","BASE","BULL"]:
    ws=wb["Proj_"+sc.title()]; lab={ws.cell(r,1).value:r for r in range(1,ws.max_row+1)}
    eps27=ws.cell(lab["Adjusted EPS ($)"],4).value
    pe27[sc]=dict(eps27=round(eps27,2),low=round(eps27*25,1),high=round(eps27*35,1))
out=dict(wacc=dict(rf=rf,raw_beta=raw_beta,adj_beta=round(beta,3),erp=erp,ke=round(ke,4),kd_pre=kd_pre,kd=round(kd,4),E=round(E,1),D=D,wd=round(wd,3),wacc=round(wacc,4)),
 bridge=dict(netdebt_pf=netdebt_pf,nci=nci,eq_inv=eq_inv,total=round(bridge,2)),dcf=res,sens=sens,reverse=dict(scale_needed=round(rev_scale,2),g_needed=round(g_needed(),4)),comps=comps,sotp=sot,pe27=pe27)
json.dump(out,open('05_Valuation_Scenarios_Risks/valuation_results.json','w'),indent=1)
print(json.dumps(out,indent=1))
# ---------- exit-multiple DCF ----------
def exitdcf(sc,mult,w=wacc):
    ws=wb["Proj_"+sc.title()]; lab={ws.cell(r,1).value:r for r in range(1,ws.max_row+1)}
    ebitda30=ws.cell(lab["Operating income ex-restructuring (EBIT)"],7).value+ws.cell(lab["D&A"],7).value
    u,n=scen(sc); flows=[u[0]*0.75]+u[1:]
    pv=sum(f/(1+w)**t for f,t in zip(flows,times)); tv=ebitda30*mult; pvtv=tv/(1+w)**4.69
    eq=pv+pvtv+bridge; s=sh+(0.182 if sc=="BEAR" else 0)
    return dict(ebitda30=round(ebitda30,2),mult=mult,ev=round(pv+pvtv,1),per_share=round(eq/s,1))
ex={sc:exitdcf(sc,m) for sc,m in [("BEAR",9),("BASE",12),("BULL",15)]}
ex_sens={m:round(exitdcf("BASE",m)["per_share"],1) for m in [8,10,12,14,16,18]}
out["exit_dcf"]=ex; out["exit_sens"]=ex_sens
# implied multiple at current price
lo,hi=1,60
for _ in range(60):
    m=(lo+hi)/2
    if exitdcf("BASE",m)["per_share"]<price: lo=m
    else: hi=m
out["implied_exit_mult"]=round(m,1)
pw=0.25*sot["BEAR"]["per_share"]+0.5*sot["BASE"]["per_share"]+0.25*sot["BULL"]["per_share"]
out["sotp_prob_weighted"]=round(pw,1)
json.dump(out,open('05_Valuation_Scenarios_Risks/valuation_results.json','w'),indent=1)
print("EXIT",ex,ex_sens,"implied",out["implied_exit_mult"],"PW",pw)

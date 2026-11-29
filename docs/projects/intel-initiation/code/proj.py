# Run from the project root folder.
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill
P="02_Financial_Model/Intel_Financial_Model_2026-04-24.xlsx"
wb=load_workbook(P)
for n in ["Assumptions","Proj_Bear","Proj_Base","Proj_Bull","Scenarios","DCF_Inputs"]:
    if n in wb.sheetnames: del wb[n]
TNR=lambda **k: Font(name="Times New Roman",**k)
HDR=PatternFill("solid",fgColor="1F3864")
YRS=["FY2025A","FY2026E","FY2027E","FY2028E","FY2029E","FY2030E"]
NUM='#,##0.0;(#,##0.0);"-"'; PCT='0.0%;(0.0%)'
# ---------- Assumptions ----------
A=wb.create_sheet("Assumptions")
A["A1"]="Forecast assumptions by scenario ($B unless %). Blue = input. Approved base case: 2026-11-27"; A["A1"].font=TNR(bold=True,size=13)
drivers=[ # name, fmt, FY25A, bear, base, bull
("CCG revenue growth",PCT,-0.034,[-.08,-.02,.01,.01,.01],[-.04,.02,.03,.03,.02],[0,.04,.04,.04,.03]),
("CCG operating margin",PCT,0.289,[.26,.26,.27,.27,.27],[.28,.29,.30,.30,.30],[.29,.30,.31,.31,.31]),
("DCAI revenue growth",PCT,0.049,[.15,0,.04,.04,.04],[.30,.15,.10,.08,.06],[.40,.25,.15,.10,.08]),
("DCAI operating margin",PCT,0.202,[.27,.26,.26,.26,.26],[.30,.31,.32,.32,.32],[.31,.33,.34,.34,.34]),
("External foundry revenue",NUM,0.14,[.6,.8,1.0,1.2,1.5],[.8,1.5,3.0,5.0,8.0],[1.0,2.5,6.0,10.0,15.0]),
("Intel Foundry operating income",NUM,-10.318,[-9,-8,-7,-6,-6],[-8,-6,-3.5,-1,1],[-7.5,-4.5,0,2,4]),
("All Other revenue",NUM,3.563,[2.5,2.6,2.7,2.8,2.9],[2.6,2.8,3.0,3.2,3.4],[2.7,3.0,3.3,3.6,3.9]),
("All Other operating margin",PCT,0.074,[.06]*5,[.08]*5,[.10]*5),
("Corporate unallocated incl. SBC (ex-restructuring)",NUM,None,[-3.0]*5,[-3.0]*5,[-3.0]*5),
("Share-based compensation (add-back for adj. EPS)",NUM,2.434,[2.5]*5,[2.5]*5,[2.5]*5),
("Interest and other, net",NUM,None,[-0.5]*5,[-0.3]*5,[-0.2]*5),
("Tax rate",PCT,None,[.11,.12,.13,.14,.15],[.11,.12,.13,.14,.15],[.11,.12,.13,.14,.15]),
("Non-controlling interests (partner share of profits)",NUM,-0.293,[-.3,-.3,-.3,-.3,-.3],[-.4,-.5,-.6,-.7,-.8],[-.5,-.7,-.9,-1.1,-1.3]),
("D&A",NUM,11.706,[12,12.3,12.4,12.4,12.3],[12,12.5,13,13.5,14],[12,12.8,13.8,14.8,15.8]),
("Gross capex",NUM,17.672,[17,15,14,14,14],[18,18,19,20,20],[19,22,24,25,25]),
("Partner / government capex offsets",NUM,6.468,[3,2,1.5,1.5,1.5],[3,2.5,2,2,2],[3,4,5,5,5]),
("Working capital investment (% of revenue change)",PCT,None,[.10]*5,[.10]*5,[.10]*5),
("Restructuring cash cost",NUM,None,[1.0,0.5,0,0,0],[0.8,0.3,0,0,0],[0.8,0.3,0,0,0]),
("New equity raised",NUM,None,[0,10,0,0,0],[0]*5,[0]*5),
("Purchase of Fab 34 minority stake (cash, closed after Q1)",NUM,None,[14.2,0,0,0,0],[14.2,0,0,0,0],[14.2,0,0,0,0]),
("Price of new shares ($/sh)",'0.00',None,[0,55,0,0,0],[0]*5,[0]*5),
("Diluted shares before new equity (M)",'#,##0',4530,[5090,5140,5190,5240,5290],[5090,5140,5190,5240,5290],[5090,5140,5190,5240,5290]),
]
r=3; ROW={}
for sc,ci in [("BEAR",0),("BASE",1),("BULL",2)]:
    A.cell(r,1,sc+" CASE").font=TNR(bold=True,color="FFFFFF")
    for i,y in enumerate(YRS): A.cell(r,2+i,y).font=TNR(bold=True,color="FFFFFF")
    for c in range(1,8): A.cell(r,c).fill=HDR
    r+=1
    for name,fmt,a,*sc_vals in drivers:
        A.cell(r,1,name).font=TNR()
        if a is not None:
            c=A.cell(r,2,a); c.font=TNR(color="0000FF"); c.number_format=fmt
        for i,v in enumerate(sc_vals[ci]):
            c=A.cell(r,3+i,v); c.font=TNR(color="0000FF"); c.number_format=fmt
        ROW[(sc,name)]=r; r+=1
    r+=1
A.cell(r,1,"Notes: FY2025A values from Historicals tab. Interest/other, NCI and working capital are simplifying assumptions (flagged for review). Bear case includes a $10B equity raise in FY2027 at $55/share. Fab 34: Intel repurchased the 49% partner stake in Ireland, funded by ~$7.7B cash + ~$6.5B new debt (Q1 2026 call); modeled as a FY2026 cash outflow.").font=TNR(italic=True,size=9)
A.column_dimensions["A"].width=52
for c in "BCDEFG": A.column_dimensions[c].width=11
# ---------- Projections ----------
cols="BCDEFG"
def proj(sc):
    S=wb.create_sheet("Proj_"+sc.title())
    S["A1"]=f"Intel projections: {sc} case ($B, except per share)"; S["A1"].font=TNR(bold=True,size=13)
    S["A2"]="All black cells are formulas linked to the Assumptions tab and FY2025A historicals."; S["A2"].font=TNR(italic=True,size=9)
    for i,y in enumerate(YRS):
        c=S.cell(3,2+i,y); c.font=TNR(bold=True,color="FFFFFF"); c.fill=HDR
    S.cell(3,1,"Line item").font=TNR(bold=True,color="FFFFFF"); S.cell(3,1).fill=HDR
    a=lambda name,col: f"Assumptions!{col}{ROW[(sc,name)]}"
    lines=[]; R={}
    def L(key,label,fy25,fn,fmt=NUM,bold=False):
        lines.append((key,label,fy25,fn,fmt,bold))
    L("ccg","CCG revenue","=Historicals!D21/1000",lambda c,p: f"={p}{{ccg}}*(1+{a('CCG revenue growth',c)})")
    L("dcai","DCAI revenue","=Historicals!D22/1000",lambda c,p: f"={p}{{dcai}}*(1+{a('DCAI revenue growth',c)})")
    L("oth","All Other revenue","=Historicals!D24/1000",lambda c,p: f"={a('All Other revenue',c)}")
    L("ext","External foundry revenue","=Historicals!D5/1000-B{ccg}-B{dcai}-B{oth}",lambda c,p: f"={a('External foundry revenue',c)}")
    L("rev","Total revenue",None,lambda c,p: f"={c}{{ccg}}+{c}{{dcai}}+{c}{{oth}}+{c}{{ext}}",bold=True)
    L("g","  Revenue growth %","=Historicals!D5/Historicals!C5-1",lambda c,p: f"={c}{{rev}}/{p}{{rev}}-1",PCT)
    L("ccgoi","CCG operating income","=Historicals!D25/1000",lambda c,p: f"={c}{{ccg}}*{a('CCG operating margin',c)}")
    L("dcaioi","DCAI operating income","=Historicals!D26/1000",lambda c,p: f"={c}{{dcai}}*{a('DCAI operating margin',c)}")
    L("fdoi","Intel Foundry operating income","=Historicals!D27/1000",lambda c,p: f"={a('Intel Foundry operating income',c)}")
    L("othoi","All Other operating income","=Historicals!D28/1000",lambda c,p: f"={c}{{oth}}*{a('All Other operating margin',c)}")
    L("corp","Corporate unallocated + eliminations (ex-restructuring)","=(Historicals!D29)/1000+0.619+2.191",lambda c,p: f"={a('Corporate unallocated incl. SBC (ex-restructuring)',c)}")
    L("ebit","Operating income ex-restructuring (EBIT)",None,lambda c,p: f"=SUM({c}{{ccgoi}}:{c}{{corp}})",bold=True)
    L("ebitm","  EBIT margin %",None,lambda c,p: f"={c}{{ebit}}/{c}{{rev}}",PCT)
    L("sbc","Add back: share-based compensation","=Historicals!D36/1000",lambda c,p: f"={a('Share-based compensation (add-back for adj. EPS)',c)}")
    L("adjoi","Adjusted operating income (non-GAAP-style)",None,lambda c,p: f"={c}{{ebit}}+{c}{{sbc}}",bold=True)
    L("int","Interest and other, net",None,lambda c,p: f"={a('Interest and other, net',c)}")
    L("pbt","Adjusted pre-tax income",None,lambda c,p: f"={c}{{adjoi}}+{c}{{int}}")
    L("tax","Taxes",None,lambda c,p: f"=-{c}{{pbt}}*{a('Tax rate',c)}")
    L("nci","Non-controlling interests",None,lambda c,p: f"={a('Non-controlling interests (partner share of profits)',c)}")
    L("adjni","Adjusted net income to Intel",None,lambda c,p: f"={c}{{pbt}}+{c}{{tax}}+{c}{{nci}}",bold=True)
    L("newsh","New shares issued (M)",None,lambda c,p: f"=IF({a('Price of new shares ($/sh)',c)}>0,{a('New equity raised',c)}*1000/{a('Price of new shares ($/sh)',c)},0)",'#,##0')
    L("cumsh","Cumulative new shares (M)",None,lambda c,p: f"=N({p}{{cumsh}})+{c}{{newsh}}",'#,##0')
    L("sh","Diluted shares (M)","=Historicals!D18",lambda c,p: f"={a('Diluted shares before new equity (M)',c)}+{c}{{cumsh}}",'#,##0')
    L("eps","Adjusted EPS ($)","=Historicals!D17",lambda c,p: f"={c}{{adjni}}*1000/{c}{{sh}}",'0.00;(0.00)',True)
    L("gni","Net income after SBC, ex-restructuring",None,lambda c,p: f"=({c}{{ebit}}+{c}{{int}})*(1-{a('Tax rate',c)})+{c}{{nci}}")
    L("blank1","CASH FLOW",None,None)
    L("da","D&A","=Historicals!D35/1000",lambda c,p: f"={a('D&A',c)}")
    L("wc","Working capital investment",None,lambda c,p: f"=-({c}{{rev}}-{p}{{rev}})*{a('Working capital investment (% of revenue change)',c)}")
    L("rsc","Restructuring cash cost",None,lambda c,p: f"=-{a('Restructuring cash cost',c)}")
    L("ocf","Operating cash flow",'=Historicals!D34/1000',lambda c,p: f"={c}{{gni}}+{c}{{sbc}}+{c}{{da}}+{c}{{wc}}+{c}{{rsc}}",bold=True)
    L("capex","Gross capex","=Historicals!D37/1000",lambda c,p: f"=-{a('Gross capex',c)}")
    L("sfcf","Simple FCF (OCF - gross capex)",None,lambda c,p: f"={c}{{ocf}}+{c}{{capex}}",bold=True)
    L("off","Partner / government offsets","=Historicals!D38/1000",lambda c,p: f"={a('Partner / government capex offsets',c)}")
    L("afcf","Adjusted FCF (company-style)","=Historicals!D39/1000",lambda c,p: f"={c}{{sfcf}}+{c}{{off}}",bold=True)
    L("fcfps","Adjusted FCF per share ($)",None,lambda c,p: f"={c}{{afcf}}*1000/{c}{{sh}}",'0.00;(0.00)')
    L("blank2","BALANCE SHEET",None,None)
    L("eq","New equity raised",None,lambda c,p: f"={a('New equity raised',c)}")
    L("fab34","Purchase of Fab 34 minority stake",None,lambda c,p: f"={a('Purchase of Fab 34 minority stake (cash, closed after Q1)',c)}")
    L("netdebt","Net debt (end of year)","=Historicals!D45/1000",lambda c,p: f"={p}{{netdebt}}-{c}{{afcf}}-{c}{{eq}}+{c}{{fab34}}",bold=True)
    L("lev","  Net debt / adjusted operating income (x)",None,lambda c,p: f"={c}{{netdebt}}/{c}{{adjoi}}",'0.0x;(0.0x)')
    r=4
    for key,*_ in lines: R[key]=r; r+=1
    for key,label,fy25,fn,fmt,bold in lines:
        rr=R[key]; S.cell(rr,1,label).font=TNR(bold=bold or fn is None)
        if fn is None:
            continue
        if fy25:
            c=S.cell(rr,2,fy25.format(**R)); c.font=TNR(bold=bold); c.number_format=fmt
        for i in range(5):
            col=cols[1+i]; prev=cols[i]
            f=fn(col,prev).format(**R)
            c=S.cell(rr,3+i,f); c.font=TNR(bold=bold); c.number_format=fmt
    # FY25 totals where formulas not given
    S.cell(R["rev"],2,f"=B{R['ccg']}+B{R['dcai']}+B{R['oth']}+B{R['ext']}").number_format=NUM
    S.cell(R["ebit"],2,f"=SUM(B{R['ccgoi']}:B{R['corp']})").number_format=NUM
    S.cell(R["ebitm"],2,f"=B{R['ebit']}/B{R['rev']}").number_format=PCT
    S.cell(R["adjoi"],2,"=Historicals!D14/1000").number_format=NUM
    S.cell(R["sfcf"],2,f"=B{R['ocf']}+B{R['capex']}").number_format=NUM
    S.cell(R["cumsh"],2,0)
    S.column_dimensions["A"].width=52
    for c in cols: S.column_dimensions[c].width=11
    S.freeze_panes="B4"
    return R
RR={sc:proj(sc) for sc in ["BEAR","BASE","BULL"]}
# ---------- Scenarios ----------
Sc=wb.create_sheet("Scenarios")
Sc["A1"]="Scenario comparison: Bear / Base / Bull"; Sc["A1"].font=TNR(bold=True,size=13)
hdr=["Metric","Bear FY26E","Base FY26E","Bull FY26E","Bear FY28E","Base FY28E","Bull FY28E","Bear FY30E","Base FY30E","Bull FY30E"]
for i,h in enumerate(hdr):
    c=Sc.cell(3,1+i,h); c.font=TNR(bold=True,color="FFFFFF"); c.fill=HDR
mets=[("Total revenue","rev",NUM),("Revenue growth %","g",PCT),("DCAI revenue","dcai",NUM),("Intel Foundry operating income","fdoi",NUM),("EBIT margin %","ebitm",PCT),("Adjusted EPS ($)","eps",'0.00;(0.00)'),("Simple FCF","sfcf",NUM),("Adjusted FCF","afcf",NUM),("Diluted shares (M)","sh",'#,##0'),("Net debt","netdebt",NUM)]
for j,(lab,key,fmt) in enumerate(mets):
    Sc.cell(4+j,1,lab).font=TNR()
    k=0
    for col in ["C","E","G"]:
        for sc in ["BEAR","BASE","BULL"]:
            c=Sc.cell(4+j,2+k,f"=Proj_{sc.title()}!{col}{RR[sc][key]}"); c.number_format=fmt; c.font=TNR(); k+=1
Sc.cell(16,1,"Bear: AI CPU demand fades, AMD/Arm take share, no 14A customer, $10B equity raise in FY27 at $55. Bull: CPU renaissance + major 14A customer signs in H2 2026, Foundry breakeven 2028.").font=TNR(italic=True,size=9)
Sc.column_dimensions["A"].width=34
for c in "BCDEFGHIJ": Sc.column_dimensions[c].width=12
# ---------- DCF inputs ----------
D=wb.create_sheet("DCF_Inputs")
D["A1"]="Unlevered free cash flow inputs (Base case, $B), for Step 5 valuation"; D["A1"].font=TNR(bold=True,size=13)
R=RR["BASE"]
for i,y in enumerate(YRS[1:]):
    c=D.cell(3,2+i,y); c.font=TNR(bold=True,color="FFFFFF"); c.fill=HDR
D.cell(3,1,"Line item").font=TNR(bold=True,color="FFFFFF"); D.cell(3,1).fill=HDR
rows=[("EBIT (ex-restructuring, after SBC)",lambda c:f"=Proj_Base!{c}{R['ebit']}"),
("Tax on EBIT",lambda c:f"=(-Proj_Base!{c}{R['ebit']}*Assumptions!{c}{ROW[('BASE','Tax rate')]})"),
("NOPAT",lambda c:"=X4+X5"),
("+ D&A",lambda c:f"=Proj_Base!{c}{R['da']}"),
("- Gross capex",lambda c:f"=Proj_Base!{c}{R['capex']}"),
("+ Partner / government offsets",lambda c:f"=Proj_Base!{c}{R['off']}"),
("- Working capital investment",lambda c:f"=Proj_Base!{c}{R['wc']}"),
("- Restructuring cash",lambda c:f"=Proj_Base!{c}{R['rsc']}"),
("Unlevered FCF",lambda c:"=SUM(X6:X11)"),
]
for j,(lab,fn) in enumerate(rows):
    D.cell(4+j,1,lab).font=TNR(bold=lab in("NOPAT","Unlevered FCF"))
    for i in range(5):
        col=cols[1+i]; dcol="BCDEF"[i]
        f=fn(col).replace("X",dcol)
        c=D.cell(4+j,2+i,f); c.number_format=NUM; c.font=TNR(bold=lab in("NOPAT","Unlevered FCF"))
D.cell(14,1,"Note: partner offsets are included here but partners also take a share of fab profits (NCI). Step 5 will treat this consistently.").font=TNR(italic=True,size=9)
D.column_dimensions["A"].width=40
wb.save(P)
print("ok")

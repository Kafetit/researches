# Run from the project root folder.
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
wb=Workbook(); ws=wb.active; ws.title="Historicals"
F=Font(name="Times New Roman"); B=Font(name="Times New Roman",bold=True); BLUE=Font(name="Times New Roman",color="0000FF")
HDR=PatternFill("solid",fgColor="1F3864"); HF=Font(name="Times New Roman",bold=True,color="FFFFFF")
cols=["FY2023","FY2024","FY2025","Q1 2026"]
ws["A1"]="Intel Corporation (INTC): Historical Financials ($M, except per share)"; ws["A1"].font=Font(name="Times New Roman",bold=True,size=14)
ws["A2"]="As of April 24, 2026. Blue = reported input, black = formula. Sources in column G."; ws["A2"].font=F
r=4
def header(title):
    global r
    ws.cell(r,1,title).font=HF
    for i,c in enumerate(cols): ws.cell(r,2+i,c).font=HF
    ws.cell(r,7,"Source / note").font=HF
    for c in range(1,8): ws.cell(r,c).fill=HDR
    r+=1
def row(label,vals,src="",bold=False,fmt='#,##0;(#,##0);"-"'):
    global r
    ws.cell(r,1,label).font=B if bold else F
    for i,v in enumerate(vals):
        c=ws.cell(r,2+i,v)
        c.font=(BLUE if not (isinstance(v,str) and v.startswith("=")) else (B if bold else F))
        c.number_format=fmt
    ws.cell(r,7,src).font=Font(name="Times New Roman",italic=True,size=9)
    r+=1; return r-1
S23="Q4'24 release"; S25="Q4'25 release"; S26="Q1'26 release"
header("INCOME STATEMENT")
rev=row("Net revenue",[54228,53101,52853,13577],"Q4'24 / Q4'25 / Q1'26 releases",True)
cos=row("Cost of sales",[32517,35756,34478,"=B{0}-B{1}".format(0,0)],"")
# fix Q1 cost of sales: gross profit = 39.4% of revenue
ws.cell(cos,5,"=E{}-E{}".format(rev,cos+1))
gp=row("Gross profit",["=B%d-B%d"%(rev,cos),"=C%d-C%d"%(rev,cos),"=D%d-D%d"%(rev,cos),5349],"Q1'26: 39.4% GAAP GM x revenue (approx.)",True)
ws.cell(cos,2).value=32517
row_gm=row("  GAAP gross margin %",["=B%d/B%d"%(gp,rev),"=C%d/C%d"%(gp,rev),"=D%d/D%d"%(gp,rev),"=E%d/E%d"%(gp,rev)],"",fmt="0.0%")
row("  Non-GAAP gross margin %",[0.436,0.360,0.367,0.410],"Company non-GAAP",fmt="0.0%")
rd=row("R&D + MG&A",[16046+5634,16546+5507,13774+4624,4400],"Q1'26 ~$4.4B per Tom's Hardware")
rs=row("Restructuring and other charges",[-62,6970,2191,4070],"Q1'26 incl. $3.45B Mobileye impairment")
oi=row("GAAP operating income (loss)",["=B%d-B%d-B%d"%(gp,rd,rs),"=C%d-C%d-C%d"%(gp,rd,rs),"=D%d-D%d-D%d"%(gp,rd,rs),-3136],"Q1'26 reported -3,136 (approx. calc differs slightly)",True)
row("  GAAP operating margin %",["=B%d/B%d"%(oi,rev),"=C%d/C%d"%(oi,rev),"=D%d/D%d"%(oi,rev),"=E%d/E%d"%(oi,rev)],"",fmt="0.0%")
row("Non-GAAP operating income",[4667,-254,2916,1668],"Company non-GAAP")
row("Net income attributable to Intel (GAAP)",[1689,-18756,-267,-3728],"",True)
row("Diluted EPS, GAAP ($)",[0.40,-4.38,-0.06,-0.73],"",fmt='0.00;(0.00)')
row("Diluted EPS, non-GAAP ($)",[1.05,-0.13,0.42,0.29],"",True,fmt='0.00;(0.00)')
row("Diluted weighted shares (M)",[4212,4280,4530,5083],"")
r+=1
header("SEGMENTS (FY2024+ recast: NEX folded into CCG/DCAI)")
c1=row("CCG revenue",[None,33346,32228,7727],S25+"; FY2023 not comparable (old structure)")
d1=row("DCAI revenue",[None,16125,16919,5052],"")
row("Intel Foundry revenue (mostly internal)",[18910,17317,17826,5421],"")
row("All Other revenue",[None,3601,3563,628],"")
row("CCG operating income",[None,11594,9317,2516],"")
row("DCAI operating income",[None,1414,3422,1542],"")
fo=row("Intel Foundry operating income (loss)",[-6955,-13291,-10318,-2437],"",True)
row("All Other operating income",[None,-57,264,102],"")
row("Corporate unallocated",[None,-11177,-5518,-5080],"Includes restructuring, SBC")
row("  CCG operating margin %",[None,"=C%d/C%d"%(c1+4,c1),"=D%d/D%d"%(c1+4,c1),"=E%d/E%d"%(c1+4,c1)],"",fmt="0.0%")
row("  DCAI operating margin %",[None,"=C%d/C%d"%(d1+4,d1),"=D%d/D%d"%(d1+4,d1),"=E%d/E%d"%(d1+4,d1)],"",fmt="0.0%")
r+=1
header("CASH FLOW")
ocf=row("Operating cash flow",[11471,8288,9697,1096],"",True)
row("Depreciation + amortization",[7847+1755,9951+1428,10757+949,None],"")
row("Share-based compensation",[3229,3410,2434,None],"")
gc=row("Gross capex (additions to PP&E, all)",[-25750,-25122,-17672,-4963],"FY24/25 incl. financing-line additions")
row("Gov. incentives + partner contributions (net)",[None,1936+12671,1577+4891,None],"")
row("Adjusted free cash flow (company definition)",[None,-2228,-1612,-2016],"",True)
row("Simple FCF = OCF + gross capex",["=B%d+B%d"%(ocf,gc),"=C%d+C%d"%(ocf,gc),"=D%d+D%d"%(ocf,gc),"=E%d+E%d"%(ocf,gc)],"Our calc: before partner money",True)
r+=1
header("BALANCE SHEET (period end)")
ca=row("Cash + short-term investments",[None,8249+13813,14265+23151,17247+15542],"")
dt=row("Total debt",[None,3729+46282,2499+44086,2004+43027],"")
row("Net debt",[None,"=C%d-C%d"%(dt,ca),"=D%d-D%d"%(dt,ca),"=E%d-E%d"%(dt,ca)],"",True)
row("PP&E, net",[None,107919,105414,None],"")
row("Total Intel stockholders' equity",[None,99270,114281,None],"")
row("Non-controlling interests",[None,5762,12079,None],"Arizona/Ireland partner stakes (Fab 34 49% bought back in Q1'26)")
row("Shares outstanding, period end (M)",[None,None,4994,5023],"")
r+=1
ws.cell(r,1,"Sources: Intel Q4'24 release https://www.intc.com/news-events/press-releases/detail/1726 ; Q4'25 release https://www.intc.com/news-events/press-releases/detail/1759 ; Q1'26 release https://www.intc.com/filings-reports/all-sec-filings/content/0000050863-26-000077/q126earningsrelease.htm").font=Font(name="Times New Roman",italic=True,size=9)
ws.column_dimensions["A"].width=46
for c in "BCDE": ws.column_dimensions[c].width=12
ws.column_dimensions["G"].width=60
ws.freeze_panes="B5"
wb.save("02_Financial_Model/Intel_Financial_Model_2026-04-24.xlsx")

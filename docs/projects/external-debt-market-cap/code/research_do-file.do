* research do-file Does External Debt Affects Stock Market Cap?
clear all
set more off
capture log close
log using "research_log.log", replace text

* import and set rows
import excel "P_Data_Extract_From_World_Development_Indicators.xlsx", 
    sheet("Data") firstrow clear

* Rename vars for convenience
rename Time                            year
rename CountryName                     country
rename CountryCode                     ccode
rename Marketcapitalizationoflisted    marketcap
rename ExternaldebtstocksofGNI         extdebt
rename GDPpercapitaconstant2015US      gdppc
rename Inflationconsumerpricesannu     inflation
rename TradeofGDPNETRDGNFSZS           trade
rename Domesticcredittoprivatesecto    domcredit

* Replace ".." and destring
foreach v in marketcap extdebt gdppc inflation trade domcredit {
    replace `v' = "." if `v' == ".."
    destring `v', replace
}
destring year, replace

* eliminate any obs with missing data
keep if !missing(marketcap, extdebt, gdppc, inflation, trade, domcredit)
count

* create variables and label vars
gen ln_gdppc     = ln(gdppc)
gen ln_marketcap = ln(marketcap)
gen extdebt_lngdppc = extdebt * ln_gdppc

label var marketcap         "Market Cap. (% of GDP)"
label var extdebt           "Ext. Debt (% of GNI)"
label var gdppc             "GDP per capita (2015 US\$)"
label var ln_gdppc          "ln(GDP per capita)"
label var inflation         "Inflation (%)"
label var trade             "Trade (% of GDP)"
label var domcredit         "Domestic Credit (% of GDP)"
label var extdebt_lngdppc   "Ext. Debt x ln(GDPpc)"
label var ln_marketcap      "ln(Market Cap.)"

* encode country string as id for xtset
encode country, gen(country_id)
xtset country_id year

tab country

* gen summary stats table
ssc install estout, replace
estpost summarize marketcap extdebt gdppc inflation trade domcredit
esttab using "SummaryStats.rtf", replace cells("mean(fmt(2)) sd(fmt(2)) min(fmt(2)) max(fmt(2)) count(fmt(0))") label title("Table 2: Summary Statistics") nonumber noobs

* gen graph
twoway (scatter marketcap extdebt, mcolor(%40)) ///
       (lfit    marketcap extdebt, lcolor(red)), ///
       title("Figure 1: External Debt vs. Market Capitalization") ///
       xtitle("External Debt (% of GNI)") ///
       ytitle("Market Capitalization (% of GDP)") ///
       legend(order(1 "Observations" 2 "Linear fit")) 
graph export "figure1.png", replace

* gen regression results

* column 1 simple ols Y and X
reg marketcap extdebt, vce(cluster country_id)
outreg2 using "ResultsTable.doc", replace label adjr2 ///
    title("Table 3: Regression Results") ///
    ctitle("(1) Simple OLS")

* column 2 add ln(gdp)
reg marketcap extdebt ln_gdppc, vce(cluster country_id)
outreg2 using "ResultsTable.doc", append label adjr2 ctitle("(2) + lnGDPpc")

* column 3 add the other controls
reg marketcap extdebt ln_gdppc inflation trade domcredit, vce(cluster country_id)
outreg2 using "ResultsTable.doc", append label adjr2 ctitle("(3) Pooled OLS")

* column 4 add country FE
xtreg marketcap extdebt ln_gdppc inflation trade domcredit, fe vce(cluster country_id)
outreg2 using "ResultsTable.doc", append label adjr2 ctitle("(4) Country FE") addtext(Country FE, Yes, Year FE, No)

* column 5 add time FE (two-way FE)
xtreg marketcap extdebt ln_gdppc inflation trade domcredit i.year, fe vce(cluster country_id)
outreg2 using "ResultsTable.doc", append label adjr2 ctitle("(5) Two-way FE")keep(extdebt ln_gdppc inflation trade domcredit) addtext(Country FE, Yes, Year FE, Yes)

* column 6 two-way FE and interaction term 
xtreg marketcap extdebt ln_gdppc extdebt_lngdppc inflation trade domcredit i.year, fe vce(cluster country_id)
outreg2 using "ResultsTable.doc", append label adjr2 ctitle("(6) FE+Interaction") ///
    keep(extdebt ln_gdppc extdebt_lngdppc inflation trade domcredit) addtext(Country FE, Yes, Year FE, Yes)

* column 7 log two way FE
xtreg ln_marketcap extdebt ln_gdppc inflation trade domcredit i.year, fe vce(cluster country_id)
outreg2 using "ResultsTable.doc", append label adjr2 ctitle("(7) Log-Lin FE") ///
    keep(extdebt ln_gdppc inflation trade domcredit) addtext(Country FE, Yes, Year FE, Yes)

* save and log final data set
save "final_dataset.dta", replace

log close

#import "style.typ": *
#show: shell
#let read(p)=csv("../"+p+".csv",row-type:dictionary)
#let src(p)=read("network/results/"+p)
#let shot(x,y,shade:mint)=block(inset:(x:9pt,y:10pt),fill:shade,width:100%)[
  #set par(leading:.36em)
  #text(weight:"bold",size:20pt,x) #linebreak()
  #text(size:10.8pt,fill:slate,y)]
#let val(s,p:3)=fmt(float(s),places:p)
#let asInt(s)=comma(int(s))
#let ref(p,s)=if draft {text(fill:ocean,s)}else{site(repo+"/blob/"+rev+"/"+p,s)}
#let fixed(s)=if draft {text(fill:ocean,s)}else{site(repo+"/tree/"+rev,s)}
#let run(i)=site("https://www.openml.org/r/"+str(i),str(i))
#let cover(s) = [
#mark("01   /   "+upper(s),sz:9pt,c:ocean)
#v(10pt)
#block(above:0pt,below:15pt)[
  #set par(leading:.32em)
  #text(size:27pt,weight:"bold",title)]
#text(size:15.2pt,weight:"bold")[Ran Baixin] #h(.6em) #text(size:12.2pt,fill:slate)[28 December 2026]
#v(10pt)
]
#let pointer(body)=context {
  v(1fr)
  sep()
  set text(size:10.8pt,fill:slate)
  set par(leading:.41em)
  body
}
#let doiText=if draft {[Local review copy]}else{cite(doi,"DOI "+doi)}
#let task(body)=site("https://www.openml.org/t/168889",body)
#let zdata(body)=site("https://www.openml.org/d/41539",body)
#let mf(body)=site("https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-mensuelles",body)
#let history(body)=site("https://www.data.gouv.fr/datasets/informations-sur-les-stations-metadonnees",body)
#let nref(p,t)=ref("network/"+p,t)
#let eref(p,t)=ref("repeat/"+p,t)
#let bref(p,t)=ref("bounds/"+p,t)
#let nt(p,t)=nref("results/"+p+".csv",t)
#let et(p,t)=eref("results/"+p+".csv",t)
#let bt(p,t)=bref("tables/"+p+".csv",t)
#let fr(p)=read("repeat/results/"+p)
#let geo(p)=read("bounds/tables/"+p)
#let eq(t,r)=r.pairs().all(kv=>t.at(kv.first())==str(kv.last()))
#let pick(a,r)=a.find(t=>eq(t,r))
#let periods=("pilot","later","roster")
#let tags=("2009–11","2012–15","2016")
#let departments=("29","67","74","83","974")
#let names=("Finistère","Bas-Rhin","Haute-Savoie","Var","La Réunion")
#let methods=("month","station_month","date")
#let predictors=("Month","Station × month","Year × month")
#let models=("nearest","mean4","idw4","idw8")
#let modelnames=("Nearest","Four equal","Four weighted","Eight weighted")
#let stages=periods.map(t=>src(t+"/scores"))
#let fulld=fr("2020/scores")
#let bde(y:1,m:"idw4",h:"same",g:"all",net:"bmd")={
 let a=stages.at(y)
 ("separate","joint").map(v=>pick(a,(method:m,timing:h,group:g,network:net,mode:v)))
}
#let fre(i,g:"all",h:"current")=pick(fulld,(department:departments.at(i),check:"original",network:"full",timing:h,model:"inverse4",stratum:g))
#let btwo(z,k,d:3,unit:1)=z.map(t=>num(unit*float(t.at(k)),d:d)).join(" / ")
#let ftwo(z,k,d:3,unit:1)=("first_","joint_").map(a=>num(unit*float(z.at(a+k)),d:d)).join(" / ")
#let bdiff(z,k,unit:1)=(float(z.first().at(k))-float(z.last().at(k)))*unit
#let bd(x)=bdiff(x,"order",unit:100)
#let main=bde()
#let mutual=bde(g:"both")
#let allsets=geo("complete")
#let ctrl=geo("controls")
#let bdmean=pick(ctrl,(phase:"later",rule:"mean",timing:"same"))

#cover("Paired station evaluation  ·  Technical report")
#lead[Two gauges have no current reading. Which recorded more precipitation? Hiding one gauge at a time can reduce the mean absolute error and make this decision less reliable.]

#grid(columns:(1fr,1fr),gutter:8pt,
 shot("40.75%","Correct order when two nearby gauges were hidden separately.",shade:sand),
 shot("64.00%","Correct order for the same pairs when both gauges were hidden together."))
#small[Bangladesh, 2012–2015. Four inverse-distance-squared donors per estimate, 45 mutual-neighbor pairs and 1,821 unequal pair-months. Predicted ties earn half credit.]

Across all 528 pairs in this panel, hiding each station separately reduced mean absolute error from 51.779 to 51.434 in the archive's units. Yet correct ordering fell from 75.86% to 73.68% and the mean loss from a wrong selection rose from 13.875 to 15.605.

Five French networks reproduced the two primary directions in 2021–2024. Earlier periods and historical inputs supply exceptions. The comparison uses the same observations on both sides and fixes the number of readings used in each estimate.

#note[Why point scores cannot decide.][A controlled exchange preserves the entire single-station prediction distribution at each date and still changes pair losses. A separate calculation determines which scores are attainable when six stations must share a single partition into test pairs.]

#sub[Practical consequence]
When the goal is to compare two missing measurements, remove both before constructing either prediction. Use a single-site holdout when other gauges will genuinely be available. Preserve which pairs were predicted under the same training set when reporting rankings.

#small[*Guide*   Design and station evidence on pages 2–11, OpenML reference on 12–14, mathematical results on 15–19, interpretation and checks on 20–22.]
#pointer[Technical report · #doiText · #fixed[Fixed source revision] \
Ran Baixin with OpenAI Codex (GPT-6). Original text and summaries under #site("https://creativecommons.org/licenses/by/4.0/",[CC BY 4.0]). This report has not undergone peer review.]

#start("02","Target of evaluation","Which observations are available to both sides?")
#lead[An estimate for one missing reading and a decision about two missing readings can require different holdouts. Start with the actual decision and specify what can be observed.]
Fix one calendar month, a roster of $n$ stations, and an unordered pair $i,j$. Write $h_i(u)$ for the estimate at $i$ after excluding $i$ and one additional station $u$. Write $h_i(0)$ for excluding $i$ alone. A third site $z$ is distinct from both targets.
#tab(("Design","Estimate at i","Estimate at j","What it allows"),(
 ("Separate",$h_i(0)$,$h_j(0)$,"Each may use its partner"),
 ("Joint",$h_i(j)$,$h_j(i)$,"Both readings unavailable"),
 ("Third site",$h_i(z)$,$h_j(z)$,"Each may use its partner, both omit z")
),widths:(.91fr,1fr,1fr,1.79fr),lefts:(0,1,2,3),font:10.15pt,pad:4pt,highlight:(1,))

#sub[Three measurements of performance]
Write $d=y_i-y_j$ for the observed difference and $s$ for the sign of the predicted difference. Assign $s=0$ for predicted gaps at most $10^(-9)$ in absolute value. A pair-month contributes
$ "MAE"=(|p_i-y_i|+|p_j-y_j|)/2, quad "loss"=(|d|-s d)/2. $
Here $p_i,p_j$ are the predictions. Selection loss is the observed gap incurred by choosing the wrong site. It is the same for a policy choosing the wetter site or the drier site, provided a tie is resolved by a fair coin. Average both metrics over all pair-months, giving zero selection loss to equal observations.

For $d!=0$, order credit is $(1+s "sign"(d))/2$. Exclude $d=0$ only from this average. A large error on one high-gap pair can outweigh several ordering improvements on nearly equal pairs.

#note[A synthetic example.][Two readings are 10 and 14. Predictions of 13 and 12 have MAE 2.5 and reverse the order, losing 4. Predictions of 7 and 17 have MAE 3 and preserve it, losing nothing. These numbers illustrate the metrics alone.]

#pointer[#nref("METHODS.md",[Definitions and finite identities]) · #eref("PLAN.md",[Replication design]). All comparisons use both estimates for the same two observed outcomes. A shared eligible roster can yield different actual donor sets at the two locations.]

#start("03","Design and timing","Which comparisons were fixed in advance?")
#lead[The Bangladesh study preceded the French replication. Each stage used local checkpoints. There was no external preregistration or random sampling of networks.]
#tab(("Stage","When specified","Main question"),(
 ("Bangladesh","After examining provenance and coverage, before local model comparisons","Do lower point error and worse ordering occur together?"),
 ("French replication","After Bangladesh, before obtaining French station observations","Do both signs recur in at least four of five departments?"),
 ("Six-site analysis","After the Bangladesh comparison","Can one partition law reproduce scores from pair-specific rules?")
),widths:(.93fr,1.72fr,1.55fr),lefts:(0,1,2),font:10.35pt,pad:4pt)
#sub[The common interpolation rule]
Use great-circle distances with radius 6,371 km. Rank eligible donors by distance, breaking ties by label in Bangladesh and station code in France. Give the nearest four weights proportional to inverse squared distance and normalize to sum to one. Rebuild the list after each exclusion. Controls use one nearest neighbor, four equal weights or eight inverse-square weights. No fitting or tuning enters these comparisons.

#sub[Which month supplies the readings?]
The primary comparison uses simultaneous observations for retrospective interpolation. The fixed historical control keeps the roster and uses the same month a year earlier. It also excludes the partner's earlier reading in the joint design. Those two information restrictions differ when historical partner measurements could still be available.

#note[Scope of an observed sign.][Each pair and period reuses sites and donors. All reported counts of signs describe this archive. Pair-months and alternative networks supply no independent trial count.]
#pointer[#nref("PLAN.md",[Initial plan]) · #nref("stages.csv",[Bangladesh checkpoints]) · #eref("stages.csv",[French checkpoints]) · #bref("DESIGN.md",[Six-site plan]). Country-specific units and networks stay separate throughout.]

#start("04","Bangladesh","Separate omission trades point error for loss")
#lead[The primary four-neighbor result persisted from the pilot to the later window, then to a year with one fewer target. Those windows share most locations.]
Use complete panels with unique station-year-month keys. The pilot uses 2008 for its first lag. The later panel has 33 labels. The 2016 check has 32. Both later panels followed local seals of the preceding calculations.

#tab(("Period","Unequal / all","MAE","Order, %","Loss"),range(3).map(i=>{
 let z=bde(y:i)
 (tags.at(i),asInt(z.first().strict)+" / "+asInt(z.first().n),btwo(z,"mae"),btwo(z,"order",d:2,unit:100),btwo(z,"shortfall"))
}),font:9.9pt,pad:4.4pt,highlight:(1,))
#small[Separate / joint. MAE and loss use the file's numerical scale. Each period scores every unordered station pair in each target month. The pooled order denominator counts only unequal observations.]

#sub[What changed in 2012–2015?]
#tab(("Treatment","Correct","Wrong","Predicted ties","Order, %"),range(2).map(i=>{
 let z=main.at(i)
 (("Separate","Joint").at(i),asInt(z.correct),asInt(z.wrong),asInt(z.ties),val(100*float(z.order),p:3))
}),pad:4pt)
The improvement amounts to 481 additional full-credit equivalents among 22,152 unequal pair-months. Losing access to the partner increased MAE by #num(-bdiff(main,"mae")) and reduced mean selection loss by #num(bdiff(main,"shortfall")).

#sub[Reading the archive conservatively]
The #zdata[public file] gives station labels without a gauge register, a unit declaration or a missing-code dictionary. We retain zeros and make no assumption that each is a dry month. Requiring both observed amounts positive gives an ordering change of #signed(bd(bde(g:"positive")),d:2) points under separate omission. That restriction uses outcomes and cannot be applied in advance.

#pointer[#nt("pilot/scores",[Pilot]) · #nt("later/scores",[Later period]) · #nt("roster/scores",[Changed roster]) · #nref("SOURCES.md",[Source limitations]). The original row task uses a different population, discussed on page 12.]

#start("05","Mechanism","Which pairs account for the ranking loss?")
#lead[Each station points to its four closest potential donors. In a mutual pair both arrows are present. In a one-way pair only one is present. Without either arrow the two designs give identical predictions.]
#let bdgroups=("both","one","none")
#let bdnames=("Mutual","One way","Neither")
#let credit(z)=int(z.correct)+int(z.ties)/2
#let verdict(z)=credit(z.last())-credit(z.first())
#let cost(z)=int(z.first().n)*bdiff(z,"shortfall")
#tab(("Exposure","Pairs","Unequal","MAE","Order, %","Loss"),
 range(3).map(i=>{
   let z=bde(g:bdgroups.at(i))
   let a=z.first()
   (bdnames.at(i),int(a.n)/48,asInt(a.strict),btwo(z,"mae",d:2),btwo(z,"order",d:2,unit:100),btwo(z,"shortfall",d:2))
 }),font:9.55pt,pad:4.45pt,highlight:(0,))
#small[Separate / joint, 2012–2015. There are $2 times 45 + 42 = 132$ directed links, four for each of 33 stations. The one-way cases reverse the overall MAE advantage.]

#sub[Contribution to excess loss under separate omission]
#let affected=("both","one")
#chart(range(2).map(i=>{
 let a=bde(g:affected.at(i))
 (bdnames.at(i),100*cost(a)/cost(main),if i==0 {ocean} else {slate})
}),("Exposure","Share of excess selection loss","Percent"),lim:100,places:2)
#small[Multiply each mean loss difference by its number of pair-months. The contributions sum to #num(cost(main),d:1) in total loss units. The mutual group also accounts for #num(verdict(mutual),d:1) of 481 added order credits, or #percent(verdict(mutual)/verdict(main)). These are descriptive shares calculated after the main comparison.]

#sub[An exact failure with one neighbor]
If the two sites are each other's closest neighbors, masking one at a time simply exchanges their contemporaneous readings. All 485 unequal pair-months of this kind were reversed. Four-neighbor estimates mix in other readings, so reversal is no longer automatic. Neither result implies a causal effect of distance alone.

#let near=bde(g:"near")
#let far=bde(g:"far")
#sub[Distance as a separate check]
Among the 94 pairs within 100 km, separate omission changes correct ordering by #signed(bd(near),d:2) percentage points. Among the remaining 434, the change is #signed(bd(far),d:2) points. The 100 km cutoff was specified before scoring. A distance threshold and mutual exposure identify different subsets of a nonuniform network.

#pointer[#nt("later/network",[Network counts]) · #nt("later/scores",[Exposure strata]) · #nref("geography.py",[Interpolation calculation]). Tied observed amounts remain in MAE and loss. The membership of an exposure group depends on the estimator.]

#start("06","Matched margins","When every pointwise loss is unchanged")
#lead[Can the order difference persist after matching the entire distribution of individual predictions? Use the same third station in the two estimates and enumerate every possible such station.]
For each target $i$ and date, sample its comparison partner $j$ and an omitted third site $z$ uniformly without replacement among the other sites. Joint omission predicts $h_i(j)$. Third-site omission predicts $h_i(z)$. Interchanging $j$ and $z$ is a bijection. Each extra omission occurs $n-2$ times under each design. Any deterministic prediction based on the focal site and eligible roster therefore has exactly the same distribution in the two designs, including its point losses.

#let ex=src("followup/exchange")
#let expair(i)=("third","joint").map(v=>pick(ex,(phase:"later",timing:"same",method:models.at(i),mode:v,group:"all")))
#tab(("Estimator","Common MAE","Order, %","Loss"),
   (("All eligible, mean",val(bdmean.mae),"0.00 / 50.00","119.912 / 59.956"),)+
   range(4).map(i=>{
    let z=expair(i)
    (modelnames.at(i),val(z.first().mae),btwo(z,"order",unit:100,d:2),btwo(z,"shortfall"))
   }),pad:4.25pt,font:10.1pt,highlight:(3,))
#small[Third-site / joint, Bangladesh 2012–2015. Both designs have $n-2$ eligible donors. The mean was planned. Extending the comparison to geographic interpolation followed the main results.]

#sub[The arithmetic mean gives a sharp contrast]
With current readings, let $S$ be their sum. Both joint means equal $(S-y_i-y_j)/(n-2)$. Under the third-site rule the difference of the two means is
$ (S-y_i-y_z)/(n-2)-(S-y_j-y_z)/(n-2)=(y_j-y_i)/(n-2). $
Each unequal pair reverses instead of tying. Selection loss doubles. This construction leaves each single-site distribution exactly intact.

The sign result for the mean requires current observations. With historical donors the difference on the right uses earlier amounts. For the geographic estimators we saw a reversal in one pilot comparison. With the previous year's nearest reading, third-site omission scored 61.754% versus 61.726% jointly, but lost 25.939 versus 25.647.

#pointer[#nt("followup/exchange",[Third-site scores]) · #nt("followup/margins",[Frequency check]) · #bt("controls",[Full-roster controls]). Restricting partners to mutual neighbors changes the symmetry. Their four-neighbor MAEs are 45.623 and 49.656.]

#start("07","External replication","An advance criterion across five departments")
#lead[We specified the French comparison after seeing the Bangladesh result. The local plan required both lower point error and worse ordering in at least four departments out of five. All five met both conditions.]
The analysis uses #mf[Météo-France monthly precipitation] in millimeters, which may include solid precipitation. The five departments were selected for geographical contrast. Donors stay inside each department. Each receives one vote regardless of network size. A department with fewer than ten eligible sites would have counted as a failure.

#tab(("Department","Sites","Unequal","MAE, mm","Order, %","Loss, mm"),
 range(5).map(i=>{
  let z=fre(i)
  (names.at(i),z.sites,asInt(z.strict),ftwo(z,"mae",d:2),ftwo(z,"order",unit:100,d:2),ftwo(z,"loss",d:2))
 }),font:9.55pt,pad:4.2pt,highlight:(0,4))
#small[Separate / joint, 2021–2024. The 144 sites give 119,376 pair-months, of which 119,167 had unequal amounts. Joint omission also reduces selection loss in every department.]

#sub[Selecting the panels]
Each station needs 60 eligible consecutive months at one recorded position and elevation. The first year supplies historical comparisons. Score all unordered pairs over the next four years. Before the main 2021–2024 window, we evaluated 2011–2014 and 2016–2019. The five-year source windows are disjoint but stations can recur.

Require a nonnegative reported amount, quality code 0 or 1 and daily coverage for every day of the month. Keep zeros. Never substitute an estimate for a missing report. Out of 44,405 station-month records in the three source windows, 41,159 passed the successive quality checks before the complete-panel requirement.

#pointer[#eref("PLAN.md",[Protocol and criterion]) · #eref("DATA_CHECK.md",[Data review]) · #et("2020/inventory",[Latest inventory]) · #et("2020/scores",[Scores]). These complete cohorts depend on later availability. The tests are retrospective.]

#start("08","French networks","Mutual pairs concentrate the loss")
#lead[The same directional check passed separately for mutual four-neighbor pairs in all five departments. Joint ordering gains range from 15.16 to 23.81 percentage points on these pairs.]
#let sharef(i,metric)={
 let a=fre(i,g:"mutual")
 let b=fre(i)
 let field=if metric=="order" {"strict"} else {"n"}
 let score(z)=float(z.at("delta_"+metric))*int(z.at(field))
 score(a)/score(b)
}
#tab(("Department","Pairs","Order, %","Loss, mm","Order share","Loss share"),
 range(5).map(i=>{
 let a=fre(i,g:"mutual")
 (names.at(i),int(a.n)/48,ftwo(a,"order",d:2,unit:100),ftwo(a,"loss",d:2),percent(sharef(i,"order"),digits:1),percent(sharef(i,"loss"),digits:1))
 }),font:9.3pt,pad:4pt,highlight:(1,))
#small[Separate / joint, 2021–2024. The last columns give the mutual group's share of the net ordering and selection improvements in each department, calculated after seeing the results. Weight each difference by the corresponding denominator as on page 5.]

The separate score exceeds 50% for mutual pairs in Bas-Rhin, yet the joint rule does better. The direction of the comparison does not require systematic reversal. Whenever neither station is a donor for the other there is no change.

#sub[Controlling the full single-site distribution]
#let exchange=fr("2020/exchange")
#let third(i)=pick(exchange,(department:departments.at(i),stratum:"all",timing:"current"))
#chart(range(5).map(i=>(names.at(i),-100*float(third(i).delta_order),ocean)),
 ("All pairs","Joint gain over third-site omission","Points"),lim:7,places:2)
#small[Each single-station MAE is preserved after averaging over partners. Joint selection loss is smaller in all five networks. Restriction to mutual pairs breaks the matching. In Finistère the two MAEs then differ by 0.570 mm.]

#pointer[#et("2020/exchange",[Exchange scores]) · #et("2020/scores",[Exposure strata]) · #eref("comparison.html",[Interactive comparison]). The graph compares the third-site rule with joint omission. The table compares separate and joint omission.]

#start("09","Failure cases","Point error depends on the chosen roster")
#lead[The ordering pattern is more persistent than the direction of MAE. Geography, data quality and the set of eligible donors all limit the interpretation.]
#tab(("Contemporary French comparisons","Lower MAE","Lower order"),
 (("Departments over three periods","14 / 15","15 / 15"),
  ("Single target years","57 / 60","60 / 60"),
  ("Delete a geographic quarter","58 / 60","60 / 60"),
  ("One nearest neighbor","12 / 15","15 / 15"),
  ("Four equal weights","14 / 15","15 / 15"),
  ("Eight inverse-square weights","15 / 15","15 / 15"),
  ("Strict dated-position agreement","14 / 14","14 / 14")),pad:3.35pt,font:10.35pt,highlight:(0,2))
#small[Counts of strictly lower values under separate omission. Lower order is worse. The subsets overlap. The final row covers the eligible comparisons only.]

#sub[Two different ways to remove stations]
In Bas-Rhin in 2011–2014, separate MAE increased by 0.01354 mm. In Finistère in 2021–2024, dropping the fourth spatial group increased separate MAE relative to joint by 0.02408 mm. The French check splits stations at the median longitude rank, then at the median latitude rank within each half. Removing a group deletes it from both targets and donors before rebuilding the neighbor lists.

In Bangladesh we instead removed each station's incident test pairs while leaving other predictions unchanged. In 2012–2015 the order changes ranged from −2.26 to −2.07 points. This tests the influence of scoring opportunities alone.

#sub[Historical locations]
The strict French check required one dated position covering the support window and close agreement with the monthly catalog. Of 144 latest memberships, 126 passed. Finistère retained just six, below the required ten. A separate follow-up used both sets of coordinates on the same 137 eligible memberships, preserving all 548 directed links in the latest period. Both directions held across five departments, with different eligibility from the strict check.

#pointer[#nt("later/jackknife",[Scoring omissions]) · #eref("POSITIONS.md",[Position criteria]) · #et("dated/coverage",[Coverage]) · #eref("LOCATION_FOLLOWUP.md",[Later sensitivity]) · #et("extensions/changes",[Link comparisons]).]

#start("10","Older information","The ordering penalty can persist with a lag")
#lead[With donors from twelve months earlier, the missing current reading can no longer enter the other estimate directly. A smaller ordering penalty remains in all five recent French networks.]
A fixed historical panel retains the original sites and replaces each donor value by its earlier reading. A rolling panel constructs its roster and predictions solely from eligible records in the earlier month, then scores sites also observed now at the same recorded location and elevation. Both panels compare identical targets within each contrast. They can differ across contrasts.

#let rolling=fr("2020/rolling")
#let historic(i)=pick(rolling,(department:departments.at(i),stratum:"all",check:"original"))
#let gain(z)=signed(-100*float(z.delta_order),d:2)
#let maed(z)=signed(float(z.delta_mae),d:3)
#tab(("2021–24","Current","Fixed lag","Rolling lag","MAE, fixed","MAE, rolling"),
 range(5).map(i=>{
 let a=fre(i,h:"previous")
 let b=historic(i)
 (names.at(i),gain(fre(i)),gain(a),gain(b),maed(a),maed(b))
 }),font:9.8pt,pad:4pt,highlight:(0,))
#small[First three numeric columns give the joint ordering advantage in points. Last two give separate minus joint MAE in millimeters. Finistère reverses the MAE direction for both lagged designs.]

#sub[When ordering and selection loss disagree]
In Var in 2022 under fixed lagged inputs, separate estimates improved ordering by 0.192 points while increasing selection loss by 0.062 mm. In 2016 the same two metrics switched directions. Bas-Rhin tied on ordering in 2019.

Bangladesh in 2016 gives another example. Separate order credit was 59.21% against 59.17% under joint omission. Loss was 35.377 against 35.035. For 2012–2015, separate MAE increased from 108.853 to 108.920 with lagged readings, while ordering fell from 63.16% to 62.77%.

#note[Use in evaluation.][Dropping an available past reading changes the assumed history. These comparisons do not justify removing information available to an operational forecast.]
#pointer[#et("2020/rolling",[Rolling panels]) · #et("2020/years",[Recent years]) · #et("2015/years",[Earlier years]) · #nt("roster/scores",[Bangladesh timing]). Both designs rely on retrospective quality flags.]

#start("11","Exploratory timing check","What if the donor years are shuffled?")
#lead[After seeing the lagged result, we compared all 24 assignments of four whole donor years to four target years. This keeps the calendar month and station geography fixed.]
For a station pair and calendar month, let $S_a$ be the sign of the observed difference in year $a$. Let $H_b$ be half the joint predicted sign minus half the separate predicted sign using donor year $b$. The order advantage of joint omission, measured in credits, is $S_a H_b$. Equal observations give zero. Write bars for averages over four years.

#sub[An exact decomposition]
With the years aligned,
$ overline(S H)=overline(S) overline(H)+C, quad C=1/4 sum_a (S_a-overline(S))(H_a-overline(H)). $
The mean over all assignments is the product of the means. In each of the nine fully mismatched assignments every year uses another year. Each off-diagonal match occurs three times across the nine assignments. The mean becomes $overline(S) overline(H)-C/3$. Multiply contributions by four, sum over station pairs and calendar months, and divide by the total count of unequal observations.

#let cal=fr("extensions/calendar")
#let yr(i)=pick(cal,(department:departments.at(i),start:"2020",metric:"order",stratum:"all"))
#tab(("2021–24","Aligned","All 24","Covariance","Nine mismatched"),
 range(5).map(i=>{
 let a=yr(i)
 (names.at(i),..("aligned","all_mean","covariance","different_mean").map(k=>num(100*float(a.at(k)))))
 }),font:10.15pt,pad:4.3pt,highlight:(0,))
#small[Joint ordering advantage in percentage points. For selection loss, replace the observed sign by the observed difference and use the all-pair denominator. This gives separate minus joint loss.]

Across all 15 department-periods, all nine fully mismatched assignments retain a positive but smaller order advantage for joint omission. The same comparison holds for selection loss and for mutual pairs. Some assignments use future values. These are descriptive calculations on four years, with no exchangeability assumption or permutation significance test.

#pointer[#eref("CALENDAR.md",[Follow-up plan]) · #et("extensions/calendar",[Full permutation results]). Persistence across years and agreement with the matching year both contribute. The decomposition cannot identify separate terrain or storm effects.]

#start("12","Public benchmark","What the published ten folds measure")
#lead[On #task[OpenML Task 168889], a record can be missing even though other gauges already report for its month. Removing the station field leaves that information available.]

We fitted one squared-error regression tree per key and fold, with ordinal encoding, a fallback for unseen categories and random state 41539. Each tree used only its listed key. All 16,755 held-out rows had a matching training cell for every key. The predictions agreed with direct cell means on every row. This equality is an empirical check on these fits.

#let runs=(10596377,10596380,10596383)
#let bench=src("official/scores")
#let folds=src("official/folds")
#let ord=src("official/ordering")
#let ident=src("official/identity")
#let fits=methods.map(t=>pick(bench,(method:t,scope:"all")))
#tab(("Input key","OpenML run","Pooled MAE","Average fold MAE"),range(3).map(i=>{
 let f=folds.filter(a=>a.method==methods.at(i))
 (predictors.at(i),run(runs.at(i)),val(fits.at(i).mae,p:6),num(f.map(a=>float(a.mae)).sum()/10,d:6))
}),font:10.65pt,highlight:(1,))
#small[The public MAEs agree with the pooled calculation shown here. The unweighted average of ten fold MAEs differs because five folds contain one more test record than the other five.]

#sub[Local comparisons using the same predictions]
#tab(("Input key","Overall r","Within key r","Order","Selection loss"),range(3).map(i=>{
 let k=methods.at(i)
 let a=pick(ord,(method:k,scope:"all",comparison:"all"))
 (predictors.at(i),val(fits.at(i).correlation),val(pick(ident,(method:k)).centered_corr),percent(float(a.order)),val(a.shortfall))
}),font:10.65pt,highlight:(2,))
#small[The last two columns use different stations observed in the same month and year, with 215,660 unequal comparisons for ordering and 244,348 comparisons for loss. These are local diagnostics. The public task measures row-level error.]

Every test row had another station reporting in its year and month. Every row also had the same station and calendar month in training, including a later year for 16,309 rows. In 34 cases an exact station, year and month key recurred in training.

#let filtered=methods.map(t=>val(pick(bench,(method:t,scope:"both_filters")).mae))
Excluding repeated keys and station-years with eight or more zero months leaves 16,623 rows. Rescoring the original predictions without refitting gives MAEs of #filtered.at(0), #filtered.at(1) and #filtered.at(2), respectively. This check cannot remove the influence of such rows from training.

#pointer[#nt("official/exposure",[Exposure counts]) · #nt("official/scores",[Pooled results]) · #nt("official/folds",[Ten fold scores]) · #nt("official/ordering",[Pair counts]). The three public runs use only the original task procedure.]

#start("13","A finite calculation","Why the correlation changes sign within a key")
#lead[For a training-cell mean, leaving out a fold links a high mean in that fold to a lower mean among the remaining observations. The identity allows unequal test counts.]

In one cell let $n$ be its size, $mu$ its mean and $F_f$ the nonempty test subset from fold $f$. Put $n_f=|F_f|<n$ and $g_f=sum_(i in F_f) (y_i-mu)$. Each row appears in one test subset. Its prediction for $i in F_f$ is
$ p_i = (n mu - sum_(j in F_f) y_j)/(n-n_f) = mu - g_f/(n-n_f). $
The centered observations sum to zero. Hence subtracting the average prediction has the same effect in the cross-product as subtracting $mu$, even if the two differ.
$ sum_i (y_i-mu)(p_i-overline(p)) = - sum_f g_f^2/(n-n_f) <= 0. $
Equality requires every represented test subset to have the cell mean. We centered both variables within each key and then pooled the residuals to calculate the correlations on page 12. The between-key component can make the overall correlation positive.

#tab(("Input key","Cells","Negative","Zero","Within-key r"),range(3).map(i=>{
 let a=pick(ident,(method:methods.at(i),))
 (predictors.at(i),a.keys,a.n_negative,a.n_zero,val(a.centered_corr))
}),font:10.4pt,highlight:(2,))
#small[An exact rational replay checked all 972 cells. This calculation uses the same cell support for fitting and the full test partition. Shrinkage or changing the training window can change the sign.]

#note[What the sign cannot prove.][A synthetic cell has two test folds with values (0, 1, 100) and (10, 11, 12). Complement means are 11 and $101/3$. The cross-product is negative. Six cross-fold pairs are correct and three are wrong. Six within-fold ties add three credits, for 60% correct order.]

#pointer[#nt("official/identity",[Numerical checks]) · #bref("center.py",[Exact replay]). For related distributional bias in validation, see #site("https://arxiv.org/abs/2406.01652",[Austin and colleagues]).]

#start("14","Exploratory fold controls","What changes if the partner record is removed?")
#lead[The year-and-month key ties both stations when they share a fold. Its poor ordering comes from comparisons between folds.]

#let df=pick(ord,(method:"date",scope:"all",comparison:"different_fold"))
#let sf=pick(ord,(method:"date",scope:"all",comparison:"same_fold"))
Across the full archive, all #asInt(sf.strict) unequal same-fold comparisons tie. The #asInt(df.strict) unequal cross-fold cases include #asInt(df.ties) prediction ties. Their order credit is #percent(float(df.order)). A partner's reading can shift the estimated mean for the opposite station.

#sub[Changing the training data on the balanced 2012–2015 panel]
#let alt=src("followup/joint_folds")
#let operators=("official_fold","remove_partner","union")
#let change(m,v)=pick(alt,(phase:"later",method:m,mode:v,group:"all"))
#let ordchange(i,m)={
 let a=change(m,operators.at(i))
 if a==none {"—"}else{percent(float(a.order))}
}
#tab(("Predictor","Own fold omitted","Also drop partner","Omit union"),
 range(4).map(i=>{
 let m=(methods+("idw4",)).at(i)
 ((predictors+("Four weighted",)).at(i),..range(3).map(j=>ordchange(j,m)))
 }),font:10.1pt,highlight:(2,))
#small[Order on 22,152 unequal pair-months. The middle column of scores additionally drops each partner's current record if present. Union removes both test folds from both training sets. No partner-only variant was run here for the geographic rule.]

For the date key, mean selection loss drops from #val(change("date","official_fold").shortfall) to #val(change("date","remove_partner").shortfall) after partner deletion. The remaining fits can still differ. Both station-free keys must tie under a common fit. For the station-and-month key, deleting a different station's row cannot affect the prediction. Hiding both station histories would instead leave the needed cells empty.

#note[An important distinction.][Under union omission, four-neighbor MAE rises from #val(change("idw4","official_fold").mae) to #val(change("idw4","union").mae). Other gauges in those folds are unavailable too. The two-site experiment on page 4 removes only the two focal gauges.]

#sub[What remains after deleting the partner?]
Two training sets may exclude both stations yet differ in which other stations they retain. Each original fold can remove additional wet or dry sites. In the date-only model this explains why partner deletion permits unequal predictions while a common fit does not. Scores above or below 50% under partner deletion need not reflect a geographic signal.

#pointer[#nt("followup/joint_folds",[All 99 local comparisons]) · #nref("exchange.py",[Training rules]) · #bref("center.py",[Independent arithmetic]). No altered training split was used for the three public runs.]

#start("15","A common allocation","How far can one real partition move the score?")
#lead[The third-site comparison on page 6 changes which omissions occur together. In a validation exercise each site may need a single prediction that is reused for every comparison. That requirement restricts the possible scores.]

Take a six-site block from a roster of $n$ stations. Partition it into three test pairs. To predict each pair, train on the full roster except that pair. Each site contributes exactly one prediction. Score all 15 pairs among the six predictions, including the 12 comparisons between different folds.

#tab(("Example folds","Training roster","Scored together","Cross-fold"),
 (("AB, CD, EF","All except A and B for fold AB","AB, CD, EF","12 pairs"),),
 font:10.45pt,pad:5.2pt,lefts:(0,1,2))
#small[Only the three within-fold comparisons share a training set for both sites. Different folds may use each other's observations. The block defines which predictions get compared, without restricting other eligible donors to the block.]

#sub[Hold each station's prediction distribution fixed]
For each block choose a law on the 15 partitions. Give every pair probability $1/5$ of forming a test fold. One law applies to every comparison and every date in that block. Different blocks can have different laws.

Give each roster pair the same total block weight $lambda$. Then each station occurs with weight $r=(n-1)lambda/5$, since each occurrence covers five pairs. Conditional on the station being in the block, the probability it shares its fold with another specified station is
$ lambda/(5 r) = 1/(n-1). $
Each prediction participates in five comparisons. At every station and date the full marginal distribution therefore matches joint and third-site omission. This equality applies before restricting comparisons to unequal outcomes.

#note[The optimization target.][For a given metric, bound its expected score over balanced laws. Every scored pair has fixed weight and the same-fold contribution is one fifth of the joint score. Only cross-fold terms can move. A different choice for each comparison would relax the shared allocation requirement.]

#pointer[#bref("DESIGN.md",[Exploratory design]) · #bref("THEORY.md",[Derivation]). These are attainable expectations across random partitions, conditional on the archive. They are not confidence limits.]

#start("16","A sharp finite reduction","Twelve schedules suffice for any score")
#lead[A schedule chooses uniformly from a set of partitions. Six schedules use five partitions each. The six others use their ten-partition complements.]

View each partition as a perfect matching of the complete graph on six sites. A resolution consists of five matchings covering each edge once. There are six labeled resolutions. Any two share exactly one matching, and each matching lies in exactly two. Label that matching by the two resolution indices $i j$. The three matchings containing a given original pair now form a perfect matching on the six indices. All 15 possibilities occur. The aggregate checker enumerates these incidences.

#sub[Why this covers real probabilities]
Let $p_(i j)$ be the probability of the matching with label $i j$ and $X_(i j)=5 p_(i j)$. Balance means that the entries sum to one on each matching of the indices. Subtracting two equations that share an edge gives, for any four distinct indices,
$ X_(i j)+X_(k l)=X_(i k)+X_(j l)=X_(i l)+X_(j k). $
Thus $2 z_i=X_(i j)+X_(i k)-X_(j k)$ does not depend on the auxiliary pair. The equations permit replacing either auxiliary index, and symmetry permits swapping them. Adding two such formulas gives $X_(i j)=z_i+z_j$. Summing along a matching gives $sum_i z_i=1$.

Nonnegative $z_i$ are mixture weights for the six resolutions. Otherwise only one can be negative, say $z_a=-t$. Every other $z_i>=t$. Put weight $z_i-t$ on each resolution $i!=a$ and $4t$ on the complement of resolution $a$. The weights sum to one. A matching touching $a$ gets $(z_i-t)/5$. Every other matching gets $(z_i+z_j-2t)/5+4t/10$, as required.

#sub[Read off the endpoints]
Let $L,H,B$ be the minimum, maximum and mean of the six resolution scores. Each matching occurs twice, so $B$ is the mean over all 15 partitions. A resolution with score $A$ has complement score $(3 B-A)/2$. Thus the exact interval is
$ [min(L,(3 B-H)/2), max(H,(3 B-L)/2)]. $
Each endpoint uses a feasible schedule. Mixing gives every intermediate expectation.

#pointer[#bref("geometry.py",[Incidence and vertex checks]) · #site("https://linear.pugetsound.edu/eagts/section-19.html",[Beezer, §5.2]). The underlying resolutions and incidence correspondence are established combinatorics.]

#start("17","A rank theorem","Six distinct readings force a narrow interval")
#lead[For a contemporary arithmetic mean with six distinct observations, every balanced expected order score is between 43/150 and 47/150. Both limits are attainable, whatever the observation spacings.]

Both predictions in a fold with sum $Y_e$ equal $(S-Y_e)/(n-2)$ where $S$ sums the roster. The fold with the larger observed sum gets the lower prediction. For four ordered observations $a<b<c<d$, this gives the following exact credits across two folds.

#tab(("Split","Cross credits out of four","Reason"),(
 ("ab | cd","0","Lower two receive higher predictions"),
 ("ac | bd","1","Only c against b is right"),
 ("ad | bc","2","Two right either way, or four ties")),
 font:10.35pt,lefts:(0,2))
#small[Exact prediction comparisons. For the integer archive in these Bangladesh panels, nonzero differences of means have magnitude at least 1/31, well above the numerical tie threshold.]

Three within-fold ties add 1.5 credits per partition. Enumerating the 15 partitions and six resolutions gives sums of twice the total credits of 43, 43, 43, 47, 47 and 47 across their five rounds. Divide by $2 times 15 times 5=150$. The mean is 30% and neither complement endpoint improves the range on page 16.

#sub[Why a separate optimum for every pair can fail]
#tab(("Synthetic readings 0 through 5","One law","Per-pair relaxation"),(
 ("Expected order × 150","43 to 47","31 to 57"),
 ("Expected selection loss × 150","259 to 271","241 to 293")),font:10.6pt,highlight:(0,))
#small[In the relaxation each scored pair may select its own balanced law. The more extreme values have no single shared realization in expectation.]

For a partition, total loss equals half the sum of the 15 absolute observation gaps plus $sum_(e<f)|Y_e-Y_f|$ over fold pairs. Indeed, within each fold the prediction ties. Between folds, the four signed observation gaps sum to twice the fold-sum difference while the prediction goes in the opposite direction.

With outcome ties, accuracy still cannot exceed one half when defined. Between two folds of unequal sums, orient the larger first. Split the four cross comparisons into two disjoint pairings. In each pairing the differences add to a positive number. At least one comparison is strictly wrong, even if another is tied. Equal sums and the three within-fold comparisons give half credit on unequal outcomes. The narrower interval requires distinct values and applies to an expectation, not one realized partition.

#pointer[#bref("example.py",[Exact counterexample]) · #bref("THEORY.md",[Proof and coefficients]). The three-row folds on page 13 explain why the half-credit cap depends on using two-row folds.]

#start("18","Shared predictions in Bangladesh","Neither matched control is attainable")
#lead[For the contemporary four-neighbor rule, any balanced schedule keeps the single-site MAE at 51.779 in 2012–2015. Its order score has less than 0.055 percentage points of freedom.]

After an initial weighted design, we used every six-site subset once to remove the role of the label order in block selection. Each pair occurs in $binom(n-2,4)$ blocks. We summed all dates of the period within each block before optimizing. Block choices are unconstrained across blocks, so the sum of the minima is attainable. The same applies to the maxima.

#let edge(t,k)=pick(allsets,(phase:t,metric:k))
#let token(t)=pick(ctrl,(phase:t,timing:"same",rule:"idw4"))
#let five(t,k)={
 let z=token(t)
 let a=edge(t,k)
 let unit(x)=if k=="order"{percent(float(x),digits:5)}else{val(x,p:5)}
 (unit(z.at("third_"+k)),..("common_min","uniform","common_max").map(s=>unit(a.at(s))),unit(z.at("joint_"+k)))
}
#tab(("All blocks","Third site","Minimum","Uniform","Maximum","Joint"),(
 ("2012–15 order",..five("later","order")),
 ("2016 order",..five("roster","order")),
 ("2012–15 loss",..five("later","shortfall")),
 ("2016 loss",..five("roster","shortfall"))),font:9.7pt,pad:4.6pt,highlight:(0,2))
#small[The three middle columns use balanced paired folds. Uniform weights every partition equally. The outer columns use the matched controls of page 6. Each metric is optimized separately. The two period-specific calculations use 1,107,568 and 906,192 blocks.]

#let eo=edge("later","order")
#let ewidth=(int(eo.common_max_raw)-int(eo.common_min_raw))/int(eo.divisor)
#let emargin=float(token("later").joint_order)-float(token("later").third_order)
#grid(columns:(1fr,1fr),gutter:8pt,
 shot(num(100*ewidth,d:5)+" points","Attainable width for 2012–15 order, using one balanced law per block."),
 shot(num(100*emargin,d:5)+" points","Difference between joint and third-site order for the same data.",shade:sand))
#small[The larger gap compares two ways of predicting one target pair at a time. Neither endpoint is a possible expectation under the shared allocation. This does not restrict arbitrary designs with equal point errors.]

#sub[Does the ten-partition complement matter?]
It strictly lowers the 2012–15 order minimum in 56 blocks and raises the maximum in 26. Including complements changes each aggregate endpoint by less than one millionth of a percentage point. We retain both kinds of schedule for an exact comparison.

#pointer[#bt("complete",[Aggregate integer numerators]) · #bt("controls",[Matched controls]) · #bref("EXTENSION.md",[Extension plan]). The sum uses denominator $60 lambda D$, where $D$ counts unequal comparisons for order and all comparisons for loss.]

#start("19","Attainability and timing","What a choice based on the pilot can recover")
#lead[The optimized interval uses knowledge of the later observations. Choosing schedules on the pilot and carrying them forward is a different, weaker comparison.]

The initial design generated blocks by multiplication by a modular unit and addition of an offset to seed indices. It covered all pairs equally using 825 distinct blocks with pair weight 300 on 33 sites, or 592 with pair weight 480 on 32 sites. Label order can affect which other four sites accompany a pair. This prompted the complete design on page 18.

#let init=geo("bounds")
#let compact(h,k)=pick(init,(phase:"later",rule:"idw4",timing:h,metric:k))
#let it(a,b,k:"order",h:"same")={
 let z=compact(h,k)
 (a,b).map(s=>if k=="order"{percent(float(z.at(s)),digits:5)}else{val(z.at(s),p:5)})
}
#tab(("2012–15, weighted blocks","First value","Second value"),(
 ("Order, optimize each pair alone",..it("pair_min","pair_max")),
 ("Order, one law per block",..it("common_min","common_max")),
 ("Order, carry pilot choices forward",..it("pilot_lower","pilot_upper")),
 ("Lagged order, carry forward",..it("pilot_lower","pilot_upper",h:"previous")),
 ("Lagged loss, carry forward",..it("pilot_lower","pilot_upper",k:"shortfall",h:"previous"))),
 font:10.5pt,highlight:(1,4))
#small[First and second refer to minimizing and maximizing the metric, respectively, on later outcomes in the first two rows and pilot outcomes in the others. The lagged loss choices switch order. Pilot ties follow enumeration order, favoring five-round schedules.]

Allowing each comparison to choose a different law is too permissive. For each endpoint, 220 of the 825 blocks strictly separate this relaxation from the shared-law result. In the separate arithmetic-mean experiment retaining real outcome ties, the weighted 2012–15 interval for order is 28.71421% to 29.27963%.

#sub[Why relatively few omissions can change the score]
For a comparison score $s(u,v)$ with additional omissions $u,v$, subtract the two single effects to get $s(u,v)-s(u,0)-s(0,v)+s(0,0)$. Within a block the probability of a common fold is fixed. Otherwise each omission is uniform over the four remaining sites. Only the displayed interaction can change its expectation. It vanishes if either prediction is unchanged. For the geographic rule, both removed sites must be among the respective first four donors.

#pointer[#bt("blocks",[Conflicts]) · #bt("bounds",[Intervals]) · #bt("exact",[Integer checks]) · #bref("all_blocks.py",[Interaction calculation]). The pilot rule remains retrospective because the archive was already inspected.]

#start("20","Interpretation","Choose the holdout that matches the decision")
#lead[The same estimator can be appropriate under several information sets. Its measured performance changes when the holdout lets one unavailable measurement enter the estimate of another.]

#tab(("Intended use","Evaluation choice","Check before interpreting"),(
 ("One missing station","Hide the one reading, retaining other gauges actually available.","Report MAE and specify when donor values arrive."),
 ("Two missing stations","Exclude both at once, then construct both estimates.","Report order, tie counts and selection loss on the same pairs."),
 ("Ranking archived predictions","Record each prediction's training set and which underlying observations it used.","Separate within-fold and cross-fold comparisons. State if a single allocation was required."),
 ("Forecast before a month starts","Restrict all features and the station roster to information then available.","Retrospective quality flags and later completeness can change eligibility.")),
 widths:(.85fr,1.4fr,1.35fr),lefts:(0,1,2),font:10.6pt,pad:5.6pt)
#small[For a larger outage, the missing set itself should be represented. The width on page 18 pertains only to paired folds in balanced six-site blocks.]

#sub[Geographic and historical uncertainties]
#let meta=("bmd","unambiguous","common_bmd","common_isd")
#let deltaGeo(i)=signed(bd(bde(net:meta.at(i))),d:2)
In Bangladesh we linked labels to public station metadata. Dropping three ambiguous links changes the 2012–15 ordering difference from #deltaGeo(0) to #deltaGeo(1) points. On 31 shared sites it is #deltaGeo(2) with department positions and #deltaGeo(3) with NOAA positions. Neither catalog establishes unchanged locations throughout the archive.

In France the departments limit donor availability, even near administrative boundaries. Monthly precipitation may include snow. Elevation does not enter the estimator. Complete histories can select denser networks or exclude difficult weather. Repeated sites, months and donors make pair counts inadequate for estimating uncertainty.

#note[What is established.][The two archives demonstrate a discrepancy under specified rules. The matched control proves that a single-site assessment alone cannot settle a pairwise decision. No theorem forces a particular geographic improvement, and no result here estimates future operational performance.]

#pointer[#nt("later/scores",[Geography sensitivities]) · #eref("SOURCES.md",[French eligibility]) · #nref("SOURCES.md",[Station alignment]). No numerical comparison across the two countries assumes a common rainfall unit.]

#start("21","Reproduction","Three levels of evidence")
#lead[The report uses an offline summary check, separate recalculations from public inputs and a formal check of selected finite arguments. Each has a different scope.]

#sub[1   Verify the attached aggregates]
In the extracted summary directory, with Python 3.10 or later, run
#block(inset:9pt,fill:paper,width:100%)[#cmd("python3 -IB checks/verify.py")]
The standard-library checker reads 42 CSV files. It reconciles fold and subgroup counts, the three public MAEs against recorded values, temporal contrasts, eligibility and exact interval numerators. It enumerates the six-site schedules and the synthetic example independently. Success prints #cmd("All aggregate checks passed.") It neither contacts OpenML nor refits models. It cannot certify source completeness.

#sub[2   Rebuild from the source revision]
In #fixed[the fixed source revision], run #box[#cmd("python3 -IB run.py")] in the network and repeat folders separately for local checks. For full source calculations add #cmd("--inputs PATH") for the appropriate verified files, or #cmd("--fetch PATH") to retrieve them. Use separate directories. Mutable catalogs can require a matching archived copy. The tested numeric environment used CPython 3.12, NumPy 2.5.5 and, for Bangladesh, SciPy 1.18.1, scikit-learn 1.8.0 and Poppler.

Follow the #bref("README.md",[bounds instructions]) for the rational fold checks and shared-allocation replay. Python accumulates omission interactions. A second C++17 program evaluates all 30,206,400 partitions from another prediction calculation. The two methods agree on the complete-design integer totals and block counts. This replay requires the public inputs.

#sub[3   Check the formal scope]
The #bref("Paired.lean",[Lean 4.36.0 module]) verifies integer implications for the incidence and mixture algebra, linear bounds, four-value credits, a coefficient identity, the half-credit cap, loss and interaction cancellation. The #bref("axioms.txt",[twelve axiom reports]) and kernel check concern these lemmas. Enumeration, application to real probabilities, the field data and empirical scores require the separate arguments and calculations above.

#pointer[#ref("checks/verify.py",[Summary check]) · #nref("README.md",[Bangladesh replay]) · #eref("README.md",[French replay]) · #bref("direct.cpp",[Direct enumeration]) · #bref("proof_check.py",[Formal replay]). The summary tables contain no raw station readings or locations.]

#start("22","Sources and attribution","Prior work and the scope of the contribution")
#lead[Ranking predictions from different training sets has known pitfalls. The contribution here is to isolate them in paired station decisions and quantify the restrictions imposed by a common validation design.]

#sub[Previous research]
#site("https://proceedings.mlr.press/v8/airola10a.html",[Airola and colleagues]) and #site("https://pmc.ncbi.nlm.nih.gov/articles/PMC6745617/",[tournament leave-pair-out research]) study rank evaluation with shared pair exclusions. #site("https://arxiv.org/abs/2406.01652",[Austin, Pe'er and Korem]) examine distributional bias in cross-validation. Here the continuous outcomes share a date. We vary access to the partner, preserve single-site distributions through a controlled exchange and compare realized selection losses.

Precipitation studies cover #cite("10.1038/s41597-022-01568-z",[Bangladesh gridding]), #cite("10.18638/quaesti.2018.6.1.392",[interpolation over complex terrain]) and #cite("10.1002/joc.8662",[seasonal estimates in France]). We hold the interpolation rule fixed within each comparison. We do not propose a replacement precipitation product.

The six-site schedules have precedents in #site("https://linear.pugetsound.edu/eagts/section-19.html",[Beezer's exposition]), #cite("10.1017/S1446788700026100",[Colbourn, Colbourn and Rosa]) and #cite("10.1016/0012-365X%2889%2990158-1",[Baartmans and Wallis]). The score calculations use this existing structure. This focused comparison establishes no priority claim.

#sub[Source data and modifications]
Yousuf Zaman's #zdata[OpenML 41539, version 3] is listed under CC0 1.0. Use #task[Task 168889] for the published split. We linked the labels to #site("https://presite.bmd.gov.bd/file/2024/02/27/pdf/162368.pdf#page=8",[Rashid et al., METreport 04/2024, Table 1.1]) and checked a subset against #site("https://www.ncei.noaa.gov/pub/data/noaa/isd-history.csv",[NOAA NCEI station history]).

Météo-France #mf[monthly observations] and #history[station histories] use #site("https://www.etalab.gouv.fr/wp-content/uploads/2018/11/open-licence.pdf",[Licence Ouverte 2.0]). The catalog lists updates on 2 November 2026 for Finistère and 2 December for the others. The history file and retrieval date are 28 December 2026. We filtered periods and quality flags, linked dated metadata, varied station omissions and aggregated results. The providers have not endorsed this analysis.

#small[*Ran Baixin, 28 December 2026.* OpenAI Codex (GPT-6) assisted with design, source review, software, formal and numerical checks, and writing. This is a technical report without peer review. Original text, graphics and summaries use #site("https://creativecommons.org/licenses/by/4.0/",[CC BY 4.0]). Original code uses Apache-2.0. Source terms remain in effect.]

#pointer[#doiText · #fixed[Fixed source revision] · #nref("NOTICE",[Bangladesh credits]) · #eref("NOTICE",[French credits]) · #bref("THEORY.md",[Combinatorial references]).]

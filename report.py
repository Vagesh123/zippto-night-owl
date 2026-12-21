"""Create the decision pack from verified DuckDB results. Run python report.py."""
import base64, json, gzip
from pathlib import Path
from textwrap import wrap
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.lib.pagesizes import A4
from run import build
from export import table
import os

D=Path('results')
db=build()
dat=json.loads(gzip.decompress(base64.b64decode((D/'dashboard.b64').read_bytes())))
e={r["metric"]:r for r in dat["experiment"]}
qa=dat['questions']
fc=dat['forecast']
qs=[table(db,f"SELECT * FROM q{i:02d}") for i in range(1,13)]
night,day=qs[1]
ledger=table(db,"select * from economics where period='Launch' and hours='00-04' and market='All'")[0]
n=ledger['orders']
assert n==29343 and abs(night['cm_per_order']+24.3633252)<.00001
assert round(e["Variable CM / user"]["difference"],2)==-12.73 and fc["total"]==14152
assert qs[4][0]['covered']==101 and qs[6][0]['repeat_buyers']==7687
assert db.sql("select count(*) from fact where net_sales<0").fetchone()[0]==275
assert db.sql("select count(*) from fact where (hour(wall_clock)<4)<>night").fetchone()[0]==15484
repo="https://github.com/Vagesh123/zippto-night-owl"
base=repo+"/blob/main/"
out=D/'Night-Owl.pdf'
W,H=A4
fontpath=Path(os.environ.get('NIGHT_OWL_FONTS','/usr/share/fonts/truetype/dejavu'))
for font,suffix in [('Reg',''),('Bold','-Bold')]:
    pdfmetrics.registerFont(TTFont(font,str(fontpath/f'DejaVuSans{suffix}.ttf')))
c=Canvas(str(out),pagesize=A4,invariant=1,pageCompression=1)
c.setTitle('Zippto Night Owl | The cost of a midnight basket')
c.setAuthor('Zippto Night Owl analysis')
NAVY='#102542'; TEAL='#00786F'; GRAY='#476079'; GRN='#83E3CA'; BLUE='#3057AE'
RED='#B54032'; MUT='#E3EAF0'; PALE='#F2F6F9'; MINT='#E7F7F1'; BLUSH='#FCECE6'
WHITE='#FFFFFF'; AMBER='#F5C370'; X=38; R=W-X; F=R-X
def box(x,y,w,h,col,r=0):
    c.setFillColor(HexColor(col))
    c.roundRect(x,H-y-h,w,h,r,stroke=0,fill=1)
def label(x,y,s,z=10,col=NAVY,b=False,right=False,maxw=None):
    font='Bold' if b else 'Reg'
    s=str(s)
    if maxw and pdfmetrics.stringWidth(s,font,z)>maxw:
        z=maxw/pdfmetrics.stringWidth(s,font,1)
    assert z>=6.8,(z,s)
    length=pdfmetrics.stringWidth(s,font,z)
    assert (x-length if right else x)>=5 and (x if right else x+length)<=W-4,(s,x,length)
    c.setFont(font,z);c.setFillColor(HexColor(col))
    (c.drawRightString if right else c.drawString)(x,H-y,s)
def line(x,y,w,col=MUT,h=.8): box(x,y,w,h,col)
def para(x,y,s,w=F,z=10,leading=15,col=GRAY,b=False,lines=9):
    ss=simpleSplit(s,'Bold' if b else 'Reg',z,w)
    assert len(ss)<=lines,(len(ss),s)
    for v in ss:
        label(x,y,v,z,col,b)
        y+=leading
    return y
def link(x,y,s,url,z=9,right=False,col=BLUE):
    label(x,y,s,z,col,True,right)
    wid=pdfmetrics.stringWidth(s,'Bold',z);l=x-wid if right else x
    c.linkURL(url,(l,H-y-3,l+wid,H-y+z+2),relative=0,thickness=0)
def head(i,section,title,subtitle):
    c.bookmarkPage('p'+str(i));c.addOutlineEntry(section.title(),'p'+str(i))
    box(0,0,W,5,TEAL)
    label(X,36,'ZIPPTO  /  NIGHT OWL',9,TEAL,1)
    label(R,36,section.upper(),8,GRAY,1,1)
    label(X,77,title,23,NAVY,1,maxw=F)
    para(X,100,subtitle,F,10,14,GRAY,lines=3)
def finish(i,detail):
    line(X,793,F)
    label(X,811,detail,7.7,GRAY,maxw=F-52)
    label(R,811,f'{i:02d}   /   09',8,NAVY,1,1)
    c.showPage()
def section(y,title):
    label(X,y,title,13,NAVY,1,maxw=F)
def note(y,h,title,s,bg=MINT):
    box(X,y,F,h,bg,9)
    label(X+14,y+21,title,10.7,TEAL if bg==MINT else NAVY,1,maxw=F-28)
    end=para(X+14,y+39,s,F-28,9.35,13.5,NAVY,lines=6)
    assert end-13.5<=y+h-7,(title,end,y+h)
def grid(y,headers,rows,widths,ht=24,z=9,hot=None):
    widths=[v*F/sum(widths) for v in widths]
    for i,row in enumerate([headers]+list(rows)):
        active=hot is not None and i-1 in hot
        box(X,y,F,ht,NAVY if not i else (MINT if active else (PALE if i%2 else WHITE)))
        x=X
        for j,(s,w) in enumerate(zip(row,widths)):
            neg=str(s).startswith(('−','-'))
            clr=WHITE if not i else (RED if neg else NAVY)
            label(x+w-7 if j else x+7,y+ht*.5+3.1,s,z if i else min(z,8.3),clr,(not i or active),j!=0,maxw=w-13)
            x+=w
        y+=ht
    line(X,y,F)
    return y
def ru(x,d=2):
    return ('−' if x<0 else '')+'₹'+f'{abs(x):,.{d}f}'
def signed(x,d=2):
    return f'{x:+.{d}f}'.replace('-','−')
def pv(x):return '<0.001' if x<.001 else f'{x:.3f}'
def highlight(y,seq):
    gap=10;w=(F-2*gap)/3
    for i,(s,num,sub,clr) in enumerate(seq):
        x=X+i*(w+gap)
        box(x,y,w,78,PALE,8)
        label(x+11,y+18,s,8.0,GRAY,1,maxw=w-22)
        label(x+11,y+44,num,18,clr,1,maxw=w-22)
        label(x+11,y+63,sub,8.1,GRAY,maxw=w-22)

# 1 / CFO recommendation
c.bookmarkPage("p1");c.addOutlineEntry("CFO decision memo","p1")
box(0,0,W,206,NAVY)
label(X,35,"ZIPPTO   /   NIGHT OWL",10,GRN,1)
label(R,35,"CFO DECISION MEMO     •     21 DEC 2026",8,WHITE,1,1)
label(X,80,"End the waiver. Narrow the pilot.",25,WHITE,1,maxw=F)
para(X,106,"Keep a paid test in Bengaluru. Test fewer night stores in Mumbai. Pause expansion in Gurugram and Hyderabad and resize those shifts where costs can be avoided.",F-6,11.2,16,WHITE,lines=3)
label(X,183,"28 SEP – 22 NOV 2026     /     4 CITIES     /     16 NIGHT STORES     /     56 NIGHTS",8.4,GRN,1)
highlight(224,[("NIGHT CONTRIBUTION",ru(night["contribution"]/100000)+" lakh","After the listed costs",RED),
               ("PER DELIVERY",ru(night["cm_per_order"]),"29,343 night deliveries",RED),
               ("STORE BREAK-EVEN","50.1 orders","32.7 observed per night",TEAL)])
section(335,"Three findings drive the decision")
for i,(title,body) in enumerate([
 ("Customers cover delivery. The store bill creates the loss.",
  "A night order earns ₹45.87 after rider and packaging costs. The store adds ₹70.23. At the current mix, each store needs 53% more orders to break even."),
 ("The loss is concentrated in two cities.",
  "Gurugram and Hyderabad account for 77.9% of the loss. Bengaluru is closest to covering costs at −₹4.69 per order. All 16 stores lost money over eight weeks."),
 ("The waiver bought a short-lived lift.",
  "Free delivery raised orders per assigned customer by 14.9% but cut contribution before fixed costs by ₹12.73 per user. By weeks 7–8 the extra volume was statistically uncertain.")]):
    yy=363+i*72
    box(X,yy-11,26,26,MINT,7)
    label(X+7,yy+6,f"0{i+1}",9,TEAL,1)
    label(X+37,yy,title,10.6,NAVY,1,maxw=F-37)
    para(X+37,yy+16,body,F-37,9.6,13.5,GRAY,lines=3)
note(576,90,"Decision rule for the next four weeks",
 "Randomize comparable catchments between current and reduced coverage, both with the paid fee. Keep a footprint only if contribution covers avoidable costs, at least 80% meet the promise and daytime contribution holds up. Use enough clusters before drawing a causal conclusion.")
section(694,"Risks to manage")
para(X,713,"The fee experiment cannot tell us what happens if service stops. Fewer stores may lengthen trips and shift demand into other hours. If staffing is committed, closing a shift could remove positive contribution without saving the bill. Confirm avoidable cost with Operations first.",F,9.8,14.5,GRAY,lines=4)
link(X,775,"Open the dashboard", "https://share.stlite.net/#https://github.com/Vagesh123/zippto-night-owl/blob/main/streamlit_app.py")
link(R,775,"Review the SQL and outputs",repo,right=True)
finish(1,"Contribution includes supplied costs only. The 80% service target is a proposed pilot guardrail.")

# 2 / accounting
head(2,"Unit economics","Where ₹475.08 goes","The average night basket generates ₹110.87 of net revenue. The nightly store bill then absorbs more than the remaining contribution.")
bridge=[("Gross merchandise value","gmv",1),("Less discounts","discounts",-1),
        ("Less refund credits","refunds",-1),("Net merchandise","net_sales",1),
        ("Gross profit on goods",None,1),("Add delivery fees","fees",1),("Net revenue","net_revenue",1),
        ("Rider cost","riders",-1),("Packaging","packs",-1),("Before store cost","before_stores",1),
        ("Night store allocation","fixed",-1),("Contribution","contribution",1)]
rows=[]
for title,key,sign in bridge:
    value=sign*(float(ledger[key]) if key else float(ledger['net_sales'])*.22)
    rows.append([title,ru(value),ru(value/n)])
grid(144,["Night deliveries","Total","Per order"],rows,[235,160,125],22.2,9.3,{3,6,9,11})
para(X,454,"The cost sheet gives Zippto 22% of net merchandise plus the collected delivery fee. Each delivery incurs one rider tariff and ₹7 for packaging. Each of 896 store-nights costs ₹2,300, divided across its own deliveries before any dashboard filter is applied.",F,9.65,14,GRAY,lines=4)
section(530,"What would change the decision?")
grid(547,["Scenario at constant mix","Eight-week CM","Interpretation"],[
    ["Observed footprint",ru(night["contribution"],0),"Loss at 16 stores"],
    ["Collect ₹25 on every free order",ru(night["contribution"]+15754*25,0),"Demand held fixed"],
    ["Reduce fixed charges by 25%",ru(night["contribution"]+2060800*.25,0),"All orders retained"],
    ["Avoid all night store charges",ru(night["variable_cm"]*n,0),"Upper bound"]],[218,120,180],25,9)
note(691,83,"The fee alone cannot close the gap.",
 "Even if every waived order paid ₹25 and no demand disappeared, the business would still lose ₹3.21 lakh. The practical test is whether fewer open locations can preserve enough volume without adding rider costs.")
finish(2,"Source  /  cost_sheet.json, cost_rider_by_hour.csv and the delivery ledger. Totals use unrounded amounts.")

# 3 / geography
head(3,"Operating detail","Bengaluru is closest to covering costs","Each city ran four stores for 56 nights. Compare contribution per delivery across the same eight launch weeks. The 04–06 window had no deliveries.")
section(149,"Contribution per order by city and hour band")
bands=['00-04','04-06','06-12','12-18','18-22','22-24']
allrows=table(db,"select * from economics where period='Launch'")
markets=['Bengaluru','Mumbai','Gurugram','Hyderabad','All']
def eco(m,b):
    return next((r for r in allrows if r['market']==m and r['hours']==b),None)
grid(165,["City"]+bands,[[m]+[ru(eco(m,b)["cm_per_order"]) if eco(m,b) else "—" for b in bands] for m in markets],
    [105,73,59,71,71,71,71],25,9.25,{4})
label(X,334,"IST  /  Start inclusive, end exclusive. A dash indicates no observations.",8.6,GRAY)
section(369,"The loss tracks store utilization")
grid(386,["Market","Orders","Per night¹","Required¹","CM / order","Total CM"],
     [[m,f"{v['orders']:,}",f"{v['orders']/224:.1f}",f"{2300*v['orders']/v['before_stores']:.1f}",
       ru(v['cm_per_order']),ru(v['contribution'],0)] for m in markets[:-1] for v in [eco(m,'00-04')]],
     [99,64,74,80,88,110],24,9.25)
label(X,524,"¹ Orders per store-night. Required volume uses the local contribution before the store bill.",8.6,GRAY)
for i,m in enumerate(markets[:-1]):
    v=eco(m,'00-04')
    yy=548+i*25
    count=v['orders']/224
    need=2300*v['orders']/v['before_stores']
    label(X,yy+8,m,9,NAVY,1)
    box(X+90,yy,302,9,PALE,3)
    box(X+90,yy,count/60*302,9,TEAL,3)
    box(X+90+need/60*302,yy-3,2.2,15,NAVY)
    label(R,yy+8,f"{100*(need/count-1):.1f}% more",9,GRAY,1,1)
label(X+90,662,"Teal bar = observed orders     |     Dark mark = break-even",8.2,GRAY)
note(681,92,"Why a shorter shift may still lose money",
     "Midnight to 02:00 accounts for 71.8% of night orders. The sheet charges a fixed amount for an open store-night. Dropping the last two hours could give up positive variable contribution with no savings. Negotiate a lower shift cost before testing shorter hours.",PALE)
link(R,785,"Full ledger with all 16 weeks",base+"results/economics.csv",8,True)
finish(3,"Launch period only  /  No additional daytime store charge was specified. Break-even assumes constant mix.")

# 4 / experiment
head(4,"Experiment","The waiver bought frequency","The test assigned a ₹25 fee or a full waiver. Every assigned customer stays in the denominator, including those who placed no orders. Only deliveries between 00:00 and 04:00 IST count.")
highlight(142,[("CONTROL","20,902","13,589 orders · ₹25 fee",NAVY),("FREE DELIVERY","21,098","15,754 orders · ₹0 fee",NAVY),("50 / 50 SPLIT","p = 0.339","No clear ratio mismatch",TEAL)])
section(250,"Free delivery minus control")
def erow(key,title,d,unit=''):
    r=e[key]
    def fmt(v): return f"{v:.{d}f}"+unit
    return [title,fmt(r['control']),fmt(r['free']),signed(r['difference'],d),
            f"{signed(r['low'],d)} to {signed(r['high'],d)}",pv(r['p'])]
rows=[erow("Conversion (pp)","Conversion",2,"%"),erow("Orders / user","Orders / user",4),
      erow("AOV","Gross AOV",2),erow("Variable CM / user","Pre-store CM / user",2),
      erow("Allocated CM / user","Full CM / user",2),erow("Allocated CM / order","Full CM / order",2),
      erow("2+ orders (pp)","2+ orders / assigned",2,"%")]
grid(267,["Metric","Control","Free","Change","95% CI on change","p"],rows,
     [125,65,63,65,139,59],24,8.95,{3})
para(X,476,"Money in INR. Changes in rates are percentage points. Ratios use totals by arm, with uncertainty calculated across users. Tests are two-sided and unadjusted for multiple comparisons.",F,8.7,12.4,GRAY,lines=3)
note(518,91,"Which margin belongs in the fee decision?",
     "Both groups used the same open stores. The waiver cut contribution before fixed costs by ₹12.73 per user. Allocated contribution fell by ₹19.43 per user because the extra orders also absorbed more of the shared bill. Allocation alone cannot tell us what a rollout would cost.")
section(638,"Did the randomization hold?")
para(X,658,"All 42,000 customers had one assignment on 28 September. No delivered night fee contradicted its arm. Baseline frequency was 3.414 versus 3.408 orders. All absolute standardized differences for city, tenure, previous orders and spend were below 0.026.",F,9.65,14,GRAY,lines=4)
para(X,722,"Free users were 2.95 days newer on average (p = 0.009). Adjusting for tenure, city, previous orders and spend leaves the pre-store effect at −₹12.73, with a 95% interval from −₹14.34 to −₹11.12. Shared riders and capacity could still cause spillovers.",F,9.65,14,GRAY,lines=4)
finish(4,"Normal 95% intervals at customer level. Ratio metrics use the delta method. Full CM inference holds allocations fixed.")

# 5 / habit and forecast
head(5,"Growth and demand","The early lift faded","Additional night deliveries per 1,000 assigned customers. Each row compares the two arms for one launch week. The horizontal lines show customer-level 95% confidence intervals.")
x0=X+100
scale=7.6
for tick in [-5,0,10,20,30]:
    xx=x0+tick*scale
    box(xx,157,1,168,TEAL if tick==0 else MUT)
    label(xx-5,149,str(tick),8,GRAY)
label(R,150,"Lift per 1,000",8,GRAY,True,True)
for i in range(8):
    z=e["Week "+str(i+1)]
    y=168+i*20.5
    label(X,y+3,f"W{i+1}",9,NAVY,True)
    xx=lambda name:x0+z[name]*1000*scale
    clr=TEAL if z['low']>0 else GRAY
    box(xx("low"),y-1,xx("high")-xx("low"),2,clr)
    box(xx("difference")-4,y-4,8,8,clr,4)
    label(R,y+3,f"{z['difference']*1000:+.2f}",9.4,clr,True,True)
note(344,83,"Repeat use rose, but the weekly gap narrowed.",
     "The first two weeks averaged 25.2 extra orders per 1,000 users per week. The last two averaged 3.0. The paired change was −22.2 per 1,000 (95% CI −27.9 to −16.5, p < 0.001). Two or more night orders rose by 1.34 percentage points across all assigned users.")
section(456,"Did the habit spill into daytime?")
para(X,476,"Night buyers averaged 3.439 daytime orders after launch against 3.437 for other users. They already ordered more before launch. The difference in changes was −0.053 orders per user (95% CI −0.114 to +0.008). This is an association because buyers selected themselves.",F,9.6,14,GRAY,lines=4)
para(X,536,"Using only early adopters to predict later daytime demand gives a similar result. The randomized waiver itself changed daytime orders by +0.033 per user (95% CI −0.026 to +0.091). Neither comparison establishes that keeping stores open builds a daytime habit.",F,9.6,14,GRAY,lines=4)
section(604,"Four weeks after the last observation")
grid(617,["Week beginning","23 Nov","30 Nov","7 Dec","14 Dec","Total"],
     [["Orders"]+[f"{fc['orders']:,}"]*4+[f"{fc['total']:,}"]],[130,76,76,76,76,83],24,9.6,{0})
para(X,685,"The last-week baseline missed by 55 orders on average over four rolling tests (1.54% weighted absolute percentage error). A three-week mean missed by 57 and an expanding mean by 150. Training on weeks 1–4 and predicting 5–8 at once also favored the last week.",F,9.5,13.8,GRAY,lines=4)
para(X,744,"A stress range of 3,439–3,637 orders per week uses the largest backtest miss. Only eight weeks are available. The projection assumes the fee mix and footprint stay unchanged.",F,9.5,13.8,GRAY,lines=3)
finish(5,"Study weeks 9–16 are launch weeks 1–8. Forecast origin 22 November 2026. Stress range is not a 95% interval.")

# 6 / quality
head(6,"Data quality","From 340,249 rows to 316,981 deliveries","The pipeline separates events from orders. It aligns clocks and geography before resolving repeated IDs, then assigns each refund to the original delivery.")
grid(141,["Stage","Affected","Remaining","Treatment"],[
 ["Raw order events","—","340,249","Order, cancellation or credit"],
 ["Normalize city","102,359","340,249","Use the store master"],
 ["Convert UTC to IST","102,224","340,249","Localize Z timestamps only"],
 ["Extra copies of IDs","3,702","336,547","Check equivalence, keep one"],
 ["Test events","900","335,647","Remove 870 deliveries and 30 cancels"],
 ["Cancellations","8,661","326,986","Keep outside fulfilled metrics"],
 ["Refund events","10,005","316,981","Attach signed credit exactly once"]],
 [129,72,84,233],24,8.8,{6})
section(364,"Checks that change the answer")
for i,(t,b) in enumerate([
 ("The duplicate rows are not all identical.",
  "Only 1,133 extra rows were exact copies. The other 2,569 differed in clock representation, city spelling or both. Zero conflicts remained after standardization. The SQL stops on a conflict."),
 ("Midnight changes the population.",
  "The 238,025 app rows already used local time. Legacy rows need +05:30. On retained deliveries, reading every clock as local would add 6,715 false night orders and miss 8,769 true ones. It would also place 1,229 deliveries in the wrong week."),
 ("Credits often belong to another hour.",
  "All 10,005 credits matched the original customer and store. Posting time would move 4,303 across the night boundary. Keep 36 posted after the last delivery date. In 275 cases the credit exceeded discounted GMV. Capping those 30 night cases improves CM by just ₹231.34 in total."),
 ("Reference tables reconcile.",
  "The file has 42,000 customers, 42,000 assignments, 28 stores, 240 riders and 24 hourly tariffs. Customer and rider city conflicts were zero. All 896 scheduled store-nights had orders. No pre-launch night deliveries appeared.")]):
    y=[389,460,543,639][i]
    label(X,y,t,10.4,NAVY,1)
    para(X,y+16,b,F,9.5,13.4,GRAY,lines=5)
note(710,68,"Limit of the source",
 "The v1 ZIP has six CSVs and one cost JSON. Items, promo terms and the official question sheet are absent. Promo analysis uses the discount and code on the order.",PALE)
finish(6,"Counts for time and city corrections overlap. Duplicate, test, cancellation and credit rows are removed sequentially.")

# 7–8 / clickable answers
texts=[
 "Night accounted for 29,343 of 173,726 launch deliveries (16.89%). Gross merchandise value was ₹1,39,40,154.26 and AOV was ₹475.08.",
 "Night earned ₹45.87 before the store bill and lost ₹24.36 after it. Other hours earned ₹94.88 per delivery in the same eight weeks. Total night loss was ₹7,14,893.05.",
 "All four lost money per night delivery. Bengaluru lost ₹4.69, Mumbai ₹12.34, Gurugram ₹53.49 and Hyderabad ₹54.67.",
 "A store needs 50.14 orders per night at the present mix, against 32.75 observed. That is 53.1% more volume. With whole orders, 51 would exceed the threshold.",
 "Only 101 of 896 store-nights covered costs (11.27%). No store covered its full eight-week night bill. Bengaluru accounted for 75 of the 101 profitable store-nights.",
 "The four hours starting at midnight had 12,281, 8,796, 5,303 and 2,963 deliveries respectively. All four lost money after allocation. The first two supplied 71.8% of night volume.",
 "Of 8,968 customers who ordered at night, 7,687 ordered twice or more during the eight weeks (85.72%). This conditions on buying, so it cannot measure the waiver’s causal effect.",
 "At night 80.31% met a 15-minute promise, but only 28.35% arrived within ten minutes. During other launch hours 66.58% met their ten-minute promise.",
 "The 1,357 credited deliveries reduced night merchandise value by ₹3,78,998.28. Discounts on 5,317 orders removed a further ₹3,18,078.94. Together they reduced recognized revenue by ₹1,53,356.99.",
 "Free versus paid raised conversion from 21.18% to 21.53% and frequency from 0.650 to 0.747. AOV rose ₹0.99. Variable CM per user fell ₹12.73. Only frequency and CM changes were clear at 5%.",
 "The gap fell from 0.0252 additional orders per user per week in weeks 1–2 to 0.0030 in weeks 7–8. The change was significant. The final two-week gap was inconclusive.",
 "Night buyers made 3.439 daytime orders after launch versus 3.437 for other users. Their daytime ordering changed by −0.015 versus +0.038. There is little evidence of a daytime gain."]
for pg,offset,ttl in [(7,0,"Demand, costs and coverage"),(8,6,"Customers, service and the waiver")]:
    head(pg,"Answer table   /   "+("01–06" if pg==7 else "07–12"),ttl,
         "These questions were derived from the brief. The v1 archive does not list the organizer’s 12 questions. Each SQL link opens the exact query for that answer.")
    for ix in range(6):
        j=ix+offset
        item=qa[j]
        y=145+ix*97
        line(X,y,F)
        label(X,y+22,item["id"],10,TEAL,1)
        label(X+39,y+22,item["question"],10.25,NAVY,1,maxw=F-88)
        link(R,y+22,"SQL ↗",base+"sql/04_answers.sql#L"+str(item["line"]),8.7,True)
        para(X+39,y+42,texts[j],F-44,9.55,13.9,GRAY,lines=4)
    box(X,738,F,37,PALE,8)
    link(X+14,761,"Full answer table with executable SQL",base+"results/answers.csv",9)
    link(R-14,761,"All 12 views",base+"sql/04_answers.sql",9,True)
    finish(pg,"Unless specified otherwise, answers use delivered orders in the eight launch weeks. Gross AOV precedes discounts.")

# 9 / checks and judgment
head(9,"Verification and AI use","How to check the result","The calculation can be reproduced from the seven v1 files. An independent row-by-row calculation and DuckDB both give 29,343 night deliveries and a loss of ₹714,893.05.")
section(156,"Reconstruct one refunded delivery")
worked=table(db,"""select gmv,discount,refund,delivery_fee,revenue,rider_cost,packaging,store_cost,cm
      from fact where order_id='O0168340'""")[0]
assert abs(worked["cm"]+46.31597)<.0001
grid(173,["SMUM01  /  O0168340","Calculation","INR"],[
 ["Net merchandise","412.34 − 61.85 − 136.07","214.42"],
 ["Revenue","22% × 214.42 + 25","72.17"],
 ["Rider and packaging","58 + 7","65.00"],
 ["Store charge","2,300 / 43 deliveries","53.49"],
 ["Contribution","72.17 − 65.00 − 53.49","−46.32"]],[175,232,110],24,9.2,{4})
para(X,335,"The order was delivered once. Its credit reduces merchandise value without triggering a second delivery fee, rider bill or packaging charge. The pipeline rounds only for presentation.",F,9.5,14,GRAY,lines=3)
section(391,"AI assistance and review")
for yy,title,body in [
 (417,"What AI did","AI drafted and implemented the SQL, experiment code, dashboard, tests, report and explanatory text. The calculations use the supplied cost definitions. The chat reads filtered aggregates through a limited set of rules."),
 (500,"A concrete error and correction","The first AI-generated DuckDB query grouped a store-night total with an ungrouped fixed cost. DuckDB rejected the query. The corrected query groups by store, city, date and cost. Tests now require the entire ₹20,60,800 bill to reconcile."),
 (584,"What the checks establish","The data pipeline tests duplicate equivalence, refund linkage, join coverage and the final ledger. App tests check KPIs and drill-downs. The separate weekly forecast check uses only earlier weeks. These checks cannot establish a causal effect of opening stores.")]:
    label(X,yy,title,10.6,NAVY,1)
    para(X,yy+16,body,F,9.6,13.8,GRAY,lines=4)
note(664,84,"Source and scope",
     "The brief’s release link returned 404 during the build. The analysis uses a content-pinned public copy of the raw v1 ZIP with matching size, schemas, sample rows and record counts. No external solution code or answer key is used.",PALE)
link(X,773,"Input checks",base+"prepare.py",8.8)
link(X+130,773,"Ledger SQL",base+"sql/01_fact.sql",8.8)
link(X+253,773,"Experiment code",base+"inference.py",8.8)
link(R,773,"Build checks",repo+"/actions",8.8,True)
finish(9,"Reproduction instructions and source location appear in the repository. All results refer to the v1 snapshot.")
c.save()

# Render and check the complete pack before publishing.
import fitz
doc=fitz.open(out)
assert len(doc)==9
for i,p in enumerate(doc):
    s=p.get_text()
    assert '�' not in s and 'ZIPPTO' in s
    xs=[l for l in p.get_links() if l.get('uri')]
    if i in (6,7): assert len(xs)==8
    print("Verified page",i+1,len(s),len(xs))
    if os.getenv("REVIEW_PDF")=="1":
        data=p.get_pixmap(matrix=fitz.Matrix(.78,.78),alpha=False).tobytes("jpeg",jpg_quality=67)
        print("SHEET"+str(i+1)+" "+base64.b64encode(data).decode("ascii"))
print("Validated",out,out.stat().st_size)

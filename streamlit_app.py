"""Streamlit UI for both Community Cloud and the in-browser Streamlit runtime."""
from base64 import b64decode
from collections import Counter
from csv import writer
from datetime import date,timedelta
from html import escape
from io import StringIO
from pathlib import Path
import gzip
import json
import re
import struct
import sys
import streamlit as st

REPO = "https://github.com/Vagesh123/zippto-night-owl"
RAW = "https://raw.githubusercontent.com/Vagesh123/zippto-night-owl/main/"
st.set_page_config(page_title="Night Owl | Zippto",page_icon="🌙",layout="wide")

@st.cache_resource
def load_data():
    if sys.platform == "emscripten":
        # Stlite runs inside a dedicated browser worker. No API keys or remote SQL.
        from js import XMLHttpRequest
        req=XMLHttpRequest.new()
        req.open("GET", RAW+"results/dashboard.b64",False)
        req.send()
        if req.status!=200:
            raise RuntimeError(f"Data request failed ({req.status}). Please reload.")
        payload=str(req.responseText)
    else:
        payload=(Path(__file__).parent/"results/dashboard.b64").read_bytes()
    data=json.loads(gzip.decompress(b64decode(payload)))
    for r in data["rows"]:
        r[-1]=struct.unpack("<"+str(r[5])+"H",b64decode(r[-1]))
    return data

def html(s):
    st.markdown(s,unsafe_allow_html=True)

def totals(rows):
    if not rows:
        return None
    buyers=Counter()
    for r in rows:
        buyers.update(r[-1])
    n,g,b,rf,fee,rev,rider,pack,fx,cm,ot,ref,mins,ten=[sum(x[i] for x in rows) for i in range(5,19)]
    return dict(orders=n,gmv=g,aov=g/n,margin=cm/n,total=cm,repeat=100*sum(v>=2 for v in buyers.values())/len(buyers),
                buyers=len(buyers),ontime=100*ot/n,minutes=mins/n,refunds=int(ref),credits=rf,
                discounts=b,fees=fee,revenue=rev,rider=rider,pack=pack,fixed=fx,ten=100*ten/n,
                net=g-rf,refund_rate=100*rf/g,variable=(cm+fx)/n)

def money(x):
    return ("−" if x<0 else "")+"₹"+format(abs(x),",.2f")

def short(x):
    if abs(x)>=10000000: return f"₹{x/10000000:.2f} cr"
    if abs(x)>=100000: return f"₹{x/100000:.2f} L"
    return money(x)

def showval(key,v):
    if key in ("orders","buyers","refunds"): return f"{v:,}"
    if key in ("repeat","ontime","ten","refund_rate"): return f"{v:.2f}%"
    if key=="minutes": return f"{v:.1f} min"
    return money(v)

def split(rows,index):
    groups={}
    for r in rows: groups.setdefault(r[index],[]).append(r)
    return [(k,totals(v)) for k,v in sorted(groups.items())]

def cards(items):
    content="".join(f'<div class="k"><div class="kl">{escape(t)}</div><div class="kv" style="color:{clr}">{escape(str(v))}</div><div class="ks">{escape(sub)}</div></div>' for t,v,sub,clr in items)
    html('<div class="grid">'+content+'</div>')

def bars(label,entries,fmt,neutral=False):
    mx=max([abs(x[1]) for x in entries]+[.00001])
    h=f'<div class="panel"><div class="cl">{escape(label)}</div>'
    for name,v in entries:
        color=("#4362be" if neutral else ("#c54d43" if v<0 else "#008678"))
        h+=f'<div class="br"><span>{escape(str(name))}</span><div class="track"><div style="height:100%;background:{color};border-radius:4px;width:{abs(v)*100/mx:.2f}%"></div></div><b style="color:{color}">{escape(fmt(v))}</b></div>'
    html(h+'</div>')

def tabular(headers,rows):
    h='<div class="wrap"><table class="ledger"><thead><tr>'
    h+=''.join('<th>'+escape(str(x))+'</th>' for x in headers)+'</tr></thead><tbody>'
    for row in rows:
        h+='<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>'
    html(h+'</tbody></table></div>')

def select(data,city,band,weeks,arm,store):
    return [r for r in data if (city=="All cities" or r[0]==city) and
            (band=="All hours" or (band=="Day" and r[3]!="00-04") or r[3]==band) and r[2] in weeks and
            (arm=="Both groups" or r[4]==arm) and (store=="All stores" or r[1]==store)]

def pformat(p):
    return "<0.001" if p<0.001 else f"{p:.3f}"

INK="#102542"
RED="#bb453c"
TEAL="#007769"
html("""<style>
[data-testid="stAppViewContainer"],.stApp{background:#f5f7fb}
.block-container{max-width:1260px;padding:3.7rem 2.4rem 3rem}
.hero{background:linear-gradient(112deg,#101e3c,#193865);border-radius:18px;padding:22px 28px;
 color:#fff;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:0 0 4px}
.hero .brand{font:700 11px/1.4 sans-serif;letter-spacing:2px;color:#82e8d1}
.hero .title{font:700 30px/1.2 sans-serif;letter-spacing:-.8px;margin:7px 0}
.hero .desc{font-size:13px;color:#d4deef}.hero .value{font-size:28px;font-weight:700;color:#ffe1a8}
.hero .ref{font-size:12px;text-align:right;color:#bfcee5}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(149px,1fr));gap:10px;margin:6px 0 10px}
.panel,.k,.wrap{border:1px solid #dde4ee;background:#fff;border-radius:13px}
.k{padding:15px 14px 13px}.kl,.cl{font-size:13px;font-weight:650;color:#354b6b}
.kv{font-size:clamp(19px,1.75vw,26px);font-weight:720;letter-spacing:-.6px;margin:4px 0;font-variant-numeric:tabular-nums}
.ks{font-size:12px;color:#52677f;line-height:1.4}
.panel{padding:16px 18px 12px}.cl{margin-bottom:12px;color:#102542;font-size:15px}
.br{display:grid;grid-template-columns:85px 1fr 86px;align-items:center;gap:8px;margin:11px 0;font-size:13px;color:#233652}
.br b{text-align:right;font-weight:650;font-variant-numeric:tabular-nums}.track{height:10px;border-radius:4px;background:#eff3f9}
.wrap{overflow:auto;max-height:420px;margin-bottom:6px}
table.ledger{width:100%;font-variant-numeric:tabular-nums;border-collapse:collapse}
table.ledger th,table.ledger td{color:#19304c;font-size:13px;padding:10px 12px;text-align:right;white-space:nowrap;border:0;border-bottom:1px solid #edf1f6}
table.ledger th{background:#eaf0f8;position:sticky;top:0}table.ledger tr:hover{background:#f2f9fa}
table.ledger td:first-child,table.ledger th:first-child{text-align:left;font-weight:600}
@media(max-width:650px){.block-container{padding:3.2rem .9rem 2rem}.hero{padding:18px}.hero .title{font-size:24px}.hero .ref{text-align:left}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.br{grid-template-columns:73px 1fr 72px;font-size:12px}.k{padding:12px}}
</style>""")
data=load_data()
rows=data["rows"]
launch=date.fromisoformat(data["launch"])
start=date.fromisoformat(data["start"])
markets=sorted(set(x[0] for x in rows))
night=totals([r for r in rows if r[3]=='00-04'])
html(f'<div class="hero"><div><div class="brand">◐ &nbsp; ZIPPTO &nbsp; / &nbsp; NIGHT OWL</div><div class="title">Delivery after midnight</div><div class="desc">Four cities · 28 stores · 3 Aug – 22 Nov 2026 · IST</div></div><div class="ref">All nights · 8 weeks<div class="value">{money(night["margin"])}</div>contribution per order</div></div>')
page=st.radio("View",["Explore","Fee experiment","Break-even","Forecast","Ask the data","Evidence"],horizontal=True,label_visibility="collapsed")
band_names={"00-04":"Night · 00–04","Day":"Day · 04–24","All hours":"All hours","04-06":"04–06","06-12":"06–12","12-18":"12–18","18-22":"18–22","22-24":"22–24"}
groups={"Both groups":"Both groups","control":"Control","free_delivery":"Free delivery"}
periods={"Launch · W9–16":list(range(9,17)),"All 16 weeks":list(range(1,17)),"Before · W1–8":list(range(1,9))}
for i in range(1,17):
    periods[f"W{i} · {(start+timedelta(weeks=i-1)):%d %b}"]=[i]
if page in ["Explore","Ask the data"]:
    c=st.columns([1.1,1.15,1.25,1.15,1])
    city=c[0].selectbox("City",["All cities"]+markets)
    band=c[1].selectbox("Hour band · IST",list(band_names),format_func=band_names.get)
    period=c[2].selectbox("Study week",list(periods))
    arm=c[3].selectbox("Assignment",list(groups),format_func=groups.get)
    stores=sorted({r[1] for r in rows if (city=="All cities" or r[0]==city) and (band!="00-04" or r[3]==band)})
    store=c[4].selectbox("Store",["All stores"]+stores)
    filtered=select(rows,city,band,periods[period],arm,store)
    m=totals(filtered)
if page=="Explore":
    if not m:
        st.info("No deliveries match this selection. Night service began in week 9. The file has no 04–06 deliveries.")
    else:
        cards([("Orders",f"{m['orders']:,}",f"{m['buyers']:,} buyers",INK),
               ("GMV",short(m["gmv"]),"Gross order value",INK),
               ("AOV",money(m["aov"]),"GMV per delivery",INK),
               ("CM / order",money(m["margin"]),"After store costs",RED if m["margin"]<0 else TEAL),
               ("Repeat rate",showval("repeat",m["repeat"]),"Buyers with 2+ orders",INK),
               ("On time",showval("ontime",m["ontime"]),"Against each promise",INK)])
        st.caption(f"Selected contribution {money(m['total'])}  ·  GMV {money(m['gmv'])}  ·  {m['ten']:.1f}% within 10 minutes  ·  {m['refunds']:,} refunds")
        st.caption(f"Net GMV {money(m['net'])}   ·   Refunded value {m['refund_rate']:.2f}% of GMV   ·   CM before refund adjustment {money(m['margin']+.22*m['credits']/m['orders'])} per order")
        a,b=st.columns(2)
        by_week=split(filtered,2)
        with a:
            bars("Delivered orders by study week",[(f"W{k} · {(start+timedelta(weeks=k-1)):%d %b}",v["orders"]) for k,v in by_week],lambda v:f"{v:,}",True)
        with b:
            idx=0 if city=="All cities" and store=="All stores" else 1
            bars("CM per order by "+("city" if idx==0 else "store"),sorted([(k,v["margin"]) for k,v in split(filtered,idx)],key=lambda a:-a[1]),money)
            st.caption("Bars show magnitude. Signed values show gain or loss.")
            st.markdown(f"**{money(m['variable'])}** per delivery before store cost, less **{money(m['fixed']/m['orders'])}** in allocated overhead.")
            if band=="00-04":
                st.caption("Night promises are 15 minutes. Compare the 10-minute rate before concluding that nights are faster.")
        st.subheader("Inspect the numbers")
        dimension=st.selectbox("Break down by",["Store","City","Week","Hour band","Assignment"])
        detail=split(filtered,{"Store":1,"City":0,"Week":2,"Hour band":3,"Assignment":4}[dimension])
        fields=["orders","gmv","aov","margin","total","repeat","ontime","refunds"]
        hdr=[dimension,"Orders","GMV","AOV","CM / order","Total CM","Repeat","On time","Refunds"]
        tabular(hdr,[[k]+[showval(j,v[j]) for j in fields] for k,v in detail])
        buf=StringIO()
        w=writer(buf)
        w.writerow(hdr)
        for k,v in detail: w.writerow([k]+[round(v[j],6) for j in fields])
        if sys.platform=="emscripten":
            with st.expander("Copy this breakdown as CSV"):
                st.code(buf.getvalue(),language=None)
        else:
            st.download_button("Export this breakdown",buf.getvalue(),"night_owl.csv","text/csv")
        with st.expander("See every step from basket to contribution"):
            values=[("Gross merchandise",m["gmv"]),("Discounts",-m["discounts"]),("Refund credits",-m["credits"]),
                    ("22% of net goods",m["revenue"]-m["fees"]),("Delivery fees",m["fees"]),("Net revenue",m["revenue"]),
                    ("Rider",-m["rider"]),("Packaging",-m["pack"]),("Store cost",-m["fixed"]),("Contribution",m["total"])]
            tabular(["Component","Total","Per delivery"],[[name,money(v),money(v/m["orders"])] for name,v in values])
            st.caption("Costs are allocated across each whole store-night before filtering. Repeat counts distinct buyers with at least two deliveries within the selection.")
elif page=="Fee experiment":
    st.subheader("More orders, less contribution")
    st.write("All 42,000 assigned customers count, including non-buyers. The experiment compares the night fee at ₹25 with a waiver. Both groups could order at night.")
    e={r["metric"]:r for r in data["experiment"]}
    def effect(key):
        x=e[key]
        digits=4 if key in ("Orders / user","Early","Late","Late minus early","Day orders / user") else 2
        num=lambda v:f"{v:.{digits}f}"
        return [key,num(x["control"]),num(x["free"]),num(x["difference"]),num(x["low"])+" to "+num(x["high"]),pformat(x["p"])]
    tabular(["Metric","Control","Free","Free − control","95% CI","p"],[effect(j) for j in ("Conversion (pp)","Orders / user","AOV","Variable CM / user","Allocated CM / user","Allocated CM / order","2+ orders (pp)","Day orders / user")])
    st.caption("Rupees for money. Conversion and repeat are percentages with differences in percentage points. User-level, two-sided tests. Allocated CM depends on the shared store bill.")
    a,b=st.columns(2)
    with a:
        bars("Extra orders per 1,000 assigned users",[(f"Week {i}",1000*e["Week "+str(i)]["difference"]) for i in range(1,9)],lambda x:f"{x:+.2f}")
    with b:
        st.markdown("#### The lift faded")
        st.write("The gap fell from 25.2 extra orders per 1,000 users per week in weeks 1–2 to 3.0 in weeks 7–8. The change is significant even when the same customer appears in both windows.")
        st.write("The fee decision costs ₹12.73 per assigned customer before fixed costs. Charging more orders a share of the existing bill makes the accounting gap larger.")
        st.caption(f"20,902 control · 21,098 free · 50/50 split test p = {data['srm']:.3f}. Tenure differed by 2.95 days. Adjusting for pre-launch characteristics gave −₹12.73.")
    with st.expander("Check the paired time contrast"):
        tabular(["Window","Control","Free","Difference","95% CI","p"],[effect(k) for k in ("Early","Late","Late minus early")])
        st.caption("Per user per week. The contrast subtracts each customer's first-two-week mean from their last-two-week mean, then compares arms.")
elif page=="Break-even":
    st.subheader("How much volume would cover the night shift?")
    st.caption("All eight launch weeks and both arms. A scenario calculator with the selected city's average basket and cost mix.")
    c1,c2,c3=st.columns(3)
    city=c1.selectbox("Market",["All cities"]+markets)
    growth=c2.slider("Demand change (%)",-50,150,0,5)
    fixed=c3.slider("Cost per store-night (₹)",1000,3500,2300,50)
    sub=select(rows,city,"00-04",range(9,17),"Both groups","All stores")
    met=totals(sub)
    slots=56*len({r[1] for r in sub})
    each=met["orders"]/slots*(1+growth/100)
    need=fixed/met["variable"]
    gain=each*met["variable"]-fixed
    cards([("Orders / store-night",f"{each:.1f}","Modelled demand",INK),("Break-even",f"{need:.1f}","Orders per store-night",INK),("CM / store-night",money(gain),"Scenario",TEAL if gain>=0 else RED),("Eight-week CM",short(gain*slots),f"{slots:,} store-nights",TEAL if gain>=0 else RED)])
    st.write(f"At {money(met['variable'])} before fixed charges, this scenario needs {max(0,need-each):.1f} more orders per store-night to cover costs." if gain<0 else "The scenario covers the store bill. Test rider capacity and service times before increasing coverage.")
    st.subheader("What if a shift closes?")
    st.caption("Closing saves the avoidable share of the shift bill but loses its variable contribution. Assume all orders disappear, with no spillover. This is a sensitivity test.")
    avoid=st.slider("Share of the shift cost that can be saved (%)",0,100,50,5)
    saved=slots*fixed*avoid/100
    lost=each*slots*met["variable"]
    cards([("Avoided cost",short(saved),"Over eight weeks",TEAL),("Lost contribution",short(lost),"Before fixed charges",RED),
           ("Change from closing",short(saved-lost),"Positive favors closure",TEAL if saved>lost else RED),
           ("Savings needed",f"{100*lost/(slots*fixed):.1f}%","Of shift costs to break even",INK)])
    st.caption("At more than 100%, even saving the entire shift bill would fail to cover lost contribution.")
    tabular(["Store","Observed / night","Required","Scenario CM / night"],[[s,f"{v['orders']/56:.1f}",f"{fixed/v['variable']:.1f}",money(v['variable']*v['orders']/56*(1+growth/100)-fixed)] for s,v in split(sub,1)])
    st.caption("A constant-mix calculation. Changing price, store count or rider capacity could also change demand, travel time and refunds.")
elif page=="Forecast":
    f=data["forecast"]
    st.subheader("Four weeks of night demand")
    st.write(f"At the end of the dataset, the lowest rolling error came from carrying the last week forward. This gives **{f['total']:,} orders** over the following four weeks if the experiment mix and footprint stay unchanged.")
    a,b=st.columns(2)
    with a: bars("Actual night deliveries",[(f"Week {i+1}",v) for i,v in enumerate(f["actual"])],lambda v:f"{v:,}",True)
    with b:
        tabular(["Week of","Orders","Stress range"],[[w,f"{f['orders']:,}",f"{f['low']:,} – {f['high']:,}"] for w in f["weeks"]])
        st.caption("Range uses the largest absolute one-week validation error. It is a planning scenario, not a confidence interval.")
        tabular(["Model","MAE","WAPE"],[[r["model"],f"{r['mae']:.1f}",f"{r['wape']:.2%}"] for r in f["validation"]])
        st.caption("Four rolling one-week predictions for launch weeks 5–8. Eight data points cannot identify holidays or long-run seasonality.")
elif page=="Ask the data":
    st.subheader("Ask a question about deliveries")
    st.caption("A local, rule-based chat. Ask for one metric with a city, study week or group. The filters above apply unless you name a different value. Type Q1 to Q12 for the full-study answers. No personal details or external AI service.")
    def respond(q):
        term=q.lower().strip()
        term=re.sub(r"\b(bangalore|blr)\b","bengaluru",term)
        term=re.sub(r"\bgurgaon\b","gurugram",term)
        term=re.sub(r"\bbombay\b","mumbai",term)
        term=re.sub(r"\bhyd\b","hyderabad",term)
        term=re.sub(r"\bday\b","daytime",term.replace("day time","daytime"))
        term=term.replace("day time","daytime").replace("at day","daytime").replace("during the day","daytime")
        term=term.replace("on-time","on time").replace("free_delivery","free delivery")
        if re.fullmatch(r"q\s*0?([1-9]|1[0-2])\??",term):
            number=int(re.search(r"\d+",term).group())
            item=data["questions"][number-1]
            return "Full study · "+item["question"]+"\n\n"+item["answer"]
        allowed=set("net what which show tell give find how many much do did we sell get me have is are was were our my the a an i for of per in from at all group and to only this please on as during by overall with total contribution profit cm margin aov gmv repeat rate unique buyers buyer refunds refund customers customer average order orders value delivered delivery deliveries on time percentage percent free control night daytime hours week w bengaluru mumbai hyderabad gurugram".split())
        unknown=set(re.findall(r"[a-z]+",term))-allowed
        if unknown or re.search(r"\d",re.sub(r"\b(?:week|w)\s*\d+","",term)) or ("night" in term and "daytime" in term):
            return "I cannot apply that request reliably. Choose a listed city, one study week and one metric, or enter Q1 to Q12 for a full-study answer."
        key=None
        for word,name in [("net gmv","net"),("refund rate","refund_rate"),("margin per order","margin"),("total margin","total"),("total contribution","total"),("profit","total"),("margin","margin"),("cm","margin"),("gmv","gmv"),("aov","aov"),("average order value","aov"),("repeat","repeat"),("on time","ontime"),("on-time","ontime"),("refund","refunds"),("buyer","buyers"),("customer","buyers"),("deliveries","orders"),("order","orders")]:
            if word in term:
                key=name
                break
        if key is None or re.search(r"\b(why|predict|forecast|caused|next|yesterday|tomorrow|item|product|best|worst|highest|lowest|median|top|least|most|versus|vs|compare|increase|decrease|between|average delivery)\b",term):
            return "Try one of orders, GMV, AOV, margin per order, total margin, repeat rate, buyers, refunds or on-time rate. The forecast and experiment have separate views."
        all_c=[v for v in markets if v.lower() in term]
        wk=re.findall(r"\b(?:week|w)\s*(\d+)",term)
        if len(wk)>1 or len(all_c)>1 or ("control" in term and "free" in term):
            return "Use one week, city and group at a time, or compare rows in Explore."
        if wk and int(wk[0]) not in range(1,17): return "Choose study weeks 1 to 16."
        loc=all_c[0] if all_c else city
        g="control" if "control" in term else ("free_delivery" if "free" in term else arm)
        hours="00-04" if "night" in term else ("All hours" if "all hours" in term or "daytime" in term else band)
        ts=[int(wk[0])] if wk else periods[period]
        use_store=store if not all_c or loc==city else "All stores"
        sample=select(rows,loc,hours,ts,g,use_store)
        if "daytime" in term:
            sample=[r for r in sample if r[3]!="00-04"]
            hours="Daytime"
        info=totals(sample)
        scope=f"{loc} · {use_store} · {hours} · W{ts[0]}–{ts[-1]} · {groups[g]}"
        if not info: return "No matching deliveries. "+scope
        label={"net":"Net GMV","refund_rate":"Refunded GMV share","margin":"CM per order","total":"Total CM","ontime":"On time","repeat":"Repeat rate"}.get(key,key.upper())
        return f"{label} = {showval(key,info[key])}  |  {info['orders']:,} deliveries\n\n{scope}"
    if 'dialog' not in st.session_state: st.session_state.dialog=[]
    samples=["Margin per order in Mumbai at night","Repeat rate in Bengaluru","Orders in week 16 for control"]
    cols=st.columns(3)
    q=None
    for i,s in enumerate(samples):
        if cols[i].button(s): q=s
    if st.button("Clear chat"): st.session_state.dialog=[]
    prompt=st.chat_input("Ask for a metric or use an example")
    if prompt or q:
        request=(prompt or q)[:240]
        st.session_state.dialog=(st.session_state.dialog+[(request,respond(request))])[-8:]
    for ask,reply in st.session_state.dialog:
        with st.chat_message("user"): st.text(ask)
        with st.chat_message("assistant"): st.write(reply)
else:
    st.subheader("From order log to decision")
    st.write("340,249 source rows → 336,547 event IDs → 335,647 non-test events → 316,981 deliveries. The other events are 8,661 cancellations and 10,005 credits linked back to their deliveries.")
    st.write("Legacy timestamps ending in Z move forward 5 hours 30 minutes. After standardization, repeated IDs agree on economic fields and time. Refunds follow the original transaction, including 4,303 that cross the night boundary.")
    st.caption("Official v1.1 questions · Full sample, independent of Explore filters. Each SQL result is cross-checked in pandas. CM includes linked credits. The before_refunds column applies the sheet before these credits.")
    st.markdown("[Answer table with SQL]("+REPO+"/blob/main/results/answers.csv) · [Cleaning checks]("+REPO+"/blob/main/results/audit.csv) · [Original questions]("+REPO+"/blob/main/questions.md)")
    for q in data["questions"]:
        with st.expander(q["id"]+"   "+q["question"]):
            st.write(q["answer"])
            st.code(q["query"],language="sql")
    st.markdown("[Open SQL]("+REPO+"/tree/main/sql) · [Download results]("+REPO+"/tree/main/results)")
st.divider()
st.caption("ZIPPTO    /    NIGHT OWL     ·     All times in IST. CM means contribution margin after the costs provided. Amounts are in INR.")
st.markdown("[Source and methods]("+REPO+") · [CFO memo and report]("+REPO+"/blob/main/results/Night-Owl.pdf)")

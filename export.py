"""Publish compact, deterministic data for the Streamlit app and the report."""
import base64
import csv
import gzip
import json
import re
import struct
from datetime import timedelta
from pathlib import Path
from run import build
from inference import experiment, forecast
from validation import checks, verify_answers

OUT = Path("results")
OUT.mkdir(exist_ok=True)

def save(name, rows):
    with (OUT/(name+".csv")).open("w",encoding="utf-8",newline="") as f:
        w = csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

def table(c,sql):
    q = c.execute(sql)
    names = [d[0] for d in q.description]
    return [dict(zip(names,r)) for r in q.fetchall()]

def fmt(v):
    if isinstance(v,str): return v
    if isinstance(v,int): return f"{v:,}"
    return f"{float(v):,.4f}".rstrip("0").rstrip(".")

def answers(c):
    src = Path("sql/04_answers.sql").read_text(encoding="utf-8")
    out=[]
    for m in re.finditer(r"-- (Q\d\d) \| (.+)\nCREATE OR REPLACE VIEW (q\d\d) AS\n([^;]+);",src):
        num,title,view,sql=m.groups()
        result = table(c,"select * from "+view)
        val = " | ".join(", ".join(f"{k}={fmt(v)}" for k,v in row.items()) for row in result)
        out.append(dict(id=num,question=title,answer=val,query=sql+";",line=src[:m.start()].count("\n")+1))
    assert len(out)==12
    save("answers",out)
    return out

def aggregate(c):
    # One row per store, study week, tariff band and assignment. Dense buyer codes
    # keep union/repeat counts exact for arbitrary filters. No original user IDs.
    return c.execute("""
        with coded as (
          select *,dense_rank() over(order by md5('night-v1|'||customer_id),customer_id) as buyer
          from fact)
        select city, store_id,wk,band,arm,count(*),sum(gmv),sum(discount),-sum(refund),
          sum(delivery_fee),sum(revenue),sum(rider_cost),sum(packaging),sum(store_cost),
          sum(cm),sum(on_time::int),sum(refunded::int),sum(delivered_minutes),
          sum((delivered_minutes<=10)::int), list(buyer order by buyer)
        from coded group by 1,2,3,4,5 order by 1,2,3,4,5
    """).fetchall()

def publish(c):
    first,last,launch=c.sql("select * from calendar_bounds").fetchone()
    save('audit',checks(c))
    verify_answers(c)
    a=answers(c)
    results,srm=experiment(c)
    f=forecast(c)
    f["weeks"]=[str(last+timedelta(days=1+7*i)) for i in range(4)]
    print("Forecast",f,"SRM",srm)
    print("Effects",[(r["metric"],*[round(r[k],6) for k in ("difference","low","high","p")]) for r in results])
    save("experiment",results)
    save("forecast",[dict(week_start=d,orders=f['orders'],low=f['low'],high=f['high'],method=f['model']) for d in f['weeks']])
    save("backtest",f['validation'])
    save("economics",table(c,"select * from economics order by period,market,hours"))
    save("store_nights",table(c,"""select store_id,city,service_date,count(*) as orders,
          sum(variable_cm) as before_store,sum(store_cost) as overhead,sum(cm) as contribution
          from fact where night group by 1,2,3 order by 1,3"""))
    raw=[]
    for row in aggregate(c):
        ids = row[-1]
        token=base64.b64encode(struct.pack('<'+'H'*len(ids),*ids)).decode('ascii')
        raw.append(list(row[:6])+[round(float(v),7) for v in row[6:-1]]+[token])
    assert len(raw)==3840 and sum(r[5] for r in raw)==316981
    assert abs(sum(r[14] for r in raw if r[3]=='00-04')+714893.0512)<.01
    data=dict(rows=raw,start=str(first),launch=str(launch),end=str(last),questions=a,
              forecast=f,experiment=results,srm=srm)
    encoded=json.dumps(data,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
    (OUT/"dashboard.b64").write_bytes(base64.b64encode(gzip.compress(encoded,mtime=0)))
    return data

if __name__=="__main__":
    publish(build())

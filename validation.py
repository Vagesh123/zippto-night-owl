"""Validate the public report against the fact table and export analyst-facing checks."""
import math

def checks(db):
    # Each assertion is scoped to v1. New data require a fresh report review.
    items=[
      ("Raw rows","select count(*) from raw",340249,"Load events"),
      ("Raw spelling differences","select count(*) from parsed where city<>clean_city",102359,"Use store city after checking reference joins"),
      ("Raw UTC rows","select count(*) from parsed where ends_with(created_at,'Z')",102224,"Convert to Asia/Kolkata"),
      ("Exact duplicate excess","select count(*)-count(distinct raw) from raw",1133,"Resolve normalized event IDs"),
      ("Duplicate excess","select count(*)-count(distinct order_id) from raw",3702,"One row per key after normalization"),
      ("After deduplication","select count(*) from events",336547,"Test flag evaluated on event IDs"),
      ("QA events","select count(*) from events where is_test",900,"Exclude"),
      ("Production events","select count(*) from events where not is_test",335647,"Preserve for reconciliation"),
      ("Cancellations","select count(*) from events where not is_test and status='CANCELLED'",8661,"Exclude from delivery and fee metrics"),
      ("Credits","select count(*) from credits",10005,"Attach by original order ID"),
      ("Credits changing window","select count(*) from fact where refunded and (hour(posted)<4)<>night",4303,"Use origin time"),
      ("Post-period credits","select count(*) from fact where posted::date>(select last_day from calendar_bounds)",36,"Keep observed linked credits"),
      ("Negative net merchandise","select count(*) from fact where net_sales<0",275,"Retain observed amounts"),
      ("Negative night net merchandise","select count(*) from fact where net_sales<0 and night",30,"Show a capped sensitivity"),
      ("Gain under cap INR","select sum(-net_sales)*0.22 from fact where net_sales<0 and night",231.3432,"Sensitivity only"),
      ("Wrong night flags if naive","select count(*) from fact where (hour(wall_clock)<4)<>night",15484,"Use normalized timestamps"),
      ("Wrong study weeks if naive","select count(*) from fact where date_trunc('week',wall_clock)<>date_trunc('week',ist)",1229,"Use IST weeks"),
      ("City conflicts","select count(*) from fact f left join riders r using(rider_id) left join customers c using(customer_id) where f.city is distinct from r.city or f.city is distinct from c.city",0,"Validate against independent masters"),
      ("Fee conflicts","select count(*) from fact where delivery_fee<>case when not night then 15 when arm='control' then 25 else 0 end",0,"Validate take-up"),
      ("Pre-launch nights","select count(*) from fact where night and not post",0,"No launch leakage"),
      ("Enabled store-nights","select count(*) from store_nights",896,"Calendar cross-join"),
      ("Empty store-nights","select count(*) from store_nights where volume=0",0,"Fail on unallocated costs"),
      ("Final deliveries","select count(*) from fact",316981,"One row per fulfilled order")
    ]
    output=[]
    for label,statement,expected,action in items:
        got=db.sql(statement).fetchone()[0]
        assert math.isclose(float(got),expected,rel_tol=0,abs_tol=.00001),(label,got,expected)
        output.append(dict(check=label,result=got,action=action,query=statement))
    return output

def verify_answers(db):
    # Independent route through the raw CSVs. Flat calendar bill,
    # UTC and local clocks parsed in separate batches, last equivalent copy wins.
    import pandas as pd
    root = 'data/raw/'
    raw = pd.read_csv(root+'orders.csv')
    utc = raw.source_system.eq('legacy_pos')
    stamp = pd.to_datetime(raw.created_at.where(~utc))
    stamp.loc[utc] = pd.to_datetime(raw.loc[utc,'created_at'],utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
    events = raw.assign(ist=stamp).drop_duplicates('order_id',keep='last')
    events = events[~events.is_test].set_index('order_id')
    refunds = events.loc[events.status=='REFUNDED','gmv'].rename(index=lambda k:k[:-2])
    d = events[events.status=='DELIVERED'].copy()
    delivered = len(d)
    d = d[d.ist>='2026-09-28'].copy()
    d['city'] = d.customer_id.map(pd.read_csv(root+'customers.csv').set_index('customer_id').city)
    d['credit'] = -refunds.reindex(d.index,fill_value=0)
    d['net'] = d.gmv-d.credit
    d['timely'] = d.delivered_minutes<=d.promised_minutes
    h = d.ist.dt.hour
    rider = h.map(pd.read_csv(root+'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order)
    d['variable'] = .22*(d.net-d.discount)+d.delivery_fee-rider-7
    night,day = d[h<4],d[h>=4]
    bills = pd.read_csv(root+'stores.csv').groupby('city').night_enabled.sum()*56*2300
    city = night.groupby('city').variable.agg(['sum','size'])
    cm = (city['sum']-bills)/city['size']
    freq = night.customer_id.value_counts()
    arms = pd.read_csv(root+'experiment_assignment.csv').set_index('customer_id').experiment_group
    rates = freq.reindex(arms.index,fill_value=0).groupby(arms).mean()
    expected = [
        [(delivered,)],
        [(i,k,v) for i,(k,v) in enumerate(d.groupby('city').net.sum().sort_values(ascending=False).items(),1)],
        [(len(night),len(d),100*len(night)/len(d))],
        [],[],[],[(cm.idxmin(),cm.min(),cm.min()+.22*night.loc[night.city==cm.idxmin(),'credit'].mean())],
        [(len(freq),(freq>=2).sum(),100*(freq>=2).mean())],[],
        [(raw.order_id.duplicated().sum(),)],[(utc.sum(),)],
        [(rates.free_delivery,rates.control,100*(rates.free_delivery/rates.control-1))]]
    for label,g,bill in [('Night',night,bills.sum()),('Day',day,0)]:
        margin=(g.variable.sum()-bill)/len(g)
        expected[3].append((label,g.gmv.mean()))
        expected[4].append((label,100*g.timely.mean()))
        expected[5].append((label,margin,margin+.22*g.credit.mean()))
        expected[8].append((label,100*g.credit.sum()/g.gmv.sum()))
    for i,want in enumerate(expected,1):
        got = db.sql(f'select * from q{i:02d}').fetchall()
        for actual,target in zip(got,want,strict=True):
            for x,y in zip(actual,target,strict=True):
                assert x==y if isinstance(y,str) else math.isclose(float(x),float(y),rel_tol=0,abs_tol=1e-6),(i,x,y)
    print('PASS: every cell in all 12 views matches the independent pandas calculation')

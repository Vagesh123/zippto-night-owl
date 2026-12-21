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
    # Report anchors computed separately from the CSV event stream.
    tests={
      'q01':('orders,launch_orders,share_pct,gmv,aov',(29343,173726,16.89039,13940154.26,475.07597)),
      'q02':("cm_per_order,contribution",(-24.36333,-714893.0512)),
      'q03':('orders,cm_per_order',(10070,-4.6924)),
      'q04':('observed,required,growth_pct',(32.7489,50.1438,53.1161)),
      'q05':('covered,covered_bengaluru,profitable_stores',(101,75,0)),
      'q06':('orders,cm_per_order',(12281,-24.1692)),
      'q07':('buyers,repeat_buyers,repeat_pct',(8968,7687,85.7159)),
      'q08':('on_time_pct,within_ten_pct',(80.3122,28.3509)),
      'q09':('refunded_orders,credits,discounts',(1357,378998.28,318078.94)),
      'q10':('assigned,conversion_pct,orders_per_user',(20902,21.175,0.6501)),
      'q11':('first_two,last_two',(0.0791,0.0831)),
      'q12':('users,before,after_launch',(33032,3.3991,3.4373))
    }
    for name,(cols,want) in tests.items():
        actual=db.sql(f'select {cols} from {name}').fetchone()
        assert all(math.isclose(float(x),v,rel_tol=0,abs_tol=.0001) for x,v in zip(actual,want)),(name,actual,want)
    print("PASS: 12 SQL views reconciled to the report")

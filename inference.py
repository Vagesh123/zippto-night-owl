"""Customer-level ITT, clustered ratios, time contrasts and short-history forecast."""
from math import erfc, sqrt
from statistics import mean, stdev
import numpy as np

def experiment(db):
    n = db.sql("""select count(*),count(distinct customer_id),count(distinct assigned_at)
                  from assignments""").fetchone()
    assert n == (42000,42000,1)
    assert db.sql("select count(*) from outcomes").fetchone()[0] == n[0]
    wk = ','.join(f'count(*) filter(where night and wk={i}) as w{i-8}' for i in range(9,17))
    frame = db.sql(f"""
       with w as (select customer_id,{wk} from fact group by 1)
       select o.*,w.* exclude(customer_id) from outcomes o left join w using(customer_id)
       order by customer_id""").df().fillna(0)
    t = frame.arm.values == 'free_delivery'
    arr = lambda name: frame[name].to_numpy(dtype=float)
    rows = []
    def contrast(label, y, denom=None, group=t, kind='ITT'):
        # Influence values are summed within a randomized customer before inference.
        y = np.asarray(y,dtype=float)
        if denom is None:
            denom = np.ones(len(y))
        result = []
        for mask in (~group, group):
            a, b = y[mask], denom[mask]
            ratio = a.sum()/b.sum()
            sd = np.std((a-ratio*b)/b.mean(),ddof=1)
            result.append((ratio,sd,len(a)))
        (c,s0,n0),(f,s1,n1) = result
        se = sqrt(s0**2/n0 + s1**2/n1)
        d = f-c
        rows.append(dict(metric=label,kind=kind,control=c,free=f,difference=d,
                         low=d-1.95996398454*se,high=d+1.95996398454*se,
                         p=erfc(abs(d/se)/sqrt(2)),standard_error=se,
                         smd=d/sqrt((s0**2+s1**2)/2) if kind=='Balance' else ''))
    for col in ('tenure','baseline','baseline_spend'):
        contrast(col,arr(col),kind='Balance')
    for city in sorted(frame.city.unique()):
        contrast(city,(frame.city==city).values,kind='Balance')
    contrast('Conversion (pp)',arr('converted')*100)
    contrast('Orders / user',arr('freq'))
    contrast('AOV',arr('spend'),arr('freq'))
    contrast('Variable CM / user',arr('variable_profit'))
    contrast('Allocated CM / user',arr('profit'),kind='Accounting')
    contrast('Allocated CM / order',arr('profit'),arr('freq'),kind='Accounting')
    contrast('2+ orders (pp)',100*(arr('freq')>=2))
    contrast('Day orders / user',arr('daytime'))
    for i in range(1,9):
        contrast('Week '+str(i),arr('w'+str(i)),kind='Weekly')
    contrast('Early',arr('early')/2)
    contrast('Late',arr('late')/2)
    contrast('Late minus early',(arr('late')-arr('early'))/2)
    # Pooled pre-period covariate adjustment, sensitivity only. All pre-treatment.
    x = np.column_stack([arr('baseline'),arr('baseline_spend'),arr('tenure')]+
        [(frame.city==v).values for v in sorted(frame.city.unique())[1:]])
    x = x-x.mean(axis=0)
    y = arr('variable_profit')
    beta = np.linalg.lstsq(x,y-y.mean(),rcond=None)[0]
    contrast('Adjusted variable CM',y-x@beta,kind='Sensitivity')
    contrast('Night buyer day change',arr('daytime')-arr('baseline'),group=arr('freq')>0,kind='Association')
    contrast('Early adopter late day',arr('late_daytime')-arr('baseline')/2,group=arr('adopted')>0,kind='Association')
    # Allocated CM treats the observed store-night charges as fixed. The fee decision
    # uses incremental CM before that allocation because both arms share the stores.
    srm = erfc(abs(t.sum()-len(t)/2)/sqrt(len(t)/4)/sqrt(2))
    return rows,float(srm)

def forecast(db):
    # Compare small, interpretable level models on four rolling one-week holdouts.
    levels = [r[1] for r in db.sql("select wk,count(*) from fact where night group by 1 order by 1").fetchall()]
    assert len(levels)==8
    models = {'Last week': lambda a:a[-1], 'Last 3 mean':lambda a:mean(a[-3:]),
              'Expanding mean':mean}
    scores = []
    for name,predict in models.items():
        errors = [levels[i]-predict(levels[:i]) for i in range(4,8)]
        scores.append(dict(model=name,mae=mean(map(abs,errors)),wape=sum(map(abs,errors))/sum(levels[4:]),
                           holdout_4w_mae=mean(abs(y-predict(levels[:4])) for y in levels[4:])))
    best = min(scores,key=lambda r:r['mae'])
    predict = models[best['model']]
    level = predict(levels)
    # A planning range for a policy-stable scenario, not a calibrated interval.
    stress = max(abs(levels[i]-predict(levels[:i])) for i in range(4,8))
    return dict(actual=levels, model=best['model'], validation=scores, orders=round(level),
                low=round(level-stress),high=round(level+stress),total=round(4*level))

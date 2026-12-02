import math
import random

def calculate(snapshot, window=30):
    hosts = [h for h in snapshot['hosts'] if h['sellable']]
    keys = ['cpu', 'ram'] + (['disk'] if snapshot['local_disk'] else [])
    counters = {'in': {}, 'out': {}}
    for row in snapshot['flows']:
        config = tuple(row[k] for k in ('cpu', 'ram', 'disk'))
        if min(config[:2]) <= 0 or min(config) < 0 or row['count'] < 0:
            raise ValueError('Invalid configuration')
        bucket = counters[row['direction']]
        bucket[config] = bucket.get(config, 0) + row['count']
    configs = [c for c,n in counters['in'].items() if n]
    weights = [counters['in'][c] for c in configs]
    free = [[h[k] for k in keys] for h in hosts]
    if any(v < 0 for h in free for v in h):
        raise ValueError('Negative host capacity')
    rng = random.Random(42)
    trials = []
    for _ in range(160 if configs else 0):
        left = [h.copy() for h in free]
        placed = 0
        while True:
            c = rng.choices(configs, weights=weights)[0]
            options = [i for i,h in enumerate(left) if all(h[j]>=c[j] for j in range(len(keys)))]
            if not options:
                break
            i = min(options, key=lambda i: sum((left[i][j]-c[j])/max(1,c[j]) for j in range(len(keys))))
            for j in range(len(keys)):
                left[i][j] -= c[j]
            placed += 1
        trials.append(placed)
    trials.sort()
    resources = {}
    for j,k in enumerate(keys):
        available = sum(h[j] for h in free)
        entered, exited = [sum(c[j]*n for c,n in counters[d].items()) for d in ('in','out')]
        growth = (entered-exited)/window
        resources[k] = dict(free=available, entered=entered, exited=exited, growth=growth, days=available/growth if growth>0 else None)
    bounded = [k for k in keys if resources[k]['days'] is not None]
    bottleneck = min(bounded,key=lambda k:resources[k]['days']) if bounded else None
    pools = snapshot['ip_pools']
    if any(type(n) is not int or n<0 for n in pools.values()):
        raise ValueError('Invalid IP count')
    if pools:
        free_ips = sum(pools.values())
        net_vms = sum(counters['in'].values()) - sum(counters['out'].values())
        resources['ip'] = dict(free=free_ips, entered=sum(counters['in'].values()), exited=sum(counters['out'].values()), growth=net_vms/window, days=free_ips*window/net_vms if net_vms>0 else None)
        ip_days = resources['ip']['days']
        if ip_days is not None and (bottleneck is None or ip_days < resources[bottleneck]['days']):
            bottleneck = 'ip'
        trials = [min(n,free_ips) for n in trials]
    plans = [{'cpu':c[0],'ram':c[1],'disk':c[2],'orders':n,'capacity':sum(min(math.floor(h[j]/c[j]) for j in range(len(keys)) if c[j]>0) for h in free)} for c,n in counters['in'].items()]
    if pools:
        for plan in plans:
            plan['capacity'] = min(plan['capacity'], free_ips)
    return dict(name=snapshot['name'],time=snapshot['time'],ip=sum(pools.values()) if pools else None,typical=trials[len(trials)//2] if trials else None, conservative=trials[len(trials)//10] if trials else None,days=resources[bottleneck]['days'] if bottleneck else None,bottleneck=bottleneck,resources=resources,plans=plans)



"""Run an interactive MHD collection in a dedicated Microsoft Edge profile."""
import datetime as dt
import json
import math
import sqlite3
import time

from pathlib import Path

import sys
from publish import publish

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'internal' / 'manual'
MB = 'https://insight.greenweb.ir'
GF = 'http://mashhad-monitoring.greenplus.cloud'
UID = 'V9C4LOcVk'
TEHRAN = dt.timezone(dt.timedelta(hours=3, minutes=30))


def request(page, path, body=None):
    print(json.dumps(dict(page=page,path=path,body=body)),flush=True)
    response=json.loads(sys.stdin.readline())
    if 'error' in response:
        raise ValueError(response['error'])
    return response['data']

def flows(page, today, raw):
    dashboard = request(page, '/api/dashboard/256')
    params = {p['id']: p for p in dashboard['parameters']}
    cards = {'CloudOrders-Config': 'in', 'CloudTermination-Config': 'out'}
    rows = []
    days = [(today - dt.timedelta(days=i)).isoformat() for i in range(1, 31)]
    for name, direction in cards.items():
        card, = [c for c in dashboard['dashcards'] if (c.get('card') or {}).get('name') == name]
        for day in days:
            filters = []
            for mapping in card['parameter_mappings']:
                p = params[mapping['parameter_id']]
                if p['slug'] in ('date', 'datacenter'):
                    filters.append(dict(id=p['id'], type=p['type'], target=mapping['target'],
                                        value=day if p['slug']=='date' else ['MHD']))
            if len({f['id'] for f in filters}) != 2:
                raise ValueError('Missing date or MHD filter')
            path = f"/api/dashboard/256/dashcard/{card['id']}/card/{card['card']['id']}/query"
            dataset = request(page, path, dict(parameters=filters))
            if dataset.get('status') != 'completed':
                raise ValueError(f'{name} query failed for {day}')
            columns = [c['name'] for c in dataset['data']['cols']]
            data = [dict(zip(columns, values, strict=True)) for values in dataset['data']['rows']]
            raw.setdefault(name, {})[day] = data
            for row in data:
                fields = {k.lower(): v for k,v in row.items()}
                count_key, = set(fields) - {'cpu','ram','disk'}
                missing = [k for k in ('cpu','ram','disk',count_key) if fields[k] is None]
                if missing:
                    raw.setdefault('incomplete_configs', []).append(dict(card=name,day=day,
                        count=fields[count_key],missing=missing))
                    continue
                rows.append(dict(direction=direction,day=day,cpu=int(fields['cpu']),
                                 ram=float(fields['ram'])/1024,disk=float(fields['disk']),count=int(fields[count_key])))
    if raw.get('incomplete_configs'):
        issues=raw['incomplete_configs']
        raise ValueError(f'{len(issues)} incomplete configuration groups saved; first: {issues[0]}')
    return rows, days


class EmptyObservation(ValueError):
    pass


def grafana(page, raw):
    for attempt in range(3):
        try:
            return grafana_once(page, raw)
        except EmptyObservation:
            if attempt == 2:
                raise
            time.sleep(10)


def grafana_once(page, raw):
    dash = request(page, '/api/dashboards/uid/'+UID)['dashboard']
    raw['panel_queries'] = {p.get('title'):p.get('targets') for p in dash['panels']}
    panels = {' '.join(p['title'].lower().split()): p for p in dash['panels'] if 'title' in p}
    observed = dt.datetime.now(dt.timezone.utc)
    end = int(observed.timestamp()*1000)
    for key, title in [('cpu','compute free vcpus'),('ram','compute free memory'),
                       ('disk','compute free disk space'),('ip','free public ip availabilities')]:
        panel, = [p for title_key,p in panels.items() if title_key==title or title_key.startswith(title+' (')]
        target, = [t for t in panel['targets'] if not t.get('hide')]
        query = dict(target, instant=True,range=False,format='time_series',
                     datasource=target.get('datasource') or panel['datasource'])
        query['refId']='A'
        result=request(page,'/api/ds/query',dict(queries=[query], **{'from':str(end-3600000),'to':str(end)}))['results']['A']
        if result.get('error'):
            raise ValueError('Grafana query failed for '+title)
        raw[key]=dict(query=query.get('expr'),frames=result['frames'],unit=panel.get('fieldConfig',{}).get('defaults',{}).get('unit'),requested_at=observed.isoformat())
    empty = [name for name in ('cpu','ram','disk','ip') if not any(
        field['type']=='number' and any(v is not None for v in column)
        for frame in raw[name]['frames']
        for field,column in zip(frame['schema']['fields'],frame['data']['values']))]
    if empty:
        raise EmptyObservation(f"No current Grafana samples for {', '.join(empty)} at {observed.isoformat()}")
    # Nova service inventory includes idle hosts that have no running VM.
    query=dict(query,expr='count by (hostname, host, service, binary, zone, adminState, state, type) (openstack_nova_agent_state{instance="Mashhad"})')
    reply=request(page,'/api/ds/query',dict(queries=[query], **{'from':str(end-3600000),'to':str(end)}))['results']['A']
    raw['nova_inventory']=[field.get('labels',{}) for frame in reply.get('frames',[])
                           for field in frame['schema']['fields'] if field['type']=='number']
    return observed


def series(metric, is_ip=False, inventory=None):
    values={}
    for frame in metric['frames']:
        fields=frame['schema']['fields']
        for field,column in zip(fields,frame['data']['values']):
            if field['type']!='number': continue
            labels=field.get('labels',{})
            if not is_ip:
                if 'type' not in labels:
                    if inventory is None or labels.get('hostname') not in inventory:
                        raise ValueError('Missing host type. Add verified hostname-to-type mapping to internal/manual/host-types.json')
                if labels.get('type', (inventory or {}).get(labels.get('hostname'))).lower()!='nova': continue
            name=json.dumps(labels,sort_keys=True) if is_ip else labels['hostname']
            if name in values or len(column)!=1 or column[0] is None or not math.isfinite(column[0]) or column[0]<0:
                raise ValueError('Incomplete or ambiguous Grafana series')
            values[name]=column[0]
    if not values: raise ValueError('Empty Grafana series')
    return values


def gib(metric, inventory):
    factors={'bytes':1/2**30,'decbytes':1/2**30,'mbytes':1/1024,'gbytes':1}
    # These OpenStack panel expressions already return GiB before Grafana formats them.
    expression = ''.join((metric.get('query') or '').split())
    if metric['unit']=='decgbytes' and expression in {
        '(openstack_placement_resource_total{resourcetype="MEMORY_MB"}-openstack_placement_resource_usage{resourcetype="MEMORY_MB"})/1024',
        'openstack_placement_resource_total{resourcetype="DISK_GB"}-openstack_placement_resource_usage{resourcetype="DISK_GB"}',
    }:
        factors['decgbytes']=1
    if metric['unit'] not in factors: raise ValueError('Unverified Grafana storage unit: '+str(metric['unit']))
    return {k:v*factors[metric['unit']] for k,v in series(metric, inventory=inventory).items()}


def publish_observation(raw,demand,days,observed):
    services={}
    for item in raw['nova_inventory']:
        if item.get('service') != 'nova-compute':
            continue
        key=item['hostname'].lower().removesuffix('.maas')
        if key in services or not item.get('zone') or item.get('adminState') not in ('enabled','disabled'):
            raise ValueError('Ambiguous Nova service inventory: '+key)
        services[key]=item
    names=[field['labels']['hostname'] for frame in raw['cpu']['frames']
           for field in frame['schema']['fields'] if field['type']=='number']
    aliases={name:name.lower().removesuffix('.maas') for name in names}
    if len(set(aliases.values()))!=len(names) or set(aliases.values())!=set(services):
        raise ValueError('Placement and Nova host inventories do not match')
    inventory={name:services[key]['zone'] for name,key in aliases.items()}
    cpu=series(raw['cpu'], inventory=inventory)
    ram=gib(raw['ram'],inventory)
    disk=gib(raw['disk'],inventory)
    ips=series(raw['ip'],True)
    if cpu.keys()!=ram.keys() or any(v!=int(v) for v in ips.values()): raise ValueError('Incomplete host or IP data')
    hosts=[dict(name=k,cpu=v,ram=ram[k],disk=disk.get(k),sellable=services[aliases[k]]['adminState']=='enabled') for k,v in cpu.items()]
    publish(dict(code='MHD',name='مشهد',time=observed.isoformat(),local_disk=False,disk_observed=True,
                 ip_pools={k:int(v) for k,v in ips.items()},hosts=hosts,flows=demand,covered_days=days),ROOT)


def run():
    ROOT.mkdir(parents=True,exist_ok=True)
    raw={}
    errors=[]
    mb,gf='metabase','grafana'
    try:
        today=dt.datetime.now(TEHRAN).date()
        try: demand,days=flows(mb,today,raw)
        except Exception as e: errors.append('Metabase: '+str(e))
        try: observed=grafana(gf,raw)
        except Exception as e: errors.append('Grafana: '+str(e))
        if not errors:
            try:
                publish_observation(raw,demand,days,observed)
            except Exception as e: errors.append('Capacity: '+str(e))
    except Exception as e:
        errors.append('Browser: '+str(e))
    finally:
        with sqlite3.connect(ROOT/'runs.sqlite3') as db:
            db.execute('create table if not exists attempts(time text, evidence text, errors text)')
            db.execute('insert into attempts values(?,?,?)',(dt.datetime.now(dt.timezone.utc).isoformat(),json.dumps(raw),json.dumps(errors)))
    if errors: raise SystemExit('\n'.join(errors))
    print(ROOT/'public'/'index.html',file=sys.stderr)


if __name__=='__main__':
    run()



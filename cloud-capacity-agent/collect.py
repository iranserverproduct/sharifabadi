"""Read configured Metabase cards and Grafana data frames, then publish one complete snapshot."""
import datetime as dt
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse
import requests
from publish import publish

def load_credentials(path):
    allowed = {'GRAFANA_USERNAME', 'GRAFANA_PASSWORD', 'METABASE_USERNAME', 'METABASE_PASSWORD'}
    if path.is_file():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            key, separator, value = line.partition('=')
            if separator and key.strip() in allowed and value:
                os.environ.setdefault(key.strip(), value)
    if any(not os.environ.get(key) for key in allowed):
        raise ValueError('Fill in the four credential fields or set the corresponding environment variables')

def collect(config):
    mb=config['metabase'].rstrip('/')
    gf=config['grafana'].rstrip('/')
    for base in (mb,gf):
        if urlparse(base).scheme!='https':
            raise ValueError('Use an HTTPS endpoint for password login')
    with requests.Session() as session:
        def post(url,payload,headers=None):
            response=session.post(url,json=payload,headers=headers,timeout=60,allow_redirects=False)
            if not 200<=response.status_code<300:
                raise RuntimeError(f'Source returned HTTP {response.status_code}')
            return response.json()
        token=post(mb+'/api/session',{'username':os.environ['METABASE_USERNAME'],'password':os.environ['METABASE_PASSWORD']})['id']
        flows=[]
        today=dt.datetime.now(dt.timezone(dt.timedelta(hours=3,minutes=30))).date()
        for delta in range(1,31):
            day=(today-dt.timedelta(days=delta)).isoformat()
            for direction,card in config['cards'].items():
                params=json.loads(json.dumps(card['parameters']).replace('{day}',day).replace('{dc}',config['code']))
                if day not in json.dumps(params) or config['code'] not in json.dumps(params):
                    raise ValueError('Daily date and datacenter filters required')
                rows=post(f"{mb}/api/card/{int(card['id'])}/query/json",{'parameters':params},{'X-Metabase-Session':token})
                for row in rows:
                    fields=card['fields']
                    flows.append(dict(day=day,direction=direction,cpu=int(row[fields['cpu']]),ram=float(row[fields['ram']])*card['ram_to_gib'],disk=float(row[fields['disk']])*card['disk_to_gib'],count=int(row[fields['count']])))
        post(gf+'/login',{'user':os.environ['GRAFANA_USERNAME'],'password':os.environ['GRAFANA_PASSWORD']})
        observed=dt.datetime.now(dt.timezone.utc)
        end_ms=int(observed.timestamp()*1000)
        def metric(name):
            rule=config['metrics'][name]
            query=dict(rule['query'],refId='A',instant=True,range=False)
            result=post(gf+'/api/ds/query',{'from':str(end_ms-1000),'to':str(end_ms),'queries':[query]})['results']['A']
            if result.get('error'): raise ValueError('Grafana query failed: '+name)
            values={}
            for frame in result['frames']:
                fields=frame['schema']['fields']
                for field,column in zip(fields,frame['data']['values']):
                    if field['type']!='number': continue
                    labels=field.get('labels',{})
                    if name!='ip':
                        type_label=rule.get('type_label','type')
                        if type_label not in labels: raise ValueError('Missing Compute type label: '+name)
                        if str(labels[type_label]).strip().lower()!='nova': continue
                    key=labels.get(rule['label'])
                    if not key or key in values or len(column)!=1 or column[0] is None: raise ValueError('Ambiguous Grafana series: '+name)
                    value=float(column[0])*rule.get('scale',1)
                    if not 0<=value<float('inf'): raise ValueError('Invalid Grafana value')
                    values[key]=value
            if not values: raise ValueError('No Grafana data: '+name)
            return values
        cpu,ram=metric('cpu'),metric('ram')
        disk=metric('disk')
        if cpu.keys()!=ram.keys() or (config['local_disk'] and cpu.keys()!=disk.keys()): raise ValueError('Incomplete host metrics')
        pools=metric('ip')
        if any(not v.is_integer() for v in pools.values()): raise ValueError('Fractional IP count')
        return dict(code=config['code'],name=config['name'],time=observed.isoformat(timespec='seconds'),covered_days=[(today-dt.timedelta(days=i)).isoformat() for i in range(1,31)],disk_observed=True,local_disk=config['local_disk'],hosts=[dict(name=k,cpu=v,ram=ram[k],disk=disk.get(k),sellable=True) for k,v in cpu.items()],ip_pools={k:int(v) for k,v in pools.items()},flows=flows)
if __name__=='__main__':
    if os.environ.get('LOCALAPPDATA'):
        load_credentials(Path(os.environ['LOCALAPPDATA'])/'CloudCapacityAgent'/'credentials.env')
    config=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
    if set(config['cards'])!={'in','out'}: raise ValueError('Both orders and terminations are required')
    publish(collect(config),Path(sys.argv[2]))



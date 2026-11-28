#!/usr/bin/env python3
"""Génère des logs synthétiques compatibles KAN-71, sans supprimer de données."""
import argparse, csv, json, random
from datetime import datetime, timedelta, timezone
from pathlib import Path

COLUMNS = ['event_id','event_type','event_category','source_dataset','is_duplicate','destination_port','network_protocol','flow_duration','total_forward_packets','total_backward_packets','total_forward_bytes','total_backward_bytes','flow_bytes_per_second','flow_packets_per_second','syn_flag_count','rst_flag_count','attack_label']
ROOT = Path(__file__).resolve().parent
BASE = datetime(2026, 11, 28, 8, 0, tzinfo=timezone.utc)

def network(out, number, count):
    rng = random.Random(71 + number)
    with out.open('w', encoding='utf-8', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=COLUMNS)
        wr.writeheader()
        for i in range(1, count + 1):
            attack = (i % 6 == 0)
            fwd = rng.randint(12, 28) if attack else rng.randint(2, 10)
            back = rng.randint(1, 8)
            row = {'event_id': f'KAN71-N{number:02d}-{i:06d}', 'event_type':'network_flow','event_category':'network',
                   'source_dataset':'cicids2018_ssh_bruteforce','is_duplicate':'false',
                   'destination_port':22 if attack else 80,'network_protocol':6,'flow_duration':rng.randint(100,100000),
                   'total_forward_packets':fwd,'total_backward_packets':back,'total_forward_bytes':fwd*64,
                   'total_backward_bytes':back*64,'flow_bytes_per_second':round(rng.uniform(100,3000),2),
                   'flow_packets_per_second':round(rng.uniform(1,80),2),'syn_flag_count':int(attack),
                   'rst_flag_count':0,'attack_label':'SSH-Bruteforce' if attack else 'Benign'}
            wr.writerow(row)

def auth_event(group,i):
    dt = BASE + timedelta(seconds=i*9+group*720)
    success = i % 3 != 0
    return {'@timestamp':dt.isoformat().replace('+00:00','Z'), 'event_id':f'KAN71-J{group:02d}-{i:06d}',
            'event_type':'authentication','event_category':'login','source_dataset':'simulated_auth_json',
            'is_duplicate':False,'username':f'user{i%12:02d}','source_ip':f'198.51.100.{(i%200)+1}',
            'service':'ssh','status':'success' if success else 'failure',
            'action':'login','message':'SSH login accepted' if success else 'SSH login failed'}

def json_records(out,group,count,kind):
    records = (auth_event(group,i) for i in range(1,count+1))
    with out.open('w',encoding='utf-8') as f:
        if kind=='json':
            json.dump(list(records),f,ensure_ascii=False,indent=2)
            f.write('\n')
        else:
            for item in records:f.write(json.dumps(item,ensure_ascii=False)+'\n')

def txt_records(out,group,count):
    with out.open('w',encoding='utf-8') as f:
        for i in range(1,count+1):
            dt = (BASE + timedelta(seconds=group*1000+i*11)).isoformat().replace('+00:00','Z')
            status='Accepted' if i%3 else 'Failed'
            f.write(f'{dt} ubuntu sshd[{2000+i}]: {status} password for user{i%12:02d} from 203.0.113.{i%200+1} port {40000+i%1000} ssh2 event_id=KAN71-T{group:02d}-{i:06d} source_dataset=simulated_auth_txt scenario=kan71_test\n')

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--output',type=Path,default=ROOT/'tests_kan71')
    a=ap.parse_args(); dest=a.output.resolve();dest.mkdir(parents=True,exist_ok=True)
    inventory=[]
    for n,c in enumerate((10,500,300),1):
        p=dest/f'reseau_{c:03d}.csv';network(p,n,c);inventory.append((p,c,'security-network'))
    for n,c in enumerate((15,25),1):
        p=dest/f'auth_json_{c:03d}.json';json_records(p,n,c,'json');inventory.append((p,c,'security-auth-json'))
    p=dest/'auth_jsonl_020.jsonl';json_records(p,3,20,'jsonl');inventory.append((p,20,'security-auth-json'))
    for n,c in enumerate((12,18),1):
        p=dest/f'auth_txt_{c:03d}.txt';txt_records(p,n,c);inventory.append((p,c,'security-auth-txt'))
    p=dest/'MANIFESTE.txt'
    p.write_text('Tests KAN-71 – fichiers synthétiques\n'+'\n'.join(f'{a.name} | {n} événements | {index}' for a,n,index in inventory)+'\n'+f'TOTAL: {sum(n for _,n,_ in inventory)} événements\n',encoding='utf-8')
    print('Fichiers créés dans :',dest)
    print(p.read_text(encoding='utf-8'))
if __name__=='__main__':main()

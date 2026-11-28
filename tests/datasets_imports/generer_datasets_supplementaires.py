#!/usr/bin/env python3
"""Génère des logs synthétiques compatibles avec KAN-71, sans dépendance externe."""
import csv
import json
import random
from datetime import datetime, timezone, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent
R = random.Random(7112026)
BASE = datetime(2026, 11, 28, 8, 0, 0, tzinfo=timezone.utc)
CSV_COLUMNS = ["event_id", "event_type", "event_category", "source_dataset", "is_duplicate", "destination_port", "network_protocol", "flow_duration", "total_forward_packets", "total_backward_packets", "total_forward_bytes", "total_backward_bytes", "flow_bytes_per_second", "flow_packets_per_second", "syn_flag_count", "rst_flag_count", "attack_label"]


def network_rows(n, token):
    records = []
    for i in range(1, n + 1):
        attack = (i % 5 == 0)
        forward = R.randint(14, 34) if attack else R.randint(2, 8)
        backward = R.randint(1, 7)
        records.append({
            "event_id": f"KAN71-PLUS-{token}-{i:06d}", "event_type": "network_flow",
            "event_category": "network", "source_dataset": "cicids2018_ssh_bruteforce",
            "is_duplicate": "false", "destination_port": 22 if attack else 80,
            "network_protocol": 6, "flow_duration": R.randint(1000, 99000),
            "total_forward_packets": forward, "total_backward_packets": backward,
            "total_forward_bytes": forward * 64, "total_backward_bytes": backward * 64,
            "flow_bytes_per_second": round(R.uniform(400, 3500), 2),
            "flow_packets_per_second": round(R.uniform(10, 75), 2),
            "syn_flag_count": 1 if attack else 0, "rst_flag_count": 0,
            "attack_label": "SSH-Bruteforce" if attack else "Benign"
        })
    return records


def write_csv(filename, rows):
    with (OUT / filename).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader(); writer.writerows(rows)


def auth_records(n, token):
    result = []
    for i in range(1, n+1):
        failed = i % 4 == 0
        result.append({
            "@timestamp": (BASE + timedelta(seconds=i*11)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "event_id": f"KAN71-PLUS-{token}-{i:06d}",
            "event_type": "authentication", "event_category": "login",
            "source_dataset": "simulated_auth_json", "is_duplicate": False,
            "username": f"user{i % 120:03d}", "source_ip": f"198.51.100.{i % 230 + 1}",
            "service": "ssh", "status": "failure" if failed else "success", "action": "login",
            "message": "SSH login failed" if failed else "SSH login accepted"
        })
    return result


def write_json(name, records):
    with (OUT/name).open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
        f.write("\n")


def write_jsonl(name, records):
    with (OUT/name).open("w", encoding="utf-8") as f:
        for item in records:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")


def txt_lines(n, token):
    result = []
    for i in range(1, n+1):
        d = (BASE + timedelta(seconds=i*7)).strftime("%Y-%m-%dT%H:%M:%SZ")
        state = "Failed" if i%4==0 else "Accepted"
        result.append(f"{d} ubuntu sshd[{2000+i}]: {state} password for user{i%120:03d} from 203.0.113.{i%230+1} port {40000+i%20000} ssh2 event_id=KAN71-PLUS-{token}-{i:06d} source_dataset=simulated_auth_txt scenario=kan71_large_test")
    return result


def write_txt(name, lines):
    (OUT/name).write_text("\n".join(lines)+"\n", encoding="utf-8")


def generate():
    write_csv('kan71_valide_reseau_2000.csv',network_rows(2000,'NETA'))
    write_csv('kan71_valide_reseau_5000.csv',network_rows(5000,'NETB'))
    write_json('kan71_valide_auth_1000.json',auth_records(1000,'JSONA'))
    write_jsonl('kan71_valide_auth_2000.jsonl',auth_records(2000,'JSONLB'))
    write_txt('kan71_valide_ssh_1200.txt',txt_lines(1200,'TXTA'))
    write_txt('kan71_valide_ssh_2500.txt',txt_lines(2500,'TXTB'))

    bad_csv=network_rows(150,'NETERR')
    bad_csv[17]['destination_port']='port_invalide' # ligne CSV 19
    bad_csv[64]['source_dataset']='mauvaise_source' # ligne CSV 66
    bad_csv[109]['event_id']='' # ligne CSV 111
    write_csv('kan71_erreurs_reseau_150.csv',bad_csv)

    bad_json=auth_records(100,'JSONERR')
    bad_json[9].pop('event_id') # enregistrement 10
    bad_json[39]['source_dataset']='autre_source' # enregistrement 40
    bad_json[79]['event_id']='' # enregistrement 80
    write_json('kan71_erreurs_auth_100.json',bad_json)

    bad_jsonl=auth_records(120,'JSONLERR')
    bad_jsonl[19]['event_id']='' # enregistrement 20
    bad_jsonl[69]['source_dataset']='autre_source' # enregistrement 70
    write_jsonl('kan71_erreurs_auth_120.jsonl',bad_jsonl)

    bad_txt=txt_lines(150,'TXTERR')
    bad_txt[14]=bad_txt[14].replace('source_dataset=simulated_auth_txt','source_dataset=autre_source') # ligne 15
    bad_txt[54]=bad_txt[54].replace('sshd[','other[',1) # ligne 55
    bad_txt[104]=bad_txt[104].replace('2026-11-28T','date-incorrecte-',1) # ligne 105
    write_txt('kan71_erreurs_ssh_150.txt',bad_txt)

    manifest = '''JEUX DE TEST KAN-71 – 28/11/2026

FICHIERS VALIDES (attendus après indexation)
kan71_valide_reseau_2000.csv   : 2000 événements -> security-network
kan71_valide_reseau_5000.csv   : 5000 événements -> security-network
kan71_valide_auth_1000.json   : 1000 événements -> security-auth-json
kan71_valide_auth_2000.jsonl  : 2000 événements -> security-auth-json
kan71_valide_ssh_1200.txt     : 1200 événements -> security-auth-txt
kan71_valide_ssh_2500.txt     : 2500 événements -> security-auth-txt
TOTAL nouveaux événements valides prévus : 13700

FICHIERS CONTENANT DES ERREURS (à tester séparément)
kan71_erreurs_reseau_150.csv  : 150 lignes, dont 3 invalides aux lignes 19, 66, 111
  port non numérique, source_dataset incorrect, event_id manquant
kan71_erreurs_auth_100.json  : 100 objets, dont 3 invalides aux objets 10, 40, 80
  event_id absent, source_dataset incorrect, event_id vide
kan71_erreurs_auth_120.jsonl : 120 objets, dont 2 invalides aux lignes 20, 70
  event_id vide, source_dataset incorrect
kan71_erreurs_ssh_150.txt    : 150 lignes, dont 3 invalides aux lignes 15, 55, 105
  source_dataset incorrect, format sshd invalide, horodatage invalide

IMPORTANT POUR LA VERSION ACTUELLE DE L'API KAN-71 :
Le backend inspect_file refuse tout le fichier si une ligne est invalide.
Les lignes valides des fichiers d'erreurs ne sont PAS indexées.
Tester séparément les fichiers valides et les fichiers contenant des erreurs.

Ces données sont synthétiques. IDs propres aux nouveaux tests.
Le script generer_datasets_supplementaires.py régénère les fichiers.
'''
    (OUT/'MANIFESTE_nouveaux_tests.txt').write_text(manifest, encoding='utf-8')

if __name__ == '__main__':
    generate()
    print('Fichiers générés dans',OUT)

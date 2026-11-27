"""KAN-70: interface de surveillance des authentifications, sans modifier l'API existante."""
import os
from datetime import datetime
from elasticsearch import Elasticsearch
from flask import Blueprint, jsonify, render_template, request

bp_dashboard = Blueprint('dashboard', __name__)
client = Elasticsearch(os.getenv('ELASTICSEARCH_URL', 'http://elasticsearch:9200'))
AUTH_INDEX = 'security-auth-json,security-auth-txt'


def _date_param(name):
    value = request.args.get(name, '').strip()
    if not value:
        return None
    # Valider ISO 8601, fuseau explicite attendu (ex. UTC Z)
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if parsed.tzinfo is None:
            raise ValueError('missing timezone')
    except ValueError:
        raise ValueError(f"Paramètre '{name}' invalide : utiliser une date ISO 8601 avec fuseau")
    return value


@bp_dashboard.get('/dashboard')
def page_dashboard():
    return render_template('dashboard.html')


@bp_dashboard.get('/api/dashboard/summary')
def api_dashboard_summary():
    try:
        start, end = _date_param('start'), _date_param('end')
        source = request.args.get('source', 'all').strip().lower()

        source_mapping = {
            'all': None,
            'json': 'simulated_auth_json',
            'txt': 'simulated_auth_txt'
        }

        if source not in source_mapping:
            return jsonify(error='Source invalide : all, json ou txt'), 400

        if start and end and datetime.fromisoformat(start.replace('Z', '+00:00')) > datetime.fromisoformat(end.replace('Z', '+00:00')):
            return jsonify(error='La date de début doit précéder la date de fin'), 400

        filters = []
        if source_mapping[source]:
            filters.append({
                'term': {
                    'source_dataset.keyword': source_mapping[source]
                }
            })

        time_range = {}
        if start:
            time_range['gte'] = start
        if end:
            time_range['lte'] = end
        if time_range:
            filters.append({'range': {'@timestamp': time_range}})
        query = {'bool': {'filter': filters}} if filters else {'match_all': {}}

        response = client.search(
            index=AUTH_INDEX,
            size=0,
            track_total_hits=True,
            query=query,
            aggs={
                'status': {'filters': {'filters': {
                    'success': {'term': {'status.keyword': 'success'}},
                    'failure': {'terms': {'status.keyword': ['failure', 'failed']}}
                }}},
                'failures_by_hour': {
                    'filter': {'terms': {'status.keyword': ['failure', 'failed']}},
                    'aggs': {'timeline': {'date_histogram': {
                        'field': '@timestamp', 'fixed_interval': '1h',
                        'min_doc_count': 1, 'format': 'yyyy-MM-dd HH:mm', 'time_zone': 'UTC'
                    }}}
                },
                'top_failure_ips': {
                    'filter': {'terms': {'status.keyword': ['failure', 'failed']}},
                    'aggs': {'ips': {'terms': {
                        'field': 'source_ip.keyword', 'size': 5,
                        'order': {'_count': 'desc'}
                    }}}
                }
            },
        )
        aggs = response['aggregations']
        successes = aggs['status']['buckets']['success']['doc_count']
        failures = aggs['status']['buckets']['failure']['doc_count']
        total = response['hits']['total']['value']
        return jsonify({

            'total': total, 'successes': successes, 'failures': failures,
            'failure_rate': round((failures / total * 100), 2) if total else 0,
            'timeline_utc': [
                {'hour': x['key_as_string'], 'count': x['doc_count']}
                for x in aggs['failures_by_hour']['timeline']['buckets']
            ],
            'top_ips': [
                {'ip': x['key'], 'failures': x['doc_count']}
                for x in aggs['top_failure_ips']['ips']['buckets']
            ],
            'access_denied': None, 'open_alerts': None,
            'alerts': [],
'scope': 'authentifications',
'source': source,
'time_field': '@timestamp',
        })
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except Exception:
        current_app = __import__('flask').current_app
        current_app.logger.exception('Dashboard Elasticsearch indisponible')
        return jsonify(error='Données Elasticsearch indisponibles'), 503

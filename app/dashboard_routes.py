"""Indicateurs globaux et surveillance des authentifications."""
import os
from datetime import datetime, timedelta, timezone

import hashlib
from functools import wraps
import redis
from flask import current_app

from elasticsearch import Elasticsearch
from flask import Blueprint, jsonify, render_template, request

bp_dashboard = Blueprint('dashboard', __name__)
client = Elasticsearch(os.getenv('ELASTICSEARCH_URL', 'http://elasticsearch:9200'))
AUTH_INDEX = 'security-auth-json,security-auth-txt'
LOG_INDICES = ['security-network', 'security-auth-json', 'security-auth-txt', 'security-events']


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


@bp_dashboard.get('/api/dashboard/overview')
def api_dashboard_overview():
    """Les filtres du tableau d'authentification ne changent pas ces compteurs."""
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    # L'index historique a un sous-champ keyword, le nouveau template un keyword direct.
    error_level = {'value': 'ERROR', 'case_insensitive': True}
    errors = {'bool': {'should': [
        {'term': {'level.keyword': error_level}},
        {'bool': {
            'must_not': {'exists': {'field': 'level.keyword'}},
            'filter': {'term': {'level': error_level}},
        }},
    ], 'minimum_should_match': 1}}
    try:
        result = client.search(
            index=LOG_INDICES, size=0, track_total_hits=True,
            allow_partial_search_results=False,
            aggs={
                'today': {'filter': {'range': {'@timestamp': {
                    'gte': start.isoformat(), 'lt': end.isoformat(),
                }}}},
                'errors': {'filter': errors},
            },
        )
        if result['timed_out'] or result['_shards']['failed']:
            raise RuntimeError('Résultats Elasticsearch incomplets')
        files = current_app.extensions['mongo_db']['file_imports'].count_documents({})
        return jsonify(
            total_logs=result['hits']['total']['value'],
            logs_today=result['aggregations']['today']['doc_count'],
            errors=result['aggregations']['errors']['doc_count'],
            imported_files=files,
            indices=LOG_INDICES, date_utc=start.date().isoformat(), time_field='@timestamp',
        )
    except Exception:
        current_app.logger.exception('Indicateurs globaux indisponibles')
        return jsonify(error='Indicateurs globaux indisponibles'), 503


def _kan56_test_cache(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if request.args.get("cache") == "0":
            return view(*args, **kwargs)

        key = "kan56:test:" + hashlib.sha256(
            request.query_string
        ).hexdigest()

        client_redis = redis.Redis.from_url(
            os.environ["REDIS_URL"],
            decode_responses=True,
            socket_connect_timeout=2
        )

        try:
            value = client_redis.get(key)
            if value is not None:
                response = current_app.response_class(
                    value, mimetype="application/json"
                )
                response.headers["X-Cache"] = "HIT"
                return response
        except redis.RedisError:
            return view(*args, **kwargs)

        response = current_app.make_response(
            view(*args, **kwargs)
        )

        if response.status_code == 200:
            try:
                client_redis.setex(
                    key, 15, response.get_data(as_text=True)
                )
            except redis.RedisError:
                response.headers["X-Cache"] = "BYPASS"
                return response

        response.headers["X-Cache"] = "MISS"
        return response

    return wrapped



def invalidate_dashboard_cache():
    """Supprimer uniquement les clés du cache Dashboard."""
    try:
        client = redis.Redis.from_url(
            os.getenv("REDIS_URL", "redis://redis:6379/0"),
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1
        )

        keys = list(
            client.scan_iter(
                match="kan56:test:*",
                count=100
            )
        )

        return client.delete(*keys) if keys else 0

    except redis.RedisError as error:
        current_app.logger.warning(
            "Invalidation Redis impossible : %s",
            error
        )
        return 0


@bp_dashboard.get('/api/dashboard/summary')
@_kan56_test_cache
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

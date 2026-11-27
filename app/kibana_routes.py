"""KAN-73 : module d'accès à Kibana."""

import http.client
from flask import Blueprint, jsonify, render_template

bp_kibana = Blueprint("kibana", __name__)


@bp_kibana.get("/kibana")
def kibana_page():
    return render_template("kibana.html")


@bp_kibana.get("/api/kibana/status")
def kibana_status():
    connection = None

    try:
        connection = http.client.HTTPConnection(
            "kibana", 5601, timeout=5
        )
        connection.request("GET", "/api/status")

        response = connection.getresponse()

        return jsonify({
            "available": response.status == 200,
            "http_status": response.status,
            "port": 15601
        })

    except (OSError, http.client.HTTPException):
        return jsonify({
            "available": False,
            "http_status": None,
            "port": 15601
        })

    finally:
        if connection is not None:
            connection.close()

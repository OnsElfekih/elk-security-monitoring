"""KAN-73 : module d'accès à Kibana."""

import http.client
import os
from flask import Blueprint, jsonify, render_template

KIBANA_PORT = int(os.getenv("KIBANA_PORT", "15601"))

bp_kibana = Blueprint("kibana", __name__)


@bp_kibana.get("/kibana")
def kibana_page():
    return render_template("kibana.html", kibana_port=KIBANA_PORT)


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
            "port": KIBANA_PORT
        })

    except (OSError, http.client.HTTPException):
        return jsonify({
            "available": False,
            "http_status": None,
            "port": KIBANA_PORT
        })

    finally:
        if connection is not None:
            connection.close()

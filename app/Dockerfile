FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY dashboard_routes.py .
COPY templates/ ./templates/
COPY static/ ./static/

EXPOSE 5000

CMD ["flask", "--app", "app", "run", "--host", "0.0.0.0", "--port", "5000"]
COPY kibana_routes.py .

COPY imports_routes.py .
COPY search_routes.py .
COPY alertes_routes.py .

COPY imports_delete_routes.py .
COPY auth.py .
COPY admin.py .

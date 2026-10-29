from flask import Flask, jsonify
app = Flask(__name__)

@app.get("/")
def index():
    return {"project": "ELK Security", "stage": "S1"}

@app.get("/health")
def health():
    return jsonify(status="ok", component="flask")

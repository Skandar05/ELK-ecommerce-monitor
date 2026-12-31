from contextlib import ExitStack
import os
from pathlib import Path

from apiflask import APIFlask
from flask import jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from werkzeug.exceptions import RequestEntityTooLarge

from src.config.elasticsearch import close_elasticsearch, connect_elasticsearch
from src.config.MongoDB import close_mongodb, connect_mongodb
from src.config.redis import close_redis, connect_redis
from src.routes.healthRoute import health_check
from src.routes.file_routes import file_bp
from src.routes.SearchLogRoutes import search_log_bp
from src.routes.LogStatsRoutes import log_stats_bp
from src.schemas.file_schema import HealthSchema
from src.security import configure_security
from src.services.FileService import MAX_UPLOAD_BYTES


load_dotenv()

app = APIFlask(__name__)
CORS(
    app,
    resources={
        r"/api/*": {"origins": os.getenv("CORS_ORIGINS", "http://localhost:5173")},
        r"/login": {"origins": os.getenv("CORS_ORIGINS", "http://localhost:5173")},
    },
)
app.config["UPLOAD_FOLDER"] = os.getenv(
    "UPLOAD_FOLDER",
    str(Path(__file__).resolve().parent / "uploads"),
)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES + 1024 * 1024
configure_security(app)
app.register_blueprint(file_bp)
app.register_blueprint(search_log_bp)
app.register_blueprint(log_stats_bp)

@app.get("/api/health")
@app.output(HealthSchema)
@app.doc(responses={500: "A dependency health check failed"})
def health():
    result, status = health_check()
    if status != 200:
        response = jsonify(result)
        response.status_code = status
        return response
    return result, status


@app.get("/")
def index():
    return {"name": "ELK ecommerce monitor API", "docs": "/docs"}, 200

@app.errorhandler(RequestEntityTooLarge)
def request_too_large(_error):
    return {"error": "Request exceeds the 100 MB file upload limit"}, 413


if __name__ == "__main__":
    with ExitStack() as connections:
        app.extensions["mongodb"] = connect_mongodb()
        connections.callback(close_mongodb)

        app.extensions["elasticsearch"] = connect_elasticsearch()
        connections.callback(close_elasticsearch)

        app.extensions["redis"] = connect_redis()
        connections.callback(close_redis)

        app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)
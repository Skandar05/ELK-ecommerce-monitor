from contextlib import ExitStack

from apiflask import APIFlask
from flask import jsonify
from dotenv import load_dotenv

from src.config.elasticsearch import close_elasticsearch, connect_elasticsearch
from src.config.MongoDB import close_mongodb, connect_mongodb
from src.config.redis import close_redis, connect_redis
from src.routes.healthRoute import health_check

load_dotenv()

app = APIFlask(__name__)


# Home route
@app.route("/")
def home():
    return "Welcome to my Flask application!"

# Health route
@app.route("/api/health")
def health():
    return health_check()

# Hello route
@app.route("/api/hello")
def hello():
    return jsonify({
        "message": "Hello from Flask!"
    })

# Users route
@app.route("/api/users")
def get_users():
    users = [
        {"id": 1, "name": "Ahmed"},
        {"id": 2, "name": "Skandar"},
        {"id": 3, "name": "Ali"}
    ]

    return jsonify(users)


if __name__ == "__main__":
    with ExitStack() as connections:
        app.extensions["mongodb"] = connect_mongodb()
        connections.callback(close_mongodb)

        app.extensions["elasticsearch"] = connect_elasticsearch()
        connections.callback(close_elasticsearch)

        app.extensions["redis"] = connect_redis()
        connections.callback(close_redis)

        app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)
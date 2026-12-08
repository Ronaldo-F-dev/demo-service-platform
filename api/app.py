"""API HTTP : dépose une commande dans la file Redis et expose son état."""
import json
import os
import uuid

import redis
from flask import Flask, jsonify, request

QUEUE = "orders:queue"
VERSION = os.environ.get("APP_VERSION", "dev")


def create_app(client=None):
    app = Flask(__name__)
    db = client or redis.Redis.from_url(
        os.environ.get("REDIS_URL", "redis://redis:6379/0"), decode_responses=True
    )

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/ready")
    def ready():
        try:
            db.ping()
        except redis.RedisError:
            return jsonify(status="redis unavailable"), 503
        return jsonify(status="ready")

    @app.get("/version")
    def version():
        return jsonify(version=VERSION)

    @app.post("/orders")
    def create_order():
        body = request.get_json(silent=True) or {}
        items = body.get("items")
        if not isinstance(items, list) or not items:
            return jsonify(error="items must be a non-empty list"), 400
        for item in items:
            if not isinstance(item, dict) or not _is_number(item.get("price")) or not _is_int(item.get("qty")):
                return jsonify(error="each item needs a numeric price and an integer qty"), 400
        order_id = uuid.uuid4().hex
        db.hset(f"order:{order_id}", mapping={"status": "pending"})
        db.rpush(QUEUE, json.dumps({"id": order_id, "items": items}))
        return jsonify(id=order_id, status="pending"), 202

    @app.get("/orders/<order_id>")
    def get_order(order_id):
        data = db.hgetall(f"order:{order_id}")
        if not data:
            return jsonify(error="order not found"), 404
        return jsonify(id=order_id, **data)

    return app


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


app = None


def get_app():
    global app
    if app is None:
        app = create_app()
    return app

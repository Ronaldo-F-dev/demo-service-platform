import json

import fakeredis
import pytest

from app import QUEUE, create_app


@pytest.fixture
def redis_client():
    return fakeredis.FakeRedis(decode_responses=True)


@pytest.fixture
def client(redis_client):
    return create_app(redis_client).test_client()


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}


def test_ready_when_redis_answers(client):
    assert client.get("/ready").status_code == 200


def test_version_comes_from_the_environment(monkeypatch, redis_client):
    monkeypatch.setattr("app.VERSION", "1.2.3")
    assert create_app(redis_client).test_client().get("/version").get_json() == {"version": "1.2.3"}


def test_create_order_queues_the_job(client, redis_client):
    response = client.post("/orders", json={"items": [{"price": 10, "qty": 2}]})
    assert response.status_code == 202
    order_id = response.get_json()["id"]
    job = json.loads(redis_client.lpop(QUEUE))
    assert job["id"] == order_id
    assert redis_client.hget(f"order:{order_id}", "status") == "pending"


@pytest.mark.parametrize(
    "body",
    [None, {}, {"items": []}, {"items": [{"price": "x", "qty": 1}]}, {"items": [{"price": 1, "qty": 0}]},
     {"items": [{"price": -1, "qty": 1}]}, {"items": [{"price": True, "qty": 1}]}],
)
def test_invalid_orders_are_rejected(client, body):
    assert client.post("/orders", json=body).status_code == 400


def test_get_order_returns_the_stored_state(client, redis_client):
    redis_client.hset("order:abc", mapping={"status": "done", "total": "24.0"})
    assert client.get("/orders/abc").get_json() == {"id": "abc", "status": "done", "total": "24.0"}


def test_unknown_order_is_404(client):
    assert client.get("/orders/nope").status_code == 404

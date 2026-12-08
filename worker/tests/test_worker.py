import json

import fakeredis
import pytest

from worker import QUEUE, compute_total, process_one


@pytest.fixture
def db():
    return fakeredis.FakeRedis(decode_responses=True)


def test_compute_total_applies_the_vat():
    assert compute_total([{"price": 10, "qty": 2}, {"price": 5, "qty": 1}], vat_rate=0.2) == 30.0


def test_process_one_stores_the_result(db):
    db.rpush(QUEUE, json.dumps({"id": "a1", "items": [{"price": 10, "qty": 2}]}))
    assert process_one(db, timeout=1) == "a1"
    assert db.hgetall("order:a1") == {"status": "done", "total": "24.0"}


def test_process_one_returns_none_on_an_empty_queue(db):
    assert process_one(db, timeout=1) is None


def test_malformed_job_is_marked_failed(db):
    db.rpush(QUEUE, json.dumps({"id": "bad", "items": [{"price": 1}]}))
    process_one(db, timeout=1)
    assert db.hget("order:bad", "status") == "failed"

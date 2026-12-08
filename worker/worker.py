"""Service métier : lit les commandes dans la file Redis et calcule le total TTC."""
import json
import logging
import os
import signal
import time

import redis

QUEUE = "orders:queue"
VAT_RATE = float(os.environ.get("VAT_RATE", "0.20"))
log = logging.getLogger("worker")


def compute_total(items, vat_rate=VAT_RATE):
    subtotal = sum(item["price"] * item["qty"] for item in items)
    return round(subtotal * (1 + vat_rate), 2)


def process_one(db, timeout=1):
    """Traite une commande si la file en contient une. Renvoie son identifiant ou None."""
    popped = db.blpop(QUEUE, timeout=timeout)
    if popped is None:
        return None
    job = json.loads(popped[1])
    key = f"order:{job['id']}"
    try:
        db.hset(key, mapping={"status": "done", "total": str(compute_total(job["items"]))})
    except (KeyError, TypeError, ValueError):
        db.hset(key, mapping={"status": "failed"})
        log.exception("invalid job %s", job.get("id"))
    return job["id"]


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    db = redis.Redis.from_url(os.environ.get("REDIS_URL", "redis://redis:6379/0"), decode_responses=True)
    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    log.info("worker started")
    while running:
        try:
            process_one(db)
        except redis.RedisError:
            log.exception("redis unavailable, retrying")
            time.sleep(2)
    log.info("worker stopped")


if __name__ == "__main__":
    main()

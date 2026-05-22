import json
import logging
import time

from redis import Redis

from app.config import get_settings
from app.db import SessionLocal
from app.schemas import InferenceLogIn
from app.services.inference_logger import store_inference_log

logger = logging.getLogger(__name__)
STREAM_NAME = "inference.logs"
GROUP_NAME = "ingestion-workers"
CONSUMER_NAME = "worker-1"


def run() -> None:
    settings = get_settings()
    redis = Redis.from_url(settings.redis_url, decode_responses=True)
    try:
        redis.xgroup_create(STREAM_NAME, GROUP_NAME, id="0", mkstream=True)
    except Exception:
        pass

    while True:
        messages = redis.xreadgroup(GROUP_NAME, CONSUMER_NAME, {STREAM_NAME: ">"}, count=25, block=5000)
        if not messages:
            time.sleep(0.2)
            continue

        for _, entries in messages:
            for message_id, fields in entries:
                db = SessionLocal()
                try:
                    payload = InferenceLogIn(**json.loads(fields["payload"]))
                    store_inference_log(db, payload)
                    redis.xack(STREAM_NAME, GROUP_NAME, message_id)
                except Exception:
                    logger.exception("failed to process inference log event")
                    db.rollback()
                finally:
                    db.close()


if __name__ == "__main__":
    run()

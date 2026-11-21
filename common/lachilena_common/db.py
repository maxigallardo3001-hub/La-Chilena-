import logging

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import monitoring

from .logging_setup import log

logger = logging.getLogger("db")
READS = {"find", "aggregate", "count"}
WRITES = {"insert", "update", "delete", "findAndModify"}


class CommandLog(monitoring.CommandListener):
    def __init__(self):
        self.collections = {}

    def started(self, event):
        if event.command_name in READS | WRITES:
            self.collections[event.request_id] = event.command.get(event.command_name)

    def succeeded(self, event):
        collection = self.collections.pop(event.request_id, None)
        if collection is None:
            return
        reply = event.reply
        if event.command_name in ("find", "aggregate"):
            documents = len(reply.get("cursor", {}).get("firstBatch", []))
        else:
            documents = reply.get("n")
        log(logger, "db_write" if event.command_name in WRITES else "db_read", database=event.database_name,
            collection=collection, op=event.command_name, documents=documents,
            ms=round(event.duration_micros / 1000, 1))

    def failed(self, event):
        collection = self.collections.pop(event.request_id, None)
        if collection is not None:
            log(logger, "db_failed", database=event.database_name, collection=collection, op=event.command_name,
                error=event.failure.get("codeName", "error"))


def get_database(uri: str):
    client = AsyncIOMotorClient(uri, serverSelectionTimeoutMS=5000, appname="la-chilena",
                                event_listeners=[CommandLog()])
    return client.get_default_database()

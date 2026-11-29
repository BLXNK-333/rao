import logging

from .db.sync_db import SyncDB
from .export.builder import ReportBuilder
from ..enums import DispatcherType, EventType
from ..eventbus import EventBus, Subscriber


class BackendService:
    def __init__(self, sync_db: SyncDB, report_builder: ReportBuilder):
        self._logger = logging.getLogger(__name__)
        self.sync_db = sync_db
        self.report_builder = report_builder

        self.subscribe()

    def subscribe(self):
        subscriptions = [
            (EventType.VIEW.TERM.STOP, self.stop_signal)
        ]

        for event, callback in subscriptions:
            EventBus.subscribe(event, Subscriber(
                callback=callback, route_by=DispatcherType.COMMON
            ))

    def stop_signal(self):
        self._logger.warning("Эта кнопка пока не работает")



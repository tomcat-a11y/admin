import threading
import time
from datetime import date, timedelta
import json

from models.ip_order import get_days_use_value


class UseValueCacheUpdater:
    def __init__(self):
        self.interval = 60
        self.stop_event = threading.Event()

    def start(self):
        t = threading.Thread(target=self._update_cache_loop)
        t.start()

    def stop(self):
        self.stop_event.set()

    def _update_cache_loop(self):
        while not self.stop_event.is_set():
            today = date.today()
            last_week = today - timedelta(days=7)
            get_days_use_value(today, last_week)
            time.sleep(self.interval)

    def update_cache(self, after_date, before_date):
        self.cache = get_days_use_value(after_date, before_date)

    def get_cache(self):
        return self.cache


if __name__ == "__main__":
    u = UseValueCacheUpdater()
    u.start()

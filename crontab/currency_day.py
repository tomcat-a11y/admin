import datetime
import time
import threading

from models.ip_order import get_days_currency_record


class CurrencyRecordCacheUpdater:
    def __init__(self):
        self.time_zone_offset = 0  # 修改为您需要的时区偏移
        self.interval = 60  # 更新缓存的时间间隔，单位为秒
        self.today = datetime.date.today()
        self.stop_event = threading.Event()

    def start(self):
        t = threading.Thread(target=self._update_cache_loop)
        t.start()

    def stop(self):
        self.stop_event.set()

    def _update_cache_loop(self):
        while not self.stop_event.is_set():
            today = datetime.date.today()
            get_days_currency_record(today, today, self.time_zone_offset)
            time.sleep(self.interval)


if __name__ == '__main__':
    c = CurrencyRecordCacheUpdater()
    c.start()

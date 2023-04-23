from crontab.currency_day import CurrencyRecordCacheUpdater
from crontab.use_value_day import UseValueCacheUpdater


def run():
    u = UseValueCacheUpdater()
    u.start()

    c = CurrencyRecordCacheUpdater()
    c.start()
if __name__ == '__main__':
    run()
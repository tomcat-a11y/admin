import calendar
import datetime
import json
import os
import re
import time
import traceback
import pytz
import constants
import db

from decimal import Decimal
from dateutil.relativedelta import relativedelta
from redis import Redis

from constants import BASE_DIR
from utils import loggers, cache, timing_decorator


log = loggers.use("mysql", os.path.join(BASE_DIR, "log/ip_order.log"))


@timing_decorator
def get_payway_by_id(payway_id: int) -> dict:
    return db.mysql.get("SELECT * FROM t_payways WHERE id = %s AND deleted_on = 0", payway_id)


@timing_decorator
def get_payway(payway: str) -> dict:
    return db.mysql.get("SELECT * FROM t_payways WHERE payway = %s AND deleted_on = 0", payway)


@timing_decorator
def set_ip_order(
        uid: int,
        type: str,
        currency_type: str,
        currency: int,
        payway: str,
        pay_order: str,
        value: int,
        extra_value: int = 0,
        receive_currency: int = 0,
        status: int = 0,
        checksum: bool = True,
        valid: bool = False,
        is_inner: bool = False,
) -> int:
    """

    :param uid:
    :param type:
    :param currency_type:
    :param currency:
    :param receive_currency:
    :param payway:
    :param pay_order:
    :param amount:
    :param status:
    :param checksum:
    :param valid:
    :param is_inner:
    :return:    失败返回0  成功返回orderID
    """
    if type not in ["+", "-"]:
        return 0
    order_id = int(re.sub(r"-|:|\.| ", "", str(datetime.datetime.now()))) // 100
    last_order = db.mysql.get(
        """
        SELECT total_money, balance FROM t_ip_orders 
        WHERE deleted_on = 0 AND uid = %s AND status != 0 AND valid = true  ORDER BY orderid DESC LIMIT 1
    """,
        uid,
    )
    total_money, balance, amount = 0, 0, value + extra_value
    if last_order:
        if type == "+":
            total_money, balance = last_order["total_money"] + amount, last_order["balance"] + amount
        elif type == "-":
            total_money, balance = last_order["total_money"], last_order["balance"] - amount
    else:
        if type == "+":
            total_money, balance = amount, amount
        elif type == "-":
            total_money, balance = 0, -amount
    if balance < 0:
        return 0
    t = int(time.time())
    try:
        db.mysql.execute(
            """
            INSERT INTO t_ip_orders(orderid, created_on, modified_on, deleted_on, uid, `type`, currency_type, currency, 
            receive_currency, payway, pay_order, value, extra_value, amount, balance, total_money, status, checksum, valid, is_inner ) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
            order_id,
            t,
            t,
            0,
            uid,
            type,
            currency_type,
            currency,
            receive_currency,
            payway,
            pay_order,
            value,
            extra_value,
            amount,
            balance,
            total_money,
            status,
            checksum,
            valid,
            is_inner,
        )
        db.mysql.execute(
            """
            UPDATE t_users_info SET balance = %s, total_balance = %s, ex_balance = %s, modified_on = %s WHERE uid = %s
        """,
            balance,
            total_money,
            total_money - balance,
            t,
            uid,
        )
        return order_id
    except:
        log.error(traceback.format_exc())
        return 0


@timing_decorator
def get_all_ip_order(after_ts: int = None, before_ts: int = None) -> list:
    before_ts = int(time.time()) if before_ts is None else int(before_ts)  # 默认 当前时间
    after_ts = int(time.time() - 60 * 60 * 24 * 30) if after_ts is None else int(after_ts)  # 默认 30天前
    return db.mysql.query(
        """
        SELECT CAST(orderid AS CHAR) as orderid,  t_ip_orders.created_on, t_users.uid, email, t_ip_orders.type, currency_type, t_ip_orders.currency, 
        pay_order, value, t_ip_orders.extra_value, amount, balance, is_inner, note, en_note, text, pay_method FROM t_ip_orders 
        LEFT JOIN t_users ON t_users.uid = t_ip_orders.uid 
        LEFT JOIN t_payways ON t_payways.payway = t_ip_orders.payway 
        WHERE t_ip_orders.deleted_on = 0 AND status > 0 AND valid = 1 AND t_ip_orders.currency_type != '' 
        AND t_ip_orders.created_on BETWEEN %s AND %s AND t_ip_orders.payway != 'new user'  ORDER BY orderid DESC
    """,
        after_ts,
        before_ts,
    )


@timing_decorator
def get_amount_record() -> dict:
    value = db.mysql.get(
        """
        SELECT SUM(value) FROM t_ip_orders WHERE deleted_on = 0 
        AND status = 1 AND valid = 1 AND is_inner = 0 AND currency_type != '' AND currency_type != 'IP'
    """
    )["SUM(value)"]
    extra_value = db.mysql.get(
        """
        SELECT SUM(extra_value) FROM t_ip_orders WHERE deleted_on = 0
        AND status = 1 AND valid = 1 AND is_inner = 0 AND currency_type != '' AND currency_type != 'IP'
    """
    )["SUM(extra_value)"]
    not_inner = db.mysql.get(
        """
        SELECT SUM(amount) FROM t_ip_orders WHERE deleted_on = 0 
        AND status = 1 AND valid = 1 AND is_inner = 0 AND currency_type != '' 
    """
    )["SUM(amount)"]
    is_inner = db.mysql.get(
        """
        SELECT SUM(amount) FROM t_ip_orders WHERE deleted_on = 0 
        AND status = 1 AND valid = 1 AND is_inner = 1 AND currency_type != '' 
    """
    )["SUM(amount)"]
    return {
        # 'total': int(not_inner + is_inner),
        "value": int(value),
        "extra_value": int(extra_value),
        "not_inner": int(not_inner),
        "is_inner": int(is_inner),
    }


@timing_decorator
def get_currency_record() -> dict:
    total = \
        db.mysql.get("SELECT SUM(receive_currency) FROM t_ip_orders WHERE deleted_on = 0 AND status = 1 AND valid = 1")[
            "SUM(receive_currency)"
        ]
    return {"total": int(total)}


currency_return_interface = {"sum": 0, "credit_card_sum": 0, "alipay_sum": 0}


# 汇总 / 每日
@timing_decorator
def get_days_currency_record(
        after_date: datetime.date = None, before_date: datetime.date = None, time_zone_offset: int = 0
) -> dict:
    before_date = before_date or datetime.date.today()
    temp_date = after_date or (before_date - relativedelta(days=7))  # 默认7天
    date_dict = {}
    tz_offset = time_zone_offset * 60
    while temp_date <= before_date:
        date_dict[str(temp_date)] = get_days_currency_by_cache(temp_date, tz_offset)
        temp_date += datetime.timedelta(days=1)
    return date_dict


def get_days_currency_by_cache(day: datetime.date = None, time_zone_offset: int = 0) -> currency_return_interface:
    """
    return {"sum": 0, "credit_card_sum": 0, "alipay_sum": 0}
    """
    key = f"{constants.CURRENCY_DAY_CACHE_PREFIX_KEY}{time_zone_offset}_{day.strftime('%Y-%m-%d')}"
    # 如果查询的日期是今天，则不进行缓存查询，并且尝试删除一下缓存
    if day == datetime.date.today():
        try:
            db.redis.delete(key)
        except Exception as e:
            pass
        data_dict = {"sum": 0.0, "credit_card_sum": 0.0, "alipay_sum": 0.0}
        data = next(iter(get_days_currency_by_db(day)), None)
        if data is not None:
            data_dict.update({k: round(float(v.__float__()), 2) if isinstance(v, Decimal) else v for k, v in data.items()})
        return data_dict

    if db.redis.exists(key):
        return {k.decode(): float(v) if k != b"date" else v.decode() for k, v in db.redis.hgetall(key).items()}

    else:
        data = next(iter(get_days_currency_by_db(day)), None)
        data_dict = {"sum": 0.0, "credit_card_sum": 0.0, "alipay_sum": 0.0}
        log.info(f"get_days_currency_by_cache: {key} data:{data}")
        if data is not None:
            data_dict.update(
                {k: round(float(v.__float__()), 2) if isinstance(v, Decimal) else v for k, v in data.items()})
        db.redis.hmset(key, data_dict)
        return data_dict


def get_days_currency_by_db(day: datetime.date = None, tz_offset: int = 0) -> currency_return_interface:
    before_date = day + relativedelta(days=1)
    group = db.mysql.query(
        """
        SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') AS date,
        SUM(IF(pay_method = 101, receive_currency, 0)) AS credit_card_sum,  -- Stripe(credit card)
        SUM(IF(pay_method = 601, receive_currency, 0)) AS alipay_sum,       -- Alipa
        SUM(receive_currency) AS sum
        FROM t_ip_orders
        WHERE deleted_on = 0 AND status = 1 AND valid = 1
        AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') BETWEEN %s AND %s
        GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d');
    """,
        tz_offset,
        tz_offset,
        str(day),
        str(before_date),
        tz_offset,
    )
    return group


# 汇总 / 月度
@timing_decorator
def get_months_currency_record(
        after_month: datetime.date = None, before_month: datetime.date = None, time_zone_offset: int = 0
) -> currency_return_interface:
    before_month = before_month or datetime.date.today()
    before_month = datetime.date(
        year=before_month.year, month=before_month.month,
        day=calendar.monthrange(before_month.year, before_month.month)[1]
    )
    after_month = after_month or (before_month - relativedelta(months=6))  # 默认6个月
    temp_month = after_month = datetime.date(year=after_month.year, month=after_month.month, day=1)
    month_dict = {}
    tz_offset = time_zone_offset * 60
    while temp_month <= before_month:
        month_dict[f"{temp_month.year}-{temp_month.month:02d}"] = get_months_currency_by_cache(temp_month, tz_offset)
        temp_month += relativedelta(months=1)
    return month_dict


def get_months_currency_by_cache(month: datetime.date = None, time_zone_offset: int = 0) -> dict:
    """
    Get monthly currency data from cache.

    Args:
        after_month: A datetime.date object representing the start of the time range to query.
        before_month: A datetime.date object representing the end of the time range to query.
        time_zone_offset: The offset of the timezone, in hours.

    Returns:
        A dictionary containing the monthly currency data.
    """

    key = f"{constants.CURRENCY_MONTH_CACHE_PREFIX_KEY}{time_zone_offset}_{month.strftime('%Y-%m')}"
    if month.month == datetime.date.today().month:
        try:
            db.redis.delete(key)
        except Exception:
            pass
        data_dict = {"sum": 0, "credit_card_sum": 0, "alipay_sum": 0}
        data = next(iter(get_months_currency_by_db(month)), None)
        data_dict.update({k: round(float(v.__float__()), 2) if isinstance(v, Decimal) else v for k, v in data.items()})
        return data_dict

    if db.redis.exists(key):
        return {k.decode(): float(v) if k != b"month" else v.decode() for k, v in db.redis.hgetall(key).items()}
    else:
        data = next(iter(get_months_currency_by_db(month)), None)
        data_dict = {"sum": 0, "credit_card_sum": 0, "alipay_sum": 0}
        if data is not None:
            data_dict.update(
                {k: round(float(v.__float__()), 2) if isinstance(v, Decimal) else v for k, v in data.items()})
        db.redis.hmset(key, data_dict)
        return data_dict


def get_months_currency_by_db(after_month: datetime.date = None, tz_offset: int = 0):
    """
    Get monthly currency data from the database.

    Args:
        after_month: A datetime.date object representing the start of the time range to query.
        time_zone_offset: The offset of the timezone, in hours.

    Returns:
        A list of dictionaries containing the monthly currency data.
    """
    before_month = after_month + relativedelta(months=1)
    before_date = datetime.date(
        year=before_month.year, month=before_month.month,
        day=calendar.monthrange(before_month.year, before_month.month)[1]
    )
    after_date = datetime.date(year=after_month.year, month=after_month.month, day=1)
    group = db.mysql.query(
        """
        SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m') AS month, 
        SUM(IF(pay_method = 101, receive_currency, 0)) AS credit_card_sum,  -- Stripe(credit card)
        SUM(IF(pay_method = 601, receive_currency, 0)) AS alipay_sum,       -- Alipay
        SUM(receive_currency) AS sum
        FROM t_ip_orders 
        WHERE deleted_on = 0 AND status = 1 AND valid = 1  
        AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') BETWEEN %s AND %s
        GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m');
        """,
        tz_offset,
        tz_offset,
        str(after_date),
        str(before_date),
        tz_offset,
    )
    return group


def set_user_traffic_proxy_expired(uid, expired=True):
    t = int(time.time())
    try:
        effect = db.mysql.execute_rowcount(
            """
            UPDATE t_user_tokens SET expired = %s, modified_on = %s 
            WHERE uid = %s AND deleted_on = 0 AND la_id > 0 AND expired != %s
        """,
            expired,
            t,
            uid,
            expired,
        )
        return effect > 0
    except:
        traceback.print_exc()
        return False


@cache(120)
@timing_decorator
def get_order_data(order_id):
    return db.mysql.get(
        """
        SELECT tu.uid, CAST(orderid AS CHAR) as orderid, tio.created_on, tu.name as user_name, tu.email as user_email, text,
        tio.currency, pay_order, pay_method, value, tio.extra_value, note, en_note, price, service_fee, receive_currency FROM t_ip_orders tio 
        LEFT JOIN t_users tu on tio.uid = tu.uid 
        LEFT JOIN t_payways tp on tio.payway = tp.payway
        WHERE orderid = %s AND status = 1 AND valid = 1 AND tio.deleted_on = 0
    """,
        order_id,
    )


@cache(120)
@timing_decorator
def get_order_info_by_py_order(pay_order: str):
    return db.mysql.get(
        """
        SELECT * FROM t_orders_info WHERE deleted_on = 0 AND pay_order = %s
    """,
        pay_order,
    )


# PTC 日消耗
@timing_decorator
def get_days_use_value(
        after_date: datetime.date = None, before_date: datetime.date = None, is_exclude: bool = True,
        time_zone_offset: int = 0
) -> dict:
    before_date = before_date or datetime.date.today()
    temp_date = after_date = after_date or (before_date - relativedelta(days=7))  # 默认7天
    date_dict = {}

    tz_offset = time_zone_offset * 60

    while temp_date <= before_date:
        date_dict[str(temp_date)] = {
            # 'dynamic_ip': 0,
            # 'static_ip': 0,
            "static_private_data_center_ip": 0,
            "static_private_residential_ip": 0,
            "dynamic_traffic": 0,
            "static_traffic": 0,
            "static_data_center_traffic": 0,
        }
        date_dict[str(temp_date)] = get_days_user_value_by_cache(temp_date, tz_offset, is_exclude)
        temp_date += relativedelta(days=1)

    return date_dict


def get_days_user_value_by_cache(day, tz_offset, is_exclude):
    key = f"{constants.USE_VALUE_DAY_PREFIX_KEY}{tz_offset}_{day.strftime('%Y-%m-%d')}"

    if db.redis.exists(key):
        return {k.decode(): float(v) if k != b"date" else v.decode() for k, v in db.redis.hgetall(key).items()}

    else:
        data = next(iter(get_days_user_value_by_db(day, tz_offset, is_exclude)), None)
        data_dict = {
            # 'dynamic_ip': 0,
            # 'static_ip': 0,
            "static_private_data_center_ip": 0,
            "static_private_residential_ip": 0,
            "dynamic_traffic": 0,
            "static_traffic": 0,
            "static_data_center_traffic": 0,
        }
        if data is not None:
            data_dict.update(
                {k: round(float(v.__float__()), 2) if isinstance(v, Decimal) else v for k, v in data.items()})
        db.redis.hmset(key, data_dict)
        if int(day.day) == int(datetime.date.today().day):
            db.redis.expire(key, constants.CACHE_EXPIRE_TIME)
        return data_dict


def get_days_user_value_by_db(day, tz_offset, is_exclude: bool):
    before_date = day + relativedelta(days=1)
    exclude_uids = db.redis.lrange("internal_user_ids", 0, -1) if is_exclude else None
    exclude_uids_sql = f"AND uid not in ({','.join([uid.decode('utf-8') for uid in exclude_uids])})" if exclude_uids else ""
    return db.mysql.query(
        f"""-- sql
            SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') AS date, 
                SUM(CASE WHEN payway = 'buy' OR payway = 'buy_a_dynamic' THEN amount ELSE 0 END )           -- +动态IP创建金额
                - SUM(CASE WHEN payway = 'refund' OR payway = 'refund_a_dynamic' THEN amount ELSE 0 END )   -- -动态IP退款金额
                + SUM(CASE WHEN payway = 'repay' OR payway = 'repay_dynamic' THEN amount ELSE 0 END )       -- +动态IP重新扣款金额
                AS dynamic_ip,     -- 动态IP消耗金额
    #             SUM(CASE WHEN payway IN ('buy_a_static', 'buy_static', 'buy_azure_ip') THEN amount ELSE 0 END )             -- +静态IP创建金额
    #             - SUM(CASE WHEN payway IN ('refund_a_static', 'refund_static', 'refund_azure_ip') THEN amount ELSE 0 END )  -- -静态IP退款金额
    #             + SUM(CASE WHEN payway = 'repay_a_static' OR payway = 'repay_static' THEN amount ELSE 0 END )               -- +静态IP重新扣款金额
    #             AS static_ip,      -- 静态IP消耗金额

                SUM(CASE WHEN payway = 'buy_data_center_private_static_ip' THEN amount ELSE 0 END )       -- +静态私有数据中心IP创建金额
                - SUM(CASE WHEN payway = 'refund_data_center_private_static_ip' THEN amount ELSE 0 END )  -- -静态私有数据中心IP退款金额
                AS static_private_data_center_ip,      -- 静态私有数据中心IP消耗金额
                SUM(CASE WHEN payway = 'buy_residential_private_static_ip' THEN amount ELSE 0 END )       -- +静态私有住宅IP创建金额
                - SUM(CASE WHEN payway = 'refund_residential_private_static_ip' THEN amount ELSE 0 END )  -- -静态私有住宅IP退款金额
                AS static_private_residential_ip,      -- 静态私有住宅IP消耗金额

                SUM(CASE WHEN payway = 'buy_1g_dynamic_traffic' THEN amount ELSE 0 END ) AS dynamic_traffic,    -- 动态流量消耗金额  
                SUM(CASE WHEN payway = 'buy_1g_static_traffic' THEN amount ELSE 0 END ) AS static_traffic,       -- 静态流量(住宅)消耗金额
                SUM(CASE WHEN payway = 'buy_1g_static_data_center_traffic' THEN amount ELSE 0 END ) AS static_data_center_traffic       -- 静态流量(机房)消耗金额
            FROM t_ip_orders
            WHERE deleted_on = 0  AND status = 1 AND valid = 1 {exclude_uids_sql}

            AND NOT (traffic_usage > 0 AND created_on BETWEEN 1639072800 AND 1639198800)  -- 排除redis 出错那天

            AND payway IN ('buy', 'refund', 'repay',                                -- 旧版动态IP代理的 创建、退款、重新扣款
                           'buy_a_dynamic', 'refund_a_dynamic', 'repay_a_dynamic',  -- 动态IP代理的 创建、退款、重新扣款
                           'buy_static', 'refund_static', 'repay_static',           -- 旧版静态IP代理的 创建、退款、重新扣款
                           'buy_a_static', 'refund_a_static', 'repay_a_static',     -- 静态IP代理的 创建、退款、重新扣款
                           'buy_data_center_private_static_ip', 'refund_data_center_private_static_ip',     -- 静态数据中心私有代理 创建 退款
                           'buy_residential_private_static_ip', 'refund_residential_private_static_ip'      -- 静态住宅私代理 创建退款
                           'buy_azure_ip', 'refund_azure_ip',                       -- Azure静态IP 创建、退款
                           'buy_1g_dynamic_traffic', 'buy_1g_static_traffic',       -- 动态流量代理的扣款    -- 静态流量(住宅)代理的扣款
                           'buy_1g_static_data_center_traffic')                     -- 静态流量(机房)代理的扣款
            AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') BETWEEN %s AND %s
            GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d');
        """,
        tz_offset,
        tz_offset,
        str(day),
        str(before_date),
        tz_offset,
    )

# PTC 消耗 月度
@timing_decorator
def get_months_use_value(
        after_month: datetime.date = None, before_month: datetime.date = None, is_exclude: bool = True,
        time_zone_offset: int = 0
) -> dict:
    before_month = before_month or datetime.date.today()
    before_month = datetime.date(
        year=before_month.year, month=before_month.month,
        day=calendar.monthrange(before_month.year, before_month.month)[1]
    )
    after_month = after_month or (before_month - relativedelta(months=6))  # 默认6个月
    temp_month = after_month = datetime.date(year=after_month.year, month=after_month.month, day=1)
    month_dict = {}
    tz_offset = time_zone_offset * 60

    while temp_month <= before_month:
        month_dict[f"{temp_month.year}-{temp_month.month:02d}"] = {
            "dynamic_ip": 0,
            "static_ip": 0,
            "static_private_data_center_ip": 0,
            "static_private_residential_ip": 0,
            "dynamic_traffic": 0,
            "static_traffic": 0,
            "static_data_center_traffic": 0,
        }
        month_dict[f"{temp_month.year}-{temp_month.month:02d}"] = get_months_use_value_by_cache(temp_month, tz_offset,
                                                                                                is_exclude)
        temp_month += relativedelta(months=1)
    return month_dict


def get_months_use_value_by_cache(month: datetime.date, tz_offset: int = 0, is_exclude: bool = True) -> dict:
    key = f"{constants.USE_VALUE_MONTH_PREFIX_KEY}{tz_offset}_{month.strftime('%Y-%m')}"

    if db.redis.exists(key):
        return {k.decode(): float(v) if k != b"date" else v.decode() for k, v in db.redis.hgetall(key).items()}

    else:
        data = next(iter(get_months_use_value_by_db(month, tz_offset, is_exclude)), None)
        data_dict = {
            # 'dynamic_ip': 0,
            # 'static_ip': 0,
            "static_private_data_center_ip": 0,
            "static_private_residential_ip": 0,
            "dynamic_traffic": 0,
            "static_traffic": 0,
            "static_data_center_traffic": 0,
        }
        if data is not None:
            data_dict.update({k: round(float(v.__float__()), 2) if isinstance(v, Decimal) else v for k, v in data.items()})
        db.redis.hmset(key, data_dict)

        if int(month.month) == int(datetime.date.today().month):
            db.redis.expire(key, constants.CACHE_EXPIRE_TIME)
        return data_dict


def get_months_use_value_by_db(month: datetime.date, tz_offset: int = 0, is_exclude: bool = True) -> dict:
    before_month = month + relativedelta(months=1)
    exclude_uids = db.redis.lrange("internal_user_ids", 0, -1) if is_exclude else None
    exclude_uids_sql = f"AND uid not in ({','.join([uid.decode('utf-8') for uid in exclude_uids])})" if exclude_uids else ""
    group = db.mysql.query(
        f"""-- sql
            SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m') AS date, 
                SUM(CASE WHEN payway = 'buy' OR payway = 'buy_a_dynamic' THEN amount ELSE 0 END )           -- +动态IP创建金额
                - SUM(CASE WHEN payway = 'refund' OR payway = 'refund_a_dynamic' THEN amount ELSE 0 END )   -- -动态IP退款金额
                + SUM(CASE WHEN payway = 'repay' OR payway = 'repay_dynamic' THEN amount ELSE 0 END )       -- +动态IP重新扣款金额
                AS dynamic_ip,     -- 动态IP消耗金额
    #             SUM(CASE WHEN payway IN ('buy_a_static', 'buy_static', 'buy_azure_ip') THEN amount ELSE 0 END )             -- +静态IP创建金额
    #             - SUM(CASE WHEN payway IN ('refund_a_static', 'refund_static', 'refund_azure_ip') THEN amount ELSE 0 END )  -- -静态IP退款金额
    #             + SUM(CASE WHEN payway = 'repay_a_static' OR payway = 'repay_static' THEN amount ELSE 0 END )               -- +静态IP重新扣款金额
    #             AS static_ip,      -- 静态IP消耗金额

                SUM(CASE WHEN payway = 'buy_data_center_private_static_ip' THEN amount ELSE 0 END )       -- +静态私有数据中心IP创建金额
                - SUM(CASE WHEN payway = 'refund_data_center_private_static_ip' THEN amount ELSE 0 END )  -- -静态私有数据中心IP退款金额
                AS static_private_data_center_ip,      -- 静态私有数据中心IP消耗金额
                SUM(CASE WHEN payway = 'buy_residential_private_static_ip' THEN amount ELSE 0 END )       -- +静态私有住宅IP创建金额
                - SUM(CASE WHEN payway = 'refund_residential_private_static_ip' THEN amount ELSE 0 END )  -- -静态私有住宅IP退款金额
                AS static_private_residential_ip,      -- 静态私有住宅IP消耗金额

                SUM(CASE WHEN payway = 'buy_1g_dynamic_traffic' THEN amount ELSE 0 END ) AS dynamic_traffic,           -- 动态流量消耗金额  
                SUM(CASE WHEN payway = 'buy_1g_static_traffic' THEN amount ELSE 0 END ) AS static_traffic,            -- 静态流量(住宅)消耗金额
                SUM(CASE WHEN payway = 'buy_1g_static_data_center_traffic' THEN amount ELSE 0 END ) AS static_data_center_traffic            -- 静态流量(机房)消耗金额
            FROM t_ip_orders
            WHERE deleted_on = 0  AND status = 1 AND valid = 1 {exclude_uids_sql}

            AND NOT (traffic_usage > 0 AND created_on BETWEEN 1639072800 AND 1639198800)  -- 排除redis 出错那天

            AND payway IN ('buy', 'refund', 'repay',                                -- 旧版动态IP代理的 创建、退款、重新扣款
                           'buy_a_dynamic', 'refund_a_dynamic', 'repay_a_dynamic',  -- 动态IP代理的 创建、退款、重新扣款
                           'buy_static', 'refund_static', 'repay_static',           -- 旧版静态IP代理的 创建、退款、重新扣款
                           'buy_a_static', 'refund_a_static', 'repay_a_static',     -- 静态IP代理的 创建、退款、重新扣款
                           'buy_data_center_private_static_ip', 'refund_data_center_private_static_ip',     -- 静态数据中心私有代理 创建 退款
                           'buy_residential_private_static_ip', 'refund_residential_private_static_ip'      -- 静态住宅私代理 创建退款
                           'buy_azure_ip', 'refund_azure_ip',                       -- Azure静态IP 创建、退款
                           'buy_1g_dynamic_traffic', 'buy_1g_static_traffic',       -- 动态流量代理的扣款      -- 静态流量(住宅)代理的扣款
                           'buy_1g_static_data_center_traffic')                     -- 静态流量(机房)代理的扣款
            AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') BETWEEN %s AND %s
            GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m');
        """,
        tz_offset,
        tz_offset,
        str(month),
        str(before_month),
        tz_offset,
    )
    return group



@cache(120)
def get_days_retention_rate_by_charge(days: int = 5, time_zone_offset: int = 0) -> dict:
    today = (
            datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    ).date()  # date.today()
    days_dict = {
        datetime.date.isoformat(today + relativedelta(days=-i)): {"num": 0, "one_charge": 0, "more_charge": 0}
        for i in range(days)
    }
    data = db.mysql.query(
        """
        SELECT tio.uid, FROM_UNIXTIME(tu.created_on - %s,'%%Y-%%m-%%d') AS register_date, 
        COUNT(IF(tio.deleted_on = 0 AND tio.status = 1 AND tio.valid = 1 AND tio.pay_order != '', 1, NULL)) AS num 
        FROM t_users tu
        LEFT JOIN t_ip_orders tio ON tio.uid = tu.uid
        WHERE tu.deleted_on = 0 
        AND FROM_UNIXTIME(tu.created_on + %s,'%%Y-%%m-%%d') > DATE(%s)
        GROUP BY tio.uid, register_date
    """,
        time_zone_offset * 60,
        time_zone_offset * 60,
        datetime.date.isoformat(today + relativedelta(days=-days)),
    )
    for d in data:
        if d["register_date"] in days_dict.keys():
            days_dict[d["register_date"]]["num"] += 1
            if d["num"] > 0:
                days_dict[d["register_date"]]["one_charge"] += 1
            if d["num"] > 1:
                days_dict[d["register_date"]]["more_charge"] += 1
    return days_dict


@cache(120)
def get_months_retention_rate_by_charge(months: int = 6, time_zone_offset: int = 0) -> dict:
    today = (
            datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    ).date()  # date.today()
    d = today - relativedelta(months=months)
    months_start = datetime.date(d.year, d.month, 1)
    months_dict = {
        (today + relativedelta(months=-i)).strftime("%Y-%m"): {"num": 0, "one_charge": 0, "more_charge": 0}
        for i in range(months)
    }
    data = db.mysql.query(
        """
        SELECT tio.uid, FROM_UNIXTIME(tu.created_on - %s,'%%Y-%%m') AS register_date, 
        COUNT(IF(tio.deleted_on = 0 AND tio.status = 1 AND tio.valid = 1 AND tio.pay_order != '', 1, NULL)) AS num 
        FROM t_users tu
        LEFT JOIN t_ip_orders tio ON tio.uid = tu.uid
        WHERE tu.deleted_on = 0 
        AND FROM_UNIXTIME(tu.created_on + %s,'%%Y-%%m-%%d') > DATE(%s)
        GROUP BY tio.uid, register_date
    """,
        time_zone_offset * 60,
        time_zone_offset * 60,
        datetime.date.isoformat(months_start),
    )
    for d in data:
        if d["register_date"] in months_dict.keys():
            months_dict[d["register_date"]]["num"] += 1
            if d["num"] > 0:
                months_dict[d["register_date"]]["one_charge"] += 1
            if d["num"] > 1:
                months_dict[d["register_date"]]["more_charge"] += 1
    return months_dict


@cache(120)
def get_used_months_contrast(months: int = 2, time_zone_offset: int = 0, is_exclude: bool = True):
    today = (
            datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    ).date()  # date.today()
    months_dict = {
        (today + relativedelta(months=-i)).strftime("%Y-%m"): {i + 1: None for i in range(31)} for i in range(months)
    }
    tz_offset = time_zone_offset * 60
    exclude_uids = db.redis.lrange("internal_user_ids", 0, -1) if is_exclude else None
    exclude_uids_sql = f"AND uid not in ({','.join([uid.decode('utf-8') for uid in exclude_uids])})" if exclude_uids else ""
    group = db.mysql.query(
        f"""
        SELECT 
            FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') AS date,  
            SUM(CASE WHEN type = '-' THEN amount ELSE -1 * amount END ) AS value
        FROM t_ip_orders
        WHERE deleted_on = 0  AND status = 1 AND valid = 1 {exclude_uids_sql}
        AND payway IN ('buy', 'refund', 'repay',                                -- 旧版动态IP代理的 创建、退款、重新扣款
                       'buy_a_dynamic', 'refund_a_dynamic', 'repay_a_dynamic',  -- 动态IP代理的 创建、退款、重新扣款
                       'buy_static', 'refund_static', 'repay_static',           -- 旧版静态IP代理的 创建、退款、重新扣款
                       'buy_a_static', 'refund_a_static', 'repay_a_static',     -- 静态IP代理的 创建、退款、重新扣款
                       'buy_data_center_private_static_ip', 'refund_data_center_private_static_ip',     -- 静态数据中心私有代理 创建 退款
                       'buy_residential_private_static_ip', 'refund_residential_private_static_ip'      -- 静态住宅私代理 创建退款
                       'buy_azure_ip', 'refund_azure_ip',                       -- Azure静态IP 创建、退款
                       'buy_1g_dynamic_traffic', 'buy_1g_static_traffic',       -- 动态流量代理的扣款    -- 静态流量(住宅)代理的扣款
                       'buy_1g_static_data_center_traffic')                     -- 静态流量(机房)代理的扣款
        AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m') in %s
        GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d');
    """,
        tz_offset,
        tz_offset,
        tuple(months_dict.keys()),
        tz_offset,
    )
    for i in group:
        date_split = i["date"].split("-")
        month_str = f"{date_split[0]}-{date_split[1]}"
        if month_str in months_dict:
            months_dict[month_str][int(date_split[2])] = float(i["value"] / 1000)
    return months_dict


@cache(120)
def get_charge_months_contrast(months: int = 2, time_zone_offset: int = 0):
    today = (
            datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    ).date()  # date.today()
    months_dict = {
        (today + relativedelta(months=-i)).strftime("%Y-%m"): {i + 1: None for i in range(31)} for i in range(months)
    }
    tz_offset = time_zone_offset * 60
    group = db.mysql.query(
        """
        SELECT 
            FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') AS date, 
            SUM(receive_currency) AS value
        FROM t_ip_orders 
        WHERE deleted_on = 0 AND status = 1 AND valid = 1  
        AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m') in %s
        GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d');
    """,
        tz_offset,
        tz_offset,
        tuple(months_dict.keys()),
        tz_offset,
    )
    for i in group:
        date_split = i["date"].split("-")
        month_str = f"{date_split[0]}-{date_split[1]}"
        if month_str in months_dict:
            months_dict[month_str][int(date_split[2])] = float(i["value"])
    return months_dict

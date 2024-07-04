import json
import os
import time
from decimal import Decimal

import pytz
import ipaddress
from typing import Union, Optional, List
from datetime import date, timedelta

import requests
from dateutil.relativedelta import relativedelta
import traceback
import constants
import db
from copy import deepcopy
from utils import loggers, cache, timing_decorator
import datetime

log = loggers.use("service_proxy.log", os.path.join(constants.BASE_DIR, "log/service_proxy.log"))


def get_ip_by_id(ip_id: int) -> dict:
    return db.mysql.get(""" SELECT id, ip_addr FROM t_ips WHERE id = %s """, ip_id)


def get_ip_by_ip_addr(ip_addr) -> dict:
    ip_addr = ipaddress.ip_address(ip_addr)
    return db.mysql.get(""" SELECT id, ip_addr FROM t_ips WHERE ip_addr = %s LIMIT 1 """, int(ip_addr))


def get_user_token_by_username_and_password(username: str, password: str) -> dict:
    return db.mysql.get(
        """
        SELECT t_user_tokens.created_on, pi_id, CAST(CONV(ip_address, 16, 10) AS SIGNED) AS ip_addr, pm_id,
        t_user_tokens.username, t_user_tokens.passwd, network, online, status, health,
        t_geo_country.name as country_name, t_geo_country.code as country_code,
        t_geo_state.name as state_name, t_geo_state.code as state_code,
        t_geo_city.name as city_name  FROM t_user_tokens
        LEFT JOIN t_proxy_ips ON t_user_tokens.pi_id = t_proxy_ips.id
        LEFT JOIN t_ips ON t_proxy_ips.ip_id = t_ips.id
        LEFT JOIN t_geo_country ON t_proxy_ips.country_id = t_geo_country.id
        LEFT JOIN t_geo_state ON t_proxy_ips.state_id = t_geo_state.id
        LEFT JOIN t_geo_city ON t_proxy_ips.city_id = t_geo_city.id
        WHERE t_user_tokens.username = %s AND passwd = %s AND t_proxy_ips.deleted_on = 0
        AND t_user_tokens.deleted_on = 0 AND network != 'rdp'
    """,
        username,
        password,
    )


def get_proxies_by_pm_id(pm_id: int) -> list:
    return db.mysql.query(
        """
        SELECT t_proxy_ips.id, INET_NTOA(ip_addr) AS ip_addr, username, password, t_proxy_ips.created_on,
        pm_id, port, forward_port, t_geo_country.name AS country_name, t_geo_country.code AS country_code,
        t_geo_state.name AS state_name, t_geo_state.code AS state_code, t_geo_city.name AS city_name FROM t_proxy_ips
        LEFT JOIN t_ips ON t_proxy_ips.ip_id = t_ips.id
        LEFT JOIN t_geo_country ON t_proxy_ips.country_id = t_geo_country.id
        LEFT JOIN t_geo_state ON t_proxy_ips.state_id = t_geo_state.id
        LEFT JOIN t_geo_city ON t_proxy_ips.city_id = t_geo_city.id
        WHERE t_proxy_ips.deleted_on = 0 AND online = 1 AND status = 1 AND pm_id = %s
    """,
        pm_id,
    )


def get_proxies_by_ids(ids: Union[list, tuple]) -> list:
    if len(ids) == 0:
        return []
    return db.mysql.query(f"SELECT * FROM t_proxy_ips WHERE deleted_on = 0 AND id IN %s", ids)


def change_proxy_status(id: int, online: int, status: int, health: int) -> bool:
    t = int(time.time())
    try:
        effect = db.mysql.execute_rowcount(
            """
            UPDATE t_proxy_ips SET modified_on = %s, online = %s, status = %s, health = %s
            WHERE deleted_on = 0 AND id = %s
        """,
            t,
            online,
            status,
            health,
            id,
        )
        return effect > 0
    except:
        log.error(traceback.format_exc())
        return False


def get_all_machines() -> list:
    return db.mysql.query(
        """
        SELECT t_proxy_machines.id, CAST(CONV(ip_address, 16, 10) AS SIGNED) AS ip_addr,
        t_proxy_machines.created_on, forward_port_start, forward_port_end,
        t_proxy_suppliers.name AS suppliers, only_http, self_check, fault FROM t_proxy_machines
        LEFT JOIN t_proxy_suppliers ON t_proxy_machines.ps_id = t_proxy_suppliers.id
        LEFT JOIN t_ips ON t_proxy_machines.ip_id = t_ips.id
        WHERE t_proxy_machines.deleted_on = 0
    """
    )


def get_all_suppliers() -> list:
    return db.mysql.query(""" SELECT * FROM t_proxy_suppliers WHERE deleted_on = 0 """)


def get_machines_by_supplier(supplier: str) -> list:
    return db.mysql.query(
        """
        SELECT t_proxy_machines.id, CAST(CONV(ip_address, 16, 10) AS SIGNED) AS ip_addr, is_linux, forward_port_start, forward_port_end,
        t_proxy_suppliers.name as suppliers, only_http, self_check, fault  FROM t_proxy_machines
        LEFT JOIN t_proxy_suppliers ON t_proxy_machines.ps_id = t_proxy_suppliers.id
        LEFT JOIN t_ips ON t_proxy_machines.ip_id = t_ips.id
        WHERE t_proxy_machines.deleted_on = 0 AND t_proxy_suppliers.deleted_on = 0 AND t_proxy_suppliers.name = %s
    """,
        supplier,
    )


def get_machines_by_ps_id(ps_id: int) -> list:
    return db.mysql.query(
        """
        SELECT t_proxy_machines.id, CAST(CONV(ip_address, 16, 10) AS SIGNED) AS ip_addr,
        t_proxy_machines.created_on, forward_port_start, forward_port_end, t_proxy_suppliers.name as suppliers,
        only_http, self_check, fault, public_ip, vm_name FROM t_proxy_machines
        LEFT JOIN t_proxy_suppliers ON t_proxy_machines.ps_id = t_proxy_suppliers.id
        LEFT JOIN t_ips ON t_proxy_machines.ip_id = t_ips.id
        WHERE t_proxy_machines.deleted_on = 0 AND ps_id = %s
    """,
        ps_id,
    )


def get_login_records(uid):
    query = """
                         select t_user_logs.id,email  ,t_user_logs.created_on,client_ip from t_user_logs left join t_users using(uid) where
                 uid = %s and (log_type_id=2 or log_type_id = 12 and msg like '%%POST%%' )  order by id desc 

    """
    return db.mysql.query(query, uid)

def get_tokens_from_uid(uid:int):
    query = """
     SELECT t_proxy_ips.id, email, t_user_tokens.created_on, t_user_tokens.deleted_on, t_user_tokens.modified_on, is_api,
        t_user_tokens.username, t_user_tokens.passwd, url, t_proxy_ips.forward_port, t_user_tokens.is_static, life_time,
        network, INET_NTOA(ip_addr) AS ip_addr, pm_id, expired, online, status, health, refund, pm_id,
        req_usage_amount, resp_usage_amount, traffic_usage,
-- 				la_id, 
-- 				case when not is_static and la_id=0 then 150 else cost end as cost,
				if(not is_static and la_id=0,150,if(is_static and la_id =0,cc,cost)) as cost,
				 source, data_center, is_deleted,
        t_proxy_suppliers.name AS supplier,
        t_proxy_ips.created_on as proxy_created_on, t_proxy_ips.modified_on as proxy_modified_on,
        t_proxy_ips.country_id, t_geo_country.name as country_name, t_geo_country.code as country_code,
        t_proxy_ips.state_id, t_geo_state.name as state_name, t_geo_state.code as state_code,
        t_proxy_ips.city_id, t_geo_city.name as city_name  FROM t_user_tokens
        LEFT JOIN t_proxy_ips ON t_proxy_ips.id = t_user_tokens.pi_id
				left join (select ut_id,sum(value) cc from t_ip_orders where uid = %s and status >0 and ut_id >0 group by ut_id) tt
				 on ut_id=t_user_tokens.id
        LEFT JOIN t_ips ON t_ips.id = t_proxy_ips.ip_id
        LEFT JOIN t_geo_country ON t_proxy_ips.country_id = t_geo_country.id
        LEFT JOIN t_geo_state ON t_proxy_ips.state_id = t_geo_state.id
        LEFT JOIN t_geo_city ON t_proxy_ips.city_id = t_geo_city.id
        LEFT JOIN t_users ON t_users.uid = t_user_tokens.uid
        LEFT JOIN t_proxy_suppliers ON t_user_tokens.ps_id = t_proxy_suppliers.id
        WHERE t_user_tokens.uid = %s
    """
    return db.mysql.query(query, uid,uid)

def get_all_user_tokens(
    after_ts: int = None,
    before_ts: int = None,
    is_static: bool = None,
    is_traffic: bool = None,
    is_api: bool = None,
    source_in: list = None,
    is_data_center: bool = None,
) -> list:
    before_ts = int(time.time()) if before_ts is None else int(before_ts)  # 默认 当前时间
    after_ts = int(time.time() - 60 * 60 * 24 * 30) if after_ts is None else int(after_ts)  # 默认 30天前
    source_in_sql = ""
    if source_in is not None:
        source_in_str = ",".join([f"'{i}'" for i in source_in])
        source_in_sql = f" AND source in ( {source_in_str} ) "
    return db.mysql.query(
        f"""
        SELECT t_proxy_ips.id, email, t_user_tokens.created_on, t_user_tokens.deleted_on, t_user_tokens.modified_on, is_api,
        t_user_tokens.username, t_user_tokens.passwd, url, t_proxy_ips.forward_port, t_user_tokens.is_static, life_time,
        network, INET_NTOA(ip_addr) AS ip_addr, pm_id, expired, online, status, health, refund, pm_id,
        req_usage_amount, resp_usage_amount, traffic_usage, cost, source, data_center, is_deleted,
        t_proxy_suppliers.name AS supplier,
        t_proxy_ips.created_on as proxy_created_on, t_proxy_ips.modified_on as proxy_modified_on,
        t_proxy_ips.country_id, t_geo_country.name as country_name, t_geo_country.code as country_code,
        t_proxy_ips.state_id, t_geo_state.name as state_name, t_geo_state.code as state_code,
        t_proxy_ips.city_id, t_geo_city.name as city_name  FROM t_user_tokens
        LEFT JOIN t_proxy_ips ON t_proxy_ips.id = t_user_tokens.pi_id
        LEFT JOIN t_ips ON t_ips.id = t_proxy_ips.ip_id
        LEFT JOIN t_geo_country ON t_proxy_ips.country_id = t_geo_country.id
        LEFT JOIN t_geo_state ON t_proxy_ips.state_id = t_geo_state.id
        LEFT JOIN t_geo_city ON t_proxy_ips.city_id = t_geo_city.id
        LEFT JOIN t_users ON t_users.uid = t_user_tokens.uid
        LEFT JOIN t_proxy_suppliers ON t_user_tokens.ps_id = t_proxy_suppliers.id
        WHERE t_proxy_ips.deleted_on = 0
        AND (%s OR t_user_tokens.is_static = %s)  -- is static
        AND (%s OR ((%s AND la_id = 0) OR (%s AND la_id > 0)))  -- is traffic
        AND (%s OR is_api = %s )  -- is api
        AND (%s OR data_center = %s )  -- is data center
        AND network != 'rdp' {source_in_sql}
        AND t_user_tokens.created_on BETWEEN %s AND %s ORDER BY t_user_tokens.created_on DESC
    """,
        is_static is None,
        bool(is_static),
        is_traffic is None,
        not bool(is_traffic),
        bool(is_traffic),
        is_api is None,
        bool(is_api),
        is_data_center is None,
        bool(is_data_center),
        after_ts,
        before_ts,
    )


def get_911_machines_condition() -> dict:
    t = int(time.time())
    accounts = {
        account["pm_id"]: {"username": account["username"], "balance": account["balance"], "t": account["modified_on"]}
        for account in db.mysql.query(""" SELECT * FROM t_911_accounts WHERE deleted_on = 0 """)
    }
    machines_condition_in_redis = db.redis.hgetall("machines_of_911")
    if machines_condition_in_redis:
        machines_condition = {
            int(key.decode("utf-8").replace("911_machine_", "")): {
                "free_port_num": int(machines_condition_in_redis[key]),
                "free_port_list": sorted([int(i) for i in db.redis.lrange(key, 0, -1)]),
                "account": accounts[int(key.decode("utf-8").replace("911_machine_", ""))]
                if int(key.decode("utf-8").replace("911_machine_", "")) in accounts
                else None,
            }
            for key in machines_condition_in_redis.keys()
            if int(machines_condition_in_redis[key]) >= 0
        }
    else:
        machines = db.mysql.query(
            """
            SELECT t_proxy_machines.id AS id, forward_port_start, forward_port_end FROM t_proxy_machines
            LEFT JOIN t_proxy_suppliers ON t_proxy_machines.ps_id = t_proxy_suppliers.id
            WHERE t_proxy_machines.deleted_on = 0 AND t_proxy_suppliers.name = '911'
        """
        )
        machines_condition = {}
        for machine in machines:
            using_ports = [
                i["forward_port"]
                for i in db.mysql.query(
                    """
                SELECT pm_id, forward_port FROM t_proxy_ips
                WHERE deleted_on = 0 AND online = 1 AND status = 1 AND pm_id = %s
            """,
                    machine["id"],
                )
            ]
            free_ports = list(set(range(machine["forward_port_end"], machine["forward_port_start"] + 1)) - set(using_ports))
            free_ports.sort()
            machines_condition[machine["id"]] = {
                "free_port_num": machine["forward_port_end"] - machine["forward_port_start"] + 1 - len(using_ports),
                "free_port_list": free_ports,
                "public"
                "account": {"username": machine["username"], "balance": machine["balance"], "t": machine["balance_t"]}
                if "username" in machines
                else {"username": None, "balance": -1, "t": t},
            }
    return machines_condition


def set_machine_fault(machine_id, fault) -> bool:
    """
    设置机器是否故障
    :param machine_id:
    :param fault:
    :return:
    """
    t = int(time.time())
    try:
        effect = db.mysql.execute_rowcount(
            "UPDATE t_proxy_machines SET modified_on = %s, fault = %s " "WHERE deleted_on = 0 AND id = %s",
            t,
            fault,
            machine_id,
        )
        return effect > 0
    except:
        log.error(traceback.format_exc())
        return False


def get_machine_using_forward_port(machine_id: int) -> list:
    """
    获取每个机器当前被使用的端口
    :param machine_id:  机器的ID
    :return: 返回端口整形列表  eg: [4001, 4003, ...]
    """
    def test_url(pm_id):
        unhealth_ids = []
        using_port_dicts = db.mysql.query(
            """
            SELECT forward_port,id FROM t_proxy_ips WHERE deleted_on = 0 AND online = 1 AND status = 1 AND pm_id = %s
        """,
            machine_id,
        )
        test_url(pm_id, )
        ports = [(using_port_dict["forward_port"],using_port_dict["id"]) for using_port_dict in using_port_dicts]
        for port,pi_id in ports:
            ips = db.mysql.query("select ip from t_ips where id in (select ip_id from t_proxy_machines where id = %s) limit 1", pm_id)
            proxy = f"http://{ips[0]['ip']}:{port}"
            proxies = {
                "http": proxy,
                "https": proxy,
            }
            try:
                resp = requests.get("https://google.com", proxies=proxies,timeout=5)
                if resp.status_code == 200:
                    return True
                else:
                    unhealth_ids.append(pi_id)
            except:
                unhealth_ids.append(pi_id)
        if unhealth_ids:
            db.mysql.execute("update t_proxy_ips set status = 0,online=0  where id in (%s)", ",".join([str(i) for i in unhealth_ids]))
            db.mysql.execute("update t_user_tokens set expired=1 where pi_id in (%s)", ",".join([str(i) for i in unhealth_ids]))


    # 满足正在使用的端口的条件： 1 未过期（online = 1）；  2 当初请求开端口时返回成功（status = 1）
    test_url(machine_id)
    using_port_dicts = db.mysql.query(
        """
        SELECT forward_port,id FROM t_proxy_ips WHERE deleted_on = 0 AND online = 1 AND status = 1 AND pm_id = %s
    """,
        machine_id,
    )
    return [using_port_dict["forward_port"] for using_port_dict in using_port_dicts]


@cache(120)
def get_24h_summary(time_zone_offset: int = 0) -> dict:
    hour, now = 24, datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    before_24h_dict = {(now + relativedelta(hours=-i)).strftime("%Y-%m-%d %H"): 0 for i in range(hour + 1)}
    group = db.mysql.query(
        """
        SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H') AS date_h, COUNT(*) AS num FROM t_user_tokens
        WHERE deleted_on = 0 AND t_user_tokens.is_static = 0 AND la_id = 0
        AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H') >= CAST(%s as datetime)
        GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H');
    """,
        time_zone_offset * 60,
        time_zone_offset * 60,
        (now + relativedelta(hours=-hour - 1)).strftime("%Y-%m-%d %H:%M:%S"),
        time_zone_offset * 60,
    )
    for g in group:
        before_24h_dict[g["date_h"]] = g["num"]
    return before_24h_dict


@cache(120)
def get_30day_summary(time_zone_offset: int = 0) -> dict:
    day, today = (
        30,
        (datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)).date(),
    )  # date.today()
    before_30day_dict = {date.isoformat(today + relativedelta(days=-i)): 0 for i in range(day + 1)}
    group = db.mysql.query(
        """
        SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') AS date, COUNT(*) AS num FROM t_user_tokens
        WHERE deleted_on = 0 AND t_user_tokens.is_static = 0 AND la_id = 0 AND network != 'rdp'
        AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') >= DATE(%s)
        GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d');
    """,
        time_zone_offset * 60,
        time_zone_offset * 60,
        date.isoformat(today + relativedelta(days=-day - 1)),
        time_zone_offset * 60,
    )
    for g in group:
        before_30day_dict[g["date"]] = g["num"]
    return before_30day_dict


@cache(120)
def get_911_proxies_unhealthy_time_summary(after_ts: int = None, before_ts: int = None) -> dict:
    after_ts = after_ts or int(time.time()) - 30 * 24 * 60 * 60
    before_ts = before_ts or int(time.time())
    group = db.mysql.query(
        """
        SELECT round((t_proxy_ips.modified_on - t_proxy_ips.created_on) / 60) AS sec, COUNT(1) AS num FROM t_proxy_ips
        LEFT JOIN t_proxy_machines ON t_proxy_ips.pm_id = t_proxy_machines.id
        LEFT JOIN t_proxy_suppliers ON t_proxy_machines.ps_id = t_proxy_suppliers.id
        WHERE t_proxy_suppliers.name = '911' AND (t_proxy_ips.online = 0 OR t_proxy_ips.health = 0)
        AND t_proxy_ips.status = 1 AND t_proxy_ips.deleted_on = 0
        AND t_proxy_ips.created_on >= %s AND t_proxy_ips.created_on <= %s
        GROUP BY round((t_proxy_ips.modified_on - t_proxy_ips.created_on) / 60)
    """,
        after_ts,
        before_ts,
    )
    temp_dict = {
        "0~3 minutes": 3,
        "3~5 minute": 5,
        "5~15 minute": 15,
        "15~30 minute": 30,
        "30~45 minute": 45,
        "45~60 minute": 60,
        "1~1.5 hour": 90,  # 60 + 30,
        "1.5~2 hour": 120,  # 60 * 2,
        "2~2.5 hour": 150,  # 60 * 2 + 30,
        "2.5~3 hour": 180,  # 60 * 3,
        "3~3.5 hour": 210,  # 60 * 3 + 30,
        "3.5~4 hour": 240,  # 60 * 4,
        "4~5 hour": 300,  # 60 * 5,
        "5~6 hour": 360,  # 60 * 6,
        "6~7 hour": 420,  # 60 * 7,
        "7~8 hour": 480,  # 60 * 8,
        "8~9 hour": 540,  # 60 * 9,
        "9~10 hour": 600,  # 60 * 10,
        "10~11 hour": 660,  # 60 * 11,
        "11~12 hour": 720,  # 60 * 12,
        "12~13 hour": 780,  # 60 * 13,
        "13~14 hour": 840,  # 60 * 14,
        "14~15 hour": 900,  # 60 * 15,
        "15~16 hour": 960,  # 60 * 16,
        "16~17 hour": 1020,  # 60 * 17,
        "17~18 hour": 1080,  # 60 * 18,
        "18~19 hour": 1140,  # 60 * 19,
        "19~20 hour": 1200,  # 60 * 20,
        "20~21 hour": 1260,  # 60 * 21,
        "21~22 hour": 1320,  # 60 * 22,
        "22~23 hour": 1380,  # 60 * 23,
        "23~24 hour": 1440 + 10,  # 60 * 24 + n,
    }
    temp_key, idx = tuple(temp_dict.keys()), 0
    _min, _max, total_max = 0, temp_dict[temp_key[idx]], temp_dict[temp_key[-1]]
    results = {temp_key[idx]: 0}
    for i in group:
        if _min <= i["sec"] < _max:
            results[temp_key[idx]] += i["num"]
        elif i["sec"] >= total_max:
            break
        elif i["sec"] >= _max:
            while idx < len(temp_key):
                idx += 1
                results[temp_key[idx]] = 0
                _min, _max = _max, temp_dict[temp_key[idx]]
                if _min <= i["sec"] < _max:
                    results[temp_key[idx]] += i["num"]
                    break
        if idx >= len(temp_key):
            break
    return results


def get_all_sell_settings() -> list:
    return db.mysql.query("SELECT * FROM t_sell_settings WHERE deleted_on = 0")


def set_one_sell_setting_value(_type: str, key: str, value) -> bool:
    t = int(time.time())
    try:
        effect = db.mysql.execute_rowcount(
            f"""
            UPDATE t_sell_settings SET modified_on = %s,  {key} = %s
            WHERE deleted_on = 0 AND `type` = %s
        """,
            t,
            value,
            _type,
        )
        if effect > 0:
            db.redis.delete("sell_setting_" + _type)
            return True
        return False
    except:
        log.error(traceback.format_exc())
        return False


def get_sell_setting(setting_type) -> dict:
    setting = db.redis.hgetall("sell_setting_" + setting_type)
    if setting:
        return {
            "on_off": int(setting[b"on_off"]),
            "how_many": int(setting[b"how_many"]),
            "how_long": int(setting[b"how_long"]),
            "probability": float(setting[b"probability"]),
        }
    setting = db.mysql.get(""" SELECT * FROM t_sell_settings WHERE deleted_on = 0 AND type = %s """, setting_type)
    if not setting:
        return {}
    setting = {
        "on_off": setting["on_off"],
        "how_many": setting["how_many"],
        "how_long": setting["how_long"],
        "probability": float(setting["probability"]),
    }
    db.redis.hset("sell_setting_" + setting_type, mapping=setting)
    db.redis.expire("sell_setting_" + setting_type, 60 * 60)
    return setting


@cache(120)
def get_24h_911_proxy_error_summary(time_zone_offset: int = 0):
    hour, now = 24, datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    before_24h_dict = {(now + relativedelta(hours=-i)).strftime("%Y-%m-%d %H"): 0 for i in range(hour + 1)}
    before_24h_refund_dict = deepcopy(before_24h_dict)
    group = db.mysql.query(
        """
        SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H') AS date_h, refund, COUNT(1) AS num FROM t_user_tokens
        WHERE deleted_on = 0 AND t_user_tokens.is_static = 0 AND la_id = 0 AND network != 'rdp'
        AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H') >= CAST(%s as datetime)
        GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H'), refund;
    """,
        time_zone_offset * 60,
        time_zone_offset * 60,
        (now + relativedelta(hours=-hour - 1)).strftime("%Y-%m-%d %H:%M:%S"),
        time_zone_offset * 60,
    )
    for g in group:
        if g["refund"]:
            before_24h_refund_dict[g["date_h"]] = g["num"]
        else:
            before_24h_dict[g["date_h"]] = g["num"]
    return before_24h_dict, before_24h_refund_dict


@cache(120)
def get_days_911_proxy_error_summary(time_zone_offset: int = 0, days: int = 30):
    today = (
        datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    ).date()  # date.today()
    before_days_dict = {date.isoformat(today + relativedelta(days=-i)): 0 for i in range(days + 1)}
    before_days_refund_dict = deepcopy(before_days_dict)
    group = db.mysql.query(
        """
        SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') AS date_h, refund, COUNT(1) AS num FROM t_user_tokens
        WHERE deleted_on = 0 AND t_user_tokens.is_static = 0 AND la_id = 0 AND network != 'rdp'
        AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') >= DATE(%s)
        GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d'), refund;
    """,
        time_zone_offset * 60,
        time_zone_offset * 60,
        date.isoformat(today + relativedelta(days=-days - 1)),
        time_zone_offset * 60,
    )
    for g in group:
        if g["refund"]:
            before_days_refund_dict[g["date_h"]] = g["num"]
        else:
            before_days_dict[g["date_h"]] = g["num"]
    return before_days_dict, before_days_refund_dict


@cache(120)
def get_911_proxy_error_by_country():
    t = int(time.time()) - 60 * 60 * 24 * 7
    group = db.mysql.query(
        """
    SELECT t_geo_country.code as country, refund, count(1) AS num FROM t_user_tokens
    LEFT JOIN t_proxy_ips ON t_user_tokens.pi_id = t_proxy_ips.id
    LEFT JOIN t_geo_country ON t_proxy_ips.country_id = t_geo_country.id
    WHERE t_user_tokens.deleted_on = 0 AND port != 0 AND t_geo_country.code is not null
    AND t_user_tokens.created_on >= %s AND t_user_tokens.is_static = 0
    GROUP BY country_id, refund ORDER BY t_proxy_ips.country_id
    """,
        t,
    )
    country_dict, refund_country_dict = {}, {}
    for g in group:
        if g["country"] not in country_dict:
            country_dict[g["country"]] = 0
        if g["country"] not in refund_country_dict:
            refund_country_dict[g["country"]] = 0
        if g["refund"]:
            refund_country_dict[g["country"]] = g["num"]
        else:
            country_dict[g["country"]] = g["num"]
    return country_dict, refund_country_dict


##### 静态代理相关 start #####


def get_static_proxies_total() -> int:
    return db.mysql.get(
        """
        SELECT COUNT(1) FROM t_proxy_ips
        LEFT JOIN t_proxy_machines ON t_proxy_machines.id = t_proxy_ips.pm_id
        LEFT JOIN t_proxy_suppliers ON t_proxy_suppliers.id = t_proxy_machines.ps_id
        WHERE t_proxy_ips.deleted_on = 0 AND port = 0 AND username != '' AND status = 1 AND t_proxy_ips.ip_id != 0
        AND t_proxy_suppliers.name IN ('supplier1_http', 'supplier1_socks5')
    """
    )["COUNT(1)"]


def get_healthy_static_proxies_total() -> int:
    return db.mysql.get(
        """
        SELECT COUNT(1) FROM t_proxy_ips
        LEFT JOIN t_proxy_machines ON t_proxy_machines.id = t_proxy_ips.pm_id
        LEFT JOIN t_proxy_suppliers ON t_proxy_suppliers.id = t_proxy_machines.ps_id
        WHERE t_proxy_ips.deleted_on = 0 AND port = 0 AND username != ''
        AND t_proxy_ips.ip_id != 0 AND status = 1 AND online = 1 AND health =1 AND country_id > 0
        AND t_proxy_suppliers.name IN ('supplier1_http', 'supplier1_socks5')
    """
    )["COUNT(1)"]


@cache(120)
def get_static_proxies_summary() -> dict:
    data = db.mysql.query(
        """
        SELECT t_geo_country.code, health, COUNT(1) FROM t_proxy_ips
        LEFT JOIN t_geo_country ON t_geo_country.id = country_id
        LEFT JOIN t_proxy_machines ON t_proxy_machines.id = t_proxy_ips.pm_id
        LEFT JOIN t_proxy_suppliers ON t_proxy_suppliers.id = t_proxy_machines.ps_id
        WHERE t_proxy_ips.deleted_on = 0 AND t_proxy_ips.ip_id != 0 AND port = 0
        AND username != '' AND status = 1 AND online = 1
        AND t_proxy_suppliers.name IN ('supplier1_http', 'supplier1_socks5')
        GROUP BY t_geo_country.code, health
    """
    )
    summary = {}
    for i in data:
        if i["code"] not in summary:
            summary[i["code"]] = {"healthy": 0, "unhealthy": 0}
        summary[i["code"]]["healthy" if i["health"] else "unhealthy"] = i["COUNT(1)"]
    return summary


@cache(120)
def get_days_static_summary(time_zone_offset: int = 0, days: int = 30) -> dict:
    today = (
        datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    ).date()  # date.today()
    before_days_dict = {
        date.isoformat(today + relativedelta(days=-i)): {
            "num": 0,
            "sum": 0,
            "data_center_num": 0,
            "data_center_sum": 0,
            "residential_num": 0,
            "residential_sum": 0,
        }
        for i in range(days + 1)
    }
    group = db.mysql.query(
        """
        SELECT FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d') AS date,

        COUNT(IF(source IN ('iproyal_data_center', 'instant_proxy'), 1, NULL)) AS data_center_num,
        SUM(IF(source IN ('iproyal_data_center', 'instant_proxy'), life_time, 0)) AS data_center_sum,

        COUNT(IF(source = 'iproyal_residential', 1, NULL)) AS residential_num,
        SUM(IF(source = 'iproyal_residential', life_time, 0)) AS residential_sum,

        COUNT(*) AS num, SUM(life_time) AS sum  FROM t_user_tokens tut
        LEFT JOIN t_proxy_ips tpi on tut.pi_id = tpi.id
        WHERE tut.deleted_on = 0 AND tut.is_static = 1 AND la_id = 0
        # AND source in ('iproyal_data_center', 'instant_proxy', 'iproyal_residential')
        AND FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d') >= DATE(%s)
        GROUP BY FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d');
    """,
        time_zone_offset * 60,
        time_zone_offset * 60,
        date.isoformat(today + relativedelta(days=-days - 1)),
        time_zone_offset * 60,
    )
    for g in group:
        before_days_dict[g["date"]] = {
            "num": g["num"],
            "sum": int(g["sum"]),
            "data_center_num": g["data_center_num"],
            "data_center_sum": int(g["data_center_sum"]),
            "residential_num": g["residential_num"],
            "residential_sum": int(g["residential_sum"]),
        }
    return before_days_dict


@cache(120)
def get_days_shared_static_summary(time_zone_offset: int = 0, days: int = 30) -> dict:
    today = (
        datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    ).date()  # date.today()
    before_days_dict = {
        date.isoformat(today + relativedelta(days=-i)): {
            "num": 0,
            "sum": 0,
        }
        for i in range(days + 1)
    }
    group = db.mysql.query(
        """
        SELECT FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d') AS date,
        COUNT(*) AS num, SUM(life_time) AS sum  FROM t_user_tokens tut
        LEFT JOIN t_proxy_ips tpi on tut.pi_id = tpi.id
        WHERE tut.deleted_on = 0 AND tut.is_static = 1 AND  la_id = 0 AND source = ''
        AND FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d') >= DATE(%s)
        GROUP BY FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d');
    """,
        time_zone_offset * 60,
        time_zone_offset * 60,
        date.isoformat(today + relativedelta(days=-days - 1)),
        time_zone_offset * 60,
    )
    for g in group:
        before_days_dict[g["date"]] = {
            "num": g["num"],
            "sum": int(g["sum"]),
        }
    return before_days_dict


@cache(120)
def get_days_private_static_summary(time_zone_offset: int = 0, days: int = 30) -> dict:
    today = (
        datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    ).date()  # date.today()
    before_days_dict = {
        date.isoformat(today + relativedelta(days=-i)): {
            "num": 0,
            "sum": 0,
        }
        for i in range(days + 1)
    }
    group = db.mysql.query(
        """
        SELECT FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d') AS date,
        COUNT(*) AS num, SUM(life_time) AS sum  FROM t_user_tokens tut
        LEFT JOIN t_proxy_ips tpi on tut.pi_id = tpi.id
        WHERE tut.deleted_on = 0 AND tut.is_static = 1 AND  la_id = 0 AND source = 'azure'
        AND FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d') >= DATE(%s)
        GROUP BY FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d');
    """,
        time_zone_offset * 60,
        time_zone_offset * 60,
        date.isoformat(today + relativedelta(days=-days - 1)),
        time_zone_offset * 60,
    )
    for g in group:
        before_days_dict[g["date"]] = {
            "num": g["num"],
            "sum": int(g["sum"]),
        }
    return before_days_dict


@cache(120)
def get_token_country_summary(
    after_ts: int = None, before_ts: int = None, is_static: bool = None, is_traffic: bool = None
) -> list:
    before_ts = int(time.time()) if before_ts is None else int(before_ts)  # 默认 当前时间
    after_ts = int(time.time() - 60 * 60 * 24 * 30) if after_ts is None else int(after_ts)  # 默认 30天前
    return db.mysql.query(
        f"""
        SELECT t_geo_country.code AS country_code ,
        COUNT(1) AS sum,
        COUNT(IF(source = '',1 , NULL)) AS num,
        COUNT(IF(source = 'iproyal_residential',1 , NULL)) AS residential_num,
        COUNT(IF(source = 'instant_proxy', 1, NULL)) AS data_center_num
        FROM t_user_tokens
        LEFT JOIN t_proxy_ips ON t_proxy_ips.id = t_user_tokens.pi_id
        LEFT JOIN t_geo_country ON t_proxy_ips.country_id = t_geo_country.id
        WHERE t_user_tokens.deleted_on = 0 AND network != 'rdp'
        AND (%s OR t_user_tokens.is_static = %s)  -- is static
        AND (%s OR ((%s AND la_id = 0) OR (%s AND la_id > 0)))  -- is traffic
        AND t_user_tokens.created_on BETWEEN %s AND %s GROUP BY t_geo_country.code ORDER BY sum DESC
    """,
        is_static is None,
        bool(is_static),
        is_traffic is None,
        not bool(is_traffic),
        bool(is_traffic),
        after_ts,
        before_ts,
    )


# 静态独享数据中心IP代理 N天用量汇总
@timing_decorator
def get_days_data_center_static_summary(time_zone_offset: int = 0, days: int = 30) -> dict:
    today = (datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)).date()
    before_days_dict = {day.isoformat(): {} for day in (today + relativedelta(days=-i) for i in range(days + 1))}
    for day_str in before_days_dict.keys():
        day = datetime.datetime.strptime(day_str, "%Y-%m-%d").date()
        before_days_dict[day_str] = _get_days_data_center_static_summary_by_cache(day, time_zone_offset)
    return before_days_dict


def _get_days_data_center_static_summary_by_cache(day, time_zone_offset):
    key = f"{constants.RESIDENTIAL_STATIC_DAY_DATA_CENTER_PREFIX_KEY}{time_zone_offset}_{day.strftime('%Y-%m-%d')}"
    data = db.redis.hgetall(key)
    if data:
        return {k.decode(): v.decode() if k == b"date" else int(v) for k, v in data.items()}
    else:
        data = _get_days_data_center_static_summary_by_db(day, time_zone_offset)
        data_dict = {"num": 0, "sum": 0}
        if data:
            data_dict.update(data)
        db.redis.hmset(key, data_dict)
        if day == datetime.date.today() or datetime.time(hour=0) <= datetime.datetime.now().time() <= datetime.time(
            hour=0, minute=0, second=59
        ):
            db.redis.expire(key, constants.CACHE_EXPIRE_TIME)
        return data_dict


def _get_days_data_center_static_summary_by_db(day, time_zone_offset):
    date_str = day.strftime("%Y-%m-%d")
    query = """
        SELECT FROM_UNIXTIME(tut.created_on - %s, '%%Y-%%m-%%d') AS date,
        COUNT(*) AS num, SUM(life_time) AS sum
        FROM t_user_tokens tut
        LEFT JOIN t_proxy_ips tpi ON tut.pi_id = tpi.id
        WHERE tut.deleted_on = 0 AND tut.is_static = 1 AND la_id = 0
        AND source IN ('iproyal_data_center', 'instant_proxy')
        AND FROM_UNIXTIME(tut.created_on - %s, '%%Y-%%m-%%d') = %s
        GROUP BY date;
    """
    group = db.mysql.query(query, time_zone_offset * 60, time_zone_offset * 60, date_str)
    return {"num": group[0]["num"] if group else 0, "sum": int(group[0]["sum"]) if group else 0}


# 静态独享数据中心IP代理 N月用量汇总
@timing_decorator
def get_months_data_center_static_summary(time_zone_offset: int = 0, months: int = 5) -> dict:
    today = (datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)).date()
    months_list = [(today + relativedelta(months=-i)).strftime("%Y-%m") for i in range(months)]
    return get_months_data_center_static_summary_by_cache(months_list, time_zone_offset)


def get_months_data_center_static_summary_by_cache(months_list: list, tz_offset: int = 0) -> dict:
    data = {}
    for month in months_list:
        key = f"{constants.RESIDENTIAL_STATIC_MONTH_DATA_CENTER_PREFIX_KEY}_{month}_{tz_offset}"
        if db.redis.exists(key):
            data[month] = {k: json.loads(v) for k, v in db.redis.hgetall(key).items()}
        else:
            data[month] = get_months_data_center_static_summary_by_db(month, tz_offset)
            db.redis.hmset(key, {k: json.dumps(v) for k, v in data[month].items()})
            db.redis.expire(key, constants.CACHE_EXPIRE_TIME)
    return data


def get_months_data_center_static_summary_by_db(month: str, tz_offset: int = 0) -> dict:
    tz_offset = tz_offset * 60
    group = db.mysql.query(
        """
        SELECT FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d') AS date,
        COUNT(*) AS num, SUM(life_time) AS sum  FROM t_user_tokens tut
        LEFT JOIN t_proxy_ips tpi on tut.pi_id = tpi.id
        WHERE tut.deleted_on = 0 AND tut.is_static = 1 AND  la_id = 0
        AND source in ('iproyal_data_center', 'instant_proxy')
        AND FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m') = %s
        GROUP BY FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d');
    """,
        tz_offset,
        tz_offset,
        month,
        tz_offset,
    )
    days_data = {i + 1: None for i in range(31)}
    for i in group:
        date_split = i["date"].split("-")
        days_data[int(date_split[2])] = int(i["sum"])
    return days_data


# 静态独享住宅IP代理 N天用量汇总
@timing_decorator
def get_days_residential_static_summary_cached(time_zone_offset: int = 0, days: int = 30) -> dict:
    today = (datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)).date()
    before_days_dict = {
        date.isoformat(today + relativedelta(days=-i)): {
            "num": 0,
            "sum": 0,
        }
        for i in range(days + 1)
    }
    r = db.redis
    cache_keys = [
        f"{constants.RESIDENTIAL_STATIC_DAY_SUMMARY_PREFIX_KEY}{time_zone_offset}:{(today + relativedelta(days=-i)).isoformat()}"
        for i in range(days + 1)
    ]
    cached_data = r.mget(cache_keys)
    for i, data in enumerate(cached_data):
        if data:
            before_days_dict[(today + relativedelta(days=-i)).isoformat()] = json.loads(data)
        else:
            before_days_dict[(today + relativedelta(days=-i)).isoformat()] = {"num": 0, "sum": 0}
    if not all(cached_data):
        group = db.mysql.query(
            """
            SELECT FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d') AS date,
            COUNT(*) AS num, SUM(life_time) AS sum
            FROM t_user_tokens tut
            LEFT JOIN t_proxy_ips tpi ON tut.pi_id = tpi.id
            WHERE tut.deleted_on = 0 AND tut.is_static = 1 AND la_id = 0
            AND source in ('iproyal_residential')
            AND FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d') >= DATE(%s)
            GROUP BY FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d');
        """,
            time_zone_offset * 60,
            time_zone_offset * 60,
            date.isoformat(today + relativedelta(days=-days - 1)),
            time_zone_offset * 60,
        )
        for g in group:
            before_days_dict[g["date"]] = {
                "num": g["num"],
                "sum": int(g["sum"]),
            }
            key = f"residential_static_summary:{time_zone_offset}:{g['date']}"
            r.set(key, json.dumps(before_days_dict[g["date"]]))
    return before_days_dict


# 静态独享住宅IP代理 N月用量汇总


def get_months_residential_static_summary(time_zone_offset: int = 0, months: int = 2) -> dict:
    today = (datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)).date()
    before_months_dict = {}
    for i in range(months):
        query_date = today + relativedelta(months=-i)
        before_months_dict.update(_query_database_residential_static_summary_by_cache_month(query_date, time_zone_offset, 1))
    return before_months_dict


def _query_database_residential_static_summary_by_db_month(time_zone_offset: int, months: int, before_months_dict: dict):
    tz_offset = time_zone_offset * 60
    group = db.mysql.query(
        """
        SELECT FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d') AS date,
        COUNT(*) AS num, SUM(life_time) AS sum  FROM t_user_tokens tut
        LEFT JOIN t_proxy_ips tpi on tut.pi_id = tpi.id
        WHERE tut.deleted_on = 0 AND tut.is_static = 1 AND  la_id = 0
        AND source in ('iproyal_residential')
        AND FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m') IN %s
        GROUP BY FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d');
        """,
        tz_offset,
        tz_offset,
        tuple(before_months_dict.keys()),
        tz_offset,
    )
    for i in group:
        date_split = i["date"].split("-")
        month_str = f"{date_split[0]}-{date_split[1]}"
        if month_str in before_months_dict:
            before_months_dict[month_str][int(date_split[2])] = int(i["sum"])
    return before_months_dict


def _query_database_residential_static_summary_by_cache_month(day: date, time_zone_offset: int, months: int) -> dict:
    cache_key = f"{constants.RESIDENTIAL_STATIC_MONTH_SUMMARY_PREFIX_KEY}{day.strftime('%Y-%m')}_{time_zone_offset}"
    cached_data = db.redis.get(cache_key)
    if cached_data:
        return json.loads(cached_data)
    before_months_dict = {
        (day + relativedelta(months=-i)).strftime("%Y-%m"): {i + 1: None for i in range(31)} for i in range(months)
    }
    before_months_dict = _query_database_residential_static_summary_by_db_month(time_zone_offset, months, before_months_dict)
    if day.year == datetime.datetime.utcnow().year and day.month == datetime.datetime.utcnow().month:
        db.redis.set(cache_key, json.dumps(before_months_dict), ex=constants.CACHE_EXPIRE_TIME)
    else:
        db.redis.set(cache_key, json.dumps(before_months_dict))
    return before_months_dict


###### 静态代理相关 end ######

##### 流量代理相关 start #####


def get_24h_traffic_summary(time_zone_offset: int = 0, payway: str = "buy_1g_traffic") -> dict:
    return _get_24h_traffic_summary_from_cache(time_zone_offset, payway)


def _generate_hourly_time_dict(time_zone_offset: int = 0) -> dict:
    now = datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    hour = 24
    return {(now + relativedelta(hours=-i)).strftime("%Y-%m-%d %H"): 0 for i in range(hour + 1)}


def _get_24h_traffic_summary_from_cache(time_zone_offset: int = 0, payway: str = "buy_1g_traffic") -> dict:
    key = f"{constants.TRAFFIC_24H_SUMMARY_PREFIX_KEY}{time_zone_offset}"
    if db.redis.exists(key):
        data_dict = {k.decode(): int(v) for k, v in db.redis.hgetall(key).items()}
        # 判断是否需要设置单独过期时间
    else:
        data_dict = _get_24h_traffic_summary_from_db(time_zone_offset, payway)
        db.redis.hmset(key, data_dict)

    now_hour = datetime.datetime.now(pytz.timezone("Etc/GMT+0")).strftime("%Y-%m-%d %H")
    if now_hour in data_dict.keys():
        db.redis.expire(key, constants.CACHE_EXPIRE_TIME)
    return data_dict


def _get_24h_traffic_summary_from_db(time_zone_offset: int = 0, payway: str = "buy_1g_traffic") -> dict:
    before_24h_dict = _generate_hourly_time_dict(time_zone_offset)
    group = db.mysql.query(
        """
        SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H') AS date_h, SUM(traffic_usage) AS num FROM t_ip_orders
        WHERE deleted_on = 0 AND payway = %s AND status = 1 AND valid = 1
        AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H') >= CAST(%s as datetime)
        GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H');
        """,
        time_zone_offset * 60,
        payway,
        time_zone_offset * 60,
        (datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S"),
        time_zone_offset * 60,
    )
    for g in group:
        before_24h_dict[g["date_h"]] = int(g["num"])
    return before_24h_dict


# 使用  / 日
@timing_decorator
def get_days_traffic_summary(
    time_zone_offset: int = 0, payway: str = "buy_1g_traffic", days: int = 30, is_exclude=True
) -> dict:
    today = (
        datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    ).date()  # date.today()
    before_days_dict = {date.isoformat(today + relativedelta(days=-i)): 0 for i in range(days)}
    exclude_uids = db.redis.lrange("internal_user_ids", 0, -1) if is_exclude else None
    exclude_uids_sql = f"AND uid not in ({','.join([uid.decode('utf-8') for uid in exclude_uids])})" if exclude_uids else ""
    group = db.mysql.query(
        f"""
        SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') AS date, SUM(traffic_usage) AS num FROM t_ip_orders
        WHERE deleted_on = 0 AND payway = %s AND status = 1 AND valid = 1  {exclude_uids_sql}
        AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') >= DATE(%s)
        GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d');
    """,
        time_zone_offset * 60,
        payway,
        time_zone_offset * 60,
        date.isoformat(today + relativedelta(days=-days - 1)),
        time_zone_offset * 60,
    )
    for g in group:
        before_days_dict[g["date"]] = int(g["num"])
    return before_days_dict


@cache(120)
def get_24h_traffic_proxies_summary(
    time_zone_offset: int = 0, is_static: bool = None, is_data_center: bool = None, is_exclude=True
) -> dict:
    hour, now = 24, datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    before_24h_dict = {(now + relativedelta(hours=-i)).strftime("%Y-%m-%d %H"): 0 for i in range(hour + 1)}
    exclude_uids = db.redis.lrange("internal_user_ids", 0, -1) if is_exclude else None
    exclude_uids_sql = f"AND uid not in ({','.join([uid.decode('utf-8') for uid in exclude_uids])})" if exclude_uids else ""
    group = db.mysql.query(
        f"""
        SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H') AS date_h, COUNT(1) AS num FROM t_user_tokens
        WHERE deleted_on = 0 AND la_id > 0 {exclude_uids_sql}
        AND (%s OR t_user_tokens.is_static = %s)
        AND (%s OR t_user_tokens.data_center = %s)
        AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H') >= CAST(%s as datetime)
        GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H');
    """,
        time_zone_offset * 60,
        is_static is None,
        is_static,
        is_data_center is None,
        is_data_center,
        time_zone_offset * 60,
        (now + relativedelta(hours=-hour - 1)).strftime("%Y-%m-%d %H:%M:%S"),
        time_zone_offset * 60,
    )
    for g in group:
        before_24h_dict[g["date_h"]] = g["num"]
    return before_24h_dict


@timing_decorator
def get_days_traffic_proxies_summary(
    time_zone_offset: int = 0, is_static: bool = None, days: int = 30, is_data_center: bool = None, is_exclude=True
) -> dict:
    today = (
        datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    ).date()  # date.today()
    before_days_dict = {date.isoformat(today + relativedelta(days=-i)): 0 for i in range(days)}
    exclude_uids = db.redis.lrange("internal_user_ids", 0, -1) if is_exclude else None
    exclude_uids_sql = f"AND uid not in ({','.join([uid.decode('utf-8') for uid in exclude_uids])})" if exclude_uids else ""
    group = db.mysql.query(
        f"""
        SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') AS date, COUNT(1) AS num FROM t_user_tokens
        WHERE deleted_on = 0 AND la_id > 0 {exclude_uids_sql}
        AND (%s OR t_user_tokens.is_static = %s)
        AND (%s OR t_user_tokens.data_center = %s)
        AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') >= DATE(%s)
        GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d');
    """,
        time_zone_offset * 60,
        is_static is None,
        is_static,
        is_data_center is None,
        is_data_center,
        time_zone_offset * 60,
        date.isoformat(today + relativedelta(days=-days - 1)),
        time_zone_offset * 60,
    )
    for g in group:
        before_days_dict[g["date"]] = g["num"]
    return before_days_dict


# 月度汇总 动态流量
@timing_decorator
def get_months_traffic_summary(
    time_zone_offset: int = 0, payway: str = "buy_1g_traffic", months: int = 2, is_exclude=True
) -> dict:
    today = (datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)).date()
    months_dict = {
        (today + relativedelta(months=-i)).strftime("%Y-%m"): {i + 1: None for i in range(31)} for i in range(months)
    }
    return _get_months_traffic_summary_from_cache(time_zone_offset, payway, months_dict, is_exclude)


def _get_months_traffic_summary_from_cache(time_zone_offset: int, payway: str, months_dict: dict, is_exclude: bool) -> dict:
    data_dict = {}
    for month, days_dict in months_dict.items():
        key = f"{constants.TRAFFIC_MONTHS_SUMMARY_PREFIX_KEY}{time_zone_offset}_{payway}_{is_exclude}_{month}"
        if db.redis.exists(key):
            # Convert "None" strings back to None values
            data_dict[month] = {k.decode(): float(v) if v != b"None" else None for k, v in db.redis.hgetall(key).items()}
        else:
            months_data = _get_traffic_summary_for_month_from_db(time_zone_offset, payway, month, is_exclude)
            for day, traffic in months_data.items():
                days_dict[day] = traffic
            # Convert None values to "None" string and convert integers to string
            values = {k: str(v) if v is not None else "None" for k, v in days_dict.items()}
            db.redis.hmset(key, values)
            # Convert "None" strings to None values
            data_dict[month] = {str(k): float(v) if isinstance(v, str) and v != "None" else None for k, v in values.items()}
        current_month = date.today().strftime("%Y-%m")
        if month == current_month:
            db.redis.expire(key, constants.CACHE_EXPIRE_TIME)
    return data_dict


def _get_traffic_summary_for_month_from_db(time_zone_offset: int, payway: str, month: str, is_exclude: bool) -> dict:
    exclude_uids = db.redis.lrange("internal_user_ids", 0, -1) if is_exclude else None
    exclude_uids_sql = f"AND uid not in ({','.join([uid.decode('utf-8') for uid in exclude_uids])})" if exclude_uids else ""
    tz_offset = time_zone_offset * 60
    query = f"""
        SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') AS date,
        SUM(traffic_usage) AS num FROM t_ip_orders
        WHERE deleted_on = 0 AND payway = %s AND status = 1 AND valid = 1 {exclude_uids_sql}
        AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m') = %s
        GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d');
    """
    data = db.mysql.query(
        query,
        tz_offset,
        payway,
        tz_offset,
        month,
        tz_offset,
    )
    result = {}
    for i in data:
        day = int(i["date"].split("-")[-1])
        result[day] = float(i["num"])
    return result


@cache(120)
def get_proxies_only_country_num(
    time_zone_offset: int = 0, is_static: bool = None, days: int = 30, is_data_center: bool = None
):
    today = (
        datetime.datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    ).date()  # date.today()
    return db.mysql.get(
        """
        SELECT CAST(SUM(traffic_usage) AS SIGNED) AS traffic, data_center,
        CAST(SUM(if(only_country, traffic_usage, 0)) AS SIGNED) AS only_country_traffic,
        count(1) AS num, COUNT(if(only_country, 1, null)) AS only_country_num FROM t_user_tokens tut
        LEFT JOIN t_luminati_accounts tla ON tut.la_id = tla.id
        WHERE tut.deleted_on = 0 AND la_id > 0
        AND (%s OR tut.is_static = %s)  -- AND is_api = 0
        AND (%s OR tut.data_center = %s)  -- AND is_data_center
        AND FROM_UNIXTIME(tut.created_on - %s,'%%Y-%%m-%%d') >= DATE(%s)
    """,
        is_static is None,
        is_static,
        is_data_center is None,
        is_data_center,
        time_zone_offset * 60,
        date.isoformat(today + relativedelta(days=-days - 1)),
    )


##### 流量代理相关 end ######


def search_proxy(
    email: str = "",
    ip_address: Optional[Union[int, str]] = None,
    token_username: str = "",
    token_password: str = "",
    token_is_http: bool = None,
    after_ts: int = None,
    before_ts: int = None,
    is_static: bool = None,
    is_traffic: bool = None,
    status: str = "",
) -> list:
    before_ts = int(time.time()) if before_ts is None else int(before_ts)  # 默认 当前时间
    after_ts = int(time.time() - 60 * 60 * 24 * 30) if after_ts is None else int(after_ts)  # 默认 30天前
    status = status.lower() if status.lower() in ("unsupported", "expired", "normal", "unhealthy") else "all"
    # try:
    #     ip_address = f"{int(ipaddress.ip_address(ip_address)):X}"
    # except:
    #     ip_address = None
    sql_add = ""
    if email:
        sql_add += f"and (email like '{email}%%'  or tu.phone like '%%{email}%%') "
    if ip_address:
        sql_add += f"and ti.ip like '{ip_address}%%' "
    if token_username:
        sql_add += f"and tut.username like '{token_username}%%' "
    if token_password:
        sql_add += f"and tut.passwd like '{token_password}%%'"

    if status == "expired":
        sql_add += "and  expired = 1 "
    elif status == "normal":
        sql_add += "and  status = 1 and expired = 0 and health = 1 "
    elif status == "unhealthy":
        sql_add += "and  health = 0 "

    if is_static is not None and  is_traffic is not None:
        if is_static:
            sql_add += "and tut.is_static = 1 "
        else:
            sql_add += "and tut.is_static = 0 "

        if is_traffic:
            sql_add += "and tut.la_id >0 "
        else:
            sql_add += "and tut.la_id =0 "

    print(token_password)
    return db.mysql.query(
        f"""
        SELECT tut.id AS token_id, tpi.id AS proxy_id, concat(email,tu.phone) as email, tut.created_on, tut.deleted_on, tut.is_static, la_id, is_api,
        tut.username, tut.passwd, url, network, INET_NTOA(ip_addr) AS ip_addr, life_time, source,
        cost, traffic_usage, req_usage_amount, resp_usage_amount, expired, online, status, health, refund,
        tpi.country_id, tcountry.name as country_name, tcountry.code as country_code,
        tpi.state_id, tstate.name as state_name, tstate.code as state_code,
        tpi.city_id, tcity.name as city_name FROM t_user_tokens tut
        LEFT JOIN t_users tu ON tut.uid = tu.uid
        LEFT JOIN t_proxy_ips tpi ON tut.pi_id = tpi.id
        LEFT JOIN t_ips ti ON tpi.ip_id = ti.id
        LEFT JOIN t_geo_country tcountry on tpi.country_id = tcountry.id
        LEFT JOIN t_geo_state tstate on tpi.state_id = tstate.id
        LEFT JOIN t_geo_city tcity on tpi.state_id = tcity.id
        WHERE network != 'rdp' -- AND tut.deleted_on = 0
        AND tut.created_on BETWEEN %s AND %s
        {sql_add}
        ORDER BY tut.created_on DESC {"" if sql_add else "limit 100" }
    """,
        after_ts,
        before_ts

    )


def get_static_private_proxy_inventory(source_in: List[str] = None):
    source_in_sql = "" if source_in is None else " AND source in (" + (",".join([f"'{s}'" for s in source_in])) + ") "
    return db.mysql.query(
        f"""
        SELECT code,
            COUNT(1) as sum,
            COUNT(IF(tpi.health AND tpi.online, 1, null)) as health_num,
            COUNT(tut.id) as using_num
        FROM t_proxy_ips tpi
        LEFT JOIN t_user_tokens tut ON tut.pi_id = tpi.id AND tut.expired = 0
        AND tut.is_static = 1 AND tut.la_id = 0 AND tut.refund = 0
        LEFT JOIN t_geo_country tgc on tpi.country_id = tgc.id
        WHERE tpi.status = 1 {source_in_sql} GROUP BY code
    """
    )


def get_iproyal_ceilings():
    return db.mysql.query(
        """
        SELECT til.id, code, ceiling FROM t_iproyal_loacations til
        LEFT JOIN t_geo_country tgc ON til.country_id = tgc.id
        WHERE tgc.deleted_on = 0
    """
    )


def change_iproyal_ceilings(_id, num):
    t = int(time.time())
    try:
        effect = db.mysql.execute_rowcount(
            """
            UPDATE t_iproyal_loacations SET modified_on = %s, ceiling = %s WHERE id = %s
        """,
            t,
            num,
            _id,
        )
        return effect > 0
    except:
        return False


# @cache(120)
# def get_proxy_forward_data(
#         after_ts: int = None,
#         before_ts: int = None,
#         order_by_traffic: bool = False,
#         desc: bool = True,
#         start: int = 1,
#         end: int = 10,
# ):
#     before_ts = int(before_ts or time.time())
#     after_ts = int(after_ts or (before_ts - timedelta(days=30).total_seconds()))
#     start, end = (start, end) if start <= end else (end, start)
#     if start <= 0 or start == end:
#         return []
#     offset, limit = start - 1, end - start + 1
#     suppliers_kv = {
#         s["name"]: s["id"]
#         for s in db.mysql.query(
#             """-- sql
#         SELECT id, name FROM t_proxy_suppliers
#     """
#         )
#     }
#     """
#         db.proxy_forward.aggregate([
#             {'$match': {'timestamp': {'$gte': 1676258478}}},
#             {'$project': {
#                 'remote_addr': 1,
#                 'usage': 1,
#                 'static_traffic_residential_cond': {'$cond': {
#                     'if': {'$and': [{'$eq': ['$is_static', 1]}, {'$ne': ['$is_traffic', 0]}, {'$eq': ['$data_center', 0]}]},
#                     'then': {'c': 1, 'u': "$usage"}, 'else': {'c': 0, 'u': 0}}
#                 },
#                 'static_traffic_data_center_cond': {'$cond': {
#                     'if': {'$and': [{'$eq': ['$is_static', 1]}, {'$ne': ['$is_traffic', 0]}, {'$eq': ['$data_center', 1]}]},
#                     'then': {'c': 1, 'u': "$usage"}, 'else': {'c': 0, 'u': 0}}
#                 },
#             }},
#             {'$group': {
#                 '_id': "$remote_addr",
#                 'total_counter': {'$sum': 1},
#                 'total_usage': {'$sum': "$usage"},
#                 'static_traffic_residential_freq': {'$sum': "$static_traffic_residential_cond.c"},
#                 'static_traffic_residential_usage': {'$sum': "$static_traffic_residential_cond.u"},
#                 'static_traffic_data_center_freq': {'$sum': "$static_traffic_data_center_cond.c"},
#                 'static_traffic_data_center_usage': {'$sum': "$static_traffic_data_center_cond.u"},
#             }},
#             {'$sort': {'total_counter': -1}},
#             {$skip: 0},
#             {$limit: 10},
#         ])
#
#         db.proxy_forward.aggregate([
#             {'$match': {'timestamp': {'$gte': 1676258478}}},
#             {'$group': {
#                 '_id': {
#                     'is_static': "$is_static",
#                     'is_traffic': {'$eq': ["$la_id", 0]},
#                     'data_center': "$data_center"
#                 },
#                 'c': {
#                     '$sum': 1
#                 }
#             }}
#         ])
#     """
#     result = db.mongo["proxy_forward"].aggregate(
#         [
#             {"$match": {"timestamp": {"$gte": after_ts, "$lte": before_ts}}},
#             {
#                 "$project": {
#                     "remote_addr": 1,
#                     "usage": 1,
#                     # 动态IP (922/911)
#                     "dynamic_ip_cond": {
#                         "$cond": {
#                             "if": {
#                                 "$and": [
#                                     {"$eq": ["$is_static", 0]},
#                                     {"$eq": ["$la_id", 0]},
#                                     {"$eq": ["$data_center", 0]},
#                                     {"$in": ["$ps_id", [suppliers_kv["911"], 0]]},
#                                 ]
#                             },
#                             "then": {"c": 1, "u": "$usage"},
#                             "else": {"c": 0, "u": 0},
#                         }
#                     },
#                     # 静态IP（iproyal_residential）
#                     "static_ip_iproyal_cond": {
#                         "$cond": {
#                             "if": {
#                                 "$and": [
#                                     {"$eq": ["$is_static", 1]},
#                                     {"$eq": ["$la_id", 0]},
#                                     {"$eq": ["$data_center", 0]},
#                                     {
#                                         "$in": [
#                                             "$ps_id",
#                                             [
#                                                 suppliers_kv["iproyal_residential"],
#                                             ],
#                                         ]
#                                     },
#                                 ]
#                             },
#                             "then": {"c": 1, "u": "$usage"},
#                             "else": {"c": 0, "u": 0},
#                         }
#                     },
#                     # 静态IP（instant_proxy）
#                     "static_ip_instant_cond": {
#                         "$cond": {
#                             "if": {
#                                 "$and": [
#                                     {"$eq": ["$is_static", 1]},
#                                     {"$eq": ["$la_id", 0]},
#                                     {"$eq": ["$data_center", 1]},
#                                     {
#                                         "$in": [
#                                             "$ps_id",
#                                             [
#                                                 suppliers_kv["instant_proxy"],
#                                             ],
#                                         ]
#                                     },
#                                 ]
#                             },
#                             "then": {"c": 1, "u": "$usage"},
#                             "else": {"c": 0, "u": 0},
#                         }
#                     },
#                     # 静态流量（住宅）
#                     "static_traffic_residential_cond": {
#                         "$cond": {
#                             "if": {
#                                 "$and": [
#                                     {"$eq": ["$is_static", 1]},
#                                     {"$ne": ["$la_id", 0]},
#                                     {"$eq": ["$data_center", 0]},
#                                     {
#                                         "$in": [
#                                             "$ps_id",
#                                             [
#                                                 suppliers_kv["luminati"],
#                                             ],
#                                         ]
#                                     },
#                                 ]
#                             },
#                             "then": {"c": 1, "u": "$usage"},
#                             "else": {"c": 0, "u": 0},
#                         }
#                     },
#                     # 静态流量（机房）
#                     "static_traffic_data_center_cond": {
#                         "$cond": {
#                             "if": {
#                                 "$and": [
#                                     {"$eq": ["$is_static", 1]},
#                                     {"$ne": ["$la_id", 0]},
#                                     {"$eq": ["$data_center", 1]},
#                                     {
#                                         "$in": [
#                                             "$ps_id",
#                                             [
#                                                 suppliers_kv["luminati"],
#                                             ],
#                                         ]
#                                     },
#                                 ]
#                             },
#                             "then": {"c": 1, "u": "$usage"},
#                             "else": {"c": 0, "u": 0},
#                         }
#                     },
#                     # 动态流量（luminati）
#                     "dynamic_traffic_lum_cond": {
#                         "$cond": {
#                             "if": {
#                                 "$and": [
#                                     {"$eq": ["$is_static", 0]},
#                                     {"$ne": ["$la_id", 0]},
#                                     {"$eq": ["$data_center", 0]},
#                                     {
#                                         "$in": [
#                                             "$ps_id",
#                                             [
#                                                 suppliers_kv["luminati"],
#                                             ],
#                                         ]
#                                     },
#                                 ]
#                             },
#                             "then": {"c": 1, "u": "$usage"},
#                             "else": {"c": 0, "u": 0},
#                         }
#                     },
#                     # 动态流量（oxylabs）
#                     "dynamic_traffic_oxy_cond": {
#                         "$cond": {
#                             "if": {
#                                 "$and": [
#                                     {"$eq": ["$is_static", 0]},
#                                     {"$ne": ["$la_id", 0]},
#                                     {"$eq": ["$data_center", 0]},
#                                     {
#                                         "$in": [
#                                             "$ps_id",
#                                             [
#                                                 suppliers_kv["oxylabs"],
#                                             ],
#                                         ]
#                                     },
#                                 ]
#                             },
#                             "then": {"c": 1, "u": "$usage"},
#                             "else": {"c": 0, "u": 0},
#                         }
#                     },
#                 }
#             },
#             {
#                 "$group": {
#                     "_id": "$remote_addr",
#                     "total_counter": {"$sum": 1},
#                     "total_usage": {"$sum": "$usage"},
#                     # 动态IP（911、922）
#                     "dynamic_ip_cond_freq": {"$sum": "$dynamic_ip_cond.c"},
#                     "dynamic_ip_cond_usage": {"$sum": "$dynamic_ip_cond.u"},
#                     # 静态IP（住宅）
#                     "static_ip_iproyal_cond_freq": {"$sum": "$static_ip_iproyal_cond.c"},
#                     "static_ip_iproyal_cond_usage": {"$sum": "$static_ip_iproyal_cond.u"},
#                     # 静态IP（机房）
#                     "static_ip_instant_freq": {"$sum": "$static_ip_instant_cond.c"},
#                     "static_ip_instant_usage": {"$sum": "$static_ip_instant_cond.u"},
#                     # 静态流量（住宅）
#                     "static_traffic_residential_freq": {"$sum": "$static_traffic_residential_cond.c"},
#                     "static_traffic_residential_usage": {"$sum": "$static_traffic_residential_cond.u"},
#                     # 静态流量（机房）
#                     "static_traffic_data_center_freq": {"$sum": "$static_traffic_data_center_cond.c"},
#                     "static_traffic_data_center_usage": {"$sum": "$static_traffic_data_center_cond.u"},
#                     # 动态流量（luminati）
#                     "dynamic_traffic_lum_freq": {"$sum": "$dynamic_traffic_lum_cond.c"},
#                     "dynamic_traffic_lum_usage": {"$sum": "$dynamic_traffic_lum_cond.u"},
#                     # 动态流量（oxylabs）
#                     "dynamic_traffic_oxy_freq": {"$sum": "$dynamic_traffic_oxy_cond.c"},
#                     "dynamic_traffic_oxy_usage": {"$sum": "$dynamic_traffic_oxy_cond.u"},
#                 }
#             },
#             {"$sort": {"total_usage" if order_by_traffic else "total_counter": -1 if desc else 1}},
#             {"$skip": offset},
#             {"$limit": limit},
#         ]
#     )
#     return list(result)


# 域名访问量统计
def get_proxy_forward_data(
    after_ts: int = None,
    before_ts: int = None,
    order_by_traffic: bool = False,
    desc: bool = True,
    start: int = 1,
    end: int = 10,
):
    before_ts = int(before_ts or time.time())
    after_ts = int(after_ts or (before_ts - timedelta(days=30).total_seconds()))
    start, end = (start, end) if start <= end else (end, start)
    if start <= 0 or start == end:
        return []

    # 获取今天的时间戳
    today_ts = int(time.time())
    # 获取查询的时间段范围
    start_date = datetime.datetime.fromtimestamp(after_ts).date()
    end_date = datetime.datetime.fromtimestamp(before_ts).date()

    # 如果查询的时间段包括今天，只查询今天的数据，其余的数据从缓存中获取
    if start_date <= datetime.datetime.now().date() and end_date >= datetime.datetime.now().date():
        # 缓存key中包括了时间范围的信息，如"proxy_forward_data_2022-05-01_2022-05-31"
        cache_key = (
            f"proxy_forward_data_{start_date.strftime('%Y-%m-%d')}_{datetime.datetime.now().date().strftime('%Y-%m-%d')}"
        )
        cached_value = db.redis.get(cache_key)
        if cached_value is not None:
            result = json.loads(cached_value)
        else:
            result = _get_proxy_forward_data_from_db(after_ts, today_ts, order_by_traffic, desc)
            db.redis.set(cache_key, json.dumps(result))
    else:
        # 如果查询的时间段不包括今天，则直接从缓存中获取数据
        cache_key = f"{constants.DOMAIN_ACCESS_COUNT_DAY_PREFIX_KEY}{start_date.strftime('%Y-%m-%d')}_{end_date.strftime('%Y-%m-%d')}"
        cached_value = db.redis.get(cache_key)
        if cached_value is not None:
            result = json.loads(cached_value)
        else:
            result = _get_proxy_forward_data_from_db(after_ts, before_ts, order_by_traffic, desc)
            db.redis.set(cache_key, json.dumps(result))

    # 返回指定范围内的数据
    return result[start - 1 : end]


def _get_proxy_forward_data_from_db(
    after_ts: int = None,
    before_ts: int = None,
    order_by_traffic: bool = False,
    desc: bool = True,
    start: int = 1,
    end: int = 10,
):
    before_ts = int(before_ts or time.time())
    after_ts = int(after_ts or (before_ts - timedelta(days=30).total_seconds()))
    start, end = (start, end) if start <= end else (end, start)
    if start <= 0 or start == end:
        return []
    offset, limit = start - 1, end - start + 1
    suppliers_kv = {
        s["name"]: s["id"]
        for s in db.mysql.query(
            """-- sql
        SELECT id, name FROM t_proxy_suppliers
    """
        )
    }

    result = db.mongo["proxy_forward"].aggregate(
        [
            {"$match": {"timestamp": {"$gte": after_ts, "$lte": before_ts}}},
            {
                "$project": {
                    "remote_addr": 1,
                    "usage": 1,
                    # 动态IP (922/911)
                    "dynamic_ip_cond": {
                        "$cond": {
                            "if": {
                                "$and": [
                                    {"$eq": ["$is_static", 0]},
                                    {"$eq": ["$la_id", 0]},
                                    {"$eq": ["$data_center", 0]},
                                    {"$in": ["$ps_id", [suppliers_kv["911"], 0]]},
                                ]
                            },
                            "then": {"c": 1, "u": "$usage"},
                            "else": {"c": 0, "u": 0},
                        }
                    },
                    # 静态IP（iproyal_residential）
                    "static_ip_iproyal_cond": {
                        "$cond": {
                            "if": {
                                "$and": [
                                    {"$eq": ["$is_static", 1]},
                                    {"$eq": ["$la_id", 0]},
                                    {"$eq": ["$data_center", 0]},
                                    {
                                        "$in": [
                                            "$ps_id",
                                            [
                                                suppliers_kv["iproyal_residential"],
                                            ],
                                        ]
                                    },
                                ]
                            },
                            "then": {"c": 1, "u": "$usage"},
                            "else": {"c": 0, "u": 0},
                        }
                    },
                    # 静态IP（instant_proxy）
                    "static_ip_instant_cond": {
                        "$cond": {
                            "if": {
                                "$and": [
                                    {"$eq": ["$is_static", 1]},
                                    {"$eq": ["$la_id", 0]},
                                    {"$eq": ["$data_center", 1]},
                                    {
                                        "$in": [
                                            "$ps_id",
                                            [
                                                suppliers_kv["instant_proxy"],
                                            ],
                                        ]
                                    },
                                ]
                            },
                            "then": {"c": 1, "u": "$usage"},
                            "else": {"c": 0, "u": 0},
                        }
                    },
                    # 静态流量（住宅）
                    "static_traffic_residential_cond": {
                        "$cond": {
                            "if": {
                                "$and": [
                                    {"$eq": ["$is_static", 1]},
                                    {"$ne": ["$la_id", 0]},
                                    {"$eq": ["$data_center", 0]},
                                    {
                                        "$in": [
                                            "$ps_id",
                                            [
                                                suppliers_kv["luminati"],
                                            ],
                                        ]
                                    },
                                ]
                            },
                            "then": {"c": 1, "u": "$usage"},
                            "else": {"c": 0, "u": 0},
                        }
                    },
                    # 静态流量（机房）
                    "static_traffic_data_center_cond": {
                        "$cond": {
                            "if": {
                                "$and": [
                                    {"$eq": ["$is_static", 1]},
                                    {"$ne": ["$la_id", 0]},
                                    {"$eq": ["$data_center", 1]},
                                    {
                                        "$in": [
                                            "$ps_id",
                                            [
                                                suppliers_kv["luminati"],
                                            ],
                                        ]
                                    },
                                ]
                            },
                            "then": {"c": 1, "u": "$usage"},
                            "else": {"c": 0, "u": 0},
                        }
                    },
                    # 动态流量（luminati）
                    "dynamic_traffic_lum_cond": {
                        "$cond": {
                            "if": {
                                "$and": [
                                    {"$eq": ["$is_static", 0]},
                                    {"$ne": ["$la_id", 0]},
                                    {"$eq": ["$data_center", 0]},
                                    {
                                        "$in": [
                                            "$ps_id",
                                            [
                                                suppliers_kv["luminati"],
                                            ],
                                        ]
                                    },
                                ]
                            },
                            "then": {"c": 1, "u": "$usage"},
                            "else": {"c": 0, "u": 0},
                        }
                    },
                    # 动态流量（oxylabs）
                    "dynamic_traffic_oxy_cond": {
                        "$cond": {
                            "if": {
                                "$and": [
                                    {"$eq": ["$is_static", 0]},
                                    {"$ne": ["$la_id", 0]},
                                    {"$eq": ["$data_center", 0]},
                                    {
                                        "$in": [
                                            "$ps_id",
                                            [
                                                suppliers_kv["oxylabs"],
                                            ],
                                        ]
                                    },
                                ]
                            },
                            "then": {"c": 1, "u": "$usage"},
                            "else": {"c": 0, "u": 0},
                        }
                    },
                }
            },
            {
                "$group": {
                    "_id": "$remote_addr",
                    "total_counter": {"$sum": 1},
                    "total_usage": {"$sum": "$usage"},
                    # 动态IP（911、922）
                    "dynamic_ip_cond_freq": {"$sum": "$dynamic_ip_cond.c"},
                    "dynamic_ip_cond_usage": {"$sum": "$dynamic_ip_cond.u"},
                    # 静态IP（住宅）
                    "static_ip_iproyal_cond_freq": {"$sum": "$static_ip_iproyal_cond.c"},
                    "static_ip_iproyal_cond_usage": {"$sum": "$static_ip_iproyal_cond.u"},
                    # 静态IP（机房）
                    "static_ip_instant_freq": {"$sum": "$static_ip_instant_cond.c"},
                    "static_ip_instant_usage": {"$sum": "$static_ip_instant_cond.u"},
                    # 静态流量（住宅）
                    "static_traffic_residential_freq": {"$sum": "$static_traffic_residential_cond.c"},
                    "static_traffic_residential_usage": {"$sum": "$static_traffic_residential_cond.u"},
                    # 静态流量（机房）
                    "static_traffic_data_center_freq": {"$sum": "$static_traffic_data_center_cond.c"},
                    "static_traffic_data_center_usage": {"$sum": "$static_traffic_data_center_cond.u"},
                    # 动态流量（luminati）
                    "dynamic_traffic_lum_freq": {"$sum": "$dynamic_traffic_lum_cond.c"},
                    "dynamic_traffic_lum_usage": {"$sum": "$dynamic_traffic_lum_cond.u"},
                    # 动态流量（oxylabs）
                    "dynamic_traffic_oxy_freq": {"$sum": "$dynamic_traffic_oxy_cond.c"},
                    "dynamic_traffic_oxy_usage": {"$sum": "$dynamic_traffic_oxy_cond.u"},
                }
            },
            {"$sort": {"total_usage" if order_by_traffic else "total_counter": -1 if desc else 1}},
            {"$skip": offset},
            {"$limit": limit},
        ]
    )
    return list(result)

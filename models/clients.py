import json

import pytz
from datetime import datetime, date
from dateutil import rrule
import pandas as pd
import os

import time
import traceback

from dateutil.relativedelta import relativedelta
from gevent.testing import timing

import constants
import db
from constants import BASE_DIR
from utils import loggers, cache, timing_decorator

log = loggers.use("mysql", os.path.join(BASE_DIR, "log/clients.log"))


def get_users_list(
    uid: int = None,
    email_like: str = None,
    sort: str = None,
    after_ts: int = None,
    before_ts: int = None,
    offset: int = 0,
    limit: int = 20,
):
    if sort not in ("applying_api", "applied_api", "applying_vm", "applied_vm", "applying_paypal", "applied_paypal"):
        sort = "all"
    sql = """-- sql
        SELECT t_users.uid, t_users.name, t_users.email, t_users.created_on, t_users_info.balance, 
        t_users.super_sell, t_users.apply_use_api, t_users.use_api, t_users.free_911, t_users.subid, ref,
        t_users.register_ip as ip_address, t_inv.email as inv_e, apply_win_vm, apply_paypal FROM t_users 
        LEFT JOIN t_users_info ON t_users.uid = t_users_info.uid 
        LEFT JOIN t_users t_inv ON t_inv.uid = invite_for 
        WHERE t_users.deleted_on = 0 
        AND ( %s OR (                                                                       -- 全部
        (%s AND apply_paypal = 1) OR                                                     -- 已经申请paypal支付
        (%s AND apply_paypal = 2) OR                                                        -- 正在申请paypal支付    
        (%s AND apply_win_vm = 1) OR                                                     -- 已经申请远程机器
        (%s AND apply_win_vm = 2) OR                                                        -- 正在申请远程机器    
        (%s AND (t_users.apply_use_api = 1 AND t_users.use_api = 0 )) OR                   -- 正在申请api
        (%s AND t_users.use_api = 1) ))                                                    -- 已申请api
    """

    param = [
        sort == "all",
        sort == "applied_paypal",
        sort == "applying_paypal",
        sort == "applied_vm",
        sort == "applying_vm",
        sort == "applying_api",
        sort == "applied_api",
    ]
    total_sql = """-- sql
        SELECT COUNT(1) AS total FROM t_users 
        LEFT JOIN t_users_info ON t_users.uid = t_users_info.uid 
        LEFT JOIN t_users t_inv ON t_inv.uid = invite_for 
        WHERE t_users.deleted_on = 0 
        AND ( %s OR (                                                                       -- 全部
        (%s AND apply_paypal = 1) OR                                                     -- 已经申请paypal支付
        (%s AND apply_paypal = 2) OR                                                        -- 正在申请paypal支付    
        (%s AND apply_win_vm = 1) OR                                                     -- 已经申请远程机器
        (%s AND apply_win_vm = 2) OR                                                        -- 正在申请远程机器    
        (%s AND (t_users.apply_use_api = 1 AND t_users.use_api = 0 )) OR                   -- 正在申请api
        (%s AND t_users.use_api = 1) ))                                                    -- 已申请api
    """
    total_param = [
        sort == "all",
        sort == "applied_paypal",
        sort == "applying_paypal",
        sort == "applied_vm",
        sort == "applying_vm",
        sort == "applying_api",
        sort == "applied_api",
    ]
    if uid:
        sql += " AND (t_users.uid = %s OR invite_for = %s) "
        total_sql += " AND (t_users.uid = %s OR invite_for = %s) "
        param.extend((uid, uid))
        total_param.extend((uid, uid))
    if email_like:
        sql += " AND (t_users.email LIKE %s OR t_inv.email LIKE %s) "
        total_sql += " AND (t_users.email LIKE %s OR t_inv.email LIKE %s) "
        param.extend((f"%%{email_like}%%", f"%%{email_like}%%"))
        total_param.extend((f"%%{email_like}%%", f"%%{email_like}%%"))
    if after_ts is not None:
        sql += " AND t_users.created_on >= %s "
        total_sql += " AND t_users.created_on >= %s "
        param.append(after_ts)
        total_param.append(after_ts)
    if before_ts is not None:
        sql += " AND t_users.created_on <= %s "
        total_sql += " AND t_users.created_on <= %s "
        param.append(before_ts)
        total_param.append(before_ts)
    sql += " ORDER BY uid DESC LIMIT %s OFFSET %s "
    param.extend((limit, offset))
    print(sql, param)
    total = db.mysql.get(total_sql, *total_param)["total"]
    res = db.mysql.query(sql, *param)
    return {"total": total, "result": res}


def get_all_users(sort: str = None, after_ts: int = None, before_ts: int = None):
    before_ts = int(time.time()) if before_ts is None else int(before_ts)  # 默认 当前时间
    after_ts = int(time.time() - 60 * 60 * 24 * 30 * 30) if after_ts is None else int(after_ts)  # 默认 900天前
    if sort not in ("applying_api", "applied_api", "applying_vm", "applied_vm", "applying_paypal", "applied_paypal"):
        sort = "all"
    return db.mysql.query(
        """
        SELECT t_users.uid, t_users.name, t_users.email, t_users.created_on, t_users_info.balance, 
        t_users.super_sell, t_users.apply_use_api, t_users.use_api, t_users.free_911, t_users.subid, ref,
        t_users.register_ip as ip_address, t_inv.email as inv_e, apply_win_vm, apply_paypal FROM t_users 
        LEFT JOIN t_users_info ON t_users.uid = t_users_info.uid 
        LEFT JOIN t_users t_inv ON t_inv.uid = invite_for
        WHERE t_users.deleted_on = 0
        AND ( %s OR (                                                                       -- 全部
        (%s AND apply_paypal = 1) OR                                                     -- 已经申请paypal支付
        (%s AND apply_paypal = 2) OR                                                        -- 正在申请paypal支付    
        (%s AND apply_win_vm = 1) OR                                                     -- 已经申请远程机器
        (%s AND apply_win_vm = 2) OR                                                        -- 正在申请远程机器    
        (%s AND (t_users.apply_use_api = 1 AND t_users.use_api = 0 )) OR                   -- 正在申请api
        (%s AND t_users.use_api = 1) ))                                                     -- 已经申请api
        AND t_users.created_on BETWEEN %s AND %s ORDER BY t_users.created_on DESC 
    """,
        sort == "all",
        sort == "applied_paypal",
        sort == "applying_paypal",
        sort == "applied_vm",
        sort == "applying_vm",
        sort == "applying_api",
        sort == "applied_api",
        after_ts,
        before_ts,
    )


def get_user_by_uid(uid: int):
    return db.mysql.query(
        """
        SELECT t_users.uid, t_users.name, t_users.email, t_users_info.balance FROM t_users 
        LEFT JOIN t_users_info ON t_users.uid = t_users_info.uid 
        WHERE t_users.uid = %s AND t_users.deleted_on = 0
    """,
        uid,
    )


def get_user_currency_sum() -> list:
    return db.mysql.query(
        """
        SELECT uid, SUM(receive_currency) AS currency_sum, 
        SUM(CASE type WHEN '+' THEN amount ELSE -amount END) AS value_sum FROM t_ip_orders 
        WHERE deleted_on = 0 AND status = 1 AND valid = 1 AND is_inner = 0 AND currency_type != '' GROUP BY uid
    """
    )


def get_user_currency_sum_by_uid(uid):
    uid = (uid,) if isinstance(uid, int) else uid
    return db.mysql.query(
        """
        SELECT uid, SUM(receive_currency) AS currency_sum, 
        SUM(CASE type WHEN '+' THEN amount ELSE -amount END) AS value_sum FROM t_ip_orders 
        WHERE deleted_on = 0 AND status = 1 AND valid = 1 AND is_inner = 0 
        AND currency_type != '' AND uid in %s GROUP BY uid 
    """,
        uid,
    )


def get_user_last_type_time(type: str) -> list:
    return db.mysql.query(
        "SELECT uid ,MAX(t_user_logs.created_on) as last_time FROM t_user_logs "
        "LEFT JOIN t_log_types ON t_log_types.id = t_user_logs.log_type_id "
        "WHERE t_user_logs.deleted_on = 0 AND type = %s GROUP BY uid",
        type,
    )


def get_user_last_type_time_by_uid(uid, log_type: str) -> list:
    uid = (uid,) if isinstance(uid, int) else uid
    return db.mysql.query(
        """-- sql
        SELECT uid ,MAX(t_user_logs.created_on) as last_time FROM t_user_logs 
        LEFT JOIN t_log_types ON t_log_types.id = t_user_logs.log_type_id 
        WHERE t_user_logs.deleted_on = 0 AND uid IN %s AND type = %s GROUP BY uid
    """,
        uid,
        log_type,
    )


def delete_users(uids) -> bool:
    t, uids_type = int(time.time()), type(uids)
    if uids_type == int or uids_type == str:
        uids = [str(uids)]
    elif uids_type == tuple or uids_type == list:
        uids = [str(uid) for uid in uids]
    else:
        raise ValueError("uid type error")
    try:
        effect = db.mysql.execute_rowcount(
            f"UPDATE t_users SET deleted_on = %s WHERE deleted_on = 0 AND uid IN ({','.join(uids)})", t
        )
        if effect > 0:
            db.mysql.execute(f"UPDATE t_users_info SET deleted_on = %s AND deleted_on = 0 AND uid IN ({','.join(uids)})", t)
            return True
        return False
    except:
        log.error(traceback.format_exc())
        return False


def set_super_sell(uids, super_sell: int = 1) -> int:
    t, uids_type = int(time.time()), type(uids)
    if uids_type == int or uids_type == str:
        uids = [str(uids)]
    elif uids_type == tuple or uids_type == list:
        uids = [str(uid) for uid in uids]
    else:
        raise ValueError("uid type error")
    try:
        effect = db.mysql.execute_rowcount(
            "UPDATE t_users SET super_sell = %s, modified_on = %s " f"WHERE deleted_on = 0 AND uid IN ({','.join(uids)})",
            super_sell,
            t,
        )
        return effect
    except:
        return -1


def set_free_911(uids, free_911: int = 1) -> int:
    t, uids_type = int(time.time()), type(uids)
    if uids_type == int or uids_type == str:
        uids = [str(uids)]
    elif uids_type == tuple or uids_type == list:
        uids = [str(uid) for uid in uids]
    else:
        raise ValueError("uid type error")
    try:
        effect = db.mysql.execute_rowcount(
            "UPDATE t_users SET free_911 = %s, modified_on = %s " f"WHERE deleted_on = 0 AND uid IN ({','.join(uids)})",
            free_911,
            t,
        )
        return effect
    except:
        return -1


def get_user_account() -> int:
    return db.mysql.get("SELECT COUNT(*) FROM t_users WHERE deleted_on = 0 ")["COUNT(*)"]


def change_user_use_api(uid: int, apply: int = 0, use: int = 0) -> bool:
    t = int(time.time())
    try:
        effect = db.mysql.execute_rowcount(
            "UPDATE t_users SET apply_use_api = %s, use_api = %s, modified_on = %s " "WHERE deleted_on = 0 and uid = %s ",
            apply,
            use,
            t,
            uid,
        )
        return effect > 0
    except:
        log.error(traceback.format_exc())
        return False


def get_email_blacklists():
    return db.mysql.query(
        """ 
        SELECT id, modified_on, email FROM t_email_blacklists 
        WHERE deleted_on = 0 ORDER BY modified_on DESC 
    """
    )


def get_email_blacklist_by_email(email):
    return db.mysql.get(""" SELECT * FROM t_email_blacklists WHERE deleted_on = 0 AND email = %s """, email)


def get_email_blacklist_by_id(_id):
    return db.mysql.get(""" SELECT * FROM t_email_blacklists WHERE deleted_on = 0 AND id = %s """, _id)


def add_email_blacklist(email) -> int:
    t = int(time.time())
    try:
        eb_obj = db.mysql.get(""" SELECT * FROM t_email_blacklists WHERE email = %s """, email)
        if eb_obj:
            effect = db.mysql.execute_rowcount(
                """ 
                UPDATE t_email_blacklists SET modified_on = %s, deleted_on = 0, note = '', en_note = '' WHERE id = %s
            """,
                t,
                eb_obj["id"],
            )
            eb_id = eb_obj["id"] if effect > 0 else 0
        else:
            eb_id = db.mysql.execute(
                """
                INSERT INTO t_email_blacklists (created_on, modified_on, deleted_on, email) VALUE (%s, %s, %s, %s)
            """,
                t,
                t,
                0,
                email,
            )
        if eb_id:
            uids = db.mysql.query(
                f"""
                SELECT uid FROM t_users WHERE deleted_on = 0 and email LIKE '%%{email}' 
            """
            )
            for uid in uids:
                db.mysql.execute_rowcount(
                    """
                    UPDATE t_user_tokens SET deleted_on = %s WHERE deleted_on = 0 AND uid = %s
                """,
                    t,
                    uid["uid"],
                )
        return eb_id
    except:
        traceback.print_exc()
        return 0


def del_email_blacklist(id):
    t = int(time.time())
    try:
        effect = db.mysql.execute_rowcount(
            """ 
            UPDATE t_email_blacklists SET deleted_on = %s WHERE id = %s 
        """,
            t,
            id,
        )
        if effect > 0:
            eb = db.mysql.get(
                """
                SELECT email, modified_on FROM t_email_blacklists WHERE id = %s AND deleted_on = %s
            """,
                id,
                t,
            )
            if eb and eb.get("email", ""):
                uids = db.mysql.query(
                    f"""
                    SELECT uid FROM t_users WHERE deleted_on = 0 and email LIKE '%%{eb['email']}' 
                """
                )
                print(uids)
                for uid in uids:
                    db.mysql.execute_rowcount(
                        """
                        UPDATE t_user_tokens SET deleted_on = 0 WHERE uid = %s AND deleted_on = %s
                    """,
                        uid["uid"],
                        eb["modified_on"],
                    )
        return effect > 0
    except:
        traceback.print_exc()
        return False


def change_email_blacklist_note(id, note="", en_note=""):
    try:
        effect = db.mysql.execute_rowcount(
            """
            UPDATE t_email_blacklists SET note = %s, en_note = %s WHERE id = %s AND deleted_on = 0
        """,
            note,
            en_note,
            id,
        )
        return effect > 0
    except:
        traceback.print_exc()
        return False


def get_24h_register_account() -> int:
    now = int(time.time())
    before_24h = now - 86400
    return db.mysql.get("SELECT COUNT(*) FROM t_users WHERE deleted_on = 0 AND created_on >= %s ", before_24h)["COUNT(*)"]


def get_7d_register_account() -> int:
    now = int(time.time())
    before_7d = now - 86400 * 7
    return db.mysql.get("SELECT COUNT(*) FROM t_users WHERE deleted_on = 0 AND created_on >= %s ", before_7d)["COUNT(*)"]


def get_30d_register_account() -> int:
    now = int(time.time())
    before_30d = now - 86400 * 30
    return db.mysql.get("SELECT COUNT(*) FROM t_users WHERE deleted_on = 0 AND created_on >= %s ", before_30d)["COUNT(*)"]


def _count_retention(df, day, date, _no=None):
    _no = _no or day
    date_df = df[df["register_date"] == date]  # type:pd.DataFrame
    dic = {"total": date_df["uid"].nunique()}
    dic.update({i: 0 if i < _no else None for i in range(day)})
    se = pd.Series(dic)
    d = df[df["register_date"] == date]
    if d.empty:
        return se
    d = d.pivot_table(index="uid", columns="num", values="ret").fillna(0).sum()
    d.reset_index("num")
    #     print(d)
    se.update(d)
    return se


def get_day_retention_rate_by_login(day: int = 5, time_zone_offset: int = 0) -> dict:
    today = (datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)).date()  # date.today()
    day_list = [date.isoformat(today + relativedelta(days=-i)) for i in range(day)]
    df = pd.DataFrame(
        db.mysql.query(
            """
        SELECT DISTINCT t_users.uid, FROM_UNIXTIME(t_users.created_on - %s,'%%Y-%%m-%%d') AS register_date,
        FROM_UNIXTIME(t_user_logs.created_on - %s,'%%Y-%%m-%%d') AS login_date FROM t_users
        RIGHT JOIN t_user_logs ON t_users.uid = t_user_logs.uid
        WHERE t_users.deleted_on = 0 AND t_user_logs.deleted_on = 0
        AND FROM_UNIXTIME(t_users.created_on + %s,'%%Y-%%m-%%d') > DATE(%s)
    """,
            time_zone_offset * 60,
            time_zone_offset * 60,
            time_zone_offset * 60,
            date.isoformat(today + relativedelta(days=-day)),
        )
    )
    if df.empty:
        return {}
    df["num"] = df.apply(
        lambda item: (
            datetime.strptime(item["login_date"], "%Y-%m-%d") - datetime.strptime(item["register_date"], "%Y-%m-%d")
        ).days,
        axis=1,
    )
    df["ret"] = 1
    res_df = pd.DataFrame({v: _count_retention(df, len(day_list), v, i + 1) for i, v in enumerate(day_list)}).T
    sum_df = res_df.sum()
    sum_df.name = "sum"
    res_df = res_df.append(sum_df).fillna(-1)[::-1]  # type: pd.DataFrame
    return res_df.to_dict("index")


def get_month_retention_rate_by_login(month: int = 5, time_zone_offset: int = 0) -> dict:
    today = (datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)).date()  # date.today()
    d = today - relativedelta(months=month)
    month_start = date(d.year, d.month, 1)
    month_list = [date.isoformat(today + relativedelta(months=-i))[:-3] for i in range(month)]
    df = pd.DataFrame(
        db.mysql.query(
            """
        SELECT DISTINCT t_users.uid, FROM_UNIXTIME(t_users.created_on - %s,'%%Y-%%m') AS register_date,
        FROM_UNIXTIME(t_user_logs.created_on - %s,'%%Y-%%m') AS login_date FROM t_users
        RIGHT JOIN t_user_logs ON t_users.uid = t_user_logs.uid
        WHERE t_users.deleted_on = 0 AND t_user_logs.deleted_on = 0
        AND FROM_UNIXTIME(t_users.created_on + %s,'%%Y-%%m-%%d') >= DATE(%s)
    """,
            time_zone_offset * 60,
            time_zone_offset * 60,
            time_zone_offset * 60,
            date.isoformat(month_start),
        )
    )
    if df.empty:
        return {}
    df["num"] = df.apply(
        lambda item: rrule.rrule(
            rrule.MONTHLY,
            until=datetime.strptime(item["login_date"], "%Y-%m"),
            dtstart=datetime.strptime(item["register_date"], "%Y-%m"),
        ).count()
        - 1,
        axis=1,
    )
    df["ret"] = 1
    res_df = pd.DataFrame({v: _count_retention(df, len(month_list), v, i + 1) for i, v in enumerate(month_list)}).T
    sum_df = res_df.sum()
    sum_df.name = "sum"
    res_df = res_df.append(sum_df).fillna(-1)[::-1]  # type: pd.DataFrame
    return res_df.to_dict("index")


def get_client_subid_collect():
    now = int(time.time())
    before_7d = now - 86400 * 7
    before_30d = now - 86400 * 30
    before_60d = now - 86400 * 60
    return db.mysql.query(
        """
        SELECT subid, COUNT(1) AS collect, COUNT(case WHEN created_on >= %s then 1 end) AS collect_7d, 
        COUNT(case WHEN created_on >= %s then 1 end) AS collect_30d, 
        COUNT(case WHEN created_on >= %s then 1 end) AS collect_60d FROM t_users 
        WHERE deleted_on = 0 GROUP BY subid ORDER BY collect DESC 
    """,
        before_7d,
        before_30d,
        before_60d,
    )


def get_client_ref_collect():
    now = int(time.time())
    before_7d = now - 86400 * 7
    before_30d = now - 86400 * 30
    before_60d = now - 86400 * 60
    return db.mysql.query(
        """
        SELECT ref, COUNT(1) AS collect, COUNT(case WHEN tu.created_on >= %s then 1 end) AS collect_7d, 
        COUNT(case WHEN tu.created_on >= %s then 1 end) AS collect_30d, 
        COUNT(case WHEN tu.created_on >= %s then 1 end) AS collect_60d FROM t_users AS tu 
        LEFT JOIN t_users_info AS tui on tu.uid = tui.uid
        WHERE tu.deleted_on = 0 GROUP BY ref ORDER BY collect DESC 
    """,
        before_7d,
        before_30d,
        before_60d,
    )


def get_client_proxies_usage(after_ts: int = None, before_ts: int = None) -> list:
    """列名对应
    'c_0_0': "dynamic_ip_count",
    'c_0_1': "dynamic_traffic_count",
    'c_1_0': "static_ip_count",
    'c_1_1': "static_traffic_count",
    't_0_0': "dynamic_ip_max_created_on",
    't_0_1': "dynamic_traffic_max_created_on",
    't_1_0': "static_ip_max_created_on",
    't_1_1': "static_traffic_max_created_on",
    's_0_0': "dynamic_ip_usage",
    's_0_1': "dynamic_traffic_usage",
    'ss_0_1': "dynamic_traffic_usage",
    's_1_0': "static_ip_usage",
    's_1_1': "static_traffic_usage",
    'ss_1_1': "static_traffic_usage",
    'v_0_0': "dynamic_ip_value",
    'v_0_1': "dynamic_traffic_value",
    'v_1_0': "static_ip_value",
    'v_1_1': "static_traffic_value",
    """
    after_ts = after_ts or int(time.time()) - 30 * 24 * 60 * 60  # 默认显示30d
    before_ts = before_ts or int(time.time())
    usage_data = db.mysql.query(
        """
        SELECT t_users.uid, email, is_static, la_id != 0 AS is_traffic, COUNT(1) AS c, 
        SUM(req_usage_amount + resp_usage_amount) AS s,
        MAX(t_user_tokens.created_on) AS t  FROM t_user_tokens 
        LEFT JOIN t_users ON t_user_tokens.uid = t_users.uid
        WHERE t_user_tokens.deleted_on = 0 AND network != 'rdp' 
        AND NOT (is_static = 0 AND la_id = 0 AND refund = 1)
        AND t_user_tokens.created_on BETWEEN %s AND %s 
        GROUP BY t_users.uid, email, is_static, la_id != 0
    """,
        after_ts,
        before_ts,
    )
    if not usage_data:
        return []
    usage_df = pd.DataFrame(usage_data)
    usage_df["s"] = usage_df["s"].astype(int)  # Decimal转数据类型为int
    usage_df = usage_df.pivot_table(
        values=["c", "s", "t"], index=["uid", "email"], columns=["is_static", "is_traffic"]
    )  # 做透视
    usage_df.columns = ["_".join(map(str, i)) for i in usage_df.columns.to_list()]  # 改列名(如上函数注释)
    value_data = db.mysql.query(
        """
        SELECT uid, 
               SUM(CASE WHEN payway = 'buy' OR payway = 'buy_a_dynamic' THEN amount ELSE 0 END )           -- +动态IP创建金额
               - SUM(CASE WHEN payway = 'refund' OR payway = 'refund_a_dynamic' THEN amount ELSE 0 END )   -- -动态IP退款金额
               + SUM(CASE WHEN payway = 'repay' OR payway = 'repay_dynamic' THEN amount ELSE 0 END )       -- +动态IP重新扣款金额
               AS v_0_0,     -- 动态IP消耗金额
               SUM(CASE WHEN payway = 'buy_a_static' OR payway = 'buy_static' THEN amount ELSE 0 END )              -- +静态IP创建金额
               - SUM(CASE WHEN payway = 'refund_a_static' OR payway = 'refund_static' THEN amount ELSE 0 END )      -- -动态IP退款金额
               + SUM(CASE WHEN payway = 'repay_a_static' OR payway = 'repay_static' THEN amount ELSE 0 END )        -- +动态IP重新扣款金额
               AS v_1_0,      -- 静态IP消耗金额
               SUM(CASE WHEN payway = 'buy_1g_dynamic_traffic' THEN amount ELSE 0 END ) AS v_0_1,           -- 动态流量消耗金额  
               SUM(CASE WHEN payway = 'buy_1g_dynamic_traffic' THEN traffic_usage ELSE 0 END ) AS ss_0_1,   -- 动态流量消耗金额  
               SUM(CASE WHEN payway = 'buy_1g_static_traffic' THEN amount ELSE 0 END ) AS v_1_1,            -- 静态流量消耗金额
               SUM(CASE WHEN payway = 'buy_1g_static_traffic' THEN traffic_usage ELSE 0 END ) AS ss_1_1     -- 静态流量消耗金额
        FROM t_ip_orders WHERE deleted_on = 0 AND status > 0 AND valid = 1
        AND payway IN ('buy', 'refund', 'repay',                                -- 旧版动态IP代理的 创建、退款、重新扣款
                       'buy_a_dynamic', 'refund_a_dynamic', 'repay_a_dynamic',  -- 动态IP代理的 创建、退款、重新扣款
                       'buy_static', 'refund_static', 'repay_static',           -- 旧版静态IP代理的 创建、退款、重新扣款
                       'buy_a_static', 'refund_a_static', 'repay_a_static',     -- 静态IP代理的 创建、退款、重新扣款
                       'buy_1g_dynamic_traffic', 'buy_1g_static_traffic')       -- 动态流量代理的扣款    -- 静态流量代理的扣款
        AND created_on BETWEEN %s AND %s GROUP BY uid
    """,
        after_ts,
        before_ts,
    )
    value_df = pd.DataFrame(value_data).fillna(0).astype(int)
    result_df = usage_df.join(other=value_df.set_index("uid"), on="uid")
    return result_df.fillna(0).astype(int).reset_index().to_dict(orient="records")  # 缺失值填充0,转换类型为int,修改index,转列表


def change_user_apply_vm(uid: int, value: int):
    try:
        effect = db.mysql.execute_rowcount(
            """
            UPDATE t_users_info SET apply_win_vm = %s WHERE uid = %s AND deleted_on = 0
        """,
            value,
            uid,
        )
        return effect > 0
    except:
        traceback.print_exc()
        return False


def change_user_apply_paypal(uid: int, value: int):
    try:
        effect = db.mysql.execute_rowcount(
            """
            UPDATE t_users_info SET apply_paypal = %s WHERE uid = %s AND deleted_on = 0
        """,
            value,
            uid,
        )
        return effect > 0
    except:
        traceback.print_exc()
        return False


## 辅助工具汇总 ##

# 辅助工具 N小时用量汇总
# def get_hours_client_forward_usage_value(time_zone_offset: int = 0, hours: int = 24) -> dict:
# now = datetime.now(pytz.timezone('Etc/GMT+0')) - relativedelta(minutes=time_zone_offset)
# # before_hours_dict = {(now + relativedelta(hours=-i)).strftime('%Y-%m-%d %H'): {} for i in range(hours + 1)}
# before_hours_dict = {}
# one_hour_sec, col = 3600, "client_forward_ip_usage"
# for i in range(hours + 1, -1, -1):
#     h = now + relativedelta(hours=-i)
#     key = h.strftime('%m/%d %H:00')
#     start_ts = (datetime(year=h.year, month=h.month, day=h.day, hour=h.hour, minute=0, second=0, microsecond=0,
#                          tzinfo=pytz.timezone('Etc/GMT+0')) + relativedelta(minutes=time_zone_offset)).timestamp()
#     # ips = [i['ip_int'] for i in
#     #        db.mongo[col].find({'connect_ts': {'$gte': start_ts, '$lt': start_ts + one_hour_sec}})]
#     # before_hours_dict[key] = {'req_num': len(ips), 'ip_num': len(set(ips))}
#     filters = {'connect_ts': {'$gte': start_ts, '$lt': start_ts + one_hour_sec}}
#     before_hours_dict[key] = {
#         'req_num': db.mongo[col].find(filters).count(),
#         'ip_num': len(db.mongo[col].distinct('ip_int', filters))
#     }
# return before_hours_dict


# 辅助工具 N小时用量汇总
@timing_decorator
def get_hours_client_forward_usage_value(time_zone_offset: int = 0, hours: int = 24) -> dict:
    now = datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)
    before_hours_dict = {}
    for i in range(hours + 1, -1, -1):
        h = now + relativedelta(hours=-i)
        key = h.strftime("%m/%d %H:%M")
        if h < datetime.now(pytz.timezone("Etc/GMT+0")).replace(minute=0, second=0, microsecond=0) - relativedelta(hours=1):
            # cache the result of the past hours
            before_hours_dict[key] = _get_hours_client_forward_usage_value_by_cache(key, time_zone_offset)
        else:
            before_hours_dict[key] = _get_hours_client_forward_usage_value_by_db(key, time_zone_offset)
    return before_hours_dict


def _get_hours_client_forward_usage_value_by_cache(key: str, time_zone_offset: int) -> dict:
    cache_key = f"{constants.CLIENT_FORWARD_IP_USAGE_HOURS_PREFIX_KEY}{time_zone_offset}_{key}"
    if db.redis.exists(cache_key):
        return {k.decode(): int(v) for k, v in db.redis.hgetall(cache_key).items()}
    else:
        data = _get_hours_client_forward_usage_value_by_db(key, time_zone_offset)
        db.redis.hmset(cache_key, data)
        return data


def _get_hours_client_forward_usage_value_by_db(key: str, time_zone_offset: int) -> dict:
    start_time = datetime.strptime(key, "%m/%d %H:%M")
    end_time = start_time + relativedelta(minutes=59)
    start_ts = (start_time + relativedelta(minutes=time_zone_offset)).timestamp()
    end_ts = (end_time + relativedelta(minutes=time_zone_offset)).timestamp()
    col = "client_forward_ip_usage"
    filters = {"connect_ts": {"$gte": start_ts, "$lt": end_ts}}
    return {"req_num": db.mongo[col].find(filters).count(), "ip_num": len(db.mongo[col].distinct("ip_int", filters))}


#  辅助工具 N天用量汇总
@timing_decorator
def get_days_client_forward_usage_value(time_zone_offset: int = 0, days: int = 30) -> dict:
    today = (datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)).date()
    before_days_dict = {}
    one_day_sec, col = 86400, "client_forward_ip_usage"
    for i in range(days + 1, -1, -1):
        d = today + relativedelta(days=-i)
        key = date.isoformat(d)
        before_days_dict[key] = _get_days_client_forward_usage_value_by_cache(key, time_zone_offset)
    return before_days_dict


def _get_days_client_forward_usage_value_by_cache(key: str, time_zone_offset: int) -> dict:
    cache_key = f"{constants.CLIENT_FORWARD_IP_USAGE_DAY_PREFIX_KEY}{time_zone_offset}_{key}"
    if db.redis.exists(cache_key):
        return {k.decode(): int(v) for k, v in db.redis.hgetall(cache_key).items()}
    else:
        data = _get_days_client_forward_usage_value_by_db(key, time_zone_offset)
        if key == datetime.now(pytz.timezone("Etc/GMT+0")).strftime("%Y-%m-%d"):
            db.redis.hmset(cache_key, data)
            db.redis.hmset(cache_key, constants.CACHE_EXPIRE_TIME)
        else:
            db.redis.hmset(cache_key, data)
        return data


def _get_days_client_forward_usage_value_by_db(key: str, time_zone_offset: int) -> dict:
    start_time = datetime.strptime(key, "%Y-%m-%d")
    end_time = start_time + relativedelta(days=1)
    start_ts = (start_time + relativedelta(minutes=time_zone_offset)).timestamp()
    end_ts = (end_time + relativedelta(minutes=time_zone_offset)).timestamp()
    col = "client_forward_ip_usage"
    filters = {"connect_ts": {"$gte": start_ts, "$lt": end_ts}}
    return {"req_num": db.mongo[col].find(filters).count(), "ip_num": len(db.mongo[col].distinct("ip_int", filters))}


def list_announcements():
    return db.mysql.query(
        """
        SELECT id, created_on, modified_on, title, en_title, content, en_content, expired_on, status
        FROM t_announcements WHERE deleted_on = 0 
    """
    )


def get_announcement(_id):
    return db.mysql.get(
        """
        SELECT id, created_on, modified_on, title, en_title, content, en_content, expired_on, status
        FROM t_announcements WHERE id = %s AND deleted_on = 0
    """,
        _id,
    )


def add_announcement(aid, title, en_title, content, en_content, expired_on=0, modified_on=0):
    t = int(time.time())
    try:
        return db.mysql.execute(
            """
            INSERT INTO t_announcements (created_on, modified_on, deleted_on, creator_id, title, en_title, 
            content, en_content, expired_on) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) 
        """,
            t,
            modified_on or t,
            0,
            aid,
            title,
            en_title,
            content,
            en_content,
            expired_on,
        )
    except:
        traceback.print_exc()
        return 0


def update_announcement(_id, title, en_title, content, en_content, expired_on=0, modified_on=0):
    t = int(time.time())
    try:
        effect = db.mysql.execute_rowcount(
            """
            UPDATE t_announcements SET modified_on = %s, title = %s, en_title = %s,  
            content = %s, en_content = %s , expired_on = %s WHERE id = %s AND deleted_on = 0
        """,
            modified_on or t,
            title,
            en_title,
            content,
            en_content,
            expired_on,
            _id,
        )
        return effect > 0
    except:
        traceback.print_exc()
        return False


def change_announcement_status(_id, status):
    try:
        effect = db.mysql.execute_rowcount(
            """
            UPDATE t_announcements SET status = %s WHERE id = %s AND deleted_on = 0
        """,
            status,
            _id,
        )
        return effect > 0
    except:
        traceback.print_exc()
        return False


def delete_announcement(_id):
    t = int(time.time())
    try:
        effect = db.mysql.execute_rowcount(
            """
            UPDATE t_announcements SET deleted_on = %s WHERE id = %s AND deleted_on = 0
        """,
            t,
            _id,
        )
        return effect > 0
    except:
        traceback.print_exc()
        return False


#
@timing_decorator
def get_days_extension_usage_value(days: int = 7, time_zone_offset: int = 0, show_internal: bool = False):
    today = datetime.now(pytz.timezone("Etc/GMT+0")).date()
    before_days_dict = {}
    for i in range(days, -1, -1):
        d = today + relativedelta(days=-i)
        key = date.isoformat(d)
        before_days_dict[key] = _get_days_extension_usage_value_by_cache(key, time_zone_offset, show_internal)
    return before_days_dict


def _get_days_extension_usage_value_by_cache(key: str, time_zone_offset: int, show_internal: bool) -> dict:
    cache_key = f"{constants.EXTENSION_USAGE_DAY_PREFIX_KEY}{time_zone_offset}_{show_internal}_{key}"
    if db.redis.exists(cache_key):
        return {k.decode(): int(v) for k, v in db.redis.hgetall(cache_key).items()}
    else:
        data = _get_days_extension_usage_value_by_db(key, time_zone_offset, show_internal)
        if key == datetime.now(pytz.timezone("Etc/GMT+0")).strftime("%Y-%m-%d"):
            db.redis.hmset(cache_key, data)
            db.redis.expire(cache_key, constants.CACHE_EXPIRE_TIME)
        else:
            db.redis.hmset(cache_key, data)
            db.redis.expire(cache_key, constants.CACHE_EXPIRE_TIME * 365)
        return data


def _get_days_extension_usage_value_by_db(key: str, time_zone_offset: int, show_internal: bool) -> dict:
    exclude_uids = None if show_internal else db.redis.lrange("internal_user_ids", 0, -1)
    exclude_uids_sql = f"AND uid not in ({','.join([uid.decode('utf-8') for uid in exclude_uids])})" if exclude_uids else ""
    group = db.mysql.query(
        f"""-- sql
        SELECT FROM_UNIXTIME(tul.created_on - %s,'%%Y-%%m-%%d') AS date,
        COUNT(DISTINCT IF(tlt.type = 'download_extension', uid, null)) AS download_num,
        COUNT(DISTINCT IF(tlt.type = 'click_extension_btn', uid, null)) AS click_num,
        COUNT(IF(tlt.type = 'download_extension', uid, null)) AS download_reqs,
        COUNT(IF(tlt.type = 'click_extension_btn', uid, null)) AS click_reqs FROM t_user_logs tul
        LEFT JOIN t_log_types tlt ON tul.log_type_id = tlt.id
        WHERE tul.deleted_on = 0 AND tlt.type IN ('download_extension', 'click_extension_btn')
        {exclude_uids_sql}
        AND FROM_UNIXTIME(tul.created_on - %s,'%%Y-%%m-%%d') = %s
        GROUP BY FROM_UNIXTIME(tul.created_on - %s,'%%Y-%%m-%%d');
    """,
        time_zone_offset * 60,
        time_zone_offset * 60,
        key,
        time_zone_offset * 60,
    )
    result = {}
    if group:
        g = group[0]
        result = {
            "download_num": g["download_num"],
            "click_num": g["click_num"],
            "download_reqs": g["download_reqs"],
            "click_reqs": g["click_reqs"],
        }
    else:
        result = {"download_num": 0, "click_num": 0, "download_reqs": 0, "click_reqs": 0}
    return result


# @cache(120)
# def get_months_extension_usage_value(months: int = 6, time_zone_offset: int = 0, show_internal: bool = False):
#     today = (datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)).date()  # date.today()
#     d = today - relativedelta(months=months)
#     months_start = date(d.year, d.month, 1)
#     months_dict = {
#         date.isoformat(today + relativedelta(months=-i))[:-3]: {
#             "download_num": 0,
#             "click_num": 0,
#             "download_reqs": 0,
#             "click_reqs": 0,
#         }
#         for i in range(months)
#     }
#     exclude_uids = None if show_internal else db.redis.lrange("internal_user_ids", 0, -1)
#     exclude_uids_sql = f"AND uid not in ({','.join([uid.decode('utf-8') for uid in exclude_uids])})" if exclude_uids else ""
#     group = db.mysql.query(
#         f"""-- sql
#         SELECT FROM_UNIXTIME(tul.created_on - %s,'%%Y-%%m') AS date,
#         COUNT(DISTINCT IF(tlt.type = 'download_extension', uid, null)) AS download_num,
#         COUNT(DISTINCT IF(tlt.type = 'click_extension_btn', uid, null)) AS click_num,
#         COUNT(IF(tlt.type = 'download_extension', uid, null)) AS download_reqs,
#         COUNT(IF(tlt.type = 'click_extension_btn', uid, null)) AS click_reqs FROM t_user_logs tul
#         LEFT JOIN t_log_types tlt ON tul.log_type_id = tlt.id
#         WHERE tul.deleted_on = 0 AND tlt.type IN ('download_extension', 'click_extension_btn')
#         {exclude_uids_sql}
#         AND FROM_UNIXTIME(tul.created_on - %s,'%%Y-%%m-%%d') >= DATE(%s)
#         GROUP BY FROM_UNIXTIME(tul.created_on - %s,'%%Y-%%m');
#     """,
#         time_zone_offset * 60,
#         time_zone_offset * 60,
#         date.isoformat(months_start),
#         time_zone_offset * 60,
#     )
#     for g in group:
#         months_dict[g["date"]] = {
#             "download_num": g["download_num"],
#             "click_num": g["click_num"],
#             "download_reqs": g["download_reqs"],
#             "click_reqs": g["click_reqs"],
#         }
#     return months_dict

# 浏览器扩展插件 N月汇总
def get_months_extension_usage_value(
    months: int = 6, time_zone_offset: int = 0, show_internal: bool = False, use_cache: bool = True
):
    today = (datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)).date()
    months_start = (today - relativedelta(months=months - 1)).replace(day=1)

    result = {}
    for i in range(months):
        month_key = (months_start + relativedelta(months=i)).strftime("%Y-%m")
        if use_cache:
            month_dict = _get_month_extension_usage_value_by_cache(month_key, time_zone_offset, show_internal)
        else:
            month_dict = _get_month_extension_usage_value_by_db(month_key, time_zone_offset, show_internal)
        result[month_key] = month_dict

    return result


def _get_month_extension_usage_value_by_cache(month_key: str, time_zone_offset: int, show_internal: bool):
    key = f"{constants.EXTENSION_USAGE_MONTH_PREFIX_KEY}_{month_key}_{show_internal}"
    is_current_month = month_key == datetime.now().strftime("%Y-%m")
    if is_current_month:
        expiration = constants.CACHE_EXPIRE_TIME
    else:
        expiration = None
    cached_value = db.redis.get(key)
    if cached_value is not None:
        return json.loads(cached_value)

    month_dict = _get_month_extension_usage_value_by_db(month_key, time_zone_offset, show_internal)
    db.redis.set(key, json.dumps(month_dict), ex=expiration)
    return month_dict


def _get_month_extension_usage_value_by_db(month_key: str, time_zone_offset: int, show_internal: bool):
    exclude_uids = None if show_internal else db.redis.lrange("internal_user_ids", 0, -1)
    exclude_uids_sql = f"AND uid not in ({','.join([uid.decode('utf-8') for uid in exclude_uids])})" if exclude_uids else ""
    group = db.mysql.query(
        f"""-- sql
        SELECT COUNT(DISTINCT IF(tlt.type = 'download_extension', uid, null)) AS download_num,
        COUNT(DISTINCT IF(tlt.type = 'click_extension_btn', uid, null)) AS click_num,
        COUNT(IF(tlt.type = 'download_extension', uid, null)) AS download_reqs,
        COUNT(IF(tlt.type = 'click_extension_btn', uid, null)) AS click_reqs 
        FROM t_user_logs tul 
        LEFT JOIN t_log_types tlt ON tul.log_type_id = tlt.id 
        WHERE tul.deleted_on = 0 AND tlt.type IN ('download_extension', 'click_extension_btn')
        {exclude_uids_sql}
        AND FROM_UNIXTIME(tul.created_on - %s,'%%Y-%%m') = %s;
    """,
        time_zone_offset * 60,
        month_key,
    )
    return {
        "download_num": group[0]["download_num"],
        "click_num": group[0]["click_num"],
        "download_reqs": group[0]["download_reqs"],
        "click_reqs": group[0]["click_reqs"],
    }


def get_internal_invitation_code(after_ts: int = None, before_ts: int = None):
    """
    获取内部邀请码
    :param after_ts:
    :param before_ts:
    :return:
    """
    after_ts = after_ts or 0
    before_ts = before_ts or int(time.time())
    return db.mysql.query(
        """
        SELECT id, created_on, code, remark, url FROM t_internal_invitation_codes 
        WHERE deleted_on = 0 AND created_on BETWEEN %s AND %s
    """,
        after_ts,
        before_ts,
    )


def add_internal_invitation_code(code: str, url: str = "", remark: str = ""):
    """
    增加内部邀请码
    :param code:
    :param url:
    :param remark:
    :return:
    """
    t = int(time.time())
    try:
        db.mysql.execute(
            """
            INSERT INTO t_internal_invitation_codes(created_on, modified_on, deleted_on, code, url, remark) 
            VALUES (%s, %s, %s, %s, %s, %s)
        """,
            t,
            t,
            0,
            code,
            url,
            remark,
        )
        return True
    except:
        return False


def change_internal_invitation_code(id: int, url: str = "", remark: str = ""):
    """
    改变内部邀请码
    :param id:
    :param url:
    :param remark:
    :return:
    """
    t = int(time.time())
    try:
        effect = db.mysql.execute_rowcount(
            """
            UPDATE t_internal_invitation_codes SET modified_on = %s, url = %s, remark = %s 
            WHERE id = %s AND deleted_on = 0
        """,
            t,
            url,
            remark,
            id,
        )
        return effect > 0
    except:
        return False


@cache(120)
def get_internal_invitation_code_days_summary(code_id: int, days: int = 7, time_zone_offset: int = 0):
    """
    统计内部邀请码N天引流情况
    :param days:
    :param time_zone_offset:
    :return:
    """
    today = (datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)).date()  # date.today()
    before_days_dict = {date.isoformat(today + relativedelta(days=-i)): 0 for i in range(days + 1)}
    group = db.mysql.query(
        """
        SELECT FROM_UNIXTIME(tui.created_on - %s,'%%Y-%%m-%%d') AS date, COUNT(1) AS sum
        FROM t_users_info tui WHERE deleted_on = 0 AND it_invite_for = %s
        AND FROM_UNIXTIME(tui.created_on - %s,'%%Y-%%m-%%d') >= DATE(%s) 
        GROUP BY FROM_UNIXTIME(tui.created_on - %s,'%%Y-%%m-%%d');
    """,
        time_zone_offset * 60,
        code_id,
        time_zone_offset * 60,
        date.isoformat(today + relativedelta(days=-days - 1)),
        time_zone_offset * 60,
    )
    for g in group:
        before_days_dict[g["date"]] = g["sum"]
    return before_days_dict


@cache(120)
def get_invitation_codes_days_summary(days: int = 7, time_zone_offset: int = 0):
    """
    统计邀请码s引流数量
    :param days:
    :param time_zone_offset:
    :return:
    """
    today = (datetime.now(pytz.timezone("Etc/GMT+0")) - relativedelta(minutes=time_zone_offset)).date()  # date.today()
    group = db.mysql.query(
        """
        SELECT  tiic.code, COUNT(1) AS sum FROM t_users_info tui 
        LEFT JOIN t_internal_invitation_codes tiic on tiic.id =tui.it_invite_for
        WHERE tui.deleted_on = 0 AND tiic.deleted_on = 0
        AND FROM_UNIXTIME(tui.created_on - %s, '%%Y-%%m-%%d') >= DATE(%s) 
        GROUP BY tiic.code ORDER BY sum DESC 
    """,
        time_zone_offset * 60,
        date.isoformat(today + relativedelta(days=-days - 1)),
    )
    return group

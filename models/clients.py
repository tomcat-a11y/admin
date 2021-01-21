import os

import time
import traceback
import db
from constants import BASE_DIR
from utils import loggers

log = loggers.use("mysql", os.path.join(BASE_DIR, "log/clients.log"))


def get_all_users() -> list:
    return db.mysql.query("SELECT t_users.uid, name, email, t_users.created_on, t_users_info.balance, super_sell, "
                          "apply_use_api, use_api, free_911, subid,"
                          "INET_NTOA(ip_addr) as ip_address FROM t_users "
                          "LEFT JOIN t_users_info ON t_users.uid = t_users_info.uid "
                          "LEFT JOIN t_ips ON t_ips.id = t_users.register_ip_id "
                          "WHERE t_users.deleted_on = 0 ORDER BY t_users.created_on DESC ")


def get_user_currency_sum() -> list:
    return db.mysql.query("SELECT uid, SUM(receive_currency) AS currency_sum FROM t_ip_orders "
                          "WHERE deleted_on = 0 AND status = 1 AND valid = 1 AND is_inner = 0 GROUP BY uid")


def get_user_last_type_time(type:str) -> list:
    return db.mysql.query("SELECT uid ,MAX(t_user_logs.created_on) as last_time FROM t_user_logs "
                          "LEFT JOIN t_log_types ON t_log_types.id = t_user_logs.log_type_id "
                          "WHERE t_user_logs.deleted_on = 0 AND type = %s GROUP BY uid", type)


def delete_users(uids) -> bool:
    t, uids_type = int(time.time()), type(uids)
    if uids_type == int or uids_type == str:
        uids = [str(uids)]
    elif uids_type == tuple or uids_type == list:
        uids = [str(uid) for uid in uids]
    else:
        raise ValueError("uid type error")
    try:
        effect = db.mysql.execute_rowcount(f"UPDATE t_users SET deleted_on = %s WHERE deleted_on = 0 AND uid IN ({','.join(uids)})", t)
        if effect > 0:
            db.mysql.execute(f"UPDATE t_users_info SET deleted_on = %s AND deleted_on = 0 AND uid IN ({','.join(uids)})", t)
            return True
        return False
    except:
        log.error(traceback.format_exc())
        return False


def set_super_sell(uids, super_sell:int=1) -> int :
    t, uids_type = int(time.time()), type(uids)
    if uids_type == int or uids_type == str:
        uids = [str(uids)]
    elif uids_type == tuple or uids_type == list:
        uids = [str(uid) for uid in uids]
    else:
        raise ValueError("uid type error")
    try:
        effect = db.mysql.execute_rowcount("UPDATE t_users SET super_sell = %s, modified_on = %s "
                                           f"WHERE deleted_on = 0 AND uid IN ({','.join(uids)})", super_sell, t)
        return effect
    except:
        return -1


def set_free_911(uids, free_911:int=1) -> int :
    t, uids_type = int(time.time()), type(uids)
    if uids_type == int or uids_type == str:
        uids = [str(uids)]
    elif uids_type == tuple or uids_type == list:
        uids = [str(uid) for uid in uids]
    else:
        raise ValueError("uid type error")
    try:
        effect = db.mysql.execute_rowcount("UPDATE t_users SET free_911 = %s, modified_on = %s "
                                           f"WHERE deleted_on = 0 AND uid IN ({','.join(uids)})", free_911, t)
        return effect
    except:
        return -1


def get_user_account() -> int:
    return db.mysql.get("SELECT COUNT(*) FROM t_users WHERE deleted_on = 0 ")['COUNT(*)']


def change_user_use_api(uid:int, apply:int=0, use:int=0) -> bool:
    t = int(time.time())
    try:
        effect = db.mysql.execute_rowcount("UPDATE t_users SET apply_use_api = %s, use_api = %s, modified_on = %s "
                                           "WHERE deleted_on = 0 and uid = %s ", apply, use, t, uid)
        return effect > 0
    except:
        log.error(traceback.format_exc())
        return False


def get_24h_register_account() -> int:
    now = int(time.time())
    before_24h = now - 86400
    return db.mysql.get("SELECT COUNT(*) FROM t_users WHERE deleted_on = 0 AND created_on >= %s ", before_24h)['COUNT(*)']


def get_7d_register_account() -> int:
    now = int(time.time())
    before_7d = now - 86400 * 7
    return db.mysql.get("SELECT COUNT(*) FROM t_users WHERE deleted_on = 0 AND created_on >= %s ", before_7d)['COUNT(*)']


def get_30d_register_account() -> int:
    now = int(time.time())
    before_30d = now - 86400 * 30
    return db.mysql.get("SELECT COUNT(*) FROM t_users WHERE deleted_on = 0 AND created_on >= %s ", before_30d)['COUNT(*)']

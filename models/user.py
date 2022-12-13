import hashlib
import traceback

import os

import time

import pandas as pd

import db
from constants import BASE_DIR
from utils import loggers

log = loggers.use("mysql", os.path.join(BASE_DIR, "log/user.log"))


def get_admin_by_aid(aid: int) -> dict:
    return db.mysql.get("SELECT * FROM t_admins WHERE deleted_on = 0 AND aid = %s", aid)


def get_admin_by_email(email:str) -> dict:
    return db.mysql.get("SELECT * FROM t_admins WHERE deleted_on = 0 AND email = %s ", email)


def add_admin(email:str, salt:str="") -> bool:
    t = int(time.time())
    try:
        db.mysql.execute("INSERT INTO t_admins (email, created_on, salt) VALUES (%s, %s, %s)", email, t, salt)
        return True
    except:
        return False


def change_admin_name(aid: int, name:str) -> bool:
    t = int(time.time())
    try:
        effect = db.mysql.execute_rowcount("UPDATE t_admins SET name = %s, modified_on = %s "
                                           "WHERE aid = %s AND deleted_on = 0 ", name, t, aid)
        return effect > 0
    except:
        log.error(traceback.format_exc())
        return False


def change_admin_password(aid: int, pwd:str, salt: str) -> bool:
    t = int(time.time())
    created_on = get_admin_by_aid(aid)['created_on']
    created_on_md5 = hashlib.md5(str(created_on).encode("utf-8")).hexdigest()
    password = hashlib.md5((pwd + created_on_md5).encode("utf-8")).hexdigest()
    try:
        effect = db.mysql.execute_rowcount("UPDATE t_admins SET password = %s, salt = %s, modified_on = %s "
                                           "WHERE aid = %s AND deleted_on = 0 ", password, salt, t, aid)
        return effect > 0
    except:
        log.error(traceback.format_exc())
        return False


def delete_admin(aid:int) -> bool:
    t = int(time.time())
    try:
        effect = db.mysql.execute("UPDATE t_admins SET deleted_on = %s WHERE aid = %s AND deleted_on = 0 ", t, aid)
        return effect > 0
    except:
        log.error(traceback.format_exc())
        return False


def get_admin_role_by_aid(aid: int) -> dict:
    return db.mysql.get("SELECT aid, t_admins_role.id FROM t_admins "
                        "LEFT JOIN t_admins_role ON t_admins_role.id = t_admins.role "
                        "WHERE t_admins.deleted_on = 0 AND t_admins_role.deleted_on = 0 AND t_admins.aid = %s", aid)


def get_role_by_id(role_id: int) -> dict:
    return db.mysql.get("SELECT * FROM t_admins_role WHERE id = %s AND deleted_on = 0 ", role_id)


def get_all_role() -> list:
    return db.mysql.query("SELECT * FROM t_admins_role WHERE deleted_on = 0")



def get_reward_users_list():
    res = db.mysql.query("""-- sql
        SELECT email, inv_code, inv_subid, withdrawal_value, inviter_rebate, invitee_max_num, 
        invitee_max_days, withdrawal_min_acc, withdrawal_months_num FROM t_invite_users AS tiu
        LEFT JOIN t_invite_users_info AS tiui ON tiu.id = tiui.inv_uid
        LEFT JOIN t_invite_user_settings AS tius ON tius.inv_uid = tiu.id
        WHERE tiu.deleted_on = 0 ORDER BY 
    """)
    
    def dulFloat(item):
        item['withdrawal_value'] = float(item['withdrawal_value'])
        item['inviter_rebate'] = float(item['inviter_rebate'])
        return item
        
    return [dulFloat(i) for i in res]
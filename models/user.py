from datetime import datetime
import hashlib
import traceback

import os

import time
import constants
import pandas as pd
import pytz
import db
from dateutil.relativedelta import relativedelta
from constants import BASE_DIR
from utils import loggers

log = loggers.use("mysql", os.path.join(BASE_DIR, "log/user.log"))


def get_admin_by_aid(aid: int) -> dict:
    return db.mysql.get("SELECT * FROM t_admins WHERE deleted_on = 0 AND aid = %s", aid)


def change_user_status(uid:int):
    row = db.mysql.get("SELECT could_get_special_areas FROM t_users WHERE  uid = %s limit 1", uid)
    if row:
        status = 0 if row['could_get_special_areas'] == 1 else 1
        db.mysql.execute("UPDATE t_users SET could_get_special_areas = %s WHERE uid = %s", status, uid)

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
        SELECT tiu.id, tiu.created_on, email, inv_code, inv_subid, withdrawal_value, inviter_rebate, invitee_max_num, 
        invitee_max_days, withdrawal_min_acc, withdrawal_months_num FROM t_invite_users AS tiu
        LEFT JOIN t_invite_users_info AS tiui ON tiu.id = tiui.inv_uid
        LEFT JOIN t_invite_user_settings AS tius ON tius.inv_uid = tiu.id
        WHERE tiu.deleted_on = 0 ORDER BY tiu.created_on DESC
    """)
    
    def dulFloat(item):
        item['withdrawal_value'] = float(item['withdrawal_value'])
        item['inviter_rebate'] = float(item['inviter_rebate'])
        return item
        
    return [dulFloat(i) for i in res]


def get_reward_user_setting(inv_uid: int):
    res = db.mysql.get("""-- sql
        SELECT inv_code, inv_subid, inviter_rebate, invitee_max_num, 
        invitee_max_days, withdrawal_min_acc, withdrawal_months_num FROM t_invite_user_settings tius
        LEFT JOIN t_invite_users_info AS tiui ON tius.inv_uid = tiui.inv_uid
        WHERE tius.deleted_on = 0 AND tius.inv_uid = %s 
    """, inv_uid)
    res['inviter_rebate'] = float(res['inviter_rebate'])        
    return res


def change_reward_user_setting(inv_uid: int, inv_subid: str, inviter_rebate: float, 
        invitee_max_num: int, invitee_max_days: int, withdrawal_min_acc: float, withdrawal_months_num: int) -> bool:
    try:
        effect = db.mysql.execute_rowcount("""-- sql
            UPDATE t_invite_user_settings, t_invite_users_info 
            SET inv_subid = %s, inviter_rebate = %s, invitee_max_num = %s, 
            invitee_max_days = %s, withdrawal_min_acc = %s, withdrawal_months_num = %s  
            WHERE t_invite_user_settings.inv_uid = t_invite_users_info.inv_uid AND t_invite_user_settings.inv_uid = %s
        """, inv_subid, inviter_rebate, invitee_max_num, invitee_max_days, withdrawal_min_acc, 
        withdrawal_months_num, inv_uid)
        return effect > 0
    except:
        traceback.print_exc()


def get_inv_order_by_inv_uid(inv_uid: int):
    return db.mysql.query("""-- sql
        SELECT tu.name, tu.email, tio.created_on, tio.charge_num, tio.payway, tio.charge_value,
        tio.value, tp.note, other FROM t_invite_orders AS tio 
        LEFT JOIN t_users tu ON tu.uid = tio.uid
        LEFT JOIN t_payways tp ON tp.payway = tio.payway
        WHERE tio.inv_uid = %s AND tio.deleted_on = 0 ORDER BY order_id DESC
    """, inv_uid)
    

def get_inv_user_settings(inv_uid):  
    try:
        return db.mysql.get("""-- sql
            SELECT * FROM t_invite_user_settings WHERE deleted_on = 0 AND inv_uid = %s
        """, inv_uid)
    except :
        return None
    
    
def get_and_update_withdrawal(inv_uid: int):
    try:
        setting = get_inv_user_settings(inv_uid=inv_uid)
        tz = pytz.timezone('Etc/GMT+8')
        now_dt = datetime.now(tz)
        reward_date = now_dt - relativedelta(months=setting['withdrawal_months_num'])
        limit_date = datetime(year=reward_date.year, month=reward_date.month, day=reward_date.day, tzinfo=tz)
        sum_value = db.mysql.get("""-- sql
            SELECT SUM(value) AS s FROM t_invite_orders 
            WHERE inv_uid = %s AND deleted_on = 0 AND status IN (1)
            AND (payway != %s OR (payway = %s AND created_on < %s))
        """, inv_uid, constants.REWARD_USER_CHARGE_PAYWAY, constants.REWARD_USER_CHARGE_PAYWAY, 
            int(limit_date.timestamp()))['s'] or 0
        db.mysql.execute("""-- sql
            UPDATE t_invite_users_info SET withdrawal_value = %s WHERE inv_uid = %s
        """, sum_value, inv_uid)
        return float(sum_value) if sum_value >= setting['withdrawal_min_acc'] else 0
    except:
        traceback.print_exc()
        return None
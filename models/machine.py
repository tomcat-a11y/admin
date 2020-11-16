from datetime import datetime

import os

import time
import hashlib
import traceback


import db
from constants import BASE_DIR
from utils import loggers


log = loggers.use("mysql", os.path.join(BASE_DIR, "log/machine_model.log"))


def add_machine(ip_address: int, is_linux: bool=True) -> int or None:
    t = int(time.time())
    try:
        res = db.mysql.get("SELECT * FROM t_ips WHERE ip_addr = %s", ip_address)
        if res:
            db.mysql.execute("UPDATE t_ips SET deleted_on = %s, modified_on = %s WHERE ip_addr = %s", 0, t, ip_address)
            db.mysql.execute("UPDATE t_proxy_machines SET deleted_on = %s, modified_on = %s WHERE ip_id = %s", 0, t, res['id'])
            machine_id = res['id']
        else:
            id = db.mysql.execute("INSERT INTO t_ips(created_on, modified_on, deleted_on, ip_addr)"
                                  "VALUES (%s, %s, %s, %s)", t, t, 0, ip_address)
            machine_id = db.mysql.execute("INSERT INTO t_proxy_machines(ip_id, created_on, modified_on, deleted_on, is_linux)"
                                          "VALUES (%s, %s, %s, %s, %s)", id, t, t, 0, is_linux)
        return machine_id
    except:
        log.error(traceback.format_exc())
        return None


def delete_machine(ip_address) -> bool:
    t = int(time.time())
    try:
        res = db.mysql.get("SELECT * FROM t_ips WHERE ip_addr = %s AND deleted_on = 0", ip_address)
        if res:
            db.mysql.execute("UPDATE t_ips SET deleted_on = %s WHERE ip_addr = %s", t, ip_address)
            db.mysql.execute("UPDATE t_proxy_machines SET deleted_on = %s WHERE ip_id = %s", t, res['id'])
            return True
        else:
            return True
    except:
        log.error(traceback.format_exc())
        return False


def change_proxy_ip_health(pi_id: int, health: bool) -> bool:
    t = time.time()
    try:
        db.mysql.execute("UPDATE t_proxy_ips SET modified_on = %s, health = %s WHERE id = %s", t, health, pi_id)
        return True
    except:
        log.error(traceback.format_exc())
        return False

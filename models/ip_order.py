import os
import traceback
import time
import datetime
import re
import db
from constants import BASE_DIR
from utils import loggers

log = loggers.use("mysql", os.path.join(BASE_DIR, "log/ip_order.log"))


def set_ip_order(uid: int, type: str, currency_type: str, currency: int, receive_currency: int, payway: str,
                 pay_order: str, amount: int, status: int, checksum: bool, valid: bool, is_inner: bool) -> int:
    if type not in ['+', '-']:
        return 0
    order_id = int(re.sub(r"-|:|\.| ", '', str(datetime.datetime.now()))) // 100
    last_order = db.mysql.get("SELECT total_money, balance FROM t_ip_orders "
                              "WHERE deleted_on = 0 AND uid = %s AND status = 1 AND valid = true  "
                              "ORDER BY orderid DESC LIMIT 1", uid)
    total_money, balance = 0, 0
    if last_order:
        if type == "+":
            total_money, balance = last_order['total_money'] + amount, last_order['balance'] + amount
        elif type == "-":
            total_money, balance = last_order['total_money'], last_order['balance'] - amount
    else:
        if type == "+":
            total_money, balance = amount, amount
        elif type == "-":
            total_money, balance = 0, -amount
    if balance < 0:
        return 0
    t = int(time.time())
    try:
        db.mysql.execute("INSERT INTO t_ip_orders(orderid, created_on, modified_on, deleted_on, "
                         "uid, `type`, currency_type, currency, receive_currency, payway, pay_order, "
                         "amount, balance, total_money, status, checksum, valid, is_inner ) "
                         "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                         order_id, t, t, 0, uid, type, currency_type, currency, receive_currency, payway, pay_order,
                         amount, balance, total_money, status, checksum, valid, is_inner)
        db.mysql.execute("UPDATE t_users_info SET balance = %s, total_balance = %s, ex_balance = %s, modified_on = %s "
                         "WHERE uid = %s", balance, total_money, total_money - balance, t, uid)
        return order_id
    except:
        log.error(traceback.format_exc())
        return 0


def get_all_ip_order() -> list:
    return db.mysql.query("SELECT orderid, t_ip_orders.created_on, email, t_ip_orders.type, currency_type, "
                          "t_ip_orders.currency, pay_order, amount, balance, is_inner, note, en_note "
                          "FROM t_ip_orders LEFT JOIN t_users ON t_users.uid = t_ip_orders.uid "
                          "LEFT JOIN t_payways ON t_payways.payway = t_ip_orders.payway "
                          "WHERE t_ip_orders.deleted_on = 0 AND status > 0 AND valid = 1 ORDER BY orderid DESC")
                          # "AND t_ip_orders.payway != 'refund' AND (t_ip_orders.type = '+' OR is_inner = 1)")


def get_amount_record() -> dict:
    not_inner =  db.mysql.get("SELECT SUM(amount) FROM t_ip_orders WHERE deleted_on = 0 AND  status = 1 AND valid = 1 AND is_inner = 0")['SUM(amount)']
    is_inner = db.mysql.get("SELECT SUM(amount) FROM t_ip_orders WHERE deleted_on = 0 AND  status = 1 AND valid = 1 AND is_inner = 1")['SUM(amount)']
    return {'total': int(not_inner + is_inner), 'not_inner': int(not_inner), 'is_inner': int(is_inner)}


def get_currency_record() -> dict:
    total = db.mysql.get("SELECT SUM(receive_currency) FROM t_ip_orders WHERE deleted_on = 0 AND status = 1 AND valid = 1")['SUM(receive_currency)']
    return {'total': int(total)}

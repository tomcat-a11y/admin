from datetime import datetime

import os

import time
import hashlib
import traceback
import ipaddress
from typing import Union
import db
from constants import BASE_DIR
from utils import loggers


log = loggers.use("mysql", os.path.join(BASE_DIR, "log/machine_model.log"))


def get_supplier_by_name(name) -> dict:
    return db.mysql.get("SELECT * FROM t_proxy_suppliers WHERE deleted_on = 0 AND name = %s", name)


def add_machine(ip_address: Union[int, str], supplier_id:int, is_linux: bool=True, public_ip:int="", vm_name:str="",
                forward_port_start:int=0, forward_port_end:int=0) -> int or None:
    t = int(time.time())
    try:
        ip_address = ipaddress.ip_address(ip_address)
        res = db.mysql.get("""
            SELECT t_proxy_machines.id FROM t_proxy_machines LEFT JOIN t_ips ON t_proxy_machines.ip_id = t_ips.id 
            WHERE CAST(CONV(ip_address, 16, 10) AS SIGNED) = %s ORDER BY t_proxy_machines.created_on DESC LIMIT 1
        """, int(ip_address))
        if res:
            db.mysql.execute_rowcount("""
                UPDATE t_proxy_machines SET deleted_on = %s, modified_on = %s, ps_id = %s, public_ip = %s, vm_name = %s,  
                forward_port_start = %s, forward_port_end = %s, fault = 0 WHERE id = %s
            """, 0, t, supplier_id, public_ip, vm_name, forward_port_start, forward_port_end, res['id'])
            machine_id = res['id']
            if supplier_id == get_supplier_by_name("911")['id']:
                if not get_911_account(machine_id):    # 当前机器没有 分配911账号
                    ##  分配一个911账号
                    account = get_911_account(0)
                    if account:
                        effect = db.mysql.execute_rowcount("""
                            UPDATE t_911_accounts SET modified_on = %s, pm_id = %s WHERE id = %s
                        """, t, machine_id, account['id'])
                        if effect:
                           log.info(f"机器绑定账号成功: {str(ip_address)} -> {account['username']}")
                        else:
                            log.error("机器绑定账号失败")
                    else:
                        log.error('没有闲置的911账号了')
        else:
            id = db.mysql.execute("""
                INSERT INTO t_ips(created_on, modified_on, deleted_on, ip_addr, ip_address) 
                VALUES (%s, %s, %s, %s, HEX(INET6_ATON(%s)))
            """, t, t, 0, int(ip_address) if type(ip_address) == ipaddress.IPv4Address else 0, str(ip_address))
            machine_id = db.mysql.execute("""
                INSERT INTO t_proxy_machines(ip_id, created_on, modified_on, deleted_on, is_linux, ps_id, 
                forward_port_start, forward_port_end, public_ip, vm_name) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, id, t, t, 0, is_linux, supplier_id, forward_port_start, forward_port_end, public_ip, vm_name)
        return machine_id
    except:
        log.error(traceback.format_exc())
        return None


def delete_machine(ip_address: Union[int, str]) -> int:
    t = int(time.time())
    try:
        ip_address = ipaddress.ip_address(ip_address)
        res = db.mysql.get("""
            SELECT t_proxy_machines.id FROM t_proxy_machines LEFT JOIN t_ips ON t_proxy_machines.ip_id = t_ips.id 
            WHERE CAST(CONV(ip_address, 16, 10) AS SIGNED) = %s ORDER BY t_proxy_machines.deleted_on DESC LIMIT 1
        """, int(ip_address))
        if res:
            return db.mysql.execute_rowcount("UPDATE t_proxy_machines SET deleted_on = %s WHERE id = %s", t, res['id'])
        return 0
    except:
        log.error(traceback.format_exc())
        return -1


def change_proxy_ip_health(pi_id: int, health: bool) -> bool:
    t = time.time()
    try:
        db.mysql.execute("UPDATE t_proxy_ips SET modified_on = %s, health = %s WHERE id = %s", t, health, pi_id)
        return True
    except:
        log.error(traceback.format_exc())
        return False


def get_proxy_ip_with_id(pi_id: int) -> dict:
    return db.mysql.get("""
        SELECT t_proxy_ips.id, t_proxy_ips.created_on, online, status, health, 
        CAST(CONV(ip_address, 16, 10) AS SIGNED) AS ip_addr, pm_id FROM t_proxy_ips 
        LEFT JOIN t_ips ON t_ips.id = t_proxy_ips.ip_id 
        WHERE t_proxy_ips.deleted_on = 0 AND t_proxy_ips.id = %s 
        ORDER BY t_proxy_ips.created_on DESC LIMIT 1
    """, pi_id)


def get_user_token_by_pi_id(pi_id: int) -> list:
    return db.mysql.query("SELECT t_users.uid, t_users.name, t_users.email, t_user_tokens.id, refund FROM t_user_tokens "
                          "LEFT JOIN t_users ON t_user_tokens.uid = t_users.uid "
                          "WHERE t_user_tokens.deleted_on = 0 AND expired = 0 AND pi_id = %s", pi_id)


def change_user_token_refund(id_list=None, refund:int=0) -> int:
    if id_list is None or len(id_list) == 0:
        return 0
    if type(id_list) not in (int, tuple, list):
        raise TypeError("id_list must type of tuple/list")
    if type(id_list) == int:
        id_list = [id_list]
    t = int(time.time())
    sql = f"UPDATE t_user_tokens SET refund = %s, modified_on = %s WHERE "\
          f"id IN ({','.join([str(i) for i in id_list])})"
    print(sql)
    return db.mysql.execute_rowcount(sql, refund, t)


def get_machine_by_ip_addr(ip_addr:int) -> dict:
    """
    通过IP地址获取对应的机器的信息
    :param ip_addr:  已经转换为int类型ip地址
    :return:
    """
    return db.mysql.get("""
        SELECT t_proxy_machines.id as id, ip_addr, ps_id, is_linux, forward_port_start, forward_port_end, 
        t_proxy_machines.deleted_on as deleted_on FROM t_proxy_machines 
        LEFT JOIN t_ips ON t_proxy_machines.ip_id = t_ips.id 
        WHERE CAST(CONV(ip_address, 16, 10) AS SIGNED) = %s AND t_proxy_machines.deleted_on = 0 
        ORDER BY t_proxy_machines.created_on DESC LIMIT 1
    """, ip_addr)


def get_machine_by_id(pm_id: int) -> dict:
    """
    通过IP地址获取对应的机器的信息
    :param ip_addr:  已经转换为int类型ip地址
    :return:
    """
    return db.mysql.get("""
        SELECT t_proxy_machines.id, CAST(CONV(ip_address, 16, 10) AS SIGNED) AS ip_addr, is_linux, domain,
        forward_port_start, forward_port_end, t_proxy_machines.deleted_on FROM t_proxy_machines 
        LEFT JOIN t_ips ON t_proxy_machines.ip_id = t_ips.id 
        WHERE t_proxy_machines.id = %s AND t_proxy_machines.deleted_on = 0
    """, pm_id)


def get_911_account(pm_id: int) -> dict:
    return db.mysql.get("SELECT * FROM t_911_accounts WHERE deleted_on = 0 AND pm_id = %s LIMIT 1", pm_id)


def get_machine_using_port(machine_id: int) -> list:
    """
    获取每个机器当前被使用的端口
    :param machine_id:  机器的ID
    :return: 返回端口整形列表  eg: [4001, 4003, ...]
    """
    # 满足正在使用的端口的条件： 1 未过期（online = 1）；  2 当初请求开端口时返回成功（status = 1）
    using_port_dicts = db.mysql.query("""
        SELECT port FROM t_proxy_ips WHERE deleted_on = 0 AND online = 1 AND status = 1 AND pm_id = %s
    """, machine_id)
    return [using_port_dict['port'] for using_port_dict in using_port_dicts]


def get_secondary_911_proxy(username: str, password:str) -> dict:
    return db.mysql.get("""
        SELECT * FROM t_proxy_ips WHERE username = %s AND password = %s AND deleted_on = 0 AND online = 1 AND status = 1 
        ORDER BY created_on DESC LIMIT 1 
    """, username, password)


def set_secondary_911_proxy(id: int, health:int=1) -> int:
    t = int(time.time())
    return db.mysql.execute_rowcount("""
        UPDATE t_proxy_ips SET health = %s, modified_on = %s WHERE deleted_on = 0 AND id = %s
    """, health, t, id)


def add_secondary_911_proxy(ip_addr: Union[int,str], username: str, password:str, pm_id: int, port: int, health:int=1,
                            country_id:int=0, state_id:int=0, city_id:int=0) -> int:
    t = int(time.time())
    try:
        ip_addr = ipaddress.ip_address(ip_addr)
        ip_id_obj = db.mysql.get("""
            SELECT * FROM t_ips WHERE CAST(CONV(ip_address, 16, 10) AS SIGNED) = %s 
        """, int(ip_addr))
        if ip_id_obj:
            db.mysql.execute("UPDATE t_ips SET deleted_on = %s, modified_on = %s WHERE id = %s", t, t, ip_id_obj['id'])
            ip_id = ip_id_obj['id']
        else:
            ip_id = db.mysql.execute("""
                INSERT INTO t_ips(created_on, modified_on, deleted_on, ip_address, ip_addr)
                VALUES (%s, %s, %s, HEX(INET6_ATON(%s)), %s)
            """, t, t, 0, str(ip_addr), int(ip_addr) if type(ip_addr) == ipaddress.IPv4Address else 0)
        p_id = db.mysql.execute("""
            INSERT INTO t_proxy_ips (created_on, modified_on, deleted_on, username, password, pm_id, 
            port, forward_port, online, health, status, ip_id,  country_id, state_id, city_id) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, t, t, 0, username, password, pm_id, port, port, 1, health, 1, ip_id, country_id, state_id, city_id)
        return p_id
    except:
        log.error(traceback.format_exc())
        return 0


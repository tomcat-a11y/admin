import os
import time

import constants
import ipaddress
import requests
import json
import traceback

import db
from models.machine import *
from models.ip_order import *
from models.proxy import *
from protocols import WebBaseHandler
from utils import loggers

log = loggers.use("service_machine.log", os.path.join(constants.BASE_DIR, "service_machine.log"))


class MachineApiHandler(WebBaseHandler):
    def get(self):
        """
        代理机器登入
        """
        ip_address = self.get_client_ip()
        big_int_ip_address = int(ipaddress.ip_address(ip_address))
        machine_system = self.get_argument("system", "windows")
        machine_supplier = self.get_argument("supplier", "911")
        supplier = get_supplier_by_name(machine_supplier)
        if not supplier:
            err = constants.ERR_ARGUMENT_TYPE
            self.write({'code': err[0], 'msg': err[1] + ":supplier", 'data': {}})
            return
        (forward_port_start, forward_port_end) = (5001, 5250) if machine_supplier == "911" else (0, 0)
        vm_name, public_ip = (db.redis.hget(f"winserver_{ip_address}", "name"),
                              db.redis.hget(f"winserver_{ip_address}", "public_ip"))
        vm_name, public_ip = vm_name.decode("utf-8") if vm_name else "", public_ip.decode("utf-8") if public_ip else ""
        res_id = add_machine(big_int_ip_address, is_linux=machine_system.lower() != "windows",
                             supplier_id=supplier['id'], public_ip=public_ip, vm_name=vm_name,
                             forward_port_start=forward_port_start, forward_port_end=forward_port_end)
        if res_id:
            self.machines_use_condition()
            account_obj = get_911_account(res_id)
            self.feishu.sendText(f"机器: {ip_address} 连入到服务器, 分配922账号: {account_obj['username']}")
            self.return_success({'id': res_id, 
                                 'email': account_obj['username'], 
                                 'password': account_obj['password'],
                                 'port_start': forward_port_start, 
                                 'port_end': forward_port_end})
        else:
            err = constants.ERR_INTERNAL_ERROR
            self.return_error(err)

    def delete(self):
        """
        代理机器登出
        """
        ip_address = self.request.headers.get("X-Forwarded-For", self.request.remote_ip)
        ip_address = ip_address.split(',')[0].strip()
        big_int_ip_address = int(ipaddress.ip_address(ip_address))
        res = delete_machine(big_int_ip_address)
        if res > 0:
            self.machines_use_condition()
            self.feishu.sendText(f"机器: {ip_address} 已退出服务器")
            self.return_success({})
        elif res == 0:
            err = constants.ERR_MACHINE_NEVER_ENTER
            self.return_error(err)
        else:
            err = constants.ERR_INTERNAL_ERROR
            self.return_error(err)

    @staticmethod
    def machines_use_condition():
        def get_machine_free_proxy(machine):
            machine_port_range = range(machine['forward_port_start'], machine['forward_port_end'] + 1)
            machine_using_port = get_machine_using_forward_port(machine['id'])
            machine_free_port = list(set(machine_port_range) - (set(machine_using_port)))
            machine_free_port.sort()
            db.redis.delete(f"911_machine_{machine['id']}")
            if machine_free_port:
                db.redis.rpush(f"911_machine_{machine['id']}", *machine_free_port)
                return machine_free_port
            else:
                return []
        machines = get_machines_by_supplier("911")
        machines_free_port = {machine['id']: get_machine_free_proxy(machine) for machine in machines}
        db.redis.delete("machines_of_911")
        db.redis.hmset("machines_of_911", {f"911_machine_{key}": len(machines_free_port[key])
                                           for key in machines_free_port.keys()})


class HealthReportApiHandler(WebBaseHandler):
    def get(self):
        """
        代理IP健康情况上报
        """
        health = self.get_argument("health", None)
        if health is None:
            err = constants.ERR_ARGUMENT_MISSING
            self.return_error(err, ":health")
            return
        elif health == "0":
            health = False
        elif health.lower() == "false":
            health = False
        else:
            health = True
        try:
            task_id = int(self.get_argument("task_id", None))
        except ValueError:
            err = constants.ERR_ARGUMENT_TYPE
            self.write({'code': err[0], 'msg': err[1] + ":task_id", 'data': {}})
            return
        except TypeError:
            err = constants.ERR_ARGUMENT_MISSING
            self.write({'code': err[0], 'msg': err[1] + ":task_id", 'data': {}})
            return
        if change_proxy_ip_health(task_id, health):
            log.info(f"request {constants.DESTROY_IP_URL}   pi_id={task_id}  "
                     f" auth({constants.DESTROY_IP_USERNAME}:{constants.DESTROY_IP_PASSWORD})")
            try:
                requests.post(constants.DESTROY_IP_URL, data={"pi_id": task_id}, timeout = 2,
                              auth=(constants.DESTROY_IP_USERNAME, constants.DESTROY_IP_PASSWORD))
            except Exception as e:
                log.error(e)
            self.write({'code': 0, 'msg': "success", 'data': {}})
        else:
            err = constants.ERR_INTERNAL_ERROR
            self.write({'code': err[0], 'msg': err[1], 'data': {}})
        p_ip = get_proxy_ip_with_id(task_id)
        if p_ip:
            if health:
                self._healthyDo(p_ip)
            else:  # 不健康
                self._unhealthyDo(p_ip)

    def _healthyDo(self, p_ip):
        if p_ip['status'] == 1 and p_ip['online'] == 1:
            user_tokens = get_user_token_by_pi_id(p_ip['id'])
            if user_tokens:
                payway = get_payway("repay_a_dynamic")
                change_user_token_refund([u_token['id'] for u_token in user_tokens if u_token['refund']], refund=0)
                for u_token in user_tokens:
                    if u_token['refund']:
                        set_ip_order(uid=u_token['uid'], type=payway['type'], currency_type="", currency=0,
                                     receive_currency=0, is_inner=False, payway=payway['payway'], pay_order="",
                                     value=payway['pay_value'], extra_value=0, status=1, checksum=True, valid=True)


    def _unhealthyDo(self, p_ip):
        if p_ip['status'] == 1 and p_ip['online'] == 1:
            t = int(time.time())
            alive_time = t - p_ip['created_on']
            if alive_time <= constants.PROXY_ALIVE:
                user_tokens = get_user_token_by_pi_id(p_ip['id'])
                if user_tokens:
                    payway = get_payway("refund_a_dynamic")
                    change_user_token_refund([u_token['id'] for u_token in user_tokens], refund=1)
                    using_this_proxy_users  = []
                    for u_token in user_tokens:
                        using_this_proxy_users.append(u_token['email'])
                        set_ip_order(uid=u_token['uid'], type=payway['type'], currency_type="", currency=0,
                                     receive_currency=0, is_inner=False, payway=payway['payway'], pay_order="",
                                     value=payway['pay_value'], extra_value=0, status=1, checksum=True, valid=True)
                    machine_ip = self.request.remote_ip
                    proxy_ip = str(ipaddress.ip_address(p_ip.get('ip_addr', 0)))
                    ## 发送飞书
                    tz = datetime.timezone(datetime.timedelta(hours=8))  # UTC+8
                    dt = datetime.datetime.fromtimestamp(time.time(), tz)
                    dt_str = dt.strftime("%Y-%m-%d %H:%M:%S")
                    msg = f"{machine_ip}机器 代理IP:{proxy_ip} \n" \
                          f"存活时间{alive_time}秒 低于{constants.PROXY_ALIVE}秒 \n" \
                          f"用户: {', '.join(using_this_proxy_users)} \n" \
                          f"不健康时间: {dt_str}"
                    log.info(msg)
                    setting = get_sell_setting("unhealthy_911_report")
                    if setting and setting['on_off']:
                        _key, now_ts = f"machine_unhealthy_reports_{machine_ip}", int(time.time())
                        ex_ts = now_ts - setting['how_long'] * 60
                        db.redis.zadd(_key,{msg: now_ts})
                        db.redis.zremrangebyscore(_key, 0,  ex_ts -1)
                        if db.redis.zcount(_key, ex_ts, now_ts + 1) >= setting['how_many']:
                            msg_lit = [msg.decode("utf-8") for msg in db.redis.zrangebyscore(_key, ex_ts, now_ts + 1)]
                            msg_connect = f"机器: {machine_ip} 在{setting['how_long']}分钟内" \
                                          f"有 {len(msg_lit)} 条不健康报警：\n\n" + '\n\n'.join(msg_lit)
                            if self.feishu.sendText(msg_connect):
                                db.redis.zremrangebyscore(_key, ex_ts, now_ts + 1)
                    else:
                        self.feishu.sendText(msg)


class MachinePortApiHandler(WebBaseHandler):
    def post(self):
        """
        机器发送端口，检查端口使用情况是否一致
        :return:
        """
        ip_address = self.request.headers.get("X-Forwarded-For", self.request.remote_ip)
        ip_address = ip_address.split(',')[0].strip()
        # ip_address = self.request.headers.get("X-Real-Ip", ip_address)
        log.info(f"register  remote_ip:{self.request.remote_ip}  X-Forwarded-For:{self.request.headers.get('X-Forwarded-For')}  X-Real-Ip:{self.request.headers.get('X-Real-Ip')}")
        ip_address_code = int(ipaddress.ip_address(ip_address))
        machine = get_machine_by_ip_addr(ip_address_code)
        open_ports = range(machine['forward_port_start'], machine['forward_port_end'] + 1)
        try:
            using_ports = [int(i) for i in self.get_argument("using_ports", "").split(",")]
            if len(using_ports) == 0:
                non_using_ports = [int(i) for i in self.get_argument('non_using_ports', "").split(",")]
                using_ports = list(set(open_ports) - set(non_using_ports))
                using_ports.sort()
            log.info(f"upload using port :{using_ports}")
        except ValueError:
            err = constants.ERR_ARGUMENT_TYPE
            self.return_error(err)
            return
        if machine:
            if machine['deleted_on'] != 0:
                err = constants.ERR_MACHINE_EXIT
                self.return_error(err)
                return
            else:
                machine_using_ports = get_machine_using_port(machine['id'])
                machine_using_ports.sort()
                log.info(f"machine using port :{machine_using_ports}")
                not_online_but_using_ports = list(set(using_ports) - set(machine_using_ports))   # 已经过期但是没有释放的端口
                not_online_but_using_ports.sort()
                online_but_not_using_ports = list(set(machine_using_ports) - set(using_ports))   # 已经释放但是还没有过期的端口
                online_but_not_using_ports.sort()
                try:
                    # 之后接入飞书警报
                    contents = f"端口检查发现异常\n机器 编号:{machine['id']}   IP:{str(ip_address)}"
                    if not_online_but_using_ports:
                        contents += f"\n已经过期但是没有释放的端口{not_online_but_using_ports} "
                        if online_but_not_using_ports:
                            contents += f"\n已经释放但是还没有过期的端口{online_but_not_using_ports} "
                    res = self.feishu.sendText(contents)
                    if res:
                        data = {'online_but_not_using_ports': online_but_not_using_ports,
                                'not_online_but_using_ports': not_online_but_using_ports,
                                'res_txt': res.text}
                        self.return_success(data)
                    else:
                        log.error("res: " + res.text)
                        err = constants.ERR_REQUEST_ERROR
                        self.return_error(err)
                        return
                except:
                    log.error(traceback.format_exc())
                    err = constants.ERR_REQUEST_ERROR
                    self.return_error(err)
                    return
                self.return_success({})
                return
        else:
            err = constants.ERR_MACHINE_NEVER_ENTER
            self.return_error(err)
            return


class AccountOf911ApiHandler(WebBaseHandler):
    def get(self):
        ip_address = self.request.headers.get("X-Forwarded-For", self.request.remote_ip)
        ip_address = ip_address.split(',')[0].strip()
        ip_addr_code = int(ipaddress.ip_address(ip_address))
        machine_obj = get_machine_by_ip_addr(ip_addr_code)
        if machine_obj:
            account_obj = get_911_account(machine_obj['id'])
            if account_obj:
                self.return_success({'username': account_obj['username'], 'password': account_obj['password']})
            else:
                err = constants.ERR_MACHINE_NOT_ALLOW_TO_CONNECT
                self.return_error(err)
        else:
            err = constants.ERR_MACHINE_EXIT
            self.return_error(err)


class Secondary911ProxiesApiHandler(WebBaseHandler):
    def post(self):
        machine_ip = self.request.headers.get("X-Forwarded-For", self.request.remote_ip)
        machine_ip = machine_ip.split(',')[0].strip()
        # machine_ip = self.request.headers.get("X-Real-Ip", machine_ip)
        log.info(f"register  remote_ip:{self.request.remote_ip}  X-Forwarded-For:{self.request.headers.get('X-Forwarded-For')}  X-Real-Ip:{self.request.headers.get('X-Real-Ip')}")
        machine_ip = int(ipaddress.ip_address(ipaddress.ip_address(machine_ip)))
        data = json.loads(self.request.body)
        log.info(f"get data : {data}")
        username, password = data.get("username", ""), data.get("password", "")
        if username == "":
            err = constants.ERR_ARGUMENT_MISSING
            self.return_error(err, ": username")
            return
        if password == "":
            err = constants.ERR_ARGUMENT_MISSING
            self.return_error(err, ": password")
            return
        try:
            ip_addr = data.get("ip", "")
            if len(ip_addr.split(".")) > 0 or len(ip_addr.split(":")) > 0:
                ip_addr = ipaddress.ip_address(ip_addr)
            else:
                ip_addr = ipaddress.ip_address(int(ip_addr))
        except:
            err = constants.ERR_ARGUMENT_TYPE
            self.return_error(err, ": ip")
            return
        health = data.get("health", None)
        if health is None:
            err = constants.ERR_ARGUMENT_MISSING
            self.return_error(err, ":health")
            return
        elif health == 0:
            health = False
        else:
            health = True
        machine = get_machine_by_ip_addr(machine_ip)
        if machine:
            pm_id = machine['id']
        else:
            pm_id = 0
        sec911_proxy_obj = get_secondary_911_proxy(username, password)
        if sec911_proxy_obj:
            effect = set_secondary_911_proxy(sec911_proxy_obj['id'], health)
            if effect:
                self.return_success({'task_id': sec911_proxy_obj['id']})
            else:
                err = constants.ERR_INTERNAL_ERROR
                self.return_error(err)
        else:
            p_id = add_secondary_911_proxy(ip_addr=int(ip_addr), username=username, password=password, pm_id=pm_id,
                                           health=health, port=constants.SEC_911_PROXY_PORT)
            if p_id:
                self.return_success({'task_id': p_id})
            else:
                err = constants.ERR_INTERNAL_ERROR
                self.return_error(err)

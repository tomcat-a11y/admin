import constants
import ipaddress
import requests
from models.machine import add_machine, delete_machine, change_proxy_ip_health
from protocols import WebBaseHandler


class MachineApiHandler(WebBaseHandler):
    def get(self):
        """
        代理机器登入
        """
        ip_address = self.request.remote_ip
        big_int_ip_address = int(ipaddress.ip_address(ip_address))
        machine_system = self.get_argument("system", "windows")
        if machine_system.lower() == "windows":
            res_id = add_machine(big_int_ip_address, is_linux=False)
        else:
            res_id = add_machine(big_int_ip_address, is_linux=True)
        if res_id:
            self.write({'code': 0, 'msg': "success", 'data': {'id': res_id}})
        else:
            err = constants.ERR_INTERNAL_ERROR
            self.write({'code': err[0], 'msg': err[1], 'data': {}})

    def delete(self):
        """
        代理机器登出
        """
        ip_address = self.request.remote_ip
        big_int_ip_address = int(ipaddress.ip_address(ip_address))
        if delete_machine(big_int_ip_address):
            self.write({'code': 0, 'msg': "success", 'data': {}})
        else:
            err = constants.ERR_INTERNAL_ERROR
            self.write({'code': err[0], 'msg': err[1], 'data': {}})


class HealthReportApiHandler(WebBaseHandler):
    def get(self):
        """
        代理IP健康情况上报
        """
        health = self.get_argument("health", None)
        if health is None:
            err = constants.ERR_ARGUMENT_MISSING
            self.write({'code': err[0], 'msg': err[1] + ":health", 'data': {}})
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
            requests.post(constants.CLEAN_CACHE_URL, json={"pi_id": task_id},
                          auth={'username': constants.CLEAN_CACHE_USERNAME,
                                'password': constants.CLEAN_CACHE_PASSWORD})
            self.write({'code': 0, 'msg': "success", 'data': {}})
        else:
            err = constants.ERR_INTERNAL_ERROR
            self.write({'code': err[0], 'msg': err[1], 'data': {}})

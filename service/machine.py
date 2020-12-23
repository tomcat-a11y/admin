import os

import constants
import ipaddress
import requests
import traceback
from models.machine import *
from protocols import WebBaseHandler
from utils import loggers

log = loggers.use("service_machine.log", os.path.join(constants.BASE_DIR, "log/service_machine.log"))


class MachineApiHandler(WebBaseHandler):
    def get(self):
        """
        代理机器登入
        """
        ip_address = self.request.remote_ip
        big_int_ip_address = int(ipaddress.ip_address(ip_address))
        machine_system = self.get_argument("system", "windows")
        machine_supplier = self.get_argument("supplier", "911")
        supplier = get_supplier_by_name(machine_supplier)
        if not supplier:
            err = constants.ERR_ARGUMENT_TYPE
            self.write({'code': err[0], 'msg': err[1] + ":supplier", 'data': {}})
            return
        (forward_port_start, forward_port_end) = (4001, 4100) if machine_supplier == "911" else (0, 0)
        res_id = add_machine(big_int_ip_address, is_linux=machine_system.lower() != "windows", supplier_id=supplier['id'],
                             forward_port_start=forward_port_start, forward_port_end=forward_port_end)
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
            log.info(f"request {constants.DESTROY_IP_URL}   pi_id={task_id}  "
                     f" auth({constants.DESTROY_IP_USERNAME}:{constants.DESTROY_IP_PASSWORD})")
            requests.post(constants.DESTROY_IP_URL, data={"pi_id": task_id},
                          auth=(constants.DESTROY_IP_USERNAME, constants.DESTROY_IP_PASSWORD))
            self.write({'code': 0, 'msg': "success", 'data': {}})
        else:
            err = constants.ERR_INTERNAL_ERROR
            self.write({'code': err[0], 'msg': err[1], 'data': {}})


class MachinePortApiHandler(WebBaseHandler):
    def post(self):
        """
        机器发送端口，检查端口使用情况是否一致
        :return:
        """
        ip_address = self.request.remote_ip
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
            self.write({'code': err[0], 'msg': err[1], 'data': {}})
            return
        if machine:
            if machine['deleted_on'] != 0:
                err = constants.ERR_MACHINE_EXIT
                self.write({'code': err[0], 'msg': err[1], 'data': {}})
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
                    contents = [[{'tag': "text", 'text': f"机器 编号:{machine['id']}   IP:{str(ip_address)}"}]]
                    if not_online_but_using_ports:
                        contents.append([{'tag': "text", 'text': f"已经过期但是没有释放的端口{not_online_but_using_ports}"}])
                    if online_but_not_using_ports:
                        contents.append([{'tag': "text", 'text': f"\n已经释放但是还没有过期的端口{online_but_not_using_ports}"}])
                    fei_shu = constants.FEI_SHU
                    fei_shu_post_data = {
                        'msg_type': "text",
                        'content': {
                            'post': {
                                'zh_cn': {
                                    'title': "端口检查发现异常",
                                    'content': contents
                                }
                            }
                        }
                    }
                    log.info(f"request  {fei_shu['url']}  data:{fei_shu_post_data}")
                    res = requests.post(url=fei_shu['url'], headers=fei_shu['headers'], data=fei_shu_post_data)
                    if res.status_code == 200 and res.json()['code'] == 0:
                        data = {'online_but_not_using_ports': online_but_not_using_ports,
                                'not_online_but_using_ports': not_online_but_using_ports,
                                'res_txt': res.text}
                        self.write({'code': 0, 'msg': "success", 'date': data})
                    else:
                        log.error("res: " + res.text)
                        err = constants.ERR_REQUEST_ERROR
                        self.write({'code': err[0], 'msg': err[1] + res.text, 'data': {}})
                        return
                except:
                    log.error(traceback.format_exc())
                    err = constants.ERR_REQUEST_ERROR
                    self.write({'code': err[0], 'msg': err[1], 'data': {}})
                    return
                self.write({'code': 0, 'msg': "success", 'data': {}})
                return
        else:
            err = constants.ERR_MACHINE_NEVER_ENTER
            self.write({'code': err[0], 'msg': err[1], 'data': {}})
            return

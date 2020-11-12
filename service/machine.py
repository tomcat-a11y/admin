import constants
import ipaddress
from models.machine import add_machine, delete_machine
from protocols import WebBaseHandler


class MachineApiHandler(WebBaseHandler):
    def get(self):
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
        ip_address = self.request.remote_ip
        big_int_ip_address = int(ipaddress.ip_address(ip_address))
        if delete_machine(big_int_ip_address):
            self.write({'code': 0, 'msg': "success", 'data': {}})
        else:
            err = constants.ERR_INTERNAL_ERROR
            self.write({'code': err[0], 'msg': err[1], 'data': {}})
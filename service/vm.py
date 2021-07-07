import os

import constants
import ipaddress
import requests
import traceback
from models.machine import *
from models.proxy import *
from protocols import WebBaseHandler
from utils import loggers

log = loggers.use("vm.log", os.path.join(constants.BASE_DIR, "log/vm.log"))


class VirtualMachineAPIHandler(WebBaseHandler):
    def get(self):
        """ 获取虚拟机列表 """
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        task = "tasks.virtual_machine.list_vm"
        data = {
            'lang': 'cn'
        }
        self.sendTask(task, data, timeout=constants.VM_TIME_LIMIT, callback=lambda x: self.write(x))


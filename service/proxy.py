import os

import constants
import ipaddress
import requests
import traceback
from models.machine import *
from models.proxy import *
from protocols import WebBaseHandler
from utils import loggers

log = loggers.use("service_machine.log", os.path.join(constants.BASE_DIR, "log/service_proxy.log"))


class UserTokenApiHandler(WebBaseHandler):
    def post(self):
        if self.check_api_token():
            username, password = self.get_argument("username", ""), self.get_argument("password", "")
            if username == "":
                err = constants.ERR_ARGUMENT_MISSING
                self.return_error(err, ": username")
            if password == "":
                err = constants.ERR_ARGUMENT_MISSING
                self.return_error(err, ": password")
            user_token_data = get_user_token_by_username_and_password(username, password)
            if user_token_data:
                machines = {machine['id']: machine for machine in get_all_machines()}
                pm_id = user_token_data['pm_id']
                if not machines or pm_id not in machines or not machines[pm_id]['self_check']:
                    url = constants.EXPORT_HOST
                else:
                    url = str(ipaddress.ip_address(machines[pm_id]['ip_addr']))
                res_data = {
                    'ip_address': user_token_data['ip_addr'],
                    'username': user_token_data['username'],
                    'password': user_token_data['passwd'],
                    'country': f"{user_token_data['country_name']}({user_token_data['country_code']})",
                    'state': f"{user_token_data['state_name']}({user_token_data['state_code']})",
                    'city': user_token_data['city_name'],
                    'host': url,
                    'port': constants.EXPORT_PORT[user_token_data['network']],
                    'network': "socks5" if user_token_data['network'].lower() == "socket" else user_token_data['network'],
                    'created_on': user_token_data['created_on'],
                    'status': user_token_data['status'],
                    'online': user_token_data['online'],
                    'health': user_token_data['health'],
                    'refund': user_token_data['refund']
                }
                self.return_success(res_data)
            else:
                err = constants.ERR_NO_THIS_USER_TOKEN
                self.return_error(err)
        else:
            err = constants.ERR_NO_API_TOKEN
            self.return_error(err)


class Refund911ProxySummary(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if aid:
            if _url.lower() == "hour":
                try:
                    time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
                except:
                    time_zone_offset = 0
                normal_data, refund_data = get_24h_911_proxy_error_summary(time_zone_offset)
                self.return_success({'normal': normal_data, 'refund': refund_data})
                return
            # elif _url.lower() == "day":
            #     try:
            #         time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            #     except:
            #         time_zone_offset = 0
            #     normal_data, refund_data = get_24h_911_proxy_error_summary(time_zone_offset)
            #     self.return_success({'normal': normal_data, 'refund': refund_data})
            #     return
            elif _url.lower() == "country":
                normal_data, refund_data = get_911_proxy_error_by_country()
                self.return_success({'normal': normal_data, 'refund': refund_data})
                return
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)
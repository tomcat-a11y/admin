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


class UserTokensApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if not aid:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)
        try:
            after_ts = int(self.get_argument("after", None))
        except:
            after_ts = None
        try:
            before_ts = int(self.get_argument("before", None))
        except:
            before_ts = None
        if _url.lower() == "all":
            usages = get_all_user_tokens(after_ts=after_ts, before_ts=before_ts)
            machines = {machine['id']: {
                'ip': str(ipaddress.ip_address(machine['ip_addr'])) if machine['ip_addr'] else "",
                'supplier': machine['suppliers'] if machine['suppliers'] != "aliyun" else "CN_Proxy",
                'port_start': machine['forward_port_start'],
                'port_end': machine['forward_port_end'],
            } for machine in get_all_machines()}
            self.return_success({'usages': usages, 'total': len(usages), 'machines': machines})
        elif _url.lower() == "dynamic":
            usages = get_all_user_tokens(after_ts=after_ts, before_ts=before_ts, is_static=False, is_traffic=False)
            machines = {machine['id']: {
                'ip': str(ipaddress.ip_address(machine['ip_addr'])) if machine['ip_addr'] else "",
                'supplier': machine['suppliers'] if machine['suppliers'] != "aliyun" else "CN_Proxy",
                'port_start': machine['forward_port_start'],
                'port_end': machine['forward_port_end'],
            } for machine in get_all_machines()}
            self.return_success({'usages': usages, 'total': len(usages), 'machines': machines})
        elif _url.lower() == "static":
            usages = get_all_user_tokens(after_ts=after_ts, before_ts=before_ts, is_static=True, is_traffic=False)
            machines = {machine['id']: {
                'ip': str(ipaddress.ip_address(machine['ip_addr'])) if machine['ip_addr'] else "",
                'supplier': machine['suppliers'] if machine['suppliers'] != "aliyun" else "CN_Proxy",
                'port_start': machine['forward_port_start'],
                'port_end': machine['forward_port_end'],
            } for machine in get_all_machines()}
            self.return_success({'usages': usages, 'total': len(usages), 'machines': machines})
        elif _url.lower() == "dynamic-traffic":
            usages = get_all_user_tokens(after_ts=after_ts, before_ts=before_ts, is_static=False, is_traffic=True)
            self.return_success({'usages': usages, 'total': len(usages)})
        elif _url.lower() == "static-traffic":
            usages = get_all_user_tokens(after_ts=after_ts, before_ts=before_ts, is_static=True, is_traffic=True)
            self.return_success({'usages': usages, 'total': len(usages)})

        else:
            self.send_error(404)

    # def post(self):
    #     if self.check_api_token():
    #         username, password = self.get_argument("username", ""), self.get_argument("password", "")
    #         if username == "":
    #             err = constants.ERR_ARGUMENT_MISSING
    #             self.return_error(err, ": username")
    #         if password == "":
    #             err = constants.ERR_ARGUMENT_MISSING
    #             self.return_error(err, ": password")
    #         user_token_data = get_user_token_by_username_and_password(username, password)
    #         if user_token_data:
    #             machines = {machine['id']: machine for machine in get_all_machines()}
    #             pm_id = user_token_data['pm_id']
    #             if not machines or pm_id not in machines or not machines[pm_id]['self_check']:
    #                 url = constants.EXPORT_HOST
    #             else:
    #                 url = str(ipaddress.ip_address(machines[pm_id]['ip_addr']))
    #             res_data = {
    #                 'ip_address': user_token_data['ip_addr'],
    #                 'username': user_token_data['username'],
    #                 'password': user_token_data['passwd'],
    #                 'country': f"{user_token_data['country_name']}({user_token_data['country_code']})",
    #                 'state': f"{user_token_data['state_name']}({user_token_data['state_code']})",
    #                 'city': user_token_data['city_name'],
    #                 'host': url,
    #                 'port': constants.EXPORT_PORT[user_token_data['network']],
    #                 'network': "socks5" if user_token_data['network'].lower() == "socket" else user_token_data['network'],
    #                 'created_on': user_token_data['created_on'],
    #                 'status': user_token_data['status'],
    #                 'online': user_token_data['online'],
    #                 'health': user_token_data['health'],
    #                 'refund': user_token_data['refund']
    #             }
    #             self.return_success(res_data)
    #         else:
    #             err = constants.ERR_NO_THIS_USER_TOKEN
    #             self.return_error(err)
    #     else:
    #         err = constants.ERR_NO_API_TOKEN
    #         self.return_error(err)


class TestProxySelfApiHandler(WebBaseHandler):
    def get(self):
        self.return_success()

    def post(self):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        try:
            proxy_id = int(self.get_argument('proxy_id', None))
            proxy_obj = get_proxies_by_ids([proxy_id])[0]
        except:
            self.return_error(constants.ERR_ARGUMENT_TYPE, " : proxy_id")
            return
        protocol = self.get_argument('protocol', None)
        if protocol is None:
            proxy = "http://"
        elif protocol.lower().startswith("http"):
            proxy = "http://"
        elif protocol.lower().startswith("sock"):
            proxy = "socks5://"
        else:
            self.return_error(constants.ERR_ARGUMENT_TYPE, " : protocol")
            return
        if proxy_obj['username']:
            proxy += f"{proxy_obj['username']}:{proxy_obj['password']}@"
        link = self.get_argument('link', "")
        if not link:
            link = "http://test-admin.proxy302.com/self-api/test_proxy"
        machine_obj = get_machine_by_id(proxy_obj['pm_id'])
        url = machine_obj['domain'] or machine_obj['ip_addr']
        proxy += url
        proxy += f":{proxy_obj['forward_port']}"
        log.info(f"url: {link}    proxy: {proxy:}")
        try:
            res = requests.get(url=link, proxies={'http': proxy, 'https': proxy}, timeout=10)
            self.return_success({'status_code': res.status_code, 'text': res.text})
        except Exception as e:
            self.return_success({'status_code': 500, 'text': str(e) })


class Refund911ProxySummaryApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if aid:
            if _url == "hour" or _url == "24h":
                try:
                    time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
                except:
                    time_zone_offset = 0
                normal_data, refund_data = get_24h_911_proxy_error_summary(time_zone_offset)
                self.return_success({'normal': normal_data, 'refund': refund_data})
                return
            elif _url == "30d":
                try:
                    time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
                except:
                    time_zone_offset = 0
                normal_data, refund_data = get_30d_911_proxy_error_summary(time_zone_offset)
                self.return_success({'normal': normal_data, 'refund': refund_data})
                return
            elif _url == "country":
                normal_data, refund_data = get_911_proxy_error_by_country()
                self.return_success({'normal': normal_data, 'refund': refund_data})
                return
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)


class StaticProxiesRecordApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if not aid:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)
            return
        if _url == "upload":
            upload_recode_keys = db.redis.keys("upload_static_proxies_record_*")
            recode_data = [self._formatRedisData(db.redis.hgetall(key)) for key in upload_recode_keys]
            self.return_success({'recode': recode_data, 'total': len(recode_data)})
        elif _url == "scan":
            upload_recode_keys = db.redis.keys("scan_static_proxies_record_*")
            recode_data = [self._formatRedisData(db.redis.hgetall(key)) for key in upload_recode_keys]
            self.return_success({'recode': recode_data, 'total': len(recode_data)})
        elif _url == "summary":
            self.return_success({'total': get_static_proxies_total(), 'healthy': get_healthy_static_proxies_total()})
        elif _url == "30d_summary":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            summary = get_30day_static_summary(time_zone_offset)
            self.return_success({'labels': list(summary.keys())[::-1], 'values': list(summary.values())[::-1]})
        elif _url == "group":
            summary = get_static_proxies_summary()
            self.return_success({'total': len(summary), 'summary': summary})
        else:
            self.send_error(404)

    @staticmethod
    def _formatRedisData(redis_data:dict) -> dict:
        return {k.decode('utf-8'): int(v) for k, v in redis_data.items()}


class TrafficProxiesUsageApiHandler(WebBaseHandler):
    def get(self, _url1, _url2):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if _url1 == 'static':
            payway, is_static = "buy_1g_static_traffic", True
        elif _url1 == 'dynamic':
            payway, is_static = "buy_1g_dynamic_traffic", False
        else:
            self.send_error(404)
            return
        if _url2 == "24h_summary":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            traffic_summary = get_24h_traffic_summary(time_zone_offset, payway=payway)
            proxies_summary = get_24h_traffic_proxies_summary(time_zone_offset, is_static=is_static)
            self.return_success({
                'traffic': {
                    'labels': list(traffic_summary.keys())[::-1],
                    'values': list(traffic_summary.values())[::-1]
                },
                'proxies': {
                    'labels': list(proxies_summary.keys())[::-1],
                    'values': list(proxies_summary.values())[::-1]
                }
            })
        elif _url2 == "30d_summary":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            traffic_summary = get_30day_traffic_summary(time_zone_offset, payway=payway)
            proxies_summary = get_30day_traffic_proxies_summary(time_zone_offset, is_static=is_static)
            self.return_success({
                'traffic': {
                    'labels': list(traffic_summary.keys())[::-1],
                    'values': list(traffic_summary.values())[::-1]
                },
                'proxies': {
                    'labels': list(proxies_summary.keys())[::-1],
                    'values': list(proxies_summary.values())[::-1]
                }
            })
        else:
            self.send_error(404)

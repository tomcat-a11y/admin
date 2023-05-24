import os
import time

import constants
import ipaddress
import requests
import traceback
from models.ip_order import get_charge_months_contrast, get_used_months_contrast
from models.machine import *
from models.proxy import *
from models.daily_summary import query_month_contrast, query_month_exchange, query_day_summary, query_summary, query_month_usage, query_month_static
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
            source_type = self.get_argument('source_type', "")
            source_in = {
                '0': ("",),
                '1': ("azure",),
                '2': ("iproyal_data_center", "instant_proxy"),
                '3': ("iproyal_residential",),
            }.get(source_type, None)
            usages = get_all_user_tokens(after_ts=after_ts, before_ts=before_ts, is_static=True, is_traffic=False,
                                         source_in=source_in)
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
            is_data_center = self.get_bool_argument('is_data_center', None)
            usages = get_all_user_tokens(after_ts=after_ts, before_ts=before_ts, is_static=True, is_traffic=True,
                                         is_data_center=is_data_center)
            self.return_success({'usages': usages, 'total': len(usages)})
        else:
            self.send_error(404)

    def post(self, _url):
        aid = self.check_header()
        if not aid:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)
        if _url == "origin_proxy":
            self.get_argument("proxy_id")


class TestProxySelfApiHandler(WebBaseHandler):
    def get(self):
        ip_address = self.get_client_ip()
        self.return_success({"ip": ip_address})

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
            elif _url == "days" or _url == "30d":
                try:
                    time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
                except:
                    time_zone_offset = 0
                days = self.get_argument('days', "")
                days = int(days) if days.isdigit() else 30
                normal_data, refund_data = get_days_911_proxy_error_summary(time_zone_offset, days=days)
                self.return_success({'normal': normal_data, 'refund': refund_data})
            elif _url == "country":
                normal_data, refund_data = get_911_proxy_error_by_country()
                self.return_success({'normal': normal_data, 'refund': refund_data})
            elif _url == "unhealthy_time":
                try:
                    after_ts = int(self.get_argument("after", None))
                except:
                    after_ts = None
                try:
                    before_ts = int(self.get_argument("before", None))
                except:
                    before_ts = None
                summary = get_911_proxies_unhealthy_time_summary(after_ts=after_ts, before_ts=before_ts)
                self.return_success({'summary': summary})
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
        elif _url == "days_summary" or _url == "30d_summary":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            days = self.get_argument('days', "")
            days = int(days) if days.isdigit() else 30
            summary = get_days_static_summary(time_zone_offset, days=days)
            self.return_success({'labels': list(summary.keys())[::-1], 'values': list(summary.values())[::-1]})
        elif _url == "shared_days_summary":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            days = self.get_argument('days', "")
            days = int(days) if days.isdigit() else 30
            summary = get_days_shared_static_summary(time_zone_offset, days=days)
            self.return_success({'labels': list(summary.keys())[::-1], 'values': list(summary.values())[::-1]})
        elif _url == "private_days_summary":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            days = self.get_argument('days', "")
            days = int(days) if days.isdigit() else 30
            summary = get_days_private_static_summary(time_zone_offset, days=days)
            self.return_success({'labels': list(summary.keys())[::-1], 'values': list(summary.values())[::-1]})
        elif _url == "data_center_days_summary":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            days = self.get_argument('days', "")
            days = int(days) if days.isdigit() else 30
            # summary = get_days_data_center_static_summary(time_zone_offset, days=days)
            # self.return_success({'labels': list(summary.keys())[::-1], 'values': list(summary.values())[::-1]})
            summary = query_day_summary(days)
            summary.reverse()
            result = {
                    'labels': [],
                    'values': [],
                    }
            for item in summary:
                result['labels'].append(item['date'])
                result['values'].append({'num': item['static_data_center_count'], 'sum': item['static_data_center_day']})
            self.return_success(result)
        elif _url == "data_center_months_summary":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            months = self.get_argument('months', "")
            months = int(months) if months.isdigit() else 2
            # self.return_success(get_months_data_center_static_summary(time_zone_offset, months=months))
            self.return_success(query_month_static(months, 'static_data_center'))
        elif _url == "residential_days_summary":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            days = self.get_argument('days', "")
            days = int(days) if days.isdigit() else 30
            # summary = get_days_residential_static_summary_cached(time_zone_offset, days=days)
            # self.return_success({'labels': list(summary.keys())[::-1], 'values': list(summary.values())[::-1]})
            summary = query_day_summary(days)
            summary.reverse()
            result = {
                    'labels': [],
                    'values': [],
                    }
            for item in summary:
                result['labels'].append(item['date'])
                result['values'].append({'num': item['static_residential_count'],'sum': item['static_residential_day']})
            self.return_success(result)
        elif _url == "residential_months_summary":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            months = self.get_argument('months', "")
            months = int(months) if months.isdigit() else 2
            # self.return_success(get_months_residential_static_summary(time_zone_offset, months=months))
            self.return_success(query_month_static(months,'static_residential'))
        elif _url == "country_summary":
            try:
                after_ts = int(self.get_argument("after", None))
            except:
                after_ts = None
            try:
                before_ts = int(self.get_argument("before", None))
            except:
                before_ts = None
            summary = get_token_country_summary(after_ts=after_ts, before_ts=before_ts, is_static=True, is_traffic=False)
            self.return_success({'summary': summary})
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
            payway, is_static, is_data_center = "buy_1g_static_traffic", True, False
        elif _url1 == 'static-data-center':
            payway, is_static, is_data_center = "buy_1g_static_data_center_traffic", True, True
        elif _url1 == 'dynamic':
            payway, is_static, is_data_center = "buy_1g_dynamic_traffic", False, False
        else:
            self.send_error(404)
            return
        if _url2 in ("24h_summary", "hours_summary"):
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            traffic_summary = get_24h_traffic_summary(time_zone_offset, payway=payway)
            proxies_summary = get_24h_traffic_proxies_summary(time_zone_offset, is_static=is_static,
                                                              is_data_center=is_data_center)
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
        elif _url2 in ["days_summary", "30d_summary"]:
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            days = self.get_argument('days', "")
            days = int(days) if days.isdigit() else 30
            # traffic_summary = get_days_traffic_summary(time_zone_offset, payway=payway, days=days)
            # proxies_summary = get_days_traffic_proxies_summary(time_zone_offset, is_static=is_static, days=days,
            #                                                    is_data_center=is_data_center)
            # self.return_success({
            #     'traffic': {
            #         'labels': list(traffic_summary.keys())[::-1],
            #         'values': list(traffic_summary.values())[::-1]
            #     },
            #     'proxies': {
            #         'labels': list(proxies_summary.keys())[::-1],
            #         'values': list(proxies_summary.values())[::-1]
            #     }
            # })
            summary = query_day_summary(days)
            summary.reverse()
            result = {
                    'traffic': {
                        'labels': [],
                        'values': [],
                        },
                    'proxies': {
                        'labels': [],
                        'values': [],
                        }
                    }
            for item in summary:
                result['traffic']['labels'].append(item['date'])
                result['proxies']['labels'].append(item['date'])
                if payway == 'buy_1g_dynamic_traffic':
                    result['proxies']['values'].append(item['buy_1g_dynamic_traffic_count'])
                    result['traffic']['values'].append(item['buy_1g_dynamic_traffic_usage'])
                elif payway == 'buy_1g_static_traffic':
                    result['proxies']['values'].append(item['buy_1g_static_traffic_count'])
                    result['traffic']['values'].append(item['buy_1g_static_traffic_usage'])
                elif payway == 'buy_1g_static_data_center_traffic':
                    result['proxies']['values'].append(item['buy_1g_static_data_center_traffic_count'])
                    result['traffic']['values'].append(item['buy_1g_static_data_center_traffic_usage'])
            self.return_success(result)
        elif _url2 == "months_summary":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            months = self.get_argument('months', "")
            months = int(months) if months.isdigit() else 2
            # self.return_success(get_months_traffic_summary(time_zone_offset, payway=payway, months=months))
            self.return_success(query_month_usage(months, payway))
        elif _url2 == "only_country_summary":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            days = self.get_argument('days', "")
            days = int(days) if days.isdigit() else 30
            num = get_proxies_only_country_num(time_zone_offset, is_static=is_static, days=days,
                                               is_data_center=is_data_center)
            self.return_success({'num': num['num'] or 0,
                                 'only_country_num': num['only_country_num'] or 0,
                                 'traffic': num['traffic'] or 0,
                                 'only_country_traffic': num['only_country_traffic'] or 0})
        else:
            self.send_error(404)


class SearchProxyApiHandler(WebBaseHandler):
    def get(self):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        try:
            after_ts = int(self.get_argument("after_ts", None))
        except:
            after_ts = None
        try:
            before_ts = int(self.get_argument("before_ts", None))
        except:
            before_ts = None
        email, ip_address = self.get_argument('email', ""), self.get_argument('ip_address', None)
        ip_address = int(ip_address) if str(ip_address).isdigit() else ip_address
        token_username, token_password = self.get_argument('token_username', ""), self.get_argument('token_password', "")
        result = search_proxy(
            email=email, ip_address=ip_address, token_username=token_username, token_password=token_password,
            after_ts=after_ts, before_ts=before_ts, status=self.get_argument('status', None),
            is_static=self.get_bool_argument('is_static', None), is_traffic=self.get_bool_argument('is_traffic', None),
        )
        # print(result)
        self.return_success({'tokens': result})


class StaticPrivateProxyInventorySummaryHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if _url == 'iproyal_residential':
            results = get_static_private_proxy_inventory(source_in=['iproyal_residential'])
            self.return_success({'results': results, 'total': len(results), 'now': int(time.time())})
        elif _url == 'instant_proxy':
            results = get_static_private_proxy_inventory(source_in=['instant_proxy'])
            self.return_success({'results': results, 'total': len(results), 'now': int(time.time())})
        elif _url == 'iproyal-ceiling':
            self.return_success({'ceilings': get_iproyal_ceilings()})
        else:
            self.send_error(404)

    def put(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if _url == 'iproyal-ceiling':
            try:
                _id = int(self.get_argument('id', None))
                num = int(self.get_argument('num', None))
            except:
                self.return_error(constants.ERR_ARGUMENT_TYPE)
                return
            if change_iproyal_ceilings(_id, num):
                self.return_success()
            else:
                self.return_error(constants.ERR_INTERNAL_ERROR)
        else:
            self.send_error(404)


class MonthsContrastApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        months = self.get_argument('months', "2")
        months = int(months) if months.isdigit() else 2
        time_zone_offset = self.get_argument("time_zone_offset", '0')
        time_zone_offset = int(time_zone_offset) if time_zone_offset.isdigit() else 2
        if _url == "used":
            # self.return_success(get_used_months_contrast(months, time_zone_offset=time_zone_offset))
            self.return_success(query_month_contrast(months))
        elif _url == "charge":
            # self.return_success(get_charge_months_contrast(months, time_zone_offset=time_zone_offset))
            self.return_success(query_month_exchange(months))
        else:
            self.send_error(404)


class ProxyForwardDataHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if _url == 'domain':
            try:
                after_ts, before_ts = int(self.get_argument('after_ts', "0")), int(self.get_argument('before_ts', "0"))
            except:
                self.return_error(constants.ERR_ARGUMENT_TYPE, 'date')
            order_by_traffic = self.get_bool_argument('order_by_traffic', False)
            desc = self.get_bool_argument('desc', True)
            try:
                start, end = int(self.get_argument('start', "1")), int(self.get_argument('end', "10"))
            except:
                self.return_error(constants.ERR_ARGUMENT_TYPE, 'N start or end')
            self.return_success({'result': get_proxy_forward_data(after_ts, before_ts, order_by_traffic, desc, end,
                                                                  start)})
        else:
            self.send_error(404)

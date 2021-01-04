import constants
from protocols import WebBaseHandler
from models.ip_order import *
from models.proxy import *


class ClientsListPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:

            self.render("content/base.html", page="content/clients_list.html", title="用户列表", data={})


class ChargeRecordPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/charge_record.html", title="充值记录", data={})


class ProxiesUsagePageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/proxies_usage.html", title="代理用量", data={})


class InformationPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/information.html", title="个人信息", data={})


class ChargeRecordApiHandler(WebBaseHandler):
    def get(self, _url:str):
        aid = self.check_header()
        if aid:
            if _url.lower() == "all":
                ip_orders = get_all_ip_order()
                self.return_success({'ip_orders': ip_orders, 'total': len(ip_orders)})
            elif _url.lower() == "currency":
                currency = get_currency_record()
                print(currency)
                self.return_success(currency)
            elif _url.lower() == "30d_currency_summary":
                summary = get_30d_currency_record()
                self.return_success({'labels': list(summary.keys())[::-1], 'values': list([int(i) for i in summary.values()])[::-1]})
            elif _url.lower() == "amount":
                amount = get_amount_record()
                print(amount)
                self.return_success(amount)
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)


class ProxiesUsageApiHandler(WebBaseHandler):
    def get(self, _url:str):
        aid = self.check_header()
        if aid:
            if _url.lower() == "all":
                usages = get_all_user_tokens()
                self.return_success({'usages': usages, 'total': len(usages)})
            elif _url.lower() == "hour":
                try:
                    time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
                except:
                    time_zone_offset = 0
                summary = get_24h_summary(time_zone_offset)
                labels = [label.split(" ")[-1] + ":00" for label in summary.keys()]
                self.return_success({'labels': labels[::-1], 'values': list(summary.values())[::-1]})
            elif _url.lower() == "day":
                try:
                    time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
                except:
                    time_zone_offset = 0
                summary = get_30day_summary(time_zone_offset)
                self.return_success({'labels': list(summary.keys())[::-1], 'values': list(summary.values())[::-1]})
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)

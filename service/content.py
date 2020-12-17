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


class ChargeRecordApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if aid:
            if _url == "all":
                ip_orders = get_all_ip_order()
                self.return_success({'ip_orders': ip_orders, 'total': len(ip_orders)})
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)


class ProxiesUsageApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if aid:
            if _url == "all":
                usages = get_all_user_tokens()
                self.return_success({'usages': usages, 'total': len(usages)})
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)

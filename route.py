from tornado.web import StaticFileHandler
from constants import STATIC_DIR
from service.clients import *
from service.proxy import *
from service.machine import *
from service.user import *
from service.content import *
from protocols import WebBaseHandler


route_pattern = [
    # Machine api
    ("/admin/api/machine", MachineApiHandler),
    ("/admin/api/health_report", HealthReportApiHandler),
    ("/admin/api/check_port", MachinePortApiHandler),
    ("/admin/api/secondary_911_proxies", Secondary911ProxiesApiHandler),
    ("/admin/api/account", AccountOf911ApiHandler),
    # Proxy api
    ("/admin/api/user_token/(.*)", UserTokensApiHandler),

    # user page
    ("/login", LoginPageHandler),
    ("/register", RegisterPageHandler),
    #user api
    ("/api/login", LoginApiHandler),
    ("/api/user", UserApiHandler),
    ("/register-verification/(.*)", RegisterVerificationPageHandler),

    #content page
    ("/clients-list", ClientsListPageHandler),
    ("/charge-record", ChargeRecordPageHandler),
    ("/dynamic-proxies-usage", DynamicProxiesUsagePageHandler),
    ("/static-proxies-usage", StaticProxiesUsagePageHandler),
    ("/usage-data", UsageDataPageHandler),
    ("/machines-list", MachinesListPageHandler),
    ("/admin-information", InformationPageHandler),
    ("/sell-settings", SellSettingsPageHandler),
    #content api
    ("/api/clients/(.*)", ClientsApiHandler),
    ("/api/record/charge/(.*)", ChargeRecordApiHandler),
    ("/api/usage/proxies/(.*)", ProxiesUsageApiHandler),
    ("/api/machines/(.*)", MachinesListApiHandler),
    ("/api/setting/sell", SellSettingsApiHandler),
    ("/api/911/summary/(.*)", Refund911ProxySummary),

    # other
    ("/index", ClientsListPageHandler),
    ("/", ClientsListPageHandler),
    ("/static/(.*)$", StaticFileHandler, {'path': STATIC_DIR}),  # 静态资源
    (".*", WebBaseHandler)      # 找不到页面跳转404,这个必须放在最后
]

from tornado.web import StaticFileHandler
from constants import STATIC_DIR
from service.clients import *
from service.proxy import *
from service.machine import *
from service.user import *
from service.content import *
from service.vm import *
from protocols import WebBaseHandler


route_pattern = [
    # Machine api
    ("/admin/api/machine", MachineApiHandler),
    ("/admin/api/health_report", HealthReportApiHandler),
    ("/admin/api/check_port", MachinePortApiHandler),
    ("/admin/api/secondary_911_proxies", Secondary911ProxiesApiHandler),
    ("/admin/api/account", AccountOf911ApiHandler),

    # Proxy api
    ("/api/user_token/(.*)", UserTokensApiHandler),
    ("/api/tokens", TokensApiHandler),
    # user page
    ("/login", LoginPageHandler),
    ("/register", RegisterPageHandler),
    ("/user/menus", InitMenuHandler),
    #user api
    ("/api/login", LoginApiHandler),
    ("/api/user", UserApiHandler),

    #content page
    ("/summary", SummaryPageHandler),
    ("/clients/list", ClientsListPageHandler),
    ("/clients/usage", ClientsUsagePageHandler),
    ("/clients/analyse", ClientsAnalysePageHandler),
    ("/clients/announcement", ClientsAnnouncementPageHandler),
    ("/clients/invitation_code", ClientsInvitationCodePageHandler),
    ("/charge/record", ChargeRecordPageHandler),
    ("/charge/analyse", ChargeAnalysePageHandler),
    ("/charge/rate", ChargeRatePageHandler),
    ("/proxy/dynamic/ip/usage", DynamicProxiesUsagePageHandler),
    ("/proxy/static/ip/usage", StaticProxiesUsagePageHandler),
    ("/proxy/dynamic/traffic/usage", DynamicTrafficProxiesUsagePageHandler),
    ("/proxy/static/traffic/usage", StaticTrafficProxiesUsagePageHandler),
    ("/proxy/dynamic/ip/data", DynamicProxiesUsageDataPageHandler),
    ("/proxy/static/ip/data", StaticProxiesUsageDataPageHandler),
    ("/proxy/dynamic/traffic/data", DynamicTrafficProxiesUsageDataPageHandler),
    ("/proxy/static/traffic/data", StaticTrafficProxiesUsageDataPageHandler),
    ("/vm/usage", RemoteVMUsagePageHandler),
    ("/machines/list", MachinesListPageHandler),
    ("/proxy/tokens/setting", TokenSettingPageHandler),
    ("/information/admin", InformationPageHandler),
    ("/settings/sell", SellSettingsPageHandler),
    ("/search_proxy", SearchProxyPageHandler),
    ("/tools", ToolsPageHandler),
    ("/reward/users", RewardUsersPageHandler),
    #content api
    ("/api/clients/(.*)", ClientsApiHandler),
    ("/api/gpt/use", GptUseHandler),
    ("/api/blacklist/(.*)", BlacklistApiHandler),
    ("/api/clients_login_retention_rate/(.*)", ClientsLoginRetentionRateApiHandler),
    ("/api/clients_proxies_usage", ClientProxiesUsageDataApiHandler),
    ("/api/clients_source/(.*)", ClientsSourceApiHandler),
    ("/api/clients_announcement/(.*)", AnnouncementApiHandler),
    ("/api/record/charge/(.*)", ChargeRecordApiHandler),
    ("/api/record/proxy/static/(.*)", StaticProxiesRecordApiHandler),
    ("/api/record/proxy/traffic/(.*)/(.*)", TrafficProxiesUsageApiHandler),
    ("/api/record/proxy/forward_data/(.*)", ProxyForwardDataHandler),
    ("/api/usage/proxies/(.*)", ProxiesUsageApiHandler),
    ("/api/search/proxy", SearchProxyApiHandler),
    ("/api/machines/(.*)", MachinesListApiHandler),
    ("/api/setting/sell", SellSettingsApiHandler),
    ("/api/setting/other/(.*)", OtherSettingsApiHandler),
    ("/api/911/summary/(.*)", Refund911ProxySummaryApiHandler),
    ("/api/test_proxy", TestProxyToolApiHandler),
    ("/api/transform_ip", IPAddressTransformToolApiHandler),
    ("/api/vm", VirtualMachineAPIHandler),
    ("/api/use_value/(.*)", UseValueDataApiHandler),
    ("/api/use_gpt/(.*)", UseGptApiHandler),
    ("/api/client_forward_usage/(.*)", ClientForwardUsageDataApiHandler),
    ("/api/extension_usage/(.*)", ExtensionUsageDateApiHandler),
    ("/api/statistics_usage/(.*)", StatisticsUsageDateApiHandler),
    ("/api/internal_invitation_code/summary/(.*)", InvitationCodeSummaryApiHandler),
    ("/api/internal_invitation_code", InternalInvitationCodeApiHandler),
    ("/api/charge_retention_rate/(.*)", ChargeRetentionRateSummaryApiHandler),
    ("/api/static/proxy/inventory/(.*)", StaticPrivateProxyInventorySummaryHandler),
    ("/api/months_contrast/(.*)", MonthsContrastApiHandler),
    ("/api/reward/users", RewardUsersApiHandler),
    ("/api/reward/setting", RewardUserSettingApiHandler),
    ("/api/reward/orders", RewardUserOrdersApiHandler),
    ("/api/tourist/summary", Tourist),


    # 修改用户状态
    ("/api/user/status", UserStatusHandler),

    # other
    ("/receipt", ReceiptPageHandler),
    ("/api/receipt", ReceiptApiHandler),
    ("/index", IndexPageHandler),
    ("/", IndexPageHandler),
    ("/self-api/test_proxy", TestProxySelfApiHandler),
    ("/static/(.*)$", StaticFileHandler, {'path': STATIC_DIR}),  # 静态资源
    (".*", WebBaseHandler)      # 找不到页面跳转404,这个必须放在最后
]

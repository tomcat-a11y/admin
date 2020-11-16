from tornado.web import StaticFileHandler
from constants import STATIC_DIR
from protocols import WebBaseHandler

from service.machine import MachineApiHandler, HealthReportApiHandler



route_pattern = [
    #Machine api
    ("/admin/api/machine", MachineApiHandler),
    ("/admin/api/health_report", HealthReportApiHandler),

    # other
    ("/static/(.*)$", StaticFileHandler, {'path': STATIC_DIR}),  # 静态资源
    (".*", WebBaseHandler)      # 找不到页面跳转404,这个必须放在最后
]

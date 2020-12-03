#/usr/bin/env python
# -*- coding:utf-8 -*-

# Copyright 2020

# @author: JerryMoo

import os.path

HOST = ""       # 服务器的域名

""" 请求清除缓存 """
DESTROY_IP_URL = ""
DESTROY_IP_USERNAME = ""
DESTROY_IP_PASSWORD = ""

""" 飞书推送消息 """
FEI_SHU = {
    'url': "",
    'api_id': "",
    'api_secret': "",
    'headers': {'Content-Type': "application/json"}
}

""" Tornado Server 定义 """
# 接收到关闭信号后多少秒后才真正重启
MAX_WAIT_SECONDS_BEFORE_SHUTDOWN = 1
# Listen IPV4 only
IPV4_ONLY = True

""" 全局配置常量 """
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')
TEMPLATE_DIR = os.path.join(BASE_DIR, "template")

SETTINGS_FILE = "settings.yaml"


""" 协议相关 """
ERR_PROTOCOL_ERROR = (-1001, "协议解析错误")
ERR_INTERNAL_ERROR = (500, "内部错误")

""" 接口相关 """
ERR_ARGUMENT_MISSING = (1001, "缺少参数")
ERR_ARGUMENT_TYPE = (1002, "参数类型错误")

""" 代理机器相关 """
ERR_MACHINE_NEVER_ENTER = (10001, "机器没有连上过服务器")
ERR_MACHINE_EXIT = (10002, "机器没有在线")
ERR_REQUEST_ERROR = (10003, "请求目标机器失败 ")




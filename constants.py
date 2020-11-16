#/usr/bin/env python
# -*- coding:utf-8 -*-

# Copyright 2020

# @author: JerryMoo

import os.path

HOST = ""       # 服务器的域名
PROXY_PORT = 2222   # 代理默认端口

""" 请求清除缓存 """
CLEAN_CACHE_URL = "http://test-proxy.proxy302.com/v1/destory_ip"
CLEAN_CACHE_USERNAME = "ppproxy"
CLEAN_CACHE_PASSWORD = "59pv9NyRHeJH"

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

"""微信支付"""
MCH_ID = ''
WX_APP_ID = ""
NONCE_STR = ''
KEY = ''

""" 协议相关 """
ERR_PROTOCOL_ERROR = (-1001, "协议解析错误")
ERR_INTERNAL_ERROR = (-1002, "内部错误")

""" 接口相关 """
ERR_ARGUMENT_MISSING = (1001, "缺少参数")
ERR_ARGUMENT_TYPE = (1002, "参数类型错误")




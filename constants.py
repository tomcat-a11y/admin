# /usr/bin/env python
# -*- coding:utf-8 -*-
import datetime
import functools
# Copyright 2020

# @author: JerryMoo

import os.path

LOCAL_NETWORK = "http"
LOCAL_HOST = ""  # 本网站的域名

EXPORT_HOST = ""  # 服务器的域名
EXPORT_PORT = {"http": 2222, "socket": 3333}  # 代理端口（http:2222， socket：3333）
REQUEST_MACHINE_URL = "http://{machine_ip}:8080/v1/proxy"

VM_TIME_LIMIT = 20

SEC_911_PROXY_PORT = 3333

""" 请求清除缓存 """
DESTROY_IP_URL = ""
DESTROY_IP_USERNAME = ""
DESTROY_IP_PASSWORD = ""

""" 缓存 """
# 收入汇总的缓存
CURRENCY_DAY_CACHE_PREFIX_KEY = "currency_cache:day_"  # 按天缓存前缀
CURRENCY_MONTH_CACHE_PREFIX_KEY = "currency_cache:month_"  # 按月缓存前缀

USE_VALUE_DAY_PREFIX_KEY = "use_value_cache:day_"  # 按天使用PTC的缓存
USE_VALUE_MONTH_PREFIX_KEY = "use_value_cache:month_"  # 按月使用PTC的缓存

TRAFFIC_24H_SUMMARY_PREFIX_KEY = "traffic_summary:24h_"  # 24小时汇总
TRAFFIC_DAY_SUMMARY_PREFIX_KEY = "traffic_summary:day_"  # 日汇总
TRAFFIC_MONTHS_SUMMARY_PREFIX_KEY = "traffic_summary:months_"  # 月汇总

TRAFFIC_DAY_PROXIES_PREFIX_KEY = "traffic_proxies:day_"  # 日汇总

RESIDENTIAL_STATIC_DAY_SUMMARY_PREFIX_KEY = "residential_static_summary:day_"  # 日汇总
RESIDENTIAL_STATIC_MONTH_SUMMARY_PREFIX_KEY = "residential_static_summary:month_"  # 月汇总
RESIDENTIAL_STATIC_DAY_DATA_CENTER_PREFIX_KEY = "residential_static_data_center:day_"  # 日汇总
RESIDENTIAL_STATIC_MONTH_DATA_CENTER_PREFIX_KEY = "residential_static_data_center:month_"  # 月汇总

CLIENT_FORWARD_IP_USAGE_HOURS_PREFIX_KEY = "client_forward_ip_usage:hour_"  # 代理用量
CLIENT_FORWARD_IP_USAGE_DAY_PREFIX_KEY = "client_forward_ip_usage:day_"  # 代理用量
EXTENSION_USAGE_DAY_PREFIX_KEY = "extension_usage:day_"  # 插件 日使用的key
EXTENSION_USAGE_MONTH_PREFIX_KEY = "extension_usage:month_"  # 插件 日使用的key
DOMAIN_ACCESS_COUNT_DAY_PREFIX_KEY = "domain_access_count:"  # domain_access_count:"

CACHE_EXPIRE_TIME = 60
CACHE_EXPIRE_MONTH_KEY = 120
EXPIRE_FILTER_LIST = [datetime.date.today().strftime('%Y-%m-%d')]


def is_today_date(dt):
    if isinstance(dt, datetime.datetime):
        dt = dt.date()
    elif isinstance(dt, float) or isinstance(dt, int):
        dt = datetime.datetime.fromtimestamp(dt).date()
    elif not isinstance(dt, datetime.date):
        raise TypeError(f"Unsupported type {type(dt)} for is_today_date function.")

    return dt == datetime.date.today()




""" 报警 """
PROXY_ALIVE = 180

""" IP INFO """
IP_INFO_URL = "https://ipinfo.io/{_ip}/json"
IP_INFO_TOKEN = ""

""" Tornado Server 定义 """
# 接收到关闭信号后多少秒后才真正重启
MAX_WAIT_SECONDS_BEFORE_SHUTDOWN = 1
# Listen IPV4 only
IPV4_ONLY = True

""" 全局配置常量 """
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATE_DIR = os.path.join(BASE_DIR, "template")

SETTINGS_FILE = "settings.yaml"

ADMIN_INIT_PWD = ""

REWARD_USER_CHARGE_PAYWAY = "user_charge_reward"
REWARD_WITHDRAWAL_PAYWAY = "reward_withdrawal"

""" 支付方式常量 """
PAY_METHODS = {
    100: "Stripe",
    101: "Stripe(credit card)",
    102: "Stripe(alipay)",
    103: "Stripe(wechat)",
    200: "Paypal",
    201: "Paypal(webhook)",
    202: "Paypal(self-check)",
    300: "Braintree",
    301: "Braintree(credit card)",
    302: "Braintree(paypal)",
    400: "Payssion",
    401: "Payssion(credit card)",
    402: "Payssion(bitcoin)",
    403: "Payssion(alipay)",
    500: "CoinPayments",
    501: "CoinPayments(LTCT)",
    502: "CoinPayments(BTC)",
    503: "CoinPayments(USDT)",
    600: "ChinaGpay",
    601: "Alipay",  # (ChinaGpay)
}

""" 协议相关 """
ERR_PROTOCOL_ERROR = (-1001, "协议解析错误", "Protocol parsing error")
ERR_INTERNAL_ERROR = (500, "内部错误", "Internal error")
ERR_TIMEOUT_ERROR = (504, "操作超时", "Operation timeout")

""" 接口相关 """
ERR_ARGUMENT_MISSING = (1001, "缺少参数", "Missing parameter")
ERR_ARGUMENT_TYPE = (1002, "参数类型错误", "Parameter type error")

""" 用户相关 """
ERR_USER_NO_INIT = (2000, "用户未初始化", "User uninitialized")
ERR_NO_USER = (2001, "用户不存在", "User does not exist")
ERR_HAVE_USER = (2002, "用户已存在", "User already exists")
ERR_PWD_ERROR = (2003, "密码错误", "Wrong password")
ERR_REGISTER_ERROR = (2005, "注册失败", "Registration failed")
ERR_TOKEN_ERROR = (2004, "身份认证失败", "Identity authentication failed")
ERR_LOGOUT_ERROR = (2006, "退出登录失败", "Logout failed")
ERR_BLACKLIST_HAVING = (2007, "黑名单已存在此邮箱", "This email exists in the blacklist")
ERR_BLACKLIST_NOT_HAVING = (2007, "黑名单不存在此邮箱", "This email not exists in the blacklist")
ERR_EMAIL_BLACKED = (
    2008, "你的邮箱账号行为有异常，请联系我们寻求帮助。", "Your email has abnormal behavior, please message us for help.")
ERR_ERROR_INVITATION_CODE = (2011, "邀请码不存在", "invitation code error")
ERR_NOT_EXIT_TOKENS = (2012, "用户不存在相关代理", "invitation code error")

""" 账单相关 """
ERR_CHARGE_ERROR = (3001, "充值失败", "Recharge failed")
ERR_BALANCE_NOT_ENOUGH = (3002, "余额不足", "Insufficient balance")
ERR_PRICE_ERROR = (3003, "金额错误", "Wrong amount")
ERR_NOT_PAYWAY = (3004, "没有此支付方式", "No such payment method")

""" 代理相关 """
ERR_AREA_ERROR = (4001, "选择地区有误", "Wrong selecting location")
ERR_MACHINE_DEFICIENCY = (
    4002, "当前没有可用的机器，请稍后重试。", "There are currently no available machines, please try again later.")
ERR_NEW_PROXY_FREQUENTLY = (
    4003, "生成代理过于频繁，请1秒后重试。", "The proxy is generated too frequently. Please try again in 1 second.")
ERR_NEW_PROXY_FAILED = (4004, "没有对应地区/IP的代理", "There is no proxy corresponding to the region/IP.")
ERR_NO_THIS_USER_TOKEN = (
    4005,
    "没有此代理记录，请核实代理账号用户和密码。",
    "No such record, please verify the proxy account user and password.",
)

""" open api 相关 """
ERR_API_TOKEN_ERROR = (5001, "API token有误，请核实后再提交。", "Wrong api-key")
ERR_API_TOKEN_TO_MORE = (
    5002,
    "创建失败，API token达到最大允许创建数量。",
    "Creation failed, API token reached the maximum allowable number of creation.",
)
ERR_NO_API_TOKEN = (5003, "不存在此API token", "Api-key does not exist")

""" 代理机器相关 """
ERR_MACHINE_NEVER_ENTER = (10001, "机器没有连上过服务器", "machine never login")
ERR_MACHINE_EXIT = (10002, "机器没有在线", "none machine online")
ERR_REQUEST_ERROR = (10003, "请求目标机器失败 ", "request machine error")
ERR_MACHINE_NOT_ALLOW_TO_CONNECT = (1004, "机器不允许连入服务器", "machine not allow connect to server")

""" win虚拟机相关 """
ERR_VM_CREATE_FAILED = (20001, "远程云虚拟机创建失败", "Failed to create remote cloud virtual machine")
ERR_CREATED_VM_SUSPENDED = (
    20002, "远程创建云虚拟机功能暂停使用", "The remote virtual machine creation function is suspended")
ERR_VM_CREATE_LIMIT = (
    20003,
    "创建远程云虚拟机数量达到个人上限",
    "The number of remote cloud virtual machines created reaches the personal limit",
)
ERR_VM_CREATING_WAIT = (
    20004, "另外一台远程云虚拟机正在创建中，请稍后。",
    "Another remote cloud virtual machine is being created, please wait.")
ERR_VM_NOT_EXIST = (20005, "虚拟机不存在", "This virtual machine does not exist")
ERR_VM_STARTING = (20006, "虚拟机正处于开机状态", "The virtual machine is powering on")
ERR_VM_SHUTDOWN = (20006, "虚拟机正处于关机状态", "The virtual machine is powering off")
ERR_VM_FREED = (20007, "虚拟机已被释放", "The virtual machine is freed")
ERR_VM_STATUS_NOT_CHANGE = (20008, "状态无效改变", "You don't have to change the state")
ERR_VM_NOT_FOUND = (20009, "机器不存在", "machine not found")

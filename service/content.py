import datetime
from decimal import Decimal

import pandas as pd
import requests
import re

from pandas import Int64Dtype

import constants
import ipaddress
import numpy as np
import requests
from datetime import timedelta
import db
from models.machine import get_machine_by_id
from models.user import (
    change_reward_user_setting,
    get_and_update_withdrawal,
    get_inv_order_by_inv_uid,
    get_reward_user_setting,
    get_reward_users_list,
)
from protocols import WebBaseHandler
from models.ip_order import *
from models.proxy import *
from models.clients import (
    get_client_proxies_usage,
    get_hours_client_forward_usage_value,
    get_days_client_forward_usage_value,
    get_days_extension_usage_value,
    get_months_extension_usage_value,
)
from models.daily_summary import (
    query_summary,
    query_month_summary, query_summary_gpt,
)


class IndexPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        log.info(f"aid:{aid}")
        if aid:
            row = db.mysql.get("select * from t_menus where href>'' and  id in (select menu_id from t_admin_menus where role_id=(select role from t_admins where aid=%s) and is_delete=0) order by sort_id asc limit 1", aid.decode())
            if row:
                self.redirect(row['href'])
            else:
                self.redirect("/summary")

class SummaryPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/summary.html", title="汇总", data={})


class RewardUsersPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/reward_users.html", title="用户列表", data={})


class ClientsListPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/clients_list.html", title="用户列表", data={})


class ClientsUsagePageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/clients_usage.html", title="用户用量", data={})


class ClientsAnalysePageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/clients_analyse.html", title="用户分析", data={})


class ClientsAnnouncementPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/clients_announcement.html", title="用户公告", data={})


class ClientsInvitationCodePageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/clients_invitation_code.html", title="邀请码", data={})


class ChargeRecordPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/charge_record.html", title="充值记录", data={})


class ChargeAnalysePageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/charge_analyse.html", title="充值分析", data={})


class ChargeRatePageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/charge_rate.html", title="充值留存", data={})


class DynamicProxiesUsagePageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/dynamic_ip_proxies_usage.html", title="动态代理", data={})


class StaticProxiesUsagePageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/static_ip_proxies_usage.html", title="静态代理", data={})


class DynamicTrafficProxiesUsagePageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/dynamic_traffic_proxies_usage.html", title="动态流量代理", data={})


class StaticTrafficProxiesUsagePageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/static_traffic_proxies_usage.html", title="静态流量代理", data={})


class DynamicProxiesUsageDataPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/dynamic_ip_proxies_usage_data.html", title="动态代理用量数据", data={})


class StaticProxiesUsageDataPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/static_ip_proxies_usage_data.html", title="静态代理用量数据", data={})


class DynamicTrafficProxiesUsageDataPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render(
                "content/base.html", page="content/dynamic_traffic_proxies_usage_data.html", title="动态流量代理用量数据", data={}
            )


class StaticTrafficProxiesUsageDataPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render(
                "content/base.html", page="content/static_traffic_proxies_usage_data.html", title="静态流量代理用量数据", data={}
            )


class RemoteVMUsagePageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/remote_vm.html", title="远程服务", data={})


class MachinesListPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/machines_list.html", title="机器列表", data={})


class TokenSettingPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/token_setting.html", title="代理配置", data={})

class SellSettingsPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/sell_settings.html", title="规则配置", data={})


class InformationPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/information.html", title="个人信息", data={})


class SearchProxyPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/search_proxy.html", title="代理搜索", data={})


class ToolsPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            self.render("content/base.html", page="content/tools_page.html", title="辅助工具", data={})


class ChargeRecordApiHandler(WebBaseHandler):
    def get(self, _url: str):
        aid = self.check_header()
        if aid:
            if _url.lower() == "all":
                try:
                    after_ts = int(self.get_argument("after", None))
                except:
                    after_ts = None
                try:
                    before_ts = int(self.get_argument("before", None))
                except:
                    before_ts = None
                ip_orders = get_all_ip_order(after_ts=after_ts, before_ts=before_ts)
                self.return_success({"ip_orders": ip_orders, "total": len(ip_orders), "pay_methods": constants.PAY_METHODS})
            elif _url.lower() == "currency":
                currency = get_currency_record()
                self.return_success(currency)
            elif _url.lower() == "days_currency_summary":
                try:
                    time_zone_offset = int(self.get_argument("time_zone_offset", "0"))
                except:
                    time_zone_offset = 0
                after_date, before_date = self.get_argument("after_date", None), self.get_argument("before_date", None)
                # try:
                #     after_date = after_date and datetime.datetime.strptime(after_date, "%Y-%m-%d").date()
                #     before_date = before_date and datetime.datetime.strptime(before_date, "%Y-%m-%d").date()
                # except Exception:
                #     after_date, before_date = None, None
                # summary = get_days_currency_record(after_date, before_date, time_zone_offset)
                summary_ = query_summary(after_date, before_date)
                summary = {}
                for item in summary_:
                    summary[item["date"]] = {"alipay_sum": item['alipay_exchange'],
                                             "credit_card_sum": item['stripe_exchange'],'epay_sum':item['epay_exchange'],'wechat_sum':item['wechat_exchange'], "sum": item['exchange']}
                self.return_success({"summary": summary})
            elif _url.lower() == "months_currency_summary":
                try:
                    time_zone_offset = int(self.get_argument("time_zone_offset", "0"))
                except:
                    time_zone_offset = 0
                after_month = self.get_argument("after_month", None)
                before_month = self.get_argument("before_month", None)
                # try:
                #     after_month = after_month and datetime.datetime.strptime(f"{after_month}-01", "%Y-%m-%d").date()
                #     before_month = before_month and datetime.datetime.strptime(f"{before_month}-01", "%Y-%m-%d").date()
                # except Exception:
                #     after_month, before_month = None, None
                # summary = get_months_currency_record(after_month, before_month, time_zone_offset)
                summary_ = query_month_summary(after_month, before_month)
                summary = {}
                for item in summary_:
                    summary[item['date_']] = {"alipay_sum": item['alipay_exchange'],'wechat_sum':item['wechat_exchange'], "credit_card_sum": item['stripe_exchange'],'epay_sum':item['epay_exchange'], "sum": item['exchange']}
                self.return_success({"summary": summary})
            elif _url.lower() == "amount":
                amount = get_amount_record()
                self.return_success(amount)
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)


class ReceiptPageHandler(WebBaseHandler):
    def get(self):
        aid = self.check_login()
        if aid:
            lang = self.get_argument("lang", "")
            if lang.startswith(("zh", "cn")):
                self.render("receipt.html", title="查看账单")
            else:
                self.render("receipt_en.html", title="View Bill")


class ReceiptApiHandler(WebBaseHandler):
    def post(self):
        aid = self.check_header()
        if aid:
            try:
                order_id = int(self.get_argument("order_id", ""))
            except:
                self.return_error(constants.ERR_ARGUMENT_TYPE)
                return
            order = get_order_data(order_id)
            data = {
                "order_id": order["orderid"],
                "order_created_on": order["created_on"],
                "pay_date": order["created_on"],
                "user_name": order["user_name"],
                "user_email": order["user_email"],
                "pay_name": order["user_name"],
                "pay_email": order["user_email"],
                "pay_order": order["pay_order"],
                "note": order["note"],
                "en_note": order["en_note"],
                "price": "{:.2f}".format(order["price"]),
                "service_fee": "{:.2f}".format(order["service_fee"]),
                "currency": "{:.2f}".format(
                    Decimal(order["price"]) + Decimal(order["service_fee"])
                ),  # "{:.2f}".format(order['currency']),
                "extra_value": order["extra_value"],
                "pay_price": "{:.2f}".format(
                    Decimal(order["price"]) + Decimal(order["service_fee"])
                ),  # "{:.2f}".format(order['receive_currency']),
                "pay_method": constants.PAY_METHODS.get(order["pay_method"], "-"),
                "funding": constants.PAY_METHODS.get(order["pay_method"], ""),
            }
            if order["text"]:
                data["pay_order"] += f"({order['text']})"
            order_info = get_order_info_by_py_order(order["pay_order"])
            if order_info:
                data.update(
                    {
                        "pay_date": order_info["created_on"],
                        "pay_name": order_info["name"],
                        "pay_email": order_info["email"],
                        "pay_price": "{:.2f}".format(order_info["amount"]),
                        "funding": order_info["funding"],
                        "address1": order_info["address1"],
                        "address2": order_info["address2"],
                        "country": order_info["country"],
                        "state": order_info["state"],
                        "city": order_info["city"],
                    }
                )
            self.return_success(data)


class ProxiesUsageApiHandler(WebBaseHandler):
    def get(self, _url: str):
        aid = self.check_header()
        if aid:
            if _url.lower() == "all":
                usages = get_all_user_tokens()
                machines = {
                    machine["id"]: {
                        "ip": str(ipaddress.ip_address(machine["ip_addr"])) if machine["ip_addr"] else "",
                        "supplier": machine["suppliers"] if machine["suppliers"] != "aliyun" else "CN_Proxy",
                        "port_start": machine["forward_port_start"],
                        "port_end": machine["forward_port_end"],
                    }
                    for machine in get_all_machines()
                }
                self.return_success({"usages": usages, "total": len(usages), "machines": machines})
            elif _url.lower() == "dynamic":
                usages = get_all_user_tokens(is_static=False, is_traffic=False)
                machines = {
                    machine["id"]: {
                        "ip": str(ipaddress.ip_address(machine["ip_addr"])) if machine["ip_addr"] else "",
                        "supplier": machine["suppliers"] if machine["suppliers"] != "aliyun" else "CN_Proxy",
                        "port_start": machine["forward_port_start"],
                        "port_end": machine["forward_port_end"],
                    }
                    for machine in get_all_machines()
                }
                self.return_success({"usages": usages, "total": len(usages), "machines": machines})
            elif _url.lower() == "static":
                usages = get_all_user_tokens(is_static=True, is_traffic=False)
                machines = {
                    machine["id"]: {
                        "ip": str(ipaddress.ip_address(machine["ip_addr"])) if machine["ip_addr"] else "",
                        "supplier": machine["suppliers"] if machine["suppliers"] != "aliyun" else "CN_Proxy",
                        "port_start": machine["forward_port_start"],
                        "port_end": machine["forward_port_end"],
                    }
                    for machine in get_all_machines()
                }
                self.return_success({"usages": usages, "total": len(usages), "machines": machines})
            elif _url.lower() == "dynamic-traffic":
                usages = get_all_user_tokens(is_static=False, is_traffic=True)
                self.return_success({"usages": usages, "total": len(usages)})
            elif _url.lower() == "static-traffic":
                usages = get_all_user_tokens(is_static=True, is_traffic=True)
                self.return_success({"usages": usages, "total": len(usages)})
            elif _url.lower() == "hour":
                try:
                    time_zone_offset = int(self.get_argument("time_zone_offset", "0"))
                except:
                    time_zone_offset = 0
                summary = get_24h_summary(time_zone_offset)
                labels = [label.split(" ")[-1] + ":00" for label in summary.keys()]
                self.return_success({"labels": labels[::-1], "values": list(summary.values())[::-1]})
            elif _url.lower() == "day":
                try:
                    time_zone_offset = int(self.get_argument("time_zone_offset", "0"))
                except:
                    time_zone_offset = 0
                summary = get_30day_summary(time_zone_offset)
                self.return_success({"labels": list(summary.keys())[::-1], "values": list(summary.values())[::-1]})
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)


class MachinesListApiHandler(WebBaseHandler):
    def get(self, _url: str):
        aid = self.check_header()
        if aid:
            if _url.lower() == "suppliers":  # 获取所有的供应商
                suppliers = get_all_suppliers()
                self.return_success({"suppliers": suppliers, "total": len(suppliers)})
            elif _url.lower() == "ps":
                try:
                    ps_id = int(self.get_argument("ps_id", None))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":ps_id")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":ps_id")
                    return
                machines = [
                    {
                        "id": machine["id"],
                        "ip": str(ipaddress.ip_address(machine["ip_addr"])) if machine["ip_addr"] else "",
                        "supplier": machine["suppliers"] if machine["suppliers"] != "aliyun" else "CN_Proxy",
                        "created_on": machine["created_on"],
                        "port_start": machine["forward_port_start"],
                        "port_end": machine["forward_port_end"],
                        "public_ip": machine["public_ip"],
                        "vm_name": machine["vm_name"],
                        "fault": machine["fault"],
                    }
                    for machine in get_machines_by_ps_id(ps_id)
                ]
                self.return_success({"machines": machines, "total": len(machines), "911": get_911_machines_condition()})
            elif _url.lower() == "all":  # 显示所有machines
                machines = [
                    {
                        "id": machine["id"],
                        "ip": str(ipaddress.ip_address(machine["ip_addr"])) if machine["ip_addr"] else "",
                        "supplier": machine["suppliers"] if machine["suppliers"] != "aliyun" else "CN_Proxy",
                        "created_on": machine["created_on"],
                        "port_start": machine["forward_port_start"],
                        "port_end": machine["forward_port_end"],
                        "public_ip": machine["public_ip"],
                        "vm_name": machine["vm_name"],
                        "fault": machine["fault"],
                    }
                    for machine in get_all_machines()
                ]
                self.return_success({"machines": machines, "total": len(machines), "911": get_911_machines_condition()})
            elif _url.lower() == "proxies":  # 显示machine对应的代理： 主要是 国内代理和其他供应商的代理
                try:
                    pm_id = int(self.get_argument("id", None))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":id")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":id")
                    return
                machine = get_machine_by_id(pm_id)
                if not machine:
                    err = constants.ERR_MACHINE_EXIT
                    self.return_error(err)
                    return
                proxies = get_proxies_by_pm_id(pm_id)
                self.return_success({"proxies": proxies, "total": len(proxies)})
            elif _url.lower() == "refresh_cache":  # 刷新 911 代理的可用端口的redis缓存数据
                try:
                    self.machines_use_condition()
                    self.return_success({})
                except Exception as e:
                    log.error(str(e))
                    err = constants.ERR_INTERNAL_ERROR
                    self.return_error(err)
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)

    def post(self, _url):
        aid = self.check_header()
        if aid:
            if _url == "make_machine_fault":
                try:
                    pm_id = int(self.get_argument("pm_id", None))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":pm_id")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":pm_id")
                    return
                if set_machine_fault(machine_id=pm_id, fault=1):

                    self.return_success({})
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)

    def put(self, _url):
        aid = self.check_header()
        if aid:
            if _url == "clear_fault":
                try:
                    pm_id = int(self.get_argument("pm_id", None))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":pm_id")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":pm_id")
                    return
                if set_machine_fault(machine_id=pm_id, fault=0):
                    self.return_success({})
                else:
                    err = constants.ERR_INTERNAL_ERROR
                    self.return_error(err)
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)

    def delete(self, _url):
        aid = self.check_header()
        if aid:
            machines_suppliers = {machine["id"]: machine["suppliers"] for machine in get_all_machines()}
            if _url == "free_port":
                try:
                    pi_ids = [int(pi_id) for pi_id in self.get_arguments("pi_id")]
                except:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":pi_id")
                    return
                if len(pi_ids) == 0:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":pi_id")
                proxies = get_proxies_by_ids(pi_ids)
                res = self.free_911_proxy(proxies)
                self.return_success({"pi_ids": res, "total": len(res)})
            elif _url == "free_all_port":
                try:
                    pm_id = int(self.get_argument("pm_id", None))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":pm_id")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":pm_id")
                    return
                if machines_suppliers.get(pm_id, "") != "911":
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ": 所选机器的供应商不是911 ")
                    return
                res = self.free_911_proxy(get_proxies_by_pm_id(pm_id))
                self.return_success({"pi_ids": res, "total": len(res)})
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)

    @staticmethod
    def machines_use_condition():
        def get_machine_free_proxy(machine):
            machine_port_range = range(machine["forward_port_start"], machine["forward_port_end"] + 1)
            machine_using_port = get_machine_using_forward_port(machine["id"])
            machine_free_port = list(set(machine_port_range) - (set(machine_using_port)))
            machine_free_port.sort()
            db.redis.delete(f"911_machine_{machine['id']}")
            if machine_free_port:
                db.redis.rpush(f"911_machine_{machine['id']}", *machine_free_port)
                return machine_free_port
            else:
                return []

        machines = get_machines_by_supplier("911")
        machines_free_port = {machine["id"]: get_machine_free_proxy(machine) for machine in machines}
        db.redis.delete("machines_of_911")
        db.redis.hmset(
            "machines_of_911", {f"911_machine_{key}": len(machines_free_port[key]) for key in machines_free_port.keys()}
        )

    @classmethod
    def free_911_proxy(cls, proxies):
        res_lit = []
        for proxy in proxies:
            if change_proxy_status(proxy["id"], online=0, status=1, health=0):
                res_lit.append(proxy["id"])
                machine_ip_addr = get_machine_by_id(proxy["pm_id"])["ip_addr"]
                cls.request2Destroy(machine_ip_addr, proxy["id"])
        cls.machines_use_condition()
        return res_lit

    @staticmethod
    def request2Destroy(machine_ip_addr_code, pi_id) -> bool:
        try:
            machine_ip_addr = str(ipaddress.ip_address(machine_ip_addr_code))
            url = constants.REQUEST_MACHINE_URL.format(machine_ip=machine_ip_addr)
            params = {"task_id": pi_id}
            HEADERS = {"Content-Type": "application/x-www-form-urlencoded"}
            log.info(f"request:  {url}   params: {params}")
            res = requests.delete(url=url, params=params, headers=HEADERS, timeout=2)
            if res.status_code == 200:
                res_data = res.json()
                log.info(res_data)
                res2 = requests.post(
                    url=constants.DESTROY_IP_URL,
                    data={"pi_id": pi_id},
                    timeout=2,
                    auth=(constants.DESTROY_IP_USERNAME, constants.DESTROY_IP_PASSWORD),
                )
                if res2.status_code == 200:
                    log.info(res2.json())
                return True
            else:
                return False
        except Exception as e:
            log.error(e)
            return False


class SellSettingsApiHandler(WebBaseHandler):
    def get(self):
        aid = self.check_header()
        if aid:
            super_sell_settings = {setting["type"]: setting for setting in get_all_sell_settings() if setting["type"]}
            self.return_success(super_sell_settings)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)

    def put(self):
        aid = self.check_header()
        if aid:
            _type, key, value = self.get_argument("type", ""), self.get_argument("key", ""), self.get_argument("value", "")
            miss_args = []
            if _type == "":
                miss_args.append("type")
            if key == "":
                miss_args.append("key")
            if value == "":
                miss_args.append("value")
            if miss_args:
                err = constants.ERR_ARGUMENT_MISSING
                self.return_error(err, ":" + ", ".join(miss_args))
                return
            if set_one_sell_setting_value(_type, key, float(value)):
                self.return_success({})
            else:
                err = constants.ERR_INTERNAL_ERROR
                self.return_error(err)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)


class OtherSettingsApiHandler(WebBaseHandler):

    select_911_machine_modes = {
        "RANDOM_MACHINE_MODE": "随机机器模式",
        "MIN_PORT_MACHINE_BLOCKING_MODE": "最少端口阻塞模式",
        "MAX_PORT_MACHINE_BLOCKING_MODE": "最多端口塞模式",
        "MIN_PORT_MACHINE_NON_BLOCKING_MODE": "最少端口非阻塞模式",
        "MAX_PORT_MACHINE_NON_BLOCKING_MODE": "最大端口非阻塞模式",
    }

    def get(self, _url: str):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if _url == "select_911_machine_mode":
            default_mode = "MIN_PORT_MACHINE_BLOCKING_MODE"
            enable_mode = db.redis.get("choose_911_machine_mode").decode("utf-8")
            self.return_success(
                {"modes": self.select_911_machine_modes, "enable_mode": enable_mode if enable_mode else default_mode}
            )
        else:
            self.write_error(404)

    def put(self, _url: str):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if _url == "select_911_machine_mode":
            mode = self.get_argument("mode", "").upper()
            if mode not in self.select_911_machine_modes.keys():
                self.return_error(constants.ERR_ARGUMENT_TYPE)
                return
            db.redis.set("choose_911_machine_mode", mode)
            self.return_success()
        else:
            self.write_error(404)


class TestProxyToolApiHandler(WebBaseHandler):
    def post(self):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        test_url = self.get_argument("test_url", "")
        if not test_url:
            self.return_error(constants.ERR_ARGUMENT_MISSING, ": 测试地址")
            return
        method = self.get_argument("method", "GET").upper()
        if method not in ("GET", "POST"):
            self.return_error(constants.ERR_ARGUMENT_TYPE, ": 请求方式只支持POST和GET")
            return
        protocol = self.get_argument("protocol", "").lower() or self.get_argument("network", "").lower()
        if protocol in ("socks", "socks5", "socket"):
            protocol_str = "socks5://"
        elif protocol in ("http", "https"):
            protocol_str = "http://"
        else:
            self.return_error(constants.ERR_ARGUMENT_TYPE, ": 协议类型")
            return
        proxy_str = self.get_argument("proxy_str", None)
        if proxy_str is None:
            self.return_error(constants.ERR_ARGUMENT_MISSING, ": 代理")
            return
        if proxy_str.startswith("http://") or proxy_str.startswith("socks5://"):
            proxy_str = proxy_str.split("://")[-1]
        # 判断代理是否正确
        if len(proxy_str.split(":")) == 4:
            p = proxy_str.split(":")
            proxy_str = p[2] + ":" + p[3] + "@" + p[0] + ":" + p[1]
            proxies = {"http": protocol_str + proxy_str, "https": protocol_str + proxy_str}
        elif bool(re.match("((.+):(.+)@)?([0-9a-zA-Z\.]+):([0-9]+)", proxy_str)):
            proxies = {"http": protocol_str + proxy_str, "https": protocol_str + proxy_str}
        else:
            self.return_error(constants.ERR_ARGUMENT_TYPE, ": 代理")
            return
        log.info(proxies)
        try:
            if method == "POST":
                resp = requests.post(url=test_url, proxies=proxies, timeout=10)
            else:
                resp = requests.get(url=test_url, proxies=proxies, timeout=10)
            self.return_success(
                {"status_code": resp.status_code, "success": resp.status_code // 100 == 2, "text": resp.text}
            )
        except Exception as e:
            self.return_success({"status_code": 500, "success": False, "text": str(e)})


class IPAddressTransformToolApiHandler(WebBaseHandler):
    def get(self):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        ip_address, ip_type = self.get_argument("ip_address", ""), self.get_argument("type", "0")
        if not ip_address:
            self.return_error(constants.ERR_ARGUMENT_MISSING, ": IP地址")
            return
        if ip_type == "1" or ip_type == "2":  # 一般IP地址  或者   整形IP地址
            try:
                ip_address = ipaddress.ip_address(ip_address)
                ip_obj = get_ip_by_ip_addr(ip_address)
                self.return_success(
                    {
                        "str": str(ip_address),
                        "int": str(int(ip_address)),
                        "hex": hex(int(ip_address)).upper().replace("0X", ""),
                        "db_id": str(ip_obj["id"]) if ip_obj else "",
                    }
                )
            except:
                self.return_error(constants.ERR_ARGUMENT_TYPE, ": IP地址")
        elif ip_type == "3":  # 十六进制ip
            try:
                ip_address = ipaddress.ip_address(int(ip_address, 16))
                ip_obj = get_ip_by_ip_addr(ip_address)
                self.return_success(
                    {
                        "str": str(ip_address),
                        "int": str(int(ip_address)),
                        "hex": hex(int(ip_address)).upper().replace("0X", ""),
                        "db_id": str(ip_obj["id"]) if ip_obj else "",
                    }
                )
            except:
                self.return_error(constants.ERR_ARGUMENT_TYPE, ": IP地址")
        elif ip_type == "4":
            ip_obj = get_ip_by_id(int(ip_address))
            if not ip_obj:
                self.return_success({"str": "", "int": "", "hex": "", "db_id": ""})
                return
            ip_address = ipaddress.ip_address(ip_obj["ip_addr"])
            self.return_success(
                {
                    "str": str(ip_address),
                    "int": str(int(ip_address)),
                    "hex": hex(int(ip_address)).upper().replace("0X", ""),
                    "db_id": str(ip_obj["id"]),
                }
            )
        else:
            self.return_error(constants.ERR_ARGUMENT_TYPE, ": IP类型")


class ClientProxiesUsageDataApiHandler(WebBaseHandler):
    def get(self):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        try:
            after_ts = int(self.get_argument("after", None))
        except:
            after_ts = None
        try:
            before_ts = int(self.get_argument("before", None))
        except:
            before_ts = None
        res_data = get_client_proxies_usage(after_ts, before_ts)
        # print(res_data)
        self.return_success({"data": res_data})


class UseGptApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return

        if _url == "days":
            after_date, before_date, is_inner = self.get_argument("after_date", None), self.get_argument("before_date", None),self.get_argument("is_inner", False)
            data = query_summary_gpt(after_date, before_date,is_inner=is_inner)
            self.return_success(data)
        elif _url == "months":
            before_date,after_date, is_inner = self.get_argument("before_month", None), self.get_argument("after_month", None),self.get_argument("is_inner", False)
            data = query_summary_gpt(after_date, before_date,date_format_type='m',is_inner=is_inner)
            return self.return_success(data)


class UseValueDataApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        try:
            time_zone_offset = int(self.get_argument("time_zone_offset", "0"))
        except:
            time_zone_offset = 0
        def t_int(num):
            try:
                res = int(num)
            except:
                res = num
            return res

        if _url == "days":
            time_zone_offset = self.get_argument("time_zone_offset", "0")
            time_zone_offset = int(time_zone_offset) if time_zone_offset.isdigit() else 0
            after_date, before_date = self.get_argument("after_date", None), self.get_argument("before_date", None)
            # try:
            #     after_date = after_date and datetime.strptime(after_date, "%Y-%m-%d").date()
            #     before_date = before_date and datetime.strptime(before_date, "%Y-%m-%d").date()
            # except Exception:
            #     after_date, before_date = None, None
            # summary = get_days_use_value(after_date, before_date, time_zone_offset=time_zone_offset)
            summary_ = query_summary(after_date, before_date)

            summary = {}
            for item in summary_:
                item = {k: t_int(v) for k, v in item.items()}
                summary[item['date']] = item
            self.return_success({"summary": summary})

        elif _url == "months":
            time_zone_offset = self.get_argument("time_zone_offset", "0")
            time_zone_offset = int(time_zone_offset) if time_zone_offset.isdigit() else 0
            after_month = self.get_argument("after_month", None)
            before_month = self.get_argument("before_month", None)
            # try:
            #     after_month = after_month and datetime.datetime.strptime(f"{after_month}-01", "%Y-%m-%d").date()
            #     before_month = before_month and datetime.datetime.strptime(f"{before_month}-01", "%Y-%m-%d").date()
            # except Exception:
            #     after_month, before_month = None, None
            # summary = get_months_use_value(after_month, before_month, time_zone_offset=time_zone_offset)
            summary_ = query_month_summary(after_month, before_month)
            summary = {}
            for item in summary_:
                item = {k:t_int(v) for k,v in item.items()}
                summary[item['date_']] = item
            self.return_success({"summary": summary})

        else:
            self.write_error(404)


class ClientForwardUsageDataApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        try:
            time_zone_offset = int(self.get_argument("time_zone_offset", "0"))
        except:
            time_zone_offset = 0
        if _url == "hours":
            hours = self.get_argument("hours", "")
            hours = int(hours) if hours.isdigit() else 24
            res_data = get_hours_client_forward_usage_value(time_zone_offset, hours)
            self.return_success(res_data)
        elif _url == "days":
            days = self.get_argument("days", "")
            days = int(days) if days.isdigit() else 30
            res_data = get_days_client_forward_usage_value(time_zone_offset, days)
            self.return_success(res_data)
        else:
            self.write_error(404)

class StatisticsUsageDateApiHandler(WebBaseHandler):

    def return_df(self,start,suffix="_suppliers"):
        records = db.mysql.query("select * from t_traffic_statistic where statistical_time >= %s", start)
        df = pd.DataFrame(records)
        df_0 = df[df.is_proxy302 == 0]
        df_1 = df[df.is_proxy302 == 1]
        names = {name: name + suffix for name in df_0.columns if name != 'statistical_time'}
        df_0 = df_0.rename(columns=names)
        df = df_1.merge(df_0, on='statistical_time')
        df = df.applymap(lambda x: round(x / 1000 / 1000 / 1000, 2) if isinstance(x, int) else x)
        df = df.sort_values(["statistical_time"])
        return df

    def get_days_statistics_usage_value(self,days,suffix="_suppliers") ->dict:
        start = datetime.datetime.now() - datetime.timedelta(days=days)
        df = self.return_df(start,suffix)
        df.statistical_time = df.statistical_time.astype(str)

        return df.to_dict(orient="list")

    @staticmethod
    def _round(x):
        try:
            return round(x,2)
        except:
            return x

    def get_weeks_statistics_usage_value(self,weeks,suffix) ->dict:
        today = datetime.datetime.today()
        monday = today - datetime.timedelta(days=today.weekday())
        start = monday - datetime.timedelta(weeks=weeks)
        df:pd.DataFrame = self.return_df(start, suffix)
        df['statistical_time'] = df['statistical_time'].apply(
            lambda x:(x - datetime.timedelta(days=x.weekday())).strftime("%m.%d")+"-"+(x + datetime.timedelta(days=6-x.weekday())).strftime("%m.%d")
        )
        df = df.groupby("statistical_time").sum().reset_index()
        df = df.apply(lambda x: self._round(x))
        df.statistical_time = df.statistical_time.astype(str)
        return df.to_dict(orient="list")

    def fix(self,records:list,suffix="_suppliers"):
        tmp = []
        for a1,a2 in zip(records,records):
            tmp.append(a1)
            tmp.append(a2+suffix)
        return tmp



    def get(self,_url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        title = ["922流量","luminati住宅","oxylab动态","luminati数据中心","iproyal","luminati动态","instantproxies流量"]
        title = self.fix(title,suffix="_供应商")
        keys = self.fix(["_922_residential_usage","luminati_isp_usage","oxylab_residential_usage","luminati_datacenter_usage",
                "iproyal_isp_usage","luminati_residential_usage","instantproxies_usage"], suffix="_suppliers")

        suffix = "_suppliers"
        if _url == "days":
            days = self.get_argument("days", "")
            days = int(days) if days.isdigit() else 7
            res_data = self.get_days_statistics_usage_value(days,suffix)
            res_data.update({"title":title,"keys":keys})
            self.return_success(res_data)
        elif _url == "weeks":
            weeks = self.get_argument("weeks", "")
            weeks = int(weeks) if weeks.isdigit() else 0
            res_data = self.get_weeks_statistics_usage_value(weeks,suffix)
            res_data.update({"title": title, "keys": keys})
            self.return_success(res_data)
        else:
            self.write_error(404)

class ExtensionUsageDateApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        try:
            time_zone_offset = int(self.get_argument("time_zone_offset", "0"))
        except:
            time_zone_offset = 0
        show_internal = self.get_bool_argument("show_internal", "0")
        if _url == "days":
            days = self.get_argument("days", "")
            days = int(days) if days.isdigit() else 7
            res_data = get_days_extension_usage_value(days, time_zone_offset, show_internal)
            print(res_data)
            self.return_success(res_data)
        elif _url == "months":
            months = self.get_argument("months", "")
            months = int(months) if months.isdigit() else 6
            res_data = get_months_extension_usage_value(months, time_zone_offset, show_internal)
            self.return_success(res_data)
        else:
            self.write_error(404)


class RewardUsersApiHandler(WebBaseHandler):
    def get(self):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        self.return_success({"users": get_reward_users_list()})

    def post(self):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        try:
            _id = int(self.get_argument("id"))
        except:
            self.return_error(constants.ERR_ARGUMENT_MISSING)
            return
        get_and_update_withdrawal(inv_uid=_id)
        self.return_success()


class RewardUserSettingApiHandler(WebBaseHandler):
    def get(self):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        try:
            _id = int(self.get_argument("id"))
        except:
            self.return_error(constants.ERR_ARGUMENT_MISSING)
            return
        self.return_success(get_reward_user_setting(_id))

    def put(self):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        try:
            _id = int(self.get_argument("id"))
            inv_subid = self.get_argument("inv_subid", "")
            inviter_rebate = float(self.get_argument("inviter_rebate"))
            invitee_max_num = int(self.get_argument("invitee_max_num"))
            invitee_max_days = int(self.get_argument("invitee_max_days"))
            withdrawal_min_acc = float(self.get_argument("withdrawal_min_acc"))
            withdrawal_months_num = int(self.get_argument("withdrawal_months_num"))
        except:
            self.return_error(constants.ERR_ARGUMENT_TYPE)
            return
        if change_reward_user_setting(
            inv_uid=_id,
            inv_subid=inv_subid,
            inviter_rebate=inviter_rebate,
            invitee_max_num=invitee_max_num,
            invitee_max_days=invitee_max_days,
            withdrawal_min_acc=withdrawal_min_acc,
            withdrawal_months_num=withdrawal_months_num,
        ):
            self.return_success()
        else:
            self.return_error(constants.ERR_INTERNAL_ERROR)


class RewardUserOrdersApiHandler(WebBaseHandler):
    def get(self):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        try:
            _id = int(self.get_argument("id"))
        except:
            self.return_error(constants.ERR_ARGUMENT_TYPE)
            return
        self.return_success({"orders": get_inv_order_by_inv_uid(_id)})


class Tourist(WebBaseHandler):
    def get(self):
        records = db.mysql.query("""
        select *, round(注册人数*100/游客人数,2) as tt from (select DATE_FORMAT(date(FROM_UNIXTIME(created_on)),'%%Y-%%m-%%d') d,count(1)注册人数 from t_users where register_ip in (
select distinct client_ip from t_user_logs where uid=26797) and created_on >1701341566 group by d ) a 
left join (select  date(FROM_UNIXTIME(created_on)) d,count(distinct client_ip ) 游客人数 from t_user_logs where uid=26797 group by d ) b using(d)
where 游客人数>注册人数 and d>'2023-12-14'
order by d desc 

        """)
        for i in  records:
            i['tt'] = float(i['tt'])
        self.return_success({"data": records})

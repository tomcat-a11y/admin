# /usr/bin/env python
# -*- coding:utf-8 -*-

# Copyright 2020

# @author: JerryMoo
import base64
import traceback

import celery
import redis
from typing import Optional, Awaitable, Union

import os

import logging

import tornado.web
import ujson as json
from celery import Celery
from tornado import template

import constants
from models import user



class WebBaseHandler(tornado.web.RequestHandler):

    def data_received(self, chunk: bytes):
        pass

    @property
    def config(self):
        return self.application.config

    @property
    def db(self):
        return self.application.db

    @property
    def redis(self):
        return self.application.redis

    @property
    def redis_cluster(self):
        return self.application.redis_cluster

    @property
    def redis_cluster_ring(self):
        return self.application.redis_cluster_ring

    @property
    def mongo(self):
        return self.application.mongo

    @property
    def emailer(self):
        return self.application.emailer

    @property
    def feishu(self):
        return self.application.feishu

    @property
    def feishu2(self):
        return self.application.feishu2

    @property
    def celery(self) -> Celery:
        return self.application.celery

    @property
    def data_collector_celery(self) -> Celery:
        return self.application.data_collector_celery

    def return_success(self, data=None, msg=""):
        if data is None:
            data = {}
        if msg == "":
            msg = "success"
        self.write({'code': 0, 'msg': msg, 'data': data})

    def return_error(self, err: tuple, msg_append: str = "", msg: str = None):
        if msg:
            message = msg
        else:
            message = err[1] if self.request.headers.get("Accept-Language", "").startswith("zh") else err[2]
        message += msg_append
        self.write({'code': err[0], 'msg': message, 'data': {}})

    def write_error(self, status_code: int, **kwargs):
        self.render("error/base.html", title="页面不存在", page="error/404.html", data={})

    def write_response_text(self, response):
        self.set_header('Content-type', 'text/html; charset=UTF-8')
        self.write(response)
        self.finish()

        # def get_current_user(self):
        #     login_token = self.get_secure_cookie('login_token')
        #     if not login_token:
        #         return None

        """ TODO: 用户模块校验"""
        # ac = user.get_info(self.redis.get(login_token))
        # if ac:
        #     self.set_secure_cookie('login_token', login_token, expires_days=1)
        #     self.redis.setex(login_token, ac['id'], 86400)
        #     return ac
        # else:
        #     return None

    def check_login(self) -> int or None:
        """
        检验登录
        :return: 用户UID， 返回None，说明验证失败
        """
        login_token = self.get_cookie('admin_login_token', None)
        if login_token is None or len(login_token) == 0:
            # self.render("user/base.html", page="user/login.html", title="登录", data={})  # token不存在跳转到未登录页面
            self.redirect(f"/login")
            return None
        uid = self.redis.get(login_token)
        if uid:
            admin_user = user.get_admin_by_aid(uid)
            if not admin_user:
                self.redirect(f"/login")
                return None
            self.redis.setex(login_token, 86400, uid)  # 刷新token
            return uid
        # self.render("user/base.html", page="user/login.html", title="登录", data={})  # token无效跳转到未登录页面
        self.redirect(f"/login")
        return None

    def check_api_token(self) -> bool:
        """
        检验api token
        :return: 用户UID， 返回None，说明验证失败
        """
        auth_header = self.request.headers.get('Authorization', None)  # type:str
        if auth_header:
            try:
                auth_model, auth_base64 = auth_header.split(" ")
                if auth_model != "Basic":
                    return False
                token_name, token_pwd = base64.b64decode(auth_base64).decode("utf-8").split(":")
                if token_name == "ppproxy" and token_pwd == "59pv9NyRHeJH":
                    return True
                else:
                    return False
            except Exception :
                traceback.print_exc()
                return False
        else:
            return False

    def check_header(self) -> int or None:
        """
        检测请求header
        :return:  返回用户id， 返回None，说明验证失败
        """
        # maybe_todo: 其他header的验证
        headers = self.request.headers
        login_token = headers.get("Token", None)
        if login_token is None or len(login_token) == 0:
            return None
        uid = self.redis.get(login_token)
        if uid:
            admin_user = user.get_admin_by_aid(uid)
            if not admin_user:
                self.redirect(f"/login")
                return None
            self.redis.setex(login_token, 86400, uid)
            return uid
        else:
            return None

    def get_client_ip(self) -> str:
        register_ip = self.request.headers.get("X-Forwarded-For", self.request.remote_ip)
        return register_ip.split(',')[0].strip()

    def get_bool_argument(self, name: str, default:Union[bool, str, None] = 'error', strip: bool = True) -> Optional[bool]:
        value = self.get_argument(name, "", strip)
        if value in ('1', 'true'):
            return True
        elif value in ('0', 'false'):
            return False
        else:
            default = str(default).strip().lower()
            if default == "none":
                return None
            elif default == "true":
                return True
            elif default == "false":
                return False
            else:
                raise ValueError(f'The parameter {name} is not boolean')

    def sendTask(self, task_name, data, timeout, callback):
        res = self.celery.send_task(task_name, kwargs=data, expires=timeout)
        try:
            res_data = res.get(timeout=timeout + 20)   # type: dict
            callback(res_data)
        except celery.exceptions.NotRegistered:
            self.write_error(404)
        except AttributeError:
            self.return_error(constants.ERR_ARGUMENT_TYPE)
        except celery.exceptions.TimeoutError:
            self.return_error(constants.ERR_TIMEOUT_ERROR)
        except:
            traceback.print_exc()
            self.return_error(constants.ERR_TIMEOUT_ERROR)


    def parse_date(self):
        from datetime import datetime, date, timedelta
        """处理日期"""
        edate = self.get_argument('edate', None)
        sdate = self.get_argument('sdate', None)
        strdate = {}
        if edate:
            strdate['e'] = edate
            edate = datetime.strptime(edate, "%Y-%m-%d")
        else:
            edate = date.today() + timedelta(days=1)
            strdate['e'] = edate.strftime("%Y-%m-%d")
        if sdate:
            strdate['s'] = sdate
            sdate = datetime.strptime(sdate, "%Y-%m-%d")
        else:
            sdate = date.today() - timedelta(days=14)
            strdate['s'] = sdate.strftime("%Y-%m-%d")

        return strdate, sdate, edate

    def parse_date_details(self):
        from datetime import datetime, date, timedelta
        """处理日期"""
        edate = self.get_argument('edate', None)
        sdate = self.get_argument('sdate', None)
        strdate = {}
        if edate:
            strdate['e'] = edate
            edate = datetime.strptime(edate, "%Y-%m-%d %H:%M")
        else:
            edate = date.today() + timedelta(days=1)
            strdate['e'] = edate.strftime("%Y-%m-%d %H:%M")
        if sdate:
            strdate['s'] = sdate
            sdate = datetime.strptime(sdate, "%Y-%m-%d %H:%M")
        else:
            sdate = date.today() - timedelta(days=14)
            strdate['s'] = sdate.strftime("%Y-%m-%d %H:%M")

        return strdate, sdate, edate

    def quote(self, value):
        return "\'" + value + "\'"

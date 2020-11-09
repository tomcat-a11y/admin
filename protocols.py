# /usr/bin/env python
# -*- coding:utf-8 -*-

# Copyright 2020

# @author: JerryMoo
import redis
from typing import Optional, Awaitable

import os

import logging

import tornado.web
import ujson as json
from tornado import template

import constants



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

    def return_success(self):
        self.write({"c": 0})

    def return_result(self, result={}):
        self.write({"c": 0, "d": result})

    def return_error(self, code, message=None):
        if not message:
            message = code[1]
        self.write({"c": code[0], "err": message})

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
        login_token = self.get_cookie('login_token', None)
        if login_token is None or len(login_token) == 0:
            self.render("error/base.html", page="error/unlogin.html", data={})  # token不存在跳转到未登录页面
            return None
        uid = self.redis.get(login_token)
        if uid:
            self.redis.setex(login_token, 86400, uid)  # 刷新token
            return uid
        self.render("error/base.html", page="error/unlogin.html", data={})  # token无效跳转到未登录页面
        return None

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
            self.redis.setex(login_token, 86400, uid)
            return uid
        else:
            return None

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

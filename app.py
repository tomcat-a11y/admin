#/usr/bin/env python
# -*- coding:utf-8 -*-

# Copyright 2020

# @author: JerryMoo


import tornado.web

import constants
from libs import torndb
import redis
import os.path

import db
from libs.emailer import Emailer
from libs.feishu import FeiShu
from route import route_pattern

try:
    import __pypy__
except ImportError:
    __pypy__ = None


import server as server
import gevent.monkey
gevent.monkey.patch_all(ssl=False)


class Application(server.Application):

    def startup(self):
        self.db = db.mysql = torndb.Connection(**self.config['db']['mysql'])

        # 基础支持redis
        pool = redis.ConnectionPool(**self.config['db']['redis'])
        self.redis = db.redis = redis.Redis(connection_pool=pool)


        # self.redis_cluster = {}
        # self.redis_cluster_ring = None
        # pool2 = redis.ConnectionPool(**self.config['redis_backup'])
        # self.redis_cluster['redis_backup'] = redis.Redis(connection_pool=pool2)
        # db.redis_cluster = self.redis_cluster

        # celery 配置
        # self.celery = Celery('startup', broker=self.config['celery']['broker'])
        # mongo 配置
        # self.mongo = pymongo.MongoClient(**self.config['mongo'])

        self.emailer = Emailer(server=self.config['email']['server'], user=self.config['email']['user'],
                               password=self.config['email']['password'], _from=self.config['email']['from'])

        constants.HOST = self.config['server']['host']
        constants.DESTROY_IP_URL = self.config['destroy']['url']
        constants.DESTROY_IP_USERNAME = self.config['destroy']['username']
        constants.DESTROY_IP_PASSWORD = self.config['destroy']['password']

        constants.FEI_SHU['url'] = self.config['feishu']['url']
        constants.FEI_SHU['api_id'] = self.config['feishu']['id']
        constants.FEI_SHU['api_secret'] = self.config['feishu']['secret']

        self.feishu = FeiShu(url=constants.FEI_SHU['url'])

        constants.LOCAL_NETWORK = self.config['server'].get('network', 'http')
        constants.LOCAL_HOST = self.config['server']['host']
        constants.EXPORT_HOST = self.config['server']['proxy']

        constants.ADMIN_INIT_PWD = self.config['admin_init_password']

        print("startuping...")


if __name__ == '__main__':
    static_path = os.path.join(os.path.dirname(__file__), "static")
    server.mainloop(Application(route_pattern))


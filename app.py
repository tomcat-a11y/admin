import pymongo
import tornado.web
from celery import Celery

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
        db.mysql_test = torndb.Connection(host="10.0.1.5", database='gpt', user='adswave_backup',
                                          password='rmGYg0eZZbi8XDgD')

        # 基础支持redis
        pool = redis.ConnectionPool(**self.config['db']['redis'])
        self.redis = db.redis = redis.Redis(connection_pool=pool)
        pool_4 = redis.ConnectionPool(**self.config['db']['redis_4'])
        self.redis_4 = db.redis_4 = redis.Redis(connection_pool=pool_4)


        # self.redis_cluster = {}
        # self.redis_cluster_ring = None
        # pool2 = redis.ConnectionPool(**self.config['redis_backup'])
        # self.redis_cluster['redis_backup'] = redis.Redis(connection_pool=pool2)
        # db.redis_cluster = self.redis_cluster

        # celery 配置
        self.celery = constants.celery = Celery('proxy302', **self.config['celery'])
        self.data_collector_celery = constants.celery = Celery('task', **self.config['data_collector_celery'])

        # mongo 配置
        # self.mongo = pymongo.MongoClient(**self.config['mongo'])
        mongo = pymongo.MongoClient(**{k: v for k, v in self.config['db']['mongo'].items() if k != 'db'})
        self.mongo = db.mongo = constants.mongo = mongo[self.config['db']['mongo']['db']]

        self.emailer = Emailer(server=self.config['email']['server'], user=self.config['email']['user'],
                               password=self.config['email']['password'], _from=self.config['email']['from'])

        self.feishu = FeiShu(id=self.config['feishu']['id'], secret=self.config['feishu']['secret'])
        self.feishu2 = FeiShu(id=self.config['feishu2']['id'], secret=self.config['feishu2']['secret'])

        constants.HOST = self.config['server']['host']
        constants.DESTROY_IP_URL = self.config['destroy']['url']
        constants.DESTROY_IP_USERNAME = self.config['destroy']['username']
        constants.DESTROY_IP_PASSWORD = self.config['destroy']['password']

        constants.LOCAL_NETWORK = self.config['server'].get('network', 'http')
        constants.LOCAL_HOST = self.config['server']['host']
        constants.EXPORT_HOST = self.config['server']['proxy']
        constants.IP_INFO_TOKEN = self.config['ipinfo']['token']
        constants.ADMIN_INIT_PWD = self.config['admin_init_password']


        print("startuping...")


if __name__ == '__main__':
    static_path = os.path.join(os.path.dirname(__file__), "static")
    server.mainloop(Application(route_pattern))


#!/usr/bin/env python
# -*- coding:utf-8 -*-

import os
import sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

sys.path.append(BASE_DIR)

import time
import yaml
from libs import torndb
import db
import json
from datetime import date, datetime, timedelta
import requests
import redis
import pytz
import utils

# print __file__
st = os.popen('ps -ef | grep "'+__file__+'" | grep -v "grep" | wc -l' ).read().strip('\n').strip()
if int(st)>2: # 允许进程数
    # exit('process Max No.:%s' %st)
    exit()

print ("[%s]=process:%s=" %(time.strftime('%Y-%m-%d %H:%M:%S',time.localtime(time.time())), st))

SETTINGS_FILE = BASE_DIR + "/settings.yaml"

# MySQL数据库连接配置
try:
    config = yaml.load(open(SETTINGS_FILE, 'r'),Loader=yaml.FullLoader)
except yaml.YAMLError as e:
    print ("Error in configuration file: %s" % e)
    exit()

SHANGHAI_TZ = pytz.timezone("Asia/Shanghai")

db.mysql = torndb.Connection(**config['db']['gptmysql'])

pool = redis.ConnectionPool(**config['db']['redis'])
db.redis = redis.Redis(connection_pool=pool)


LUMINATI_HEADER = {
    'Authorization': 'Bearer a7769599-c79e-4314-99ef-424cd4c2f605'
}


def review_luminati():
    r = requests.get('https://brightdata.com/api/customer/balance', headers=LUMINATI_HEADER)
    r_json = json.loads(r.text)
    today = datetime.fromtimestamp(int(time.time()), SHANGHAI_TZ).strftime('%Y%m%d')
    if 'balance' in r_json and 'pending_costs' in r_json:
        real_balance = float(r_json['balance']) - float(r_json['pending_costs'])
        credit = 0
        if 'credit' in r_json:
            real_balance += float(r_json['credit'])
            credit = float(r_json['credit'])
        print (real_balance)
        if real_balance < 100:
            msg = '==== LUMINATI 余额不足 ====\n当前账户金额: $%s\n当前账户账单: $%s\n当前账户余额: $%s\nCredit: $%s\n' % (r_json['balance'], r_json['pending_costs'], real_balance, credit)
            print (msg)
            key = 'REVIEW_LUMINATI_BALANCE_%s' % (today)
            if db.redis.exists(key):
                return
            db.redis.incr(key)

def review_oxylab_by_api():
    today = datetime.fromtimestamp(int(time.time()), SHANGHAI_TZ).strftime('%Y%m%d')
    headers = {
        'Authorization': 'Basic ckFkc3dhdmU6TVJNdTZaNHFtYw=='
    }
    response = requests.post('https://residential-api.oxylabs.io/v1/login', headers=headers)
    resp_json = json.loads(response.text)
    if 'user_id' in resp_json and 'token' in resp_json:
        headers = {
            'Authorization': 'Bearer %s' % (resp_json['token']),
        }
        url = 'https://residential-api.oxylabs.io/v1/users/%s/sub-users' % (resp_json['user_id'])
        response = requests.get(url, headers=headers)
        resp_json = json.loads(response.text)
        usage = 0.0
        limit = 6600.0
        for item in resp_json:
            usage += float(item['traffic'])
        print (limit, usage)
        quota = float(limit) - float(usage)
        if quota < 500:
            msg = '==== OXYLAB 余额不足 ====\n总额度:%s\n用量:%s\n' % (limit, usage)
            key = 'REVIEW_OXYLAB_BALANCE_%s' % (today)
            if db.redis.exists(key):
                return
            db.redis.incr(key)
            utils.pushfeishaws(msg, msg)




def main():
    review_luminati()
    review_oxylab_by_api()


if __name__ == '__main__':
    main()

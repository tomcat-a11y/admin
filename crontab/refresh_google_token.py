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

db.mysql = torndb.Connection(**config['db']['gptmysql'])

pool = redis.ConnectionPool(**config['db']['redis'])
db.redis = redis.Redis(connection_pool=pool)

def main():
    google_token = db.mysql.get("SELECT * FROM t_token_supplier where id = 27")
    url = "https://developers.google.com/oauthplayground/refreshAccessToken"
    headers = {
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Content-Type": "application/json"
    }
    payload = json.dumps({
        "token_uri": "https://oauth2.googleapis.com/token",
        "refresh_token": google_token['primary_key'],
    })
    response = requests.post(url, data=payload, headers=headers)
    response.raise_for_status()  # Will raise an exception for HTTP errors
    j_data = response.json()
    print (j_data)
    cache_key = "GOOGLE_ACCESS_TOKEN_%s" % (google_token['primary_key'])
    db.redis.set(cache_key, json.dumps(j_data), ex=1800)
    if 'access_token' not in j_data:
        warning_key = 'GOOGLE_TOKEN_REFRESH_FAILED_%s' % (google_token['primary_key'])
        if db.redis.exists(warning_key):
            return
        db.redis.incr(warning_key)
        send_notify("Google token refresh failed")


def send_notify(msg):
    url = 'https://open.feishu.cn/open-apis/bot/v2/hook/e68e56e9-3d0c-41f1-8c74-617dc8fd2768'
    params = {
        'msg_type': 'text',
        'content': {
            'text': msg,
        }
    }
    r = requests.post(url, json=params, verify=False, timeout=5)
    return r

if __name__ == '__main__':
    main()

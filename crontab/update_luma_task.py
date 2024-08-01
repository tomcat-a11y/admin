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

def get_luma_log():
    return db.mysql.query("SELECT * FROM t_luma_log where state not in ('failed', 'completed')")


def get_luma_account_by_id(id):
    return db.mysql.get("SELECT * FROM t_luma_account where id = %s", id)

def update_luma_cookie():
    luma_account = db.mysql.query("SELECT * FROM t_luma_account WHERE status = 1")
    for item in luma_account:
        proxy_info = item['proxy'].split(":")
        proxies = {
                'http': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
                'https': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
                }
        params = {
            'offset': '0',
            'limit': '10',
        }
        headers = {
            'accept': 'application/json, text/plain, */*',
            'accept-language': 'en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7',
            'content-type': 'application/json',
            'cookie': item['cookie'],
            'origin': 'https://lumalabs.ai',
            'referer': 'https://lumalabs.ai/',
            'sec-ch-ua': '"Google Chrome";v="123", "Not:A-Brand";v="8", "Chromium";v="123"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"macOS"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'same-site',
            'user-agent': item['user_agent']

                }
        resp = requests.get("https://internal-api.virginia.labs.lumalabs.ai/api/photon/v1/user/generations/", params=params, headers=headers, proxies=proxies)
        resp_json = resp.json()
        print(resp_json, resp.headers)
        if 'set-cookie' in resp.headers:
            db.mysql.execute("UPDATE t_luma_account set cookie = %s, modified_on=%s where id = %s", resp.headers['set-cookie'], int(time.time()), item['id'])

        if 'detail' in resp_json and resp_json['detail'] == 'Not authenticated':
            warning_key = 'LUMA_ACCOUNT_WARNING_LOCK_REDIS_%s' % (item['cookie'])
            if db.redis.exists(warning_key):
                return
            db.redis.incr(warning_key)
            send_notify("Luma cookie expired")


def main():
    logs = get_luma_log()
    for item in logs:
        luma_account = get_luma_account_by_id(item['luma_account_id'])
        proxy_info = luma_account['proxy'].split(":")
        proxies = {
                'http': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
                'https': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
                }
        params = {
            'offset': '0',
            'limit': '10',
        }
        headers = {
            'accept': 'application/json, text/plain, */*',
            'accept-language': 'en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7',
            'content-type': 'application/json',
            'cookie': luma_account['cookie'],
            'origin': 'https://lumalabs.ai',
            'referer': 'https://lumalabs.ai/',
            'sec-ch-ua': '"Google Chrome";v="123", "Not:A-Brand";v="8", "Chromium";v="123"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"macOS"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'same-site',
            'user-agent': luma_account['user_agent']

                }
        resp = requests.get("https://internal-api.virginia.labs.lumalabs.ai/api/photon/v1/user/generations/", params=params, headers=headers, proxies=proxies)
        if 'set-cookie' in resp.headers:
            db.mysql.execute("UPDATE t_luma_account set cookie = %s, modified_on=%s where id = %s", resp.headers['set-cookie'], int(time.time()), luma_account['id'])
        resp_json = resp.json()

        for item2 in resp_json:
            if item2['id'] == item['luma_task_id']:
                if item2['state'] != "pending":
                    video_url = ''
                    if item2['video'] != None:
                        video_url = item2['video']['url']
                    try:
                        req_video_url = 'https://internal-api.virginia.labs.lumalabs.ai/api/photon/v1/generations/%s/download_video_url' % (item['luma_task_id'])
                        resp_video = requests.get(req_video_url, headers=headers, proxies=proxies)
                        if 'set-cookie' in resp_video.headers:
                            db.mysql.execute("UPDATE t_luma_account set cookie = %s, modified_on=%s where id = %s", resp_video.headers['set-cookie'], int(time.time()), luma_account['id'])
                        resp_video_json = resp_video.json()
                        if 'url' in resp_video_json:
                            video_url = resp_video_json['url']
                    except:
                        pass
                    db.mysql.execute("UPDATE t_luma_log SET state = %s, video=%s, modified_on=%s  WHERE id = %s", item2['state'], video_url, int(time.time()), item['id'])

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
    update_luma_cookie()
    main()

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


def get_runway_log():
    return db.mysql.query("SELECT * FROM t_runway_log where status not in('SUCCEEDED', 'FAILED') ")


def get_runway_account_by_id(id):
    return db.mysql.get("SELECT * FROM t_runway_account where id = %s", id)



def main():
    logs = get_runway_log()
    for item in logs:
        runway_account = get_runway_account_by_id(item['runway_account_id'])
        proxy_info = runway_account['proxy'].split(":")
        proxies = {
                'http': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
                'https': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
                }
        headers = {
                'user-agent': runway_account['user_agent'],
                'Authorization': 'Bearer ' + runway_account['access_token'],
                'accept': 'application/json, text/plain, */*',
                }
        url = 'https://api.runwayml.com/v1/tasks/%s?asTeamId=%s' % (item['runway_task_id'], runway_account['as_team_id'])
        resp = requests.get(url, headers=headers, proxies=proxies)
        resp_json = resp.json()
        video = ''
        if resp_json['task']['status'] == "SUCCEEDED":
            video = resp_json['task']['artifacts'][0]['url']
        process_ratio = 0
        if resp_json['task']['progressRatio'] != None:
            process_ratio = resp_json['task']['progressRatio']
        resp_json['task']['id'] = item['task_id']
        db.mysql.execute("update t_runway_log SET status = %s, process_ratio=%s, resp_body=%s, video = %s, modified_on = %s where id = %s", resp_json['task']['status'], process_ratio, json.dumps(resp_json), video, int(time.time()), item['id'])


if __name__ == '__main__':
    main()

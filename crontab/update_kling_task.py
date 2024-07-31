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


def get_kling_log():
    return db.mysql.query("SELECT * FROM t_kling_log where status != 99 ")

def get_kling_account_by_id(id):
    return db.mysql.get("SELECT * FROM t_kling_account where id = %s", id)


def main():
    logs = get_kling_log()
    for item in logs:
        account = get_kling_account_by_id(item['kling_account_id'])
        headers = {
                'user-agent': account['user_agent'],
                'cookie': account['cookie'],
                'accept': 'application/json, text/plain, */*',
                }
        fetch_url = 'https://klingai.kuaishou.com/api/task/status?taskId=' +  str(item['kling_task_id'])
        resp = requests.get(fetch_url, headers=headers, timeout=60)
        resp_json = resp.json()
        status_code = item['status']
        work_id = ''
        work_item_id = ''
        if 'data' in resp_json:
            if 'task' in resp_json['data']:
                resp_json['data']['task']['id'] = item['task_id']
                status_code = resp_json['data']['task']['status']
                del resp_json['data']['task']['userId']
            if 'userPoints' in resp_json['data']:
                del resp_json['data']['userPoints']
            if 'works' in resp_json['data']:
                if 'workId' in resp_json['data']['works'][0]:
                    work_id = resp_json['data']['works'][0]['workId']
                    del resp_json['data']['works'][0]['workId']
                if 'workItemId' in resp_json['data']['works'][0]:
                    work_item_id = resp_json['data']['works'][0]['workItemId']
                    del resp_json['data']['works'][0]['workItemId']
                if 'taskId' in resp_json['data']['works'][0]:
                    del resp_json['data']['works'][0]['taskId']
                if 'userId' in resp_json['data']['works'][0]:
                    del resp_json['data']['works'][0]['userId']

        db.mysql.execute("UPDATE t_kling_log SET status = %s, resp_body = %s, modified_on = %s WHERE id = %s", status_code, json.dumps(resp_json), int(time.time()), item['id'])
        if work_id != '' or work_item_id != '':
            db.mysql.execute("UPDATE t_kling_log SET work_id = %s, work_item_id = %s, modified_on = %s WHERE id = %s", work_id, work_item_id, int(time.time()), item['id'])

if __name__ == '__main__':
    main()

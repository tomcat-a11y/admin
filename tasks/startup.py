#!/usr/bin/env python
# -*- coding:utf-8 -*-


# Copyright 2020
# @author: jerry wu

import os
from os.path import exists
import sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

sys.path.append(BASE_DIR)
from celery import Celery
import yaml
from libs import torndb
import db
import json
from datetime import date, datetime, timedelta
import requests
import time
import secrets

SETTINGS_FILE = BASE_DIR + "/settings.yaml"

# MySQL数据库连接配置
try:
    config = yaml.load(open(SETTINGS_FILE, 'r'),Loader=yaml.FullLoader)
except yaml.YAMLError as e:
    print ("Error in configuration file: %s" % e)
    exit()

db.mysql = torndb.Connection(**config['db']['gptmysql'])

app = Celery('tasks', broker=config['celery_gpt']['broker'], backend=config['celery_gpt']['backend'])


@app.task
def luma_task(data):
    print(data)
    # 寻找一个可用账户 暂时status=1 以后估计得补充调用次数的计算
    luma_account = db.mysql.get("SELECT * FROM t_luma_account WHERE status = 1 and deleted_on = 0 LIMIT 1")
    if not luma_account:
        # @TODO
        # 没有可用账户
        return {'error': 'no available account'}
    proxy_info = luma_account['proxy'].split(":")
    req_body = {}
    if 'user_prompt' in data and data['user_prompt'] != '':
        req_body['user_prompt'] = data['user_prompt']
    if 'image_url' in data and data['image_url'] != '':
        req_body['image_url'] = data['image_url']
    req_body['aspect_ratio'] = '16:9'
    req_body['expand_prompt'] = True
    proxies = {
            'http': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
            'https': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
            }
    headers = {
            'User-Agent': luma_account['user_agent'],
            'Cookie': luma_account['cookie'],
            'Origin': 'https://lumalabs.ai',
            'Accept': "application/json, text/plain, */*",
            'Accept-Language': "en-US,en;q=0.9",
            'Referer': "https://lumalabs.ai/"
            }
    resp = requests.post('https://internal-api.virginia.labs.lumalabs.ai/api/photon/v1/generations/', json=data, proxies=proxies, headers=headers)
    resp_json = resp.json()
    print (resp_json)
    if 'detail' in resp_json:
        return {'error': resp_json['detail']}
    # Success
    if type(resp_json) != list:
        return {'error': 'error'}
    result = resp_json[0]
    if 'state' in result:
        task_id = 'luma_' + secrets.token_hex(6)
        db.mysql.execute("INSERT INTO t_luma_log (token_mapping_id, task_id, luma_task_id, luma_account_id, aspect_ratio, expand_prompt, user_prompt, image_url, state, created_at, video, created_on, modified_on) VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)", data['token_mapping_id'], task_id, result['id'], luma_account['id'], '16:9', '1', data['user_prompt'], data['image_url'] if 'image_url' in data else '', result['state'], result['created_at'], '', int(time.time()), int(time.time()))
        return {'task_id': task_id, 'state': result['state'], 'luma_task_id': result['id']}

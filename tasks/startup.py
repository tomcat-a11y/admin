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
import random
from urllib.parse import urlparse, unquote
from PIL import Image
from io import BytesIO


SETTINGS_FILE = BASE_DIR + "/settings.yaml"

# MySQL数据库连接配置
try:
    config = yaml.load(open(SETTINGS_FILE, 'r'),Loader=yaml.FullLoader)
except yaml.YAMLError as e:
    print ("Error in configuration file: %s" % e)
    exit()

db.mysql = torndb.Connection(**config['db']['gptmysql'])
"""
host: 127.0.0.1:3306
    database: proxy
    user: adswave_backup
    password: rmGYg0eZZbi8XDgD
"""
db.mysql_test = torndb.Connection(host="10.0.1.5", database='gpt', user='adswave_backup', password='rmGYg0eZZbi8XDgD')

app = Celery('tasks', broker=config['celery_gpt']['broker'], backend=config['celery_gpt']['backend'])


@app.task
def luma_task(data):
    print(data)
    # 寻找一个可用账户 暂时status=1 以后估计得补充调用次数的计算
    luma_account = None
    post_url = ''
    extend_id = 0
    if 'task_id' in data:
        luma_log = db.mysql.get("SELECT * FROM `t_luma_log` WHERE task_id = %s LIMIT 1", data['task_id'])
        if not luma_log:
            return {'error': 'task not found'}
        luma_account = db.mysql.get("SELECT * FROM t_luma_account where id = %s LIMIT 1", luma_log['luma_account_id'])

        post_url = 'https://internal-api.virginia.labs.lumalabs.ai/api/photon/v1/generations/%s/extend' % (luma_log['luma_task_id'])
        extend_id = luma_log['id']
    else:
        luma_account = db.mysql.get("SELECT * FROM t_luma_account WHERE status = 1 and deleted_on = 0 LIMIT 1")

        post_url = 'https://internal-api.virginia.labs.lumalabs.ai/api/photon/v1/generations/'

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
        time.sleep(2)
    if 'image_end_url' in data and ['image_end_url'] != '':
        req_body['image_end_url'] = data['image_end_url']
        time.sleep(2)
    if 'loop' in data and data['loop'] != '':
        req_body['loop'] = data['loop']
    else:
        req_body['loop'] = False
    print (req_body)


    # extend 不需要此字段
    if 'task_id' not in data:
        req_body['aspect_ratio'] = '16:9'
    req_body['expand_prompt'] = True
    proxies = {
            'http': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
            'https': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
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
    resp = None
    for i in range(0, 3):
        resp = requests.post(post_url, json=req_body, proxies=proxies, headers=headers)
        if resp.status_code != 500:
            break
    print (resp.text)
    if 'set-cookie' in resp.headers:
        db.mysql.execute("UPDATE t_luma_account set cookie = %s, modified_on=%s where id = %s", resp.headers['set-cookie'], int(time.time()), luma_account['id'])
    resp_json = resp.json()
    print (resp_json)
    if 'detail' in resp_json:
        return {'error': resp_json}
    # Success
    if type(resp_json) != list:
        return {'error': 'error'}
    result = resp_json[0]
    if 'state' in result:
        task_id = 'luma_' + secrets.token_hex(6)
        db.mysql.execute("INSERT INTO t_luma_log (token_mapping_id, task_id, luma_task_id, luma_account_id, extend_id, aspect_ratio, expand_prompt, user_prompt, image_url, state, created_at, video, created_on, modified_on) VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)", data['token_mapping_id'], task_id, result['id'], luma_account['id'], extend_id, '16:9', '1', data['user_prompt'], data['image_url'] if 'image_url' in data else '', result['state'], result['created_at'], '', int(time.time()), int(time.time()))
        return {'task_id': task_id, 'state': result['state'], 'luma_task_id': result['id'], 'created_at': result['created_at'], 'liked': result['liked'], 'estimate_wait_seconds': result['estimate_wait_seconds']}


@app.task
def runway_task(data):
    print (data)
    runway_account = None

    post_url = 'https://api.runwayml.com/v1/tasks'
    runway_account = db.mysql.get("SELECT * FROM t_runway_account WHERE status = 1 and deleted_on = 0 LIMIT 1")
    if not runway_account:
        return {'error': 'no available account'}
    proxy_info = runway_account['proxy'].split(":")

    # req_body = {
    #         'taskType': 'europa',
    #         'internal': False,
    #         'asTeamId': runway_account['as_team_id'],
    #         'options': {
    #             "name": "Gen-3 Alpha ",
    #             "seconds": 10,
    #             "text_prompt": "",
    #             "seed": 0,
    #             "exploreMode": True,
    #             "watermark": False,
    #             "enhance_prompt": True,
    #             "width": 1270,
    #             "height": 768,
    #             "assetGroupName": "Generative Video"
    #             },
    #         }
    req_body = {
            'taskType': 'gen3a',
            'internal': False,
            'options': {
                'name': 'Gen-3 Alpha',
                'seconds': 10,
                'text_prompt': '',
                'seed': 0,
                'exploreMode': True,
                'watermark': False,
                'enhance_prompt': True,
                'assetGroupName': 'Generative Video',
                'image_as_end_frame': False,
                },
            'asTeamId': runway_account['as_team_id'],
            }
    if 'init_image' in data and data["init_image"] != '':
        check_image = check_image_resolution_from_url(data['init_image'])
        if check_image == False:
            return {'error': 'init image resolution must be 1280 * 768'}
        else:
            req_body['options']['init_image'] = upload_runway_iamge(data['init_image'], runway_account)
            req_body['options']['resolution'] = "720p"
    else:
        req_body['options']['width'] = 1280
        req_body['options']['height'] = 768

    if 'text_prompt' in data and data['text_prompt'] != '':
        req_body['options']['text_prompt'] = data['text_prompt']
    seed = 0
    if 'seed' in data and data['seed'] != '':
        seed = data['seed']
    else:
        seed = random.randint(0, 4000000000)
    req_body['options']['seed'] = seed
    req_body['options']['name'] = req_body['options']['name'] + str(seed)
    if 'seconds' in data and data['seconds'] != '':
        data_seconds = data['seconds']
        if int(data_seconds) == 5 or int(data_seconds) == 10:
            req_body['options']['seconds'] = int(data_seconds)
    if 'image_as_end_frame' in data:
        req_body['options']['image_as_end_frame'] = data['image_as_end_frame']

    proxies = {
            'http': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
            'https': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
            }
    headers = {
            'user-agent': runway_account['user_agent'],
            'Authorization': 'Bearer ' + runway_account['access_token'],
            'accept': 'application/json, text/plain, */*',
            }
    resp = None
    for i in range(0, 3):
        resp = requests.post(post_url, json=req_body, proxies=proxies, headers=headers)
        if resp.status_code != 500:
            break
    print (resp.text)
    resp_json = resp.json()
    print (resp_json)
    if 'error' in resp_json:
        return resp_json
    if 'task' not in resp_json:
        return {'error': resp_json}
    # Success
    task_id = 'runway_' + secrets.token_hex(6)
    runway_task_id = resp_json['task']['id']
    resp_json['task']['id'] = task_id
    db.mysql.execute("INSERT INTO t_runway_log (token_mapping_id, task_id, runway_task_id, runway_account_id, text_prompt, seed, seconds, req_body, resp_body, status, process_ratio, created_on, modified_on) VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)", data['token_mapping_id'], task_id, runway_task_id, runway_account['id'], req_body['options']['text_prompt'], req_body['options']['seed'], req_body['options']['seconds'], json.dumps(req_body), json.dumps(resp_json), resp_json['task']['status'], 0, int(time.time()), int(time.time()))
    return resp_json



@app.task
def kling_task(data):
    print (data)
    kling_account = None

    post_url = 'https://klingai.kuaishou.com/api/task/submit'

    kling_account = db.mysql.get("SELECT * FROM t_kling_account WHERE status = 1 and deleted_on = 0 LIMIT 1")
    if not kling_account:
        return {'error': 'no available account'}
    # proxy_info = kling_account['proxy'].split(":")
    arguments = []
    # 第一层 prompt
    prompt = {'name': 'prompt', 'value': ''}
    if 'prompt' in data:
        prompt['value'] = data['prompt']
    arguments.append(prompt)
    # 第二层 negative_prompt
    negative_prompt = {'name': 'negative_prompt', 'value': ''}
    if 'negative_prompt' in data:
        negative_prompt['value'] = data['negative_prompt']
    arguments.append(negative_prompt)
    # 第三层 cfg
    cfg = {'name': 'cfg', 'value': 0}
    if 'cfg' in data:
        cfg['value'] = data['cfg']
    arguments.append(cfg)
    # 第四层 duration
    duration = {'name': 'duration', 'value': 5}
    if 'duration' in data:
        duration['value'] = data['duration']
    arguments.append(duration)
    # 第4.5层 针对图片转视频 tail_image_enabled
    if data['type'] in ('m2v_img2video', 'm2v_img2video_hq'):
        tail_image_enabled = {'name': 'tail_image_enabled', 'value': False}
        if 'tail_image_enabled' in data:
            tail_image_enabled['value'] = data['tail_image_enabled']
        arguments.append(tail_image_enabled)
    # 第五层 aspect_ratio
    if data['type'] not in ('m2v_img2video', 'm2v_img2video_hq'):
        ascii_ratio = {'name': 'aspect_ratio', 'value': '16:9'}
        if 'aspect_ratio' in data:
            ascii_ratio['value'] = data['aspect_ratio']
        arguments.append(ascii_ratio)
    # 第六层 camera_json
    camera_json_value = {"type": "empty", "horizontal":0,"vertical":0,"zoom":0,"tilt":0,"pan":0,"roll":0}
    if 'camera_type' in data:
        camera_json_value['type'] = data['camera_type']
        if 'camera_value' in data:
            if data["camera_type"] in camera_json_value:
                camera_json_value[data["camera_type"]] = data["camera_value"]
        if camera_json_value['type'] == "down_back":
            camera_json_value["vertical"] = -10
            camera_json_value['zoom'] = -10
        if camera_json_value['type'] == "forward_up":
            camera_json_value['vertical'] = 10
            camera_json_value['zoom'] = 10
        if camera_json_value['type'] == 'right_turn_forward':
            camera_json_value['zoom'] = 10
            camera_json_value['pan'] = -10
        if camera_json_value['type'] == 'left_turn_forward':
            camera_json_value['zoom'] = 10
            camera_json_value['pan'] = 10
    camera_json = {'name': 'camera_json', 'value': json.dumps(camera_json_value)}
    arguments.append(camera_json)
    # 第七层 biz
    biz = {'name': 'biz', 'value': 'klingai'}
    arguments.append(biz)


    inputs = []
    if 'input_image' in data:
        input_image_url = upload_kling_image(data['input_image'], kling_account)
        input_image = {'inputType': "URL", "name": "input", "url": input_image_url}
        inputs.append(input_image)
    if 'tail_image' in data:
        tail_image_url = upload_kling_image(data['tail_image'], kling_account)
        tail_image = {'inputType': "URL", "name": "tail_image", "url": tail_image_url}
        inputs.append(tail_image)


    req_data = {
            'arguments': arguments,
            'inputs': inputs,
            'type': data['type'],
            }

    # proxies = {
    #         'http': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
    #         'https': 'http://%s:%s@%s:%s' % (proxy_info[2], proxy_info[3], proxy_info[0], proxy_info[1]),
    #         }
    headers = {
            'user-agent': kling_account['user_agent'],
            'cookie': kling_account['cookie'],
            'accept': 'application/json, text/plain, */*',
            }
    resp = None
    for i in range(0, 3):
        resp = requests.post(post_url, json=req_data, headers=headers)
        if resp.status_code != 500:
            break
    print (resp.text)
    resp_json = resp.json()
    if 'status' in resp_json and int(resp_json['status']) != 200:
        return resp_json
    status_code = 0
    # Success
    task_id = 'kling_' + secrets.token_hex(6)
    kling_task_id = ''
    if 'data' in resp_json:
        if 'task' in resp_json['data']:
            kling_task_id = resp_json['data']['task']['id']
            resp_json['data']['task']['id'] = task_id
            status_code = resp_json['data']['task']['status']
            del resp_json['data']['task']['userId']
        if 'userPoints' in resp_json['data']:
            del resp_json['data']['userPoints']

    db.mysql.execute("INSERT INTO t_kling_log (token_mapping_id, kling_account_id, type, req_body, resp_body, status, task_id, kling_task_id, created_on, modified_on) VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",data['token_mapping_id'], kling_account['id'],  data['type'], json.dumps(req_data), json.dumps(resp_json), status_code, task_id, kling_task_id, int(time.time()), int(time.time()))
    return resp_json


def upload_runway_iamge(url, runway_account):
    file_name = get_filename_from_url(url)
    headers = {
            'user-agent': runway_account['user_agent'],
            'Authorization': 'Bearer ' + runway_account['access_token'],
            'accept': 'application/json, text/plain, */*',
            }
    uploads_req_url = 'https://api.runwayml.com/v1/uploads'
    json_data = {
        'filename': file_name,
        'numberOfParts': 1,
        'type': 'DATASET_PREVIEW',
    }
    uploads_resp = requests.post(uploads_req_url, headers=headers, json=json_data)
    uploads_resp_json = uploads_resp.json()
    put_resource_url = uploads_resp_json['uploadUrls'][0]
    image_response = requests.get(url)
    image_data = image_response.content
    put_headers = {
            'Accept': '*/*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Connection': 'keep-alive',
            'Content-Type': 'image/jpeg',
            'Origin': 'https://app.runwayml.com',
            'Referer': 'https://app.runwayml.com/',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'cross-site',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
            'sec-ch-ua': '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
            }
    put_resp = requests.put(put_resource_url, headers=put_headers, data=image_data)
    complete_req_url = 'https://api.runwayml.com/v1/uploads/' + uploads_resp_json['id'] + '/complete'
    complete_req_params = {'parts': [{'PartNumber': 1}]}
    complete_resp = requests.post(complete_req_url, headers=headers, json=complete_req_params)
    complete_resp_json = complete_resp.json()
    return complete_resp_json['url']






def upload_kling_image(url, kling_account):
    file_name = get_filename_from_url(url)
    headers = {
            'user-agent': kling_account['user_agent'],
            'cookie': kling_account['cookie'],
            'accept': 'application/json, text/plain, */*',
            }
    token_req_url = 'https://klingai.kuaishou.com/api/upload/issue/token?filename=' + file_name
    token_resp = requests.get(token_req_url, headers=headers)
    token_resp_json = token_resp.json()
    resume_req_url = 'https://upload.kuaishouzt.com/api/upload/resume'
    resume_req_params = {'upload_token': token_resp_json['data']['token']}
    resume_resp = requests.get(resume_req_url, headers=headers, params=resume_req_params)
    fragment_req_url = 'https://upload.kuaishouzt.com/api/upload/fragment'
    fragment_req_params = {'upload_token': token_resp_json['data']['token'], 'fragment_id': '0'}
    # img data
    image_response = requests.get(url)
    image_data = image_response.content
    fragment_resp = requests.post(fragment_req_url, headers=headers, params=fragment_req_params, data=image_data)
    # complete
    complete_req_url = 'https://upload.kuaishouzt.com/api/upload/complete'
    complete_req_params = {'fragment_count': '1', 'upload_token': token_resp_json['data']['token']}
    complete_resp = requests.post(complete_req_url, headers=headers, params=complete_req_params)
    # verify_token
    verify_token_req_url = 'https://klingai.kuaishou.com/api/upload/verify/token'
    verify_token_req_params = {'token': token_resp_json['data']['token']}
    verify_token_resp = requests.get(verify_token_req_url, headers=headers, params=verify_token_req_params)
    verify_token_resp_json = verify_token_resp.json()
    return verify_token_resp_json['data']['url']


def get_filename_from_url(url):
    # 解析 URL
    parsed_url = urlparse(url)
    # 获取路径部分
    path = parsed_url.path
    # 提取路径中的文件名并进行解码（处理百分号编码）
    filename = unquote(path.split('/')[-1])
    return filename


def check_image_resolution_from_url(url):
    response = requests.get(url)
    if response.status_code == 200:
        img = Image.open(BytesIO(response.content))
        width, height = img.size
        return (width, height) == (1280, 768)
    else:
        return False

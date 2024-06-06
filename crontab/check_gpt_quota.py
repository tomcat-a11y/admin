#!/usr/bin/env python
# -*- coding:utf-8 -*-

import os
import sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

sys.path.append(BASE_DIR)

import time
import yaml
# from libs import torndb
# import db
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
# try:
#     config = yaml.load(open(SETTINGS_FILE, 'r'),Loader=yaml.FullLoader)
# except yaml.YAMLError as e:
#     print ("Error in configuration file: %s" % e)
#     exit()

# db.mysql = torndb.Connection(**config['db']['gptmysql'])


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

def check_aigcbest_quota():
    cookies = {
        'session': 'MTcxNjk2NTM2M3xEWDhFQVFMX2dBQUJFQUVRQUFCeF80QUFCQVp6ZEhKcGJtY01CQUFDYVdRRGFXNTBCQVFBX2hOV0JuTjBjbWx1Wnd3S0FBaDFjMlZ5Ym1GdFpRWnpkSEpwYm1jTUNnQUlhbVZ5Y25sdGIyOEdjM1J5YVc1bkRBWUFCSEp2YkdVRGFXNTBCQUlBQWdaemRISnBibWNNQ0FBR2MzUmhkSFZ6QTJsdWRBUUNBQUk9fCn6fXbspeZXtV7pOt1d06Ar5v7uFdpJX7O30PyORpk5',
    }
    response = requests.get('https://aigcbest.top/api/user/self', cookies=cookies, timeout=30)
    resp_json = json.loads(response.text)
    if 'data' in resp_json:
        if 'quota' in resp_json['data']:
            quota = resp_json['data']['quota']
            quota = int(float(quota)/5000/100)
            print ('aigc quota:', quota)
            if quota > 100:
                return
            msg = '==== 余额不足 ====\n平台: %s\n余额: %s' % ('佩奇', quota)
            send_notify(msg)


def check_35_aigcbest_quota():
    cookies = {
        'session': 'MTcxNzQwNjE0MXxEWDhFQVFMX2dBQUJFQUVRQUFCeF80QUFCQVp6ZEhKcGJtY01DQUFHYzNSaGRIVnpBMmx1ZEFRQ0FBSUdjM1J5YVc1bkRBUUFBbWxrQTJsdWRBUUVBUDRCMWdaemRISnBibWNNQ2dBSWRYTmxjbTVoYldVR2MzUnlhVzVuREFvQUNHcGxjbko1Ylc5dkJuTjBjbWx1Wnd3R0FBUnliMnhsQTJsdWRBUUNBQUk9fO3o9XsvxHgQ4lSnrjtvuRjnGUQeQQleSxc9d1-cJ7n6',
    }
    response = requests.get('https://35.aigcbest.top/api/user/self', cookies=cookies, timeout=30)
    resp_json = json.loads(response.text)
    if 'data' in resp_json:
        if 'quota' in resp_json['data']:
            quota = resp_json['data']['quota']
            quota = int(float(quota)/5000/100)
            print ('35 aigc quota:', quota)
            if quota >= 100:
                return
            msg = '==== 余额不足 ====\n平台: %s\n余额: %s' % ('佩奇35分站', quota)
            send_notify(msg)


def check_gptapius_quota():
    cookies = {
        'session': 'MTcxNzY1NTU4OHxEWDhFQVFMX2dBQUJFQUVRQUFCeF80QUFCQVp6ZEhKcGJtY01CQUFDYVdRRGFXNTBCQVFBX2pxQUJuTjBjbWx1Wnd3S0FBaDFjMlZ5Ym1GdFpRWnpkSEpwYm1jTUNnQUlhbVZ5Y25sdGIyOEdjM1J5YVc1bkRBWUFCSEp2YkdVRGFXNTBCQUlBQWdaemRISnBibWNNQ0FBR2MzUmhkSFZ6QTJsdWRBUUNBQUk9fG0PJLYv9fCLyEzOAycLOVT5gsrLVEp4PuZwc3Wb7xO2',
    }
    response = requests.get('https://www.gptapi.us/api/user/self', cookies=cookies, timeout=30)
    resp_json = json.loads(response.text)
    if 'data' in resp_json:
        if 'quota' in resp_json['data']:
            quota = resp_json['data']['quota']
            quota = int(float(quota)/5000/100)
            print ('gptapi.us quota:', quota)
            if quota >= 100:
                return
            msg = '==== 余额不足 ====\n平台: %s\n余额: %s' % ('gptapi.us', quota)
            send_notify(msg)


def main():
    check_aigcbest_quota()
    check_35_aigcbest_quota()
    check_gptapius_quota()


if __name__ == '__main__':
    main()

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

SETTINGS_FILE = BASE_DIR + "/settings.yaml"

# MySQL数据库连接配置
try:
    config = yaml.load(open(SETTINGS_FILE, 'r'),Loader=yaml.FullLoader)
except yaml.YAMLError as e:
    print ("Error in configuration file: %s" % e)
    exit()

db.mysql = torndb.Connection(**config['db']['gptmysql'])

app = Celery('tasks', broker=config['celery_gpt']['broker'])


@app.task
def luma_task(data):
    print (data)

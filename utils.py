# /usr/bin/env python
# -*- coding:utf-8 -*-

# Copyright 2020

# @author: JerryMoo
import decimal
import inspect
import json
import logging
import os.path
import random
import string
import time
import yaml
import functools
import db

from logging.handlers import RotatingFileHandler
from functools import wraps
from log import get_logger
import requests


class YamlLoader(yaml.Loader):
    """Yaml loader

    Add some extra command to yaml.

    !include:
        see http://stackoverflow.com/questions/528281/how-can-i-include-an-yaml-file-inside-another
        include another yaml file into current yaml
    """

    def __init__(self, stream):
        self._root = os.path.split(stream.name)[0]
        super(YamlLoader, self).__init__(stream)

    def include(self, node):
        filename = os.path.join(self._root, self.construct_scalar(node))
        with open(filename, "r") as f:
            return yaml.load(f, YamlLoader)


YamlLoader.add_constructor("!include", YamlLoader.include)


class Loggers(object):
    """简单的logging wrapper"""

    def __init__(self):
        self.loggers = {}

    def use(self, log_name, log_path):
        if not log_name in self.loggers:
            logger = logging.getLogger(log_name)
            logger.setLevel(logging.INFO)
            if not logger.handlers:
                # fh = logging.FileHandler(log_path)
                fh = RotatingFileHandler(log_path, maxBytes=5 * 1024 * 1024, backupCount=2, delay=False)
                fh.setLevel(logging.INFO)
                formatter = logging.Formatter("[%(asctime)s] - %(message)s")
                fh.setFormatter(formatter)
                logger.addHandler(fh)
            self.loggers[log_name] = logger
        return self.loggers[log_name]


loggers = Loggers()


def pagination(total_count, page, limit=40):
    """分页器

    data: 分页数据,
    page: 指定页码,
    limit: 每页长度,
    """
    total_page = (total_count - 1) / limit + 1 if total_count > 0 else 0
    page = total_count / limit if page * limit > total_count else page - 1
    pre_page = page if page > 0 else None
    next_page = page + 2 if page * limit < total_count else None
    offset = page * limit
    result = {
        "total_page": total_page,
        "cur_page": page + 1,
        "pre_page": pre_page,
        "next_page": next_page,
        "offset": offset,
        "limit": limit,
    }
    return result


def randomString(length: int, number: bool = True, uppercase: bool = True, lowercase: bool = True) -> str:
    if type(length) != int:
        raise TypeError("length must be int")
    scope = ""
    if number:
        scope += string.digits
    if uppercase:
        scope += string.ascii_uppercase
    if lowercase:
        scope += string.ascii_lowercase
    if scope:
        return "".join(random.choice(scope) for _ in range(length))
    else:
        raise ValueError("number / uppercase / lowercase not all False")


def cache(timeout: int):
    """
    缓存装饰器
    :param timeout: 缓存到期时间
    :return:
    """

    def inner(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            key = (
                "func_"
                + func.__name__.upper()  # 函数名
                + (("_" + "_".join([str(arg) for arg in args])) if args else "")  # 参数
                + (("_" + "_".join(f"{str(k).upper()}_{str(v)}" for k, v in kwargs.items())) if kwargs else "")
            )  # 指定参数
            value = db.redis.get(key)
            if value:
                # print(f"use cache {key}")
                if isinstance(value, bytes):
                    value = value.decode("utf-8")
                return json.loads(value)
            res = func(*args, **kwargs)
            # print(f"no cache, set cache {key}")
            db.redis.setex(key, timeout, json.dumps(res, cls=DecimalEncoder))
            return res

        return wrapper

    return inner


class DecimalEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, decimal.Decimal):
            return float(o)
        return super(DecimalEncoder, self).default(o)


logger = get_logger(__name__)


class TimingDecorator:
    def __init__(self, func=None, logger_name=None):
        self.func = func
        self.logger_name = logger_name
        self.logger = None

    def __call__(self, *args, **kwargs):
        if self.logger is None:
            self.logger = get_logger(self.logger_name or inspect.getmodule(self.func).__name__)

        start_time = time.time()
        result = self.func(*args, **kwargs)
        end_time = time.time()

        # 检查函数返回值是否为None
        if result is None:
            result = "None"

        self.logger.info(f"Function {self.func.__name__} took {end_time - start_time:.4f} seconds to run.")
        return result


def timing_decorator(func=None, logger_name=None):
    if func is None:
        return functools.partial(TimingDecorator, logger_name=logger_name)
    else:
        return TimingDecorator(func, logger_name)


# pushfeishu server相关
def pushfeishaws(title, message):
    url = 'https://open.feishu.cn/open-apis/bot/hook/35d3307db9b543058c3e483992a2921c'
    params = {
        # 'title': title,
        'text': message
    }
    r = requests.post(url, json=params, verify=False, timeout=5)
    return r

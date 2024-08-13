#/usr/bin/env python
# -*- coding:utf-8 -*-

# Copyright 2020

# @author: JerryMoo

from typing import Optional

from pymongo.database import Database
from redis import Redis

from libs.torndb import Connection

mysql = None            # type: Optional[Connection]
mysql_test = None            # type: Optional[Connection]
redis:Redis = None            # type: Optional[Redis]
redis_4:Redis = None            # type: Optional[Redis]
redis_cluster = None
redis_cluster_ring = None
mongo = None            # type: Optional[Database]

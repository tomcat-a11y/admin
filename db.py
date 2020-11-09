#/usr/bin/env python
# -*- coding:utf-8 -*-

# Copyright 2020

# @author: JerryMoo

import ujson as json
from datetime import datetime
from redis import Redis

from libs.torndb import Connection

mysql = None            # type: Connection
redis = None            # type: Redis
redis_cluster = None
redis_cluster_ring = None

# -*- coding:utf-8 -*-
import db
import time

def query_summary(start_date, end_date):
    return db.mysql.query("SELECT * FROM t_summary where date >= %s and date <= %s order by date ASC", start_date, end_date)

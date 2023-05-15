# -*- coding:utf-8 -*-
import db
import time

def query_summary(start_date, end_date):
    return db.mysql.query("SELECT * FROM t_summary where date >= %s and date <= %s order by date ASC", start_date, end_date)

def query_month_summary(start_date, end_date):
    return db.mysql.query("SELECT date_, SUM(dynamic_ip) as dynamic_ip, SUM(dynamic_traffic) as dynamic_traffic, SUM(static_data_center_traffic) as static_data_center_traffic, SUM(static_private_data_center_ip) as static_private_data_center_ip, SUM(static_private_residential_ip) as static_private_residential_ip, SUM(static_traffic) as static_traffic FROM t_summary WHERE date_ >= %s and date_ <= %s GROUP BY date_ ORDER BY date_ ASC", start_date, end_date)

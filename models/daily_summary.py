# -*- coding:utf-8 -*-
import pandas as pd

import db
import time
import datetime
import pytz
from dateutil.relativedelta import relativedelta

def query_summary(start_date, end_date):
    return db.mysql.query("SELECT *,wechat_pay as wechat_exchange FROM t_summary where date >= %s and date <= %s order by date ASC", start_date, end_date)

def query_month_summary(start_date, end_date):
    return db.mysql.query("SELECT date_, SUM(dynamic_ip) as dynamic_ip, SUM(dynamic_traffic) as dynamic_traffic,sum(wechat_pay) as wechat_exchange,"
                          " SUM(static_data_center_traffic) as static_data_center_traffic, SUM(static_private_data_center_ip)"
                          " as static_private_data_center_ip, SUM(static_private_residential_ip) as static_private_residential_ip, SUM(static_traffic)"
                          " as static_traffic, SUM(alipay_exchange) as alipay_exchange, SUM(stripe_exchange) as stripe_exchange,sum(epay_exchange) as epay_exchange , SUM(exchange)"
                          "as exchange ,sum(oracle_data_center_count) as oracle_data_center_count,sum(oracle_data_center_traffic) as oracle_data_center_traffic,"
                          "sum(static_data_center_count) as static_data_center_count,sum(luna_dynamic_traffic_amount) as luna_dynamic_traffic_amount,sum(iproyal_amount) as iproyal_amount FROM t_summary"
                          " WHERE date_ >= %s and date_ <= %s GROUP BY date_ ORDER BY date_ ASC", start_date, end_date)



def query_summary_gpt(start_date, end_date,date_format_type = "d",is_inner=False):
    if date_format_type == 'd':
        date_format = "%%Y-%%m-%%d"
    elif date_format_type == 'm':
        date_format = "%%Y-%%m"
        start_date = start_date+'-01'
        end_date = end_date+'-01'
        date = pd.to_datetime(end_date)
        last_day_of_month = date + pd.offsets.MonthEnd(1)

        # 将时间设置为 23:59:59
        last_day_of_month = last_day_of_month.replace(hour=23, minute=59, second=59)
        end_date = last_day_of_month

    sql = f"""
    select date_format(FROM_UNIXTIME(created_on+8*3600),'{date_format}') d,model 
    ,round(sum(total_cost),6) as cost from gpt.t_log  where created_on between  
    UNIX_TIMESTAMP('{start_date}')-8*60*60  and UNIX_TIMESTAMP('{end_date}')-8*60*60 and model >'' 
    and total_cost>0 and token_mapping_id {"not" if not is_inner else ""} in (select id from gpt.t_token_mapping where uid in (select uid from proxy.t_users where email like '%%@adswave%%' ))   group by  d,model 
    """
    record = db.mysql.query(sql)

    record2 = db.mysql_test.query(sql) if is_inner else []
    df = pd.DataFrame(record)
    df2 = pd.DataFrame(record2)
    df = pd.concat([df,df2]).groupby(['d','model']).sum().reset_index()


    top_10_model_list = df.groupby("model").sum("cost").sort_values("cost", ascending=False).head(10).index.to_list()
    df['model'] = df['model'].apply(lambda x: x if x in top_10_model_list else 'other')


    df_pi = df.pivot_table(index='d', columns=['model']).fillna(0)
    df_pi = df_pi.applymap(lambda x: round(x, 6))
    df_pi.columns = [i[1] for i in df_pi.columns]
    record = df_pi.to_dict("list")
    labels = df_pi.index.tolist()
    return {"labels": labels, "data": record}




def query_month_contrast(months):
    SHANGHAI_TZ = pytz.timezone("Asia/Shanghai")
    today = (datetime.datetime.now(SHANGHAI_TZ)).date()
    months_dict = {}
    for i in range(months):
        key = (today + relativedelta(months=-i)).strftime('%Y-%m')
        months_dict[key] = {}
    for key, val in months_dict.items():
        summary = db.mysql.query("SELECT date, total_used_ptc FROM t_summary WHERE  date_ = %s ORDER BY date ASC", key)
        for item in summary:
            day_ = int(item['date'].split('-')[-1])
            months_dict[key][day_] = item['total_used_ptc']

    return months_dict

def query_month_exchange(months):
    SHANGHAI_TZ = pytz.timezone("Asia/Shanghai")
    today = (datetime.datetime.now(SHANGHAI_TZ)).date()
    months_dict = {}
    for i in range(months):
        key = (today + relativedelta(months=-i)).strftime('%Y-%m')
        months_dict[key] = {}
    for key, val in months_dict.items():
        summary = db.mysql.query("SELECT date, exchange,user_balance FROM t_summary WHERE  date_ = %s ORDER BY date ASC", key)
        for item in summary:
            day_ = int(item['date'].split('-')[-1])
            months_dict[key][day_] = {"exchange":item['exchange'],"user_balance":item['user_balance']}

    return months_dict

def query_month_usage(months, payway):
    SHANGHAI_TZ = pytz.timezone("Asia/Shanghai")
    today = (datetime.datetime.now(SHANGHAI_TZ)).date()
    months_dict = {}
    for i in range(months):
        key = (today + relativedelta(months=-i)).strftime('%Y-%m')
        months_dict[key] = {}
    for key, val in months_dict.items():
        summary = db.mysql.query("SELECT date, buy_1g_dynamic_traffic_usage, buy_1g_static_traffic_usage, buy_1g_static_data_center_traffic_usage  FROM t_summary WHERE  date_ = %s ORDER BY date ASC", key)
        for item in summary:
            day_ = int(item['date'].split('-')[-1])
            if payway == 'buy_1g_dynamic_traffic':
                months_dict[key][day_] = item['buy_1g_dynamic_traffic_usage']
            elif payway == 'buy_1g_static_traffic':
                months_dict[key][day_] = item['buy_1g_static_traffic_usage']
            elif payway == 'buy_1g_static_data_center_traffic':
                months_dict[key][day_] = item['buy_1g_static_data_center_traffic_usage']

    return months_dict

def query_month_static(months, type_):
    SHANGHAI_TZ = pytz.timezone("Asia/Shanghai")
    today = (datetime.datetime.now(SHANGHAI_TZ)).date()
    months_dict = {}
    for i in range(months):
        key = (today + relativedelta(months=-i)).strftime('%Y-%m')
        months_dict[key] = {}
    for key, val in months_dict.items():
        summary = db.mysql.query("SELECT date,static_residential_count,static_residential_day,static_data_center_count, static_data_center_day  FROM t_summary WHERE  date_ = %s ORDER BY date ASC", key)
        for item in summary:
            day_ = int(item['date'].split('-')[-1])
            if type_ == 'static_residential':
                months_dict[key][day_] = item['static_residential_day']
            elif type_ == 'static_data_center':
                months_dict[key][day_] = item['static_data_center_day']
    return months_dict


def query_day_summary(days):
    return db.mysql.query("SELECT * FROM t_summary order by date desc LIMIT %s", days)

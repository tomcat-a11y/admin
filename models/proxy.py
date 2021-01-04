import pytz
from datetime import datetime, date
from dateutil.relativedelta import relativedelta

import db


def get_user_token_by_username_and_password(username:str, password:str) -> dict:
    return db.mysql.get("SELECT t_user_tokens.created_on, pi_id, ip_addr, pm_id,  "
                        "t_user_tokens.username, t_user_tokens.passwd, network, online, status, health, "
                        "t_geo_country.name as country_name, t_geo_country.code as country_code,"
                        "t_geo_state.name as state_name, t_geo_state.code as state_code,"
                        "t_geo_city.name as city_name  FROM t_user_tokens "
                        "LEFT JOIN t_proxy_ips ON t_user_tokens.pi_id = t_proxy_ips.id "
                        "LEFT JOIN t_ips ON t_proxy_ips.ip_id = t_ips.id "
                        "LEFT JOIN t_geo_country ON t_proxy_ips.country_id = t_geo_country.id "
                        "LEFT JOIN t_geo_state ON t_proxy_ips.state_id = t_geo_state.id "
                        "LEFT JOIN t_geo_city ON t_proxy_ips.city_id = t_geo_city.id "
                        "WHERE t_user_tokens.username = %s AND passwd = %s AND t_proxy_ips.deleted_on = 0 "
                        "AND t_user_tokens.deleted_on = 0", username, password)


def get_all_machines() -> list:
    return db.mysql.query("SELECT t_proxy_machines.id, t_ips.ip_addr, is_linux, forward_port_start, forward_port_end, "
                          "t_proxy_suppliers.name as suppliers, only_http, self_check  FROM t_proxy_machines "
                          "LEFT JOIN t_proxy_suppliers ON t_proxy_machines.ps_id = t_proxy_suppliers.id "
                          "LEFT JOIN t_ips ON t_proxy_machines.ip_id = t_ips.id "
                          "WHERE t_proxy_machines.deleted_on = 0")


def get_all_user_tokens() -> list:
    return db.mysql.query("SELECT t_proxy_ips.id, email, t_user_tokens.created_on, t_user_tokens.modified_on, "
                          "t_user_tokens.username, t_user_tokens.passwd, url, t_proxy_ips.forward_port, "
                          "network, INET_NTOA(ip_addr) as ip_addr, pm_id, expired, online, status, health, refund, pm_id, "
                          "t_proxy_ips.created_on as proxy_created_on, t_proxy_ips.modified_on as proxy_modified_on, "
                          "t_geo_country.name as country_name, t_geo_country.code as country_code,"
                          "t_geo_state.name as state_name, t_geo_state.code as state_code,"
                          "t_geo_city.name as city_name  FROM t_user_tokens "
                          "LEFT JOIN t_proxy_ips ON t_proxy_ips.id = t_user_tokens.pi_id "
                          "LEFT JOIN t_ips ON t_ips.id = t_proxy_ips.ip_id "
                          "LEFT JOIN t_geo_country ON t_proxy_ips.country_id = t_geo_country.id "
                          "LEFT JOIN t_geo_state ON t_proxy_ips.state_id = t_geo_state.id "
                          "LEFT JOIN t_geo_city ON t_proxy_ips.city_id = t_geo_city.id "
                          "LEFT JOIN t_users ON t_users.uid = t_user_tokens.uid "
                          "WHERE t_proxy_ips.deleted_on = 0 ORDER BY t_user_tokens.created_on DESC")



def get_24h_summary(time_zone_offset:int=0) -> dict:
    hour, now = 24, datetime.now(pytz.timezone('Etc/GMT+0')) - relativedelta(minutes=time_zone_offset)
    before_24h_dict = {(now + relativedelta(hours=-i)).strftime('%Y-%m-%d %H'): 0 for i in range(hour + 1)}
    group = db.mysql.query("SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H') AS date_h, COUNT(*) AS num FROM t_user_tokens "
                           "WHERE deleted_on = 0 AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H') >= CAST(%s as datetime)"
                           "GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d %%H');", time_zone_offset * 60, time_zone_offset * 60, (now + relativedelta(hours=-hour-1)).strftime('%Y-%m-%d %H:%M:%S'), time_zone_offset * 60)
    for g in group:
        before_24h_dict[g['date_h']] = g['num']
    return before_24h_dict


def get_30day_summary(time_zone_offset:int=0) -> dict:
    day, today = 30,  (datetime.now(pytz.timezone('Etc/GMT+0')) - relativedelta(minutes=time_zone_offset)).date()   #date.today()
    before_30day_dict = {date.isoformat(today + relativedelta(days=-i)): 0 for i in range(day + 1)}
    group = db.mysql.query("SELECT FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') AS date, COUNT(*) AS num FROM t_user_tokens "
                           "WHERE deleted_on = 0 AND FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d') >= DATE(%s) "
                           "GROUP BY FROM_UNIXTIME(created_on - %s,'%%Y-%%m-%%d');", time_zone_offset * 60, time_zone_offset * 60, date.isoformat(today + relativedelta(days=-day-1)), time_zone_offset * 60)
    for g in group:
        before_30day_dict[g['date']] = g['num']
    return before_30day_dict

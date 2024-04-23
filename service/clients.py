from datetime import timedelta

import pandas as pd

import constants
import db
import utils
from models.ip_order import set_ip_order, set_user_traffic_proxy_expired, get_days_retention_rate_by_charge, \
    get_months_retention_rate_by_charge
from protocols import WebBaseHandler
from models.clients import *

log = loggers.use("mysql", os.path.join(BASE_DIR, "log/ip_order.log"))

class GptUseHandler(WebBaseHandler):
    def get(self,_url:str=''):
        tz = pytz
        tz = tz.timezone('Asia/Shanghai')
        now_time =datetime.now(tz)
        last_now_time = now_time - timedelta(hours=1)
        _now_h = now_time.strftime("%Y%m%d%H")
        _last_h = last_now_time.strftime("%Y%m%d%H")
        _d = now_time.strftime("%Y%m%d")

        name_list = db.mysql.query("select name from gpt.t_models")
        day_key = "MODEL_CALL_COUNT_{date}_{name}"
        hour_key = "MODEL_CALL_COUNT_{hour}_{name}"
        p = db.redis_4.pipeline()
        keys = []
        for _ in name_list:
            name = _.get("name")
            keys.append(name)
            d = day_key.format(date=_d, name=name)
            p.get(d)
            d += "_SUC"
            p.get(d)
        values = p.execute()
        values = [int(i.decode()) if i else 0 for i in values]
        all = values[::2]
        all_suc = values[1::2]

        df = pd.DataFrame([{'key':key,'times':times,"suc":suc} for key,times,suc in zip(keys,all, all_suc)]).set_index(['key'])
        print(df)

        for _ in name_list:
            name = _.get("name")
            h = hour_key.format(hour=_now_h, name=name)
            lh = hour_key.format(hour=_last_h, name=name)
            print(h)
            p.get(h)
            p.get(lh)
            h += "_SUC"
            lh += "_SUC"
            p.get(h)
            p.get(lh)
        values = p.execute()
        print(values)
        values = [int(i.decode()) if i else 0 for i in values]
        h = values[::4]
        lh = values[1::4]
        h_suc = values[2::4]
        lh_suc = values[3::4]
        h = [i+i1 for i,i1 in zip(h,lh)]
        h_suc = [i+i1 for i,i1 in zip(h_suc,lh_suc)]
        df2 = pd.DataFrame([{'key':key,'times_h':times,"suc_h":suc} for key,times,suc in zip(keys,h, h_suc)]).set_index(['key'])
        df3 = df.join(df2)
        values = df3.sort_values("times", ascending=False).reset_index().to_dict("records")


        self.return_success({"values":values})




class ClientsApiHandler(WebBaseHandler):
    def get(self, _url:str):
        aid = self.check_header()
        if aid:
            if _url.lower() == "list":
                uid = self.get_argument("uid", "")
                ip = self.get_argument("ip", "")
                uid = int(uid) if uid.isdigit() else uid
                email = self.get_argument('email', None)
                sort = self.get_argument("sort", "").lower()
                try:
                    after_ts = int(self.get_argument("after", None))
                except:
                    after_ts = None
                try:
                    before_ts = int(self.get_argument("before", None))
                except:
                    before_ts = None
                try:
                    offset = int(self.get_argument('offset', '0')) 
                except:
                    offset = 1
                try:
                    limit = int(self.get_argument('limit', 20))
                except:
                    limit = 20
                is_gpt = self.get_argument('is_gpt', '')
                res = get_users_list(uid, email, sort, after_ts, before_ts, offset, limit,ip=ip,is_gpt=is_gpt)
                res_uids = [u['uid'] for u in res['result']]
                user_currency_sum = {
                    currency['uid']: {
                        'currency_sum': int(currency['currency_sum']),
                        'value_sum': int(currency['value_sum'])
                    }  for currency in get_user_currency_sum_by_uid(res_uids)} if res_uids else {}
                self.return_success({'total': res['total'], 'clients': res['result'], 'currency': user_currency_sum})
            elif _url.lower() == "all":
                user_currency_sum = {
                    currency['uid']: {
                        'currency_sum': currency['currency_sum'],
                        'value_sum': currency['value_sum']
                    } for currency in get_user_currency_sum()}
                user_last_login_time = { i['uid']: i['last_time'] for i in get_user_last_type_time("login")}
                def handle_client_data(x):
                    currency = user_currency_sum.get(x['uid'], {})
                    x['currency_sum'] = int(currency.get('currency_sum', 0))
                    x['value_sum'] = int(currency.get('value_sum', 0))
                    x['last_login_time'] = user_last_login_time.get(x['uid'], 0)
                    return x
                try:
                    after_ts = int(self.get_argument("after", None))
                except:
                    after_ts = None
                try:
                    before_ts = int(self.get_argument("before", None))
                except:
                    before_ts = None
                sort = self.get_argument("sort", "").lower()
                users_list = [handle_client_data(i) for i in get_all_users(sort, after_ts, before_ts)]
                self.return_success({'clients': users_list})
            elif _url.lower() == "uid":
                uid = self.get_argument("uid", "")
                if not uid.isdigit():
                    self.return_error(constants.ERR_NO_USER)
                    return
                u = get_user_by_uid(int(uid))
                if not u:
                    self.return_error(constants.ERR_NO_USER)
                    return
                currency = get_user_currency_sum_by_uid(uid)
                self.return_success({'clients': [{**i, **{
                    'currency_sum': int((currency or {}).get('currency_sum', 0)),
                    'value_sum': int((currency or {}).get('value_sum', 0))}
                                                  } for i in u]})
            elif _url.lower() == "account":
                self.return_success({'account': get_user_account(),
                                     '24h_account': get_24h_register_account(),
                                     '7d_account': get_7d_register_account(),
                                     '30d_account': get_30d_register_account(),})
            else:
                self.write_error(404)

    def post(self, _url:str):
        aid = self.check_header()
        if aid:
            if _url.lower() == "charge":        # 充值
                try:
                    uid = int(self.get_argument("uid", None))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":uid")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":uid")
                    return
                try:
                    value = int(float(self.get_argument("value", None)))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":value")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":value")
                    return
                pay_order = self.get_argument("pay_order",'')
                if pay_order:
                    order_id = set_ip_order(
                        uid=uid, type="+" if value >= 0 else "-", currency_type="IP", currency=0, receive_currency=0,
                        payway="",
                        pay_order=pay_order, value=abs(value), extra_value=0, status=1, checksum=True, valid=True,
                        is_inner=True,feishu2=self.feishu2
                    )

                else:
                    order_id = set_ip_order(
                        uid=uid, type="+" if value >= 0 else "-", currency_type="IP", currency=0, receive_currency=0, payway="charge_by_ip",
                        pay_order="", value=0, extra_value=abs(value), status=1, checksum=True, valid=True, is_inner=True
                    )
                if value >= 0:
                    set_user_traffic_proxy_expired(uid, expired=False)
                if order_id == 0:
                    err = constants.ERR_CHARGE_ERROR
                    self.return_error(err)
                else:
                    self.return_success({'order_id': order_id})
            elif _url.lower() == "set_super_sell":      # 改变超卖
                uids = self.get_arguments("uid")
                try:
                    super_sell = int(self.get_argument("super_sell", None))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":super_sell")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":super_sell")
                    return
                if uids:
                    try:
                        effect = set_super_sell(uids, super_sell)
                        if effect < 0:
                            err = constants.ERR_INTERNAL_ERROR
                            self.return_error(err)
                        else:
                            self.return_success({'effect': effect})
                    except ValueError:
                        err = constants.ERR_ARGUMENT_TYPE
                        self.return_error(err, ": uid")
                else:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ": uid")
            elif _url.lower() == "set_free_911":      # 改变免费911
                uids = self.get_arguments("uid")
                try:
                    free_911 = int(self.get_argument("free_911", None))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":free_911")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":free_911")
                    return
                if uids:
                    try:
                        effect = set_free_911(uids, free_911)
                        if effect < 0:
                            err = constants.ERR_INTERNAL_ERROR
                            self.return_error(err)
                        else:
                            self.return_success({'effect': effect})
                    except ValueError:
                        err = constants.ERR_ARGUMENT_TYPE
                        self.return_error(err, ": uid")
                else:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ": uid")
            elif _url.lower() == "set_use_api":
                try:
                    uid = int(self.get_argument("uid", None))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":uid")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":uid")
                    return
                apply_use_api, use_api = self.get_argument("apply_use_api", '0'), self.get_argument("use_api", '0')
                apply_use_api = 1 if apply_use_api == '1' or apply_use_api.lower() == "true" else 0
                use_api = 1 if use_api == '1' or use_api.lower() == "true" else 0
                if change_user_use_api(uid, apply_use_api, use_api):
                    self.return_success()
                else:
                    err = constants.ERR_INTERNAL_ERROR
                    self.return_error(err)
            elif _url == "use_win_vm":
                try:
                    uid = int(self.get_argument("uid", None))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":uid")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":uid")
                    return
                try:
                    value = int(self.get_argument("value", None))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":value")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":value")
                    return
                if change_user_apply_vm(uid, value):
                    self.return_success()
                    return
                self.return_error(constants.ERR_INTERNAL_ERROR)
            elif _url == "apply_paypal":
                try:
                    uid = int(self.get_argument("uid", None))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":uid")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":uid")
                    return
                try:
                    value = int(self.get_argument("value", None))
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ":value")
                    return
                except TypeError:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err, ":value")
                    return
                if change_user_apply_paypal(uid, value):
                    self.return_success()
                    return
                self.return_error(constants.ERR_INTERNAL_ERROR)
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)

    def delete(self, _url:str):
        aid = self.check_header()
        if aid:
            if _url == "delete_clients":
                uids = self.get_arguments("uid")
                try:
                    effect = delete_users(uids)
                    if effect < 0:
                        err = constants.ERR_INTERNAL_ERROR
                        self.return_error(err)
                    else:
                        self.return_success({'effect': effect})
                except ValueError:
                    err = constants.ERR_ARGUMENT_TYPE
                    self.return_error(err, ": uid")
            else:
                self.send_error(404)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)


class ClientsLoginRetentionRateApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if _url == "day":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            num = self.get_argument("num", '5')
            if not num.isdigit() or int(num) < 1:
                self.return_error(constants.ERR_ARGUMENT_TYPE, "num")
                return
            self.return_success(get_day_retention_rate_by_login(day=int(num), time_zone_offset=time_zone_offset))
        elif _url == "month":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            num = self.get_argument("num", '5')
            if not num.isdigit() or int(num) < 1:
                self.return_error(constants.ERR_ARGUMENT_TYPE, "num")
                return
            self.return_success(get_month_retention_rate_by_login(month=int(num), time_zone_offset=time_zone_offset))
        else:
            self.send_error(404)


class ClientsSourceApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if _url == "subid_collect":
            self.return_success({'collect': get_client_subid_collect()})
        elif _url == "ref_collect":
            self.return_success({'collect': get_client_ref_collect()})
        else:
            self.send_error(404)


class BlacklistApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
        if _url == "email":
            self.return_success({'emails': get_email_blacklists()})
        elif _url == "email_detail":
            try:
                _id = int(self.get_argument("id", None))
            except ValueError:
                self.return_error(constants.ERR_ARGUMENT_TYPE, ":id")
                return
            except TypeError:
                self.return_error(constants.ERR_ARGUMENT_MISSING, ":id")
                return
            blacklist = get_email_blacklist_by_id(_id)
            if blacklist:
                self.return_success(blacklist)
            else:
                self.return_error(constants.ERR_BLACKLIST_NOT_HAVING)
        else:
            self.send_error(404)

    def delete(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if _url == "email":
            try:
                id = int(self.get_argument("id", None))
            except ValueError:
                self.return_error(constants.ERR_ARGUMENT_TYPE, ":id")
                return
            except TypeError:
                self.return_error(constants.ERR_ARGUMENT_MISSING, ":id")
                return
            if del_email_blacklist(id):
                self.return_success()
            else:
                self.return_error(constants.ERR_BLACKLIST_HAVING)
        else:
            self.send_error(404)

    def post(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if _url == "email":
            email = self.get_argument("email", None)
            if not email:
                self.return_error(constants.ERR_ARGUMENT_MISSING, ": email")
                return
            if get_email_blacklist_by_email(email):
                self.return_error(constants.ERR_BLACKLIST_HAVING)
                return
            eb_id = add_email_blacklist(email)
            if eb_id:
                self.return_success({'id': eb_id})
            else:
                self.return_error(constants.ERR_BLACKLIST_HAVING)
        else:
            self.send_error(404)

    def put(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if _url == "email_note":
            try:
                id = int(self.get_argument("id", None))
            except ValueError:
                self.return_error(constants.ERR_ARGUMENT_TYPE, ":id")
                return
            except TypeError:
                self.return_error(constants.ERR_ARGUMENT_MISSING, ":id")
                return
            note, en_note = self.get_argument('note', ""), self.get_argument('en_note', "")
            if change_email_blacklist_note(id, note, en_note):
                self.return_success()
            else:
                self.return_error(constants.ERR_BLACKLIST_NOT_HAVING)
        else:
            self.send_error(404)


class AnnouncementApiHandler(WebBaseHandler):
    def get(self, announcement_id=None):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if not announcement_id:
            announcements = list_announcements()
            self.return_success({'announcements': announcements })
            return
        elif announcement_id.isdigit():
            announcement = get_announcement(int(announcement_id))
            if announcement:
                self.return_success(announcement)
            else:
                self.return_success({})
            return
        else:
            self.send_error(404)

    def post(self, announcement_id=None):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        title, en_title = self.get_argument('title', ""), self.get_argument('en_title', "")
        content, en_content = self.get_argument('content', ""), self.get_argument('en_content', "")
        chose_platform = self.get_argument("selected_value")
        try:
            expired_ts = int(self.get_argument('expired_ts', ""))
        except:
            expired_ts = 0
        try:
            modified_ts = int(self.get_argument('modified_ts', ""))
        except:
            modified_ts = 0
        if not announcement_id:
            if add_announcement(aid, title, en_title, content, en_content, expired_ts, modified_ts,chose_platform):
                db.redis.delete('func_GET_ANNOUNCEMENT')
                self.return_success()
            else:
                self.return_error(constants.ERR_INTERNAL_ERROR)
        elif announcement_id.isdigit():
            if update_announcement(announcement_id, title, en_title, content, en_content, expired_ts, modified_ts):
                db.redis.delete('func_GET_ANNOUNCEMENT')
                self.return_success()
            else:
                self.return_error(constants.ERR_INTERNAL_ERROR)
        else:
            self.send_error(404)

    def put(self, announcement_id=None):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if announcement_id.isdigit():
            status = self.get_argument('status', None)
            if status is None or status not in ('0', '1'):
                self.return_error(constants.ERR_ARGUMENT_MISSING)
                return
            if change_announcement_status(int(announcement_id), status):
                db.redis.delete('func_GET_ANNOUNCEMENT')
                self.return_success()
            else:
                self.return_error(constants.ERR_INTERNAL_ERROR)
        else:
            self.send_error(404)

    def delete(self, announcement_id=None):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if announcement_id.isdigit():
            if delete_announcement(int(announcement_id)):
                db.redis.delete('func_GET_ANNOUNCEMENT')
                self.return_success()
            else:
                self.return_error(constants.ERR_INTERNAL_ERROR)
        else:
            self.send_error(404)


class InternalInvitationCodeApiHandler(WebBaseHandler):
    def get(self):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        results = get_internal_invitation_code()
        self.return_success({'results': results})

    def post(self):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        url = self.get_argument("url", "")
        remark = self.get_argument('remark', "")
        code = utils.randomString(5, uppercase=False)
        if add_internal_invitation_code(code, url, remark):
            self.return_success()
        else:
            self.return_error(constants.ERR_INTERNAL_ERROR)

    def put(self):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        try:
            id = int(self.get_argument('id'))
        except:
            self.return_error(constants.ERR_ERROR_INVITATION_CODE)
            return
        url = self.get_argument("url", "")
        remark = self.get_argument('remark', "")
        if change_internal_invitation_code(id, url, remark):
            self.return_success()
        else:
            self.return_error(constants.ERR_ERROR_INVITATION_CODE)


class InvitationCodeSummaryApiHandler(WebBaseHandler):
    def get(self, _url):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        try:
            time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
        except:
            time_zone_offset = 0
        days = self.get_argument('days', "")
        days = int(days) if days.isdigit() else 7
        if _url == "a_code_days":
            data = get_invitation_codes_days_summary(days, time_zone_offset)
            self.return_success({'data': data})
        elif _url == "codes_days":
            code_id = self.get_argument('id')
            if not code_id.isdigit():
                self.return_error(constants.ERR_ARGUMENT_MISSING)
                return
            data = get_internal_invitation_code_days_summary(int(code_id), days, time_zone_offset)
            self.return_success({'data': data})
        else:
            self.return_error(constants.ERR_ERROR_INVITATION_CODE)


class ChargeRetentionRateSummaryApiHandler(WebBaseHandler):
    def get(self, _url:str):
        aid = self.check_header()
        if not aid:
            self.return_error(constants.ERR_TOKEN_ERROR)
            return
        if _url == "days":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            days = self.get_argument('days', "")
            days = int(days) if days.isdigit() else 7
            self.return_success(get_days_retention_rate_by_charge(days=days, time_zone_offset=time_zone_offset))
        elif _url == "months":
            try:
                time_zone_offset = int(self.get_argument("time_zone_offset", '0'))
            except:
                time_zone_offset = 0
            months = self.get_argument('months', "")
            months = int(months) if months.isdigit() else 6
            self.return_success(get_months_retention_rate_by_charge(months=months, time_zone_offset=time_zone_offset))
        else:
            self.return_error(constants.ERR_ERROR_INVITATION_CODE)
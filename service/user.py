import hashlib
import json

import uuid
import constants
import db
from models.user import *
from protocols import WebBaseHandler
from utils import randomString


class LoginPageHandler(WebBaseHandler):
    def get(self):
        self.render("user/base2.html", page="user/login2.html", title="登录", data={})


class InitMenuHandler(WebBaseHandler):
    def get(self):
        """
        初始化菜单
        """
        aid = self.check_header()
        if aid:
            role = db.mysql.get("select role from t_admins where aid = %s", aid.decode())
            if not role:
                err = constants.ERR_NO_USER
                self.return_error(err)
                return
            role = role["role"]
            m = db.redis.get("admin_menus_%s" % role)
            if m:
                self.return_success({'menus': json.loads(m)})
                return
            query = "select * from t_menus where id in (select menu_id from t_admin_menus where role_id=%s and is_delete=0) order by sort_id asc"
            records = db.mysql.query(query, role)
            level_2 = [dict(i) for i in records if i["level"] == 2]
            level_2_keys =set([i.get("p_id") for i in level_2])
            values = {i:[] for i in level_2_keys}
            menus = []
            for i in records:
                tmp = dict(i)
                if i["level"] == 1:
                    menus.append(tmp)
                    if tmp["id"] in level_2_keys:
                        tmp["children"] = values[tmp["id"]]
                    else:
                        tmp["children"] = []
                if i["level"] == 2:
                    values[tmp["p_id"]].append(tmp)
            db.redis.setex("admin_menus_%s" % role, 60 * 60 * 24, json.dumps(menus))
            self.return_success({'menus': menus})
            return
        else:
            err = constants.ERR_NO_USER
            self.return_error(err)


class RegisterPageHandler(WebBaseHandler):
    def post(self):
        email = self.get_argument("email","")
        if email == "":
            self.write_error(404)
        a = get_admin_by_email(email)
        if a and a['password'] == "":
            self.render("user/base2.html", page="user/register2.html", title="账号初始化", data={'email': email})
        else:
            self.write_error(404)


class LoginApiHandler(WebBaseHandler):
    def get(self):
        """
        获取登录需要的salt和create_on或者invite_code
        """
        email = self.get_argument("email", "")
        aid = self.check_header()
        if email:
            a = get_admin_by_email(email)
            if a:
                self.return_success({'created_on': a['created_on'], 'salt': a['salt']})
            else:
                err = constants.ERR_NO_USER
                self.return_error(err)
        elif aid:
            a = get_admin_by_aid(aid)
            if a:
                self.return_success({'created_on': a['created_on'], 'salt': a['salt']})
            else:
                err = constants.ERR_NO_USER
                self.return_error(err)
        else:
            err = constants.ERR_ARGUMENT_MISSING
            self.return_error(err, ": email")

    def post(self):
        """
        登录
        """
        ts, password = self.get_argument("ts", None), self.get_argument("password", None)
        if ts is None:
            err = constants.ERR_ARGUMENT_MISSING
            self.return_error(err, ": ts")
            return
        email = self.get_argument("email", "")
        a = get_admin_by_email(email)
        if password == "":
            err = constants.ERR_ARGUMENT_MISSING
            self.return_error(err, ": password")
            return
        if a['password']:
            if password == "":
                err = constants.ERR_ARGUMENT_MISSING
                self.return_error(err, ": password")
                return
            pwd = hashlib.md5((hashlib.md5(ts.encode("utf-8")).hexdigest() + a['password']).encode('utf-8')).hexdigest()
            if pwd == password:
                token = str(uuid.uuid4()).replace("-", "")
                self.redis.setex(token, 86400, a['aid'])    # 保存token，保存登录状态,设置token过期时间
                self.return_success({'token': token, 'user_name': a['name'], 'email': a['email']})
            else:
                err = constants.ERR_PWD_ERROR
                self.return_error(err)
        else:
            password_md5 = hashlib.md5(constants.ADMIN_INIT_PWD.encode("utf-8")).hexdigest()
            salt_md5 = hashlib.md5(a['salt'].encode("utf-8")).hexdigest()
            created_on_md5 = hashlib.md5(str(a['created_on']).encode("utf-8")).hexdigest()
            p = hashlib.md5((password_md5 + salt_md5).encode("utf-8")).hexdigest()
            pw = hashlib.md5((p + created_on_md5).encode("utf-8")).hexdigest()
            pwd = hashlib.md5((hashlib.md5(ts.encode("utf-8")).hexdigest() + pw).encode('utf-8')).hexdigest()
            if pwd == password:
                err = constants.ERR_USER_NO_INIT
                self.return_error(err)
            else:
                err = constants.ERR_PWD_ERROR
                self.return_error(err)

    def put(self):
        """
        更新状态
        """

    def delete(self):
        """
        退出登录
        """
        aid = self.check_header()
        if aid:
            headers = self.request.headers
            login_token = headers.get("Token", None)
            try:
                self.redis.delete(login_token)
                self.return_success()
            except:
                log.error(traceback.format_exc())
                err = constants.ERR_LOGOUT_ERROR
                self.return_error(err)
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)


class UserStatusHandler(WebBaseHandler):

    def put(self):
        """
        更新状态
        """
        uid = self.get_argument('uid', "")
        if uid:
            change_user_status(uid)
            self.return_success()
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)


class UserApiHandler(WebBaseHandler):
    def get(self):
        """
        通过 email 或者 invite_code 用户查询
        """
        email = self.get_argument('email', "")
        if email:
            if get_admin_by_email(email):
                self.return_success({'have': True})
            else:
                self.return_success({'have': False})
        else:
            err = constants.ERR_ARGUMENT_MISSING
            self.return_error(err)

    def post(self):
        """
        用户注册
        """
        user_name, email = self.get_argument("user_name", None), self.get_argument("email", None)
        password, salt = self.get_argument("password", None), self.get_argument("salt", None)
        if user_name is None or user_name == "":
            err = constants.ERR_ARGUMENT_MISSING
            self.return_error(err, ":user_name")
            return
        if email is None or email == "":
            err = constants.ERR_ARGUMENT_MISSING
            self.return_error(err, ":email")
            return
        if password is None or password == "":
            err = constants.ERR_ARGUMENT_MISSING
            self.return_error(err, ":password")
            return
        if salt is None or salt == "":
            err = constants.ERR_ARGUMENT_MISSING
            self.return_error(err, ":salt")
            return
        a = get_admin_by_email(email)
        if not a:
            err = constants.ERR_NO_USER
            self.return_error(err)
            return
        if a and a['password'] != "":    # 返回密码非空说明邮箱已被注册
            err = constants.ERR_HAVE_USER
            self.return_error(err)
            return
        u = get_admin_by_email(email)
        if u:
            if change_admin_name(u['aid'], user_name) and change_admin_password(u['aid'], password, salt):
                self.return_success()
            else:
                err = constants.ERR_INTERNAL_ERROR
                self.return_error(err)
        else:
            err = constants.ERR_NO_USER
            self.return_error(err)
        # # 组成账号邮箱发送逻辑
        # user_data = {'name': user_name, 'pwd': password, 'salt': salt, 'email': email}
        # verification_code = str(uuid.uuid4()).replace("-", "")
        # self.redis.hmset(verification_code, user_data)
        # self.redis.expire(verification_code, 86400 * 1)    # 一天有效
        # self.write({'code': 0, 'msg': "注册成功，注册认证邮件已发到您的邮箱", 'data': {}})
        # verification_url = f"{constants.LOCAL_NETWORK}://{constants.LOCAL_HOST}/register-verification/{verification_code}"
        # if self.emailer.sendVerificationEmail(to_user_name=user_name, to=email, verification_url=verification_url):
        #     self.return_success()
        # else:
        #     err = constants.ERR_REGISTER_ERROR
        #     self.return_error(err)

    def put(self):
        """
        修改用户信息
        """
        aid = self.check_header()
        zh = self.request.headers.get("Accept-Language", "").startswith("zh")
        if aid:
            user_name, email = self.get_argument("user_name", None), self.get_argument("email", None)
            ts, original_password = self.get_argument("ts", None), self.get_argument("original_password", None)
            password, salt = self.get_argument("password", None), self.get_argument("salt", None)
            if user_name is None and email is None and password is None:
                err = constants.ERR_ARGUMENT_MISSING
                self.return_error(err)
            success_list = []
            print(user_name)
            if user_name:
                if change_admin_name(aid, user_name):
                    success_list.append("用户名" if zh else "username")
            if password:
                if salt is None or original_password is None or ts is None:
                    err = constants.ERR_ARGUMENT_MISSING
                    self.return_error(err)
                    return
                u = get_admin_by_aid(aid)
                pwd = hashlib.md5((hashlib.md5(ts.encode("utf-8")).hexdigest() + u['password']).encode('utf-8')).hexdigest()
                if pwd == original_password:
                    if change_admin_password(aid, password, salt):
                        success_list.append("密码" if zh else "password")
                else:
                    err = constants.ERR_PWD_ERROR
                    self.return_error(err)
                    return
            if success_list:
                if zh:
                    msg = "、".join(success_list) + "修改成功"
                else:
                    msg = ", ".join(success_list) + "changed successfully"
                self.return_success(msg=msg)
                return
            else:
                err = constants.ERR_INTERNAL_ERROR
                self.return_error(err)
                return
        else:
            err = constants.ERR_TOKEN_ERROR
            self.return_error(err)

    def delete(self):
        """
        用户注销
        """
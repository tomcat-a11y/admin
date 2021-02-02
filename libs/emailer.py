import smtplib
import traceback
from email.mime.text import MIMEText


class Emailer:
    def __init__(self, server: str, user: str, password: str, _from: str):
        self._from, self.server, self.user, self.password = _from, server, user, password

    def sendVerificationEmail(self, to: str, verification_url: str, to_user_name: str=None, zh=False) -> bool:
        """
        发送注册验证邮件
        :param to:                  接受者的邮箱地址
        :param verification_url:    注册验证地址
        :param to_user_name:        邮箱接受者的用户名
        :return:    True: 成功  False：失败
        """
        if zh:
            content = self.makeVerificationRegisterHtml(to_user_name if to_user_name else to, verification_url)
            return self.send(to, "Proxy302注册激活邮件", content)
        else:
            content = self.makeEnglishVerificationRegisterHtml(to_user_name if to_user_name else to, verification_url)
            return self.send(to, "Proxy302 registration activation email", content)

    def send(self, to, title, content) -> bool:
        """
        发送邮件
        :param to:      要发送到的邮箱
        :param title:   邮箱标题
        :param content: 邮件内容（HTML）
        :return:  是否发送成功
        """
        self.client = smtplib.SMTP_SSL(self.server, smtplib.SMTP_SSL_PORT)
        print("邮件服务器连接成功")
        self.client.login(self.user, self.password)
        print("邮箱登录成功")
        msg = MIMEText(content, 'html', 'utf-8')
        msg['Subject'] = title
        msg['From'] = self._from
        msg['To'] = to
        try:
            self.client.sendmail(self.user, to, msg.as_string())
            return True
        except smtplib.SMTPException as e:
            traceback.print_exc()
            print("邮件发送失败")
            return False

    @staticmethod
    def makeVerificationRegisterHtml(to_user_name:str, verification_url:str) -> str:
        """
        构建注册验证的html
        """
        html_content = f"""
        <div>
            <p>尊敬的{to_user_name}:</p>
            <p>您好！</p>
            <p>感谢您注册Proxy302，请点击以下链接完成注册,(若点击跳转不成功可以复制到浏览器打开),24小时有效:</p>
            <p><a href="{verification_url}">{verification_url}</a></p>
            </br>
            <p>（系统发送，请勿回复）</p>
        </div>
        """
        return html_content

    @staticmethod
    def makeEnglishVerificationRegisterHtml(to_user_name:str, verification_url:str) -> str:
        """
        构建注册验证的html
        """
        html_content = f"""
        <div>
            <p>Dear {to_user_name}:</p>
            <p>Hello！</p>
            <p>Thank you for registering Proxy302, please click on the following link to complete the registration, (if you click on the link is not successful, you can copy to the browser to open), valid for 24 hours:</p>
            <p><a href="{verification_url}">{verification_url}</a></p>
            </br>
            <p>(Sent by the system, please do not reply)</p>
        </div>
        """
        return html_content

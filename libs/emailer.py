import smtplib
from email.mime.text import MIMEText

from constants import EMAIL_USER, EMAIL_PASSWORD


class Emailer:
    def __init__(self):
        self.client = smtplib.SMTP_SSL("smtp.qq.com", smtplib.SMTP_SSL_PORT)
        print("邮件服务器连接成功")
        self.client.login(EMAIL_USER, EMAIL_PASSWORD)
        print("邮箱登录成功")

    def send(self, to, title, content) -> bool:
        """
        发送邮件
        :param to:      要发送到的邮箱
        :param title:   邮箱标题
        :param content: 邮件内容（HTML）
        :return:  是否发送成功
        """
        msg = MIMEText(content, 'html', 'utf-8')
        msg['Subject'] = title
        msg['From'] = EMAIL_USER
        msg['To'] = to
        try:
            self.client.sendmail(EMAIL_USER, to, msg.as_string())
            return True
        except smtplib.SMTPException as e:
            print("邮件发送失败")
            return False

    @staticmethod
    def makeRegisterHtml(url) -> str:
        """
        构建注册验证的html
        :param url:   确认注册连接
        :return:      返回拼接好的html
        """
        msg = """
<html>
    <head></head>
    <body>
        欢迎注册，点击下面连接确认注册
        <br>
        <a href="{url}">{url}</a>
    </body>
</html>
                """.format(url=url)
        return msg

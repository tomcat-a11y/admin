import requests


class FeiShu:
    url = "https://open.feishu.cn/open-apis/bot/v2/hook/"
    headers = {'Content-Type': "application/json"}
    def __init__(self, id, secret=""):
        self.id, self.secret = id, secret

    def sendText(self, text:str) -> bool:
        url = self.url + self.id
        post_data = {
            'msg_type': "text",
            'content': {
                'text': text
            }
        }
        print(f"request：{url}  data:{post_data}")
        try:
            res = requests.post(url=self.url, json=post_data, headers= self.headers, timeout=5)
            print(res.text)
            if res.status_code == 200:
                print("send succeed")
                return True
            else:
                print(f"send failed: status={res.status_code}")
                return False
        except Exception as e:
            print(f"send failed: {e}")
            return False

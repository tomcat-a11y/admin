import requests


class FeiShu:
    headers = {'Content-Type': "application/json"}
    def __init__(self, url, token=""):
        self.url, token = url, token

    def sendText(self, text:str) -> bool:
        post_data = {
            'msg_type': "text",
            'content': {
                'text': text
            }
        }
        print(f"request：{self.url}  data:{post_data}")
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

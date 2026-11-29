"""DeepSeek适配层：只向官方地址发请求，密钥只留在服务端。"""
import json
import urllib.error
import urllib.request


class ProviderError(Exception):
    pass


class DeepSeekClient:
    def __init__(self, key, model="deepseek-flash"):
        self.key, self.model, self.last_usage = key, model, 0

    def complete(self, messages, timeout=60):
        payload = {"model": self.model, "messages": messages, "response_format": {"type": "json_object"},
                   "thinking": {"type": "disabled"}, "max_tokens": 6500, "stream": False}
        request = urllib.request.Request(
            "https://api.deepseek.com/chat/completions",
            data=json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + self.key})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ProviderError("模型响应过大，请缩小任务。")
            data = json.loads(raw)
            choice = data["choices"][0]
            if choice.get("finish_reason") in ("length", "content_filter", "insufficient_system_resource"):
                raise ProviderError("模型响应被截断或中止，没有作为完整结果显示。请缩小要求后重试。")
            message = choice["message"]
            if not isinstance(message, dict):
                raise ValueError("invalid message")
            self.last_usage = data.get("usage", {}).get("total_tokens", 0)
            return message
        except urllib.error.HTTPError as error:
            notes = {401: "DeepSeek密钥无效，请检查本机.env。", 402: "DeepSeek账户余额不足。",
                     429: "DeepSeek请求过于频繁，请稍后重试。"}
            raise ProviderError(notes.get(error.code, "DeepSeek服务暂不可用（HTTP " + str(error.code) + "）。")) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise ProviderError("连接DeepSeek超时或网络不可达，请稍后重试。") from None
        except (ValueError, KeyError, IndexError, TypeError):
            raise ProviderError("DeepSeek返回格式不完整，请稍后重试。") from None

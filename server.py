"""运行：python server.py。仅在本机提供网页及API，不需要安装包。"""
import json
import os
from pathlib import Path
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from api_client import DeepSeekClient, ProviderError
from mechanism_service import generate_mechanism_demo

ROOT = Path(__file__).resolve().parent


def load_settings():
    # 环境变量优先于本项目.env，不读取其他项目的配置。
    local = {}
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                local[key.strip()] = value.strip().strip('"').strip("'")
    return {name: os.environ.get(name, local.get(name, default)) for name, default in [
        ("DEEPSEEK_API_KEY", ""), ("DEEPSEEK_MODEL", "deepseek-flash"), ("LAB_PORT", "8084")]}


def create_server(port, key="", model="deepseek-flash"):
    busy = threading.BoundedSemaphore(1)
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ROOT / "dist"), **kwargs)

        def end_headers(self):
            path = getattr(self, "path", "").split("?", 1)[0]
            if path == "/" or path.endswith((".html", ".css", ".js")):
                self.send_header("Cache-Control", "no-cache")
            super().end_headers()

        def send_json(self, status, data):
            payload = json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def permitted(self):
            origin = self.headers.get("Origin")
            return (self.headers.get("Host") in allowed_hosts
                    and (not origin or origin in {"http://" + x for x in allowed_hosts}))

        def do_GET(self):
            if not self.permitted():
                return self.send_json(403, {"error": "仅供本机同源访问。"})
            if urlsplit(self.path).path == "/api/status":
                return self.send_json(200, {"configured": bool(key), "model": model,
                                            "mode": "model_generated_simulation"})
            super().do_GET()

        def do_POST(self):
            if not self.permitted():
                return self.send_json(403, {"error": "仅供本机同源访问。"})
            path = urlsplit(self.path).path
            if path != "/api/demo":
                return self.send_json(404, {"error": "接口不存在。"})
            if not key:
                return self.send_json(503, {"error": "尚未配置DeepSeek密钥，请设置本机环境变量或.env后重启。"})
            if not busy.acquire(blocking=False):
                return self.send_json(429, {"error": "上一项演示仍在生成，请稍后再试。"})
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 48000:
                    raise ValueError("请求大小不合适。")
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError("请求必须是对象。")
                result = generate_mechanism_demo(data.get("goal"), DeepSeekClient(key, model),
                                                 history=data.get("history", []))
                self.send_json(200, result)
            except ProviderError as error:
                self.send_json(502, {"error": str(error)})
            except (ValueError, UnicodeDecodeError) as error:
                self.send_json(400, {"error": str(error)})
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
            except Exception:
                self.send_json(500, {"error": "本地服务处理失败，没有生成有效演示。"})
            finally:
                busy.release()

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    # port=0用于测试，由系统分配端口；普通启动仍使用配置端口。
    allowed_hosts.clear()
    allowed_hosts.update({f"127.0.0.1:{server.server_port}", f"localhost:{server.server_port}"})
    return server


if __name__ == "__main__":
    settings = load_settings()
    port = int(settings["LAB_PORT"])
    print(f"本地预览：http://127.0.0.1:{port}/lab.html")
    print("DeepSeek密钥已配置，尚待实际请求验证。" if settings["DEEPSEEK_API_KEY"] else "尚未配置密钥；网页可浏览，API实验暂不能运行。")
    create_server(port, settings["DEEPSEEK_API_KEY"], settings["DEEPSEEK_MODEL"]).serve_forever()

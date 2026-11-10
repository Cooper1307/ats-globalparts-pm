# -*- coding: utf-8 -*-
"""
通用项目启动器（Launcher）—— 后端

- 自动扫描 roots 下各项目的 launcher.json 清单，识别已安装项目。
- 提供启动 / 停止 / 状态查看，Web UI 在根路径 `/`。
- 状态判定：service 型看端口/healthUrl 是否通；process 型看 PID 是否存活。
- 错误提示：端口被占用、启动后未起来、启动命令报错，均回显到 UI。
- 仅依赖 Python 标准库，任意装了 Python3 的机器可直接跑。

用法：
    python server.py            # 默认读同目录 launcher.conf.json
    python server.py --port 7777
"""
import os
import sys
import json
import time
import socket
import subprocess
import urllib.request
import urllib.error
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
CONF = os.path.join(HERE, "launcher.conf.json")
STATE_FILE = os.path.join(HERE, "launcher.state.json")
LOGS_DIR = os.path.join(HERE, "logs")

STATE = {}          # id -> {pid, startedAt, lastMsg, lastError}
PROJECTS = []       # 扫描到的项目清单（含运行时状态）


# --------------------------------------------------------------------------
# 配置与扫描
# --------------------------------------------------------------------------
def load_conf():
    if os.path.exists(CONF):
        try:
            return json.loads(open(CONF, encoding="utf-8").read())
        except Exception as e:
            print("launcher.conf.json 解析失败:", e)
    return {"host": "0.0.0.0", "port": 7777, "scanDepth": 5,
            "roots": [os.path.dirname(HERE)], "ignoreDirs": ["node_modules", ".git", ".venv", "__pycache__", ".accio"]}


def load_state():
    global STATE
    if os.path.exists(STATE_FILE):
        try:
            STATE = json.loads(open(STATE_FILE, encoding="utf-8").read())
        except Exception:
            STATE = {}


def save_state():
    try:
        os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(STATE, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("save_state 失败:", e)


def is_pid_alive(pid):
    """Windows 上用 tasklist 判活最可靠（os.kill(pid,0) 对 pythonw 派生进程会误判）。"""
    if not pid:
        return False
    try:
        out = subprocess.run(
            ["tasklist", "/FI", "PID eq %d" % int(pid), "/NH"],
            capture_output=True, text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=5).stdout
        if "INFO: No tasks" in out or not out.strip():
            return False
        return ("%d" % int(pid)) in out
    except Exception:
        try:
            os.kill(pid, 0)
            return True
        except Exception:
            return False


def port_listening(port, host="127.0.0.1"):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    try:
        return s.connect_ex((host, int(port))) == 0
    finally:
        s.close()


def health_ok(url):
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=2) as r:
            return r.status < 500
    except Exception:
        return False


def scan_projects(conf):
    roots = conf.get("roots", [])
    depth = int(conf.get("scanDepth", 5))
    ignore = set(conf.get("ignoreDirs", []))
    out = []
    seen = set()
    for root in roots:
        if not os.path.isdir(root):
            continue
        for base, dirs, files in os.walk(root):
            # 剪枝
            dirs[:] = [d for d in dirs if d not in ignore]
            level = base[len(root):].count(os.sep)
            if level > depth:
                dirs[:] = []
                continue
            if "launcher.json" in files:
                path = os.path.join(base, "launcher.json")
                try:
                    man = json.loads(open(path, encoding="utf-8").read())
                except Exception as e:
                    out.append({"_error": "清单解析失败: %s" % e, "path": path})
                    continue
                man.setdefault("cwd", base)
                man.setdefault("name", os.path.basename(base))
                pid = abs(hash(os.path.abspath(path))) % (10 ** 8)
                man["id"] = "%08x" % pid
                man["manifest"] = os.path.abspath(path)
                if man["id"] in seen:
                    continue
                seen.add(man["id"])
                out.append(man)
    return out


def refresh_status():
    """给 PROJECTS 补上运行时状态，写入 STATE 的 lastMsg/lastError。"""
    for p in PROJECTS:
        if p.get("_error"):
            continue
        st = STATE.get(p["id"], {})
        pid = st.get("pid")
        ports = p.get("ports", [])
        track = p.get("trackPid", False)
        health = p.get("healthUrl")
        running = False
        if health and health_ok(health):
            running = True
        if ports:
            running = running or all(port_listening(x) for x in ports)
        if track and pid and is_pid_alive(pid):
            running = True
        # 端口占用检测（任一声明端口被非本进程占用也记为占用）
        conflict = False
        for x in ports:
            if port_listening(x) and not running:
                conflict = True
        # 若下发过启动命令、超过启动窗口仍未运行，给出排查提示（异步版错误检测）。
        last_msg = st.get("lastMsg", "")
        last_err = st.get("lastError", "")
        if not running and last_msg.startswith("已下发启动命令") and st.get("startedAt"):
            try:
                t0 = datetime.fromisoformat(st["startedAt"])
                elapsed = (datetime.now() - t0).total_seconds()
                if elapsed > float(p.get("startupSeconds", 5)) + 2:
                    last_err = ("启动命令已下发，但 %d 秒后仍未就绪（端口/进程未就绪或端口被占用）。"
                                "请看 logs/%s.log 排查。" % (int(elapsed), p["id"]))
                    st["lastError"] = last_err
                    st["lastMsg"] = ""
                    save_state()
            except Exception:
                pass
        p["running"] = running
        p["pidAlive"] = bool(pid and is_pid_alive(pid))
        p["portConflict"] = conflict
        p["lastMsg"] = last_msg if not last_err else ""
        p["lastError"] = last_err
        p["startedAt"] = st.get("startedAt", "")


# --------------------------------------------------------------------------
# 启动 / 停止
# --------------------------------------------------------------------------
def log_path(p):
    os.makedirs(LOGS_DIR, exist_ok=True)
    return os.path.join(LOGS_DIR, p["id"] + ".log")


def do_start(p):
    refresh_status()
    if p.get("running"):
        return False, "已经在运行"
    if p.get("portConflict"):
        return False, "端口 %s 已被其它进程占用，请先释放再启动" % p.get("ports")
    cmd = p.get("start", "")
    argv = p.get("argv")           # 常驻守护优先用数组 argv（无 shell，PID 精确）
    if not cmd and not argv:
        return False, "清单里没有 start / argv"
    cwd = p.get("cwd")
    lf = log_path(p)
    try:
        # 日志文件句柄保持打开；子进程三路句柄全重定向，不共享父控制台。
        lf_h = open(lf, "a", encoding="utf-8")
        lf_h.write("\n[%s] START: %s\n" % (datetime.now().isoformat(timespec="seconds"),
                                            cmd or " ".join(map(str, argv))))
        lf_h.flush()
        devnull = open(os.devnull, "r")
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if argv:
            proc = subprocess.Popen(
                list(map(str, argv)), cwd=cwd, shell=False,
                stdin=devnull, stdout=lf_h, stderr=subprocess.STDOUT,
                close_fds=True, creationflags=creationflags,
            )
        else:
            proc = subprocess.Popen(
                cmd, cwd=cwd, shell=True,
                stdin=devnull, stdout=lf_h, stderr=subprocess.STDOUT,
                close_fds=True, creationflags=creationflags,
            )
        STATE[p["id"]] = {
            "pid": proc.pid if p.get("trackPid") else (STATE.get(p["id"], {}).get("pid")),
            "startedAt": datetime.now().isoformat(timespec="seconds"),
            "lastMsg": "已下发启动命令，稍候自动刷新状态",
            "lastError": "",
        }
        save_state()
    except Exception as e:
        STATE[p["id"]] = {"lastError": "启动失败: %s" % e, "lastMsg": ""}
        save_state()
        return False, "启动失败: %s" % e
    # 不在请求线程里等待。状态由前端轮询 /api/projects 判定；
    # 若一段时间后仍未起来，refresh_status 会给出「启动后未就绪」提示。
    return True, "已下发启动命令"


def do_stop(p):
    st = STATE.get(p["id"], {})
    pid = st.get("pid")
    stop_cmd = p.get("stop")
    tried = []
    if stop_cmd:
        try:
            subprocess.Popen(stop_cmd, cwd=p.get("cwd"), shell=True,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            tried.append("stop 命令")
        except Exception as e:
            return False, "停止命令执行失败: %s" % e
    if p.get("trackPid") and pid and not stop_cmd:
        # 常驻守护只按记录的 PID 杀整棵树，不依赖判活前置（判活可能滞后）。
        subprocess.run("taskkill /PID %d /T /F" % int(pid), shell=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        tried.append("taskkill PID %d" % int(pid))
    if not tried:
        return False, "清单里没有 stop 命令，且未开启 trackPid，无法停止"
    STATE[p["id"]]["lastMsg"] = "已下发停止命令，稍候自动刷新状态"
    STATE[p["id"]]["lastError"] = ""
    STATE[p["id"]]["pid"] = None
    STATE[p["id"]]["startedAt"] = ""
    save_state()
    # 不在请求线程里等待，状态交给前端轮询。
    return True, "已下发停止命令"


# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            try:
                html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
                self._send(200, html, "text/html; charset=utf-8")
            except Exception as e:
                self._send(500, json.dumps({"error": str(e)}))
            return
        if self.path == "/api/projects":
            refresh_status()
            out = []
            for p in PROJECTS:
                out.append({
                    "id": p.get("id"), "name": p.get("name"),
                    "description": p.get("description", ""),
                    "path": p.get("manifest", ""), "cwd": p.get("cwd", ""),
                    "start": p.get("start", ""), "stop": p.get("stop", ""),
                    "ports": p.get("ports", []), "healthUrl": p.get("healthUrl", ""),
                    "running": p.get("running", False), "portConflict": p.get("portConflict", False),
                    "lastMsg": p.get("lastMsg", ""), "lastError": p.get("lastError", ""),
                    "error": p.get("_error", ""),
                })
            self._send(200, json.dumps({"projects": out}, ensure_ascii=False))
            return
        self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        # /api/projects/<id>/start  | /stop
        import re
        m = re.match(r"/api/projects/([0-9a-f]+)/(start|stop)", self.path)
        if not m:
            self._send(400, json.dumps({"error": "bad path"}))
            return
        pid, action = m.group(1), m.group(2)
        p = next((x for x in PROJECTS if x.get("id") == pid), None)
        if not p:
            self._send(404, json.dumps({"error": "project not found"}))
            return
        ok, msg = (do_start(p) if action == "start" else do_stop(p))
        refresh_status()
        self._send(200, json.dumps({"ok": ok, "msg": msg,
                                     "running": p.get("running", False)}))

    def log_message(self, fmt, *args):
        pass  # 静默


def main():
    conf = load_conf()
    load_state()
    global PROJECTS
    PROJECTS = scan_projects(conf)
    refresh_status()
    host = conf.get("host", "0.0.0.0")
    port = int(conf.get("port", 7777))
    if "--port" in sys.argv:
        idx = sys.argv.index("--port")
        if idx + 1 < len(sys.argv):
            port = int(sys.argv[idx + 1])
    srv = ThreadingHTTPServer((host, port), Handler)
    print("Launcher 已启动: http://127.0.0.1:%d  (手机用本机局域网 IP 访问)" % port)
    print("已扫描到 %d 个项目:" % len(PROJECTS))
    for p in PROJECTS:
        print("  -", p.get("name"), "->", p.get("running", False))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")


if __name__ == "__main__":
    main()

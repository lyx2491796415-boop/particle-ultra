#!/usr/bin/env python3
# BYF Telegram Bot v1
# 功能: AI 聊天 (OpenRouter 免费模型) + 视频下载 (X / YouTube / B站, 走 yt-dlp)
# 配置: 同目录 .env 文件, 内容:
#   BOT_TOKEN=机器人Token(本人在服务器上填)
#   OPENROUTER_KEY=OpenRouter API key(免费模型, 不扣费, 本人在服务器上填)
#   OWNER_ID=主人的Telegram数字ID(留空=设置模式, 机器人会把来访者ID报出来)
#   MODEL=nvidia/nemotron-3-ultra-550b-a55b:free(可选, :free 免费档; 也可写 openrouter/free 自动挑)
import json
import os
import subprocess
import tempfile
import time
import urllib.request
import urllib.error

BASE = os.path.dirname(os.path.abspath(__file__))


def load_env():
    env = {}
    path = os.path.join(BASE, ".env")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip()
    return env


CFG = load_env()
TOKEN = CFG.get("BOT_TOKEN", "")
OPENROUTER_KEY = CFG.get("OPENROUTER_KEY", "")
OWNER_ID = CFG.get("OWNER_ID", "")
MODEL = CFG.get("MODEL", "nvidia/nemotron-3-ultra-550b-a55b:free")
API = "https://api.telegram.org/bot" + TOKEN
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
VIDEO_HOSTS = ("x.com", "twitter.com", "youtube.com", "youtu.be",
               "bilibili.com", "b23.tv", "instagram.com", "tiktok.com")

histories = {}  # chat_id -> list of {role, content}


def tg(method, params=None, files=None, timeout=60):
    url = API + "/" + method
    if files:
        # 简单 multipart 上传
        import uuid
        boundary = uuid.uuid4().hex
        body = b""
        for k, v in (params or {}).items():
            body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                     % (boundary, k, v)).encode()
        for k, (fname, data, ctype) in files.items():
            body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\n"
                     "Content-Type: %s\r\n\r\n" % (boundary, k, fname, ctype)).encode()
            body += data + b"\r\n"
        body += ("--%s--\r\n" % boundary).encode()
        req = urllib.request.Request(url, data=body, headers={
            "Content-Type": "multipart/form-data; boundary=" + boundary})
    else:
        data = json.dumps(params or {}).encode()
        req = urllib.request.Request(url, data=data, headers={
            "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def send_msg(chat_id, text):
    for i in range(0, len(text), 4000):
        tg("sendMessage", {"chat_id": chat_id, "text": text[i:i + 4000]})


def ask_ai(chat_id, user_text):
    hist = histories.setdefault(chat_id, [])
    hist.append({"role": "user", "content": user_text})
    del hist[:-10]
    payload = {"model": MODEL,
               "messages": [{"role": "system",
                             "content": "你是一个在 Telegram 里陪聊的 AI 助手, 回答简洁、说人话。"}] + hist}
    req = urllib.request.Request(OPENROUTER_URL, data=json.dumps(payload).encode(), headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer " + OPENROUTER_KEY})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read().decode())
    reply = data["choices"][0]["message"]["content"]
    hist.append({"role": "assistant", "content": reply})
    return reply


def download_video(url):
    tmp = tempfile.mkdtemp(prefix="byfbot_")
    out = os.path.join(tmp, "v.%(ext)s")
    cmd = ["yt-dlp", "-f", "mp4/best", "--max-filesize", "45M",
           "--no-playlist", "-o", out, url]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    for name in os.listdir(tmp):
        if name.startswith("v."):
            return os.path.join(tmp, name)
    raise RuntimeError("下载失败: " + (p.stderr or "")[-300:])


def handle(msg):
    chat_id = msg["chat"]["id"]
    user_id = str(msg.get("from", {}).get("id", ""))
    text = (msg.get("text") or "").strip()
    if not text:
        return
    # 设置模式: 还没填 OWNER_ID 时, 告诉来访者他的数字 ID
    if not OWNER_ID:
        send_msg(chat_id, "设置模式: 你的 Telegram 数字 ID 是 %s\n"
                          "把这个数字填进服务器上 .env 的 OWNER_ID, 重启机器人后就只认你一个人。" % user_id)
        return
    if user_id != OWNER_ID:
        send_msg(chat_id, "这个机器人只给主人用, 你喊我我也不干活。")
        return
    if text.startswith("/start"):
        send_msg(chat_id, "我上线了。\n"
                          "· 直接发文字 = 跟 GPT 聊天\n"
                          "· 发 X / YouTube / B站 视频链接 = 我下载好把视频发回给你\n"
                          "· 发 /new = 清空聊天记忆, 换个新话题")
        return
    if text.startswith("/new"):
        histories.pop(chat_id, None)
        send_msg(chat_id, "记忆清空了, 说吧。")
        return
    url = None
    for word in text.split():
        if any(h in word for h in VIDEO_HOSTS) and word.startswith("http"):
            url = word
            break
    if url:
        send_msg(chat_id, "收到, 正在下载, 稍等…")
        try:
            path = download_video(url)
            with open(path, "rb") as f:
                data = f.read()
            tg("sendVideo", {"chat_id": str(chat_id)},
               files={"video": ("video.mp4", data, "video/mp4")}, timeout=600)
        except Exception as e:
            send_msg(chat_id, "这个没下下来: %s" % str(e)[:300])
        return
    try:
        reply = ask_ai(chat_id, text)
        send_msg(chat_id, reply)
    except Exception as e:
        send_msg(chat_id, "AI 那边出错了: %s" % str(e)[:300])


def main():
    if not TOKEN:
        print("BOT_TOKEN 没填, 先在 .env 里填好再启动。")
        return
    print("BYF Bot 启动, 模型:", MODEL)
    offset = 0
    while True:
        try:
            res = tg("getUpdates", {"offset": offset, "timeout": 50}, timeout=70)
            for upd in res.get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message")
                if msg:
                    try:
                        handle(msg)
                    except Exception as e:
                        print("handle error:", e)
        except Exception as e:
            print("loop error:", e)
            time.sleep(3)


if __name__ == "__main__":
    main()

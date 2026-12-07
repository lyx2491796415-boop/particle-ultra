# BYF Telegram Bot 部署备忘（放进洛杉矶 VPS 时照这个走）

## 文件
- `bot.py` — 机器人本体（AI 聊天 + 视频下载）
- `byf-tg-bot.service` — systemd 服务，开机自启、崩溃自动重启
- `.env` — **在服务器上现写**，四行，全部由用户本人填，绝不经过聊天：
  ```
  BOT_TOKEN=（BotFather 给的新 Token）
  OPENROUTER_KEY=（OpenRouter API key，免费模型，不扣费）
  OWNER_ID=（先留空，第一次跟机器人说话它会报出你的数字 ID，填回这里再重启）
  MODEL=nvidia/nemotron-3-ultra-550b-a55b:free（免费档；也可写 openrouter/free 自动挑）
  ```
  OpenRouter 免费档：20 请求/分钟、50 请求/天（终身充值 < $10 时），一个人聊天够用；免费模型每几周轮换，某天模型下线就改 MODEL 一行 + 重启。注册用 GitHub 登录（openrouter.ai，自己的 Chrome 里做），Settings → API keys 建 key。2026-12-07 改版：GitHub Models 已于 2026-07-30 退役，此前 PackyCode 方案改走 OpenRouter 免费档。

## 部署步骤（FinalShell 里，用户在电脑前，Muse 逐步带）
1. `mkdir -p /opt/byf-tg-bot`，把 bot.py 和 byf-tg-bot.service 传进去
2. 装依赖：`apt-get update && apt-get install -y python3-requests` 不需要（bot.py 只用标准库）；
   视频下载需要 yt-dlp：`curl -L https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp -o /usr/local/bin/yt-dlp && chmod +x /usr/local/bin/yt-dlp`
3. 写 .env（用户本人填 Token 和 PackyCode 钥匙），`chmod 600 .env`
4. `cp byf-tg-bot.service /etc/systemd/system/ && systemctl daemon-reload && systemctl enable --now byf-tg-bot`
5. Telegram 里给 @BYFTetrisBot 发 /start → 它报出 OWNER_ID → 填进 .env → `systemctl restart byf-tg-bot`
6. 验收：发一句话（GPT 回复）、发一个 X 视频链接（回传视频）

## 安全设计
- OWNER_ID 填好后，机器人只理主人一个人，防别人盗刷 PackyCode 余额
- Token / 钥匙只存在服务器 .env（600 权限），不进 GitHub、不进聊天

## 第二期
- 节点测速走 Koipy 开源项目：它是独立程序，一个 Token 只能喂一个程序，
  所以要**再建一个机器人**（如 @BYFSpeedBot）单独给它用，部署在同一台 VPS。

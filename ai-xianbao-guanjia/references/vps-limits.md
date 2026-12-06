# VPS 承载边界（RackNerd 洛杉矶 DC03，1GB 内存 / 6TB 月流量）

来源：2026-12-06 Gemini 分析 + 芬宝宝核对，结论基本可信。

## 能稳稳干的
- sing-box 代理本体：常驻约 30–80MB，流量 6TB 绰绰有余
- Python 轻量机器人/后端：常驻约 50–100MB/个，24h 运行没问题
- 纯转发型的 API 网关类服务：I/O 型，不吃内存

## 红线
- 本地大模型：1GB 连最小的都装不下，一律走 API
- 无头浏览器（Playwright/Puppeteer）：单实例 400–800MB，极易 OOM 把梯子一起带崩——禁用
- yt-dlp 下载：限 45MB、限单文件格式，避免 ffmpeg 合并大文件时的内存和带宽尖峰

## 上车前保命设置（部署第一个机器人之前做）
1. `free -h` 看 Swap 是否为 0
2. 加 2GB Swap：`fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile && echo '/swapfile none swap sw 0 0' >> /etc/fstab`
3. 每个常驻服务 systemd 里加 MemoryMax（机器人 300M），泄漏了只重启它自己，不拖垮 sing-box

## 隐私提醒
- 服务器公网 IP 不要贴到公开帖子/群里，防扫描爆破；私聊里提没问题

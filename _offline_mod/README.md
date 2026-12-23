# _offline_mod — 离线登录补丁与本地模拟服务器

官方服务器已停运，本目录让游戏可以离线进入并解锁全部内容。
具体安装与使用请查看游戏根目录的 `README_CN.md` / `README_EN.md` / `README_JP.md` 与 `使用说明.txt`。

## 文件
- `start_game.bat` — 一键启动（清理旧端口 → 启动本地服务器 → 打开游戏），推荐日常使用
- `start_game_console.bat` — 带控制台窗口启动服务器，排错用
- `patch.py` — 给 `Assembly-CSharp.dll` 打/还原等长 URL 补丁（原文件备份为 `Assembly-CSharp.dll.orig`）
- `patch.bat` / `restore.bat` — 手动打补丁 / 还原
- `cleanup.bat` — 结束占用 8080 端口的残留服务器进程
- `server.py` — 本地模拟服务器（账号验证、曲目、服装、等级、货币等数据）
- `server.log` — 服务器运行日志（首次运行后生成）

## 原理简述
游戏把接口基址硬编码为 `https://dansparkling.com`。补丁把该字符串原地等长替换为
`http://127.0.0.1:8080/pa`（不改变文件结构），本地 `server.py` 对所有接口返回明文 JSON。
游戏自身的解密逻辑解密失败时会直接按明文 JSON 解析，因此无需实现加密。

# DanSparkling MOD 整合包（v0.8.0）

> **下载最新版**：[Releases](https://github.com/TUdoudoubudou/DanSparkling-Mod/releases/latest)（`DanSparkling_Mod_v0.8.0.zip`）

官方服务器已停运，且原版不支持替换角色模型。本包让游戏完全离线运行，并提供 VRM 模型替换、VR 追踪、自定义歌曲与网页谱面编辑器。

> 本包**不含游戏本体**，也**不含 VRM 模型文件**，请自备 DanSparkling 0.5.9 与自己的模型。

## 包含内容

| 组件 | 目录 / 文件 | 作用 |
|---|---|---|
| 离线补丁 + 本地服 | `_offline_mod\`、`install.bat` | 把接口地址改到 `127.0.0.1:8080`，本地提供账号、曲目、等级、货币等全部数据，并解锁全部内容（商店 27 个背景、10 个货币/增益商品、衣橱 13 类 355 件服装、4 个战斗道具，全部免费可选可穿戴）；成绩写入 `_offline_mod\scores.json` |
| VrmMod | `VrmMod.dll`、`_vrm_mod\` | 用任意 `.vrm` / `.glb` / `.gltf` 替换角色；支持 SteamVR / OpenVR 全身追踪；无 VR 设备时不会误启动 SteamVR |
| SongMod | `SongMod.dll`、`_custom_songs\` | 运行时加载自制歌曲（音乐、试听、封面、谱面），独立目录、独立日志 |
| OfflineFix | `OfflineFix.dll` | 拦截本地服偶发异常引起的断线弹窗与自动退出，记录到 `_offline_mod\offline_fix.log` |
| 谱面编辑器 | `启动谱面编辑器.bat`、`song_editor\index.html` | 浏览器内编辑游戏 CSV 谱面，可直连本地服读写游戏目录 |

公共运行库：`0Harmony.dll`、`NVorbis.dll`、`NLayer.dll`（由安装脚本复制到 `DanSparkling_Data\Managed\`）。

## 运行环境

- Windows 10 / 11，Steam 客户端已登录（游戏需从 Steam 读取账号 ID）
- Python 3（安装时勾选 `Add python.exe to PATH`）
- 游戏本体 DanSparkling 0.5.9
- 可选：VR 头显 + 控制器 + SteamVR（OpenVR）

## 安装与启动

1. 将压缩包**全部文件和文件夹**解压到游戏根目录（与 `DanSparkling.exe` 同一层）。
2. 双击 `install.bat`：
   - 为 `DanSparkling_Data\Managed\Assembly-CSharp.dll` 打离线补丁（自动备份 `.orig`）；
   - 复制 DLL 与运行库到 `Managed\`；
   - 将旧版 `_vrm_mod\custom_songs\` 迁移到 `_custom_songs\`；
   - 在 `ScriptingAssemblies.json` / `RuntimeInitializeOnLoads.json` 注册模块（原始文件备份于 `_vrm_mod\backup\`）；
   看到 `Install complete! 安装完成。` 即成功。
3. 双击 `_offline_mod\start_game.bat` 启动游戏（自动清理 8080 旧进程 → 启动本地服 → 打开 `DanSparkling.exe`）。
   **请始终通过此脚本启动**，直接点 Steam 的开始游戏无法进入离线服。

## VrmMod：添加模型

- **推荐方式**：进入游戏后按 `F1` → 左侧点击 **Choose model file...**，选择本地的 `.vrm` / `.glb` / `.gltf` 文件。文件会自动复制到 `_vrm_mod\models\` 并立即替换角色，下次启动自动记住（写入 `_vrm_mod\config.json` 的 `model`）。
- **手动方式**：把 `.vrm` / `.glb` / `.gltf` 直接放进 `_vrm_mod\models\`，再在 F1 左侧 **Model** 列表点选（或点 **Reload model**）；重启游戏时也会自动扫描该目录。
- 模型使用文件内嵌的贴图（MMD 转换模型重复的轮廓网格会自动过滤）；加载失败请查看 `_vrm_mod\mod.log`。
- 换上新模型后若大小 / 位置 / 朝向不对，用左侧滑块调整：**Scale**（点 **Auto** 恢复按身高自动适配，推荐）、**Offset Y**（上下）、**Yaw**（水平旋转，模型背对时可调到 180° 附近）；**Shader** 默认 `toon`，发灰 / 偏暗可切 `standard`，纯自发光模型用 `emissive`。调整值会自动保存。

## VrmMod：使用 VR

1. 准备 OpenVR 兼容设备：VR 头显 + 控制器（可加 Vive Tracker 等），并在电脑上安装好 SteamVR。
2. 通过 `_offline_mod\start_game.bat` 启动游戏，进入游戏后按 `F1`。
3. 在右侧 `VR Tracking` 区域点 **VR Tracking: ON**。此时若 SteamVR 尚未运行，会尝试拉起 SteamVR（没有检测到头显时不会启动）；状态行会显示 `OpenVR: connected` 与追踪到的关节数，连接并完成校准后会自动跳过摄像头校准画面直接进入游戏。
4. 准备就绪后，用 VR 手柄 / 绑定到手脚的 Tracker 点击游戏内按钮与音符（HUD 显示 `VR hands/legs active (6/6)` 表示手 / 脚交互已就绪）。
5. 常用调整：
   - **Recenter**：以当前头显位置 / 朝向重新居中（站位偏移或朝错方向时点一下）；
   - **Mirror L/R**：默认 `ON` = 你的右手映射到屏幕右侧的模型手（面对面视角）；`OFF` = 同侧解剖映射；
   - **Joint bindings**：13 个关节（Head / Chest / Hips / L/R Shoulder / Elbow / Hand / Knee / Foot）。默认 Head → 头显、L/R Hand → 左右控制器，其余未绑定；点击一行可改为 `None` / `Auto` / 具体设备序列号。要让脚或膝参与交互，请给 L/R Knee、L/R Foot 绑定 Tracker（或控制器）。
6. 不用 VR 时把 **VR Tracking** 点回 `OFF`，会释放 SteamVR 连接并回到摄像头流程；没有 VR 设备时保持 `OFF` 即可（程序不会主动启动 SteamVR）。

## 游戏内 F1 菜单

- **Choose model file...**：选择本地 `.vrm` / `.glb` / `.gltf`，自动复制到 `_vrm_mod\models\` 并立即替换角色。
- **Model / Scale / Offset Y / Yaw / Shader**：切换模型、缩放、上下位置、水平旋转、着色器（`toon` 默认；偏暗可试 `standard`；自发光用 `emissive`）；`Auto` 恢复自动适配身高。改动即时生效并保存到 `_vrm_mod\config.json`。
- **VR Tracking**：`ON/OFF` 开关 VR 追踪（仅开启时连接 SteamVR）；`Recenter` 重新居中；`Mirror L/R` 左右镜像；`Joint bindings` 可为头、胸、腰、肩、肘、手、膝、脚绑定具体控制器或 Tracker 序列号；`UI / Note input` 显示交互状态。

## 添加自定义歌曲

在 `_custom_songs\` 下为每首歌建一个子文件夹，重启游戏后会出现在选歌列表末尾（资源号 900+）：

```
_custom_songs\
  01_my_song\
    song.json    必需：{"title": "My Song", "artist": "Artist", "levels": {"ez": 2, "nm": 5, "hd": 8}}
    audio.ogg    必需：.ogg / .mp3 / .wav 均可
    chart.csv    谱面（由编辑器保存生成）
    cover.jpg    封面，2:1 横图（推荐 2048x1024）
    intro.wav    可选：选歌界面试听片段，不提供则静音
```

`title` / `artist` 必填；其余字段可省略，按默认文件名自动查找。删掉整个文件夹即可移除该曲。

## 谱面编辑器

- **推荐**：双击根目录 `启动谱面编辑器.bat` → 自动启动本地服并打开 `http://127.0.0.1:8080/editor/`。状态栏显示「已连接游戏本地服务器」后，「＋ 新建歌曲」「💾 保存」「删除歌曲」都会直接写入 / 删除 `_custom_songs\` 中的整个歌曲文件夹，保存后重启游戏即可游玩。
- **离线打开**：直接用 Chrome / Edge 打开 `song_editor\index.html`（单文件、纯本地），未连接本地服时可手动选文件夹授权或下载成品 zip。
- 编辑器界面语言可在「⚙ 设置」中切换 中文 / English / 日本語。常用快捷键：`V` 选择、`1~4` 音符工具、`Q/W/E` 手/膝/脚、`Z/X` 八度行、`空格` 播放、`G` 网格、`Ctrl+Z / Ctrl+Y` 撤销重做。
- 详细编辑说明见 `使用说明.txt` 第七节。

## 卸载

关闭游戏后双击 `uninstall.bat`：删除安装复制的 DLL、还原 `ScriptingAssemblies.json` / `RuntimeInitializeOnLoads.json` 与 `Assembly-CSharp.dll.orig`。`_vrm_mod`（模型）、`_custom_songs`（歌曲）、`_offline_mod`（存档）、`song_editor` 均保留，不会丢失个人数据。

## 常见问题

1. **提示找不到 Python**：安装 Python 3 并勾选 `Add python.exe to PATH`，重开窗口；可用 `_offline_mod\start_game_console.bat` 查看报错。
2. **卡在验证界面 / 进不去游戏**：确认 Steam 已登录，且通过 `start_game.bat` 启动；查看 `_offline_mod\server.log`。
3. **按 F1 没反应**：激活游戏窗口；刚安装完请完全关闭游戏后重启。
4. **模型没有替换**：按 F1 → `Choose model file...` 选模型；查看 `_vrm_mod\mod.log`。
5. **自定义歌曲没出现 / 没声音**：确认文件夹在 `_custom_songs\`，`song.json` 是 UTF-8 且含 `title`/`artist`，增删后必须重启游戏；查看 `_custom_songs\mod.log` 与 `server.log` 的 `/song/gettracks`。
6. **8080 端口被占用**：双击 `_offline_mod\cleanup.bat` 结束残留本地服进程。

---

仅限个人使用与学习交流，请勿用于商业用途。详见 `使用说明.txt`（中文完整手册）、`README_EN.md`、`README_JP.md`。

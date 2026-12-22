# Changelog

## 3.1.2 · 动作与对白分离

- 修复 AI 偏离输出格式、将动作 JSON 追加到自然对白时指令会显示在气泡中的问题。动作分离后仍按原有白名单执行，语音与新聊天记录不包含控制指令。
- 手动对话、自动场景和流式预览增加回归测试。原有豆包语音 3.0 与其他功能保持不变。

## 3.1.1 · 豆包语音兼容

- 新增豆包语音 3.0 独立配置、官方流式接口及默认团子 3.0 音色。保留旧版语音合成与声音复刻配置。
- 豆包语音失败时提供安全的错误码和请求编号，方便定位权限及接口问题。

## 3.1.0 · 借点风，去你那边

- 右键「选项」集中管理外观、声音、人格与动作、休息提醒、智能伙伴和关于。保留原画外观与原有偏好。
- 增加侧身飞行、回身、鞠躬、小跳和原地扑翅。AI 可按语境组合动作，移动可单独关闭。自定义人格卡优先于预置性格。
- 新增 294 段预置离线语音、可调哔哔啵啵和实时 TTS。与轻提示音、关闭共五种互斥选择。
- 调整 Mac 按住 Shift 拖动转身的识别，降低高分屏待机绘制开销。提供精细采样开关。
- 支持从选项直接安装或更新 Codex 智能伙伴。获取版本或下载失败时，可自动切换备用站点。

## 3.0.0 · 桌角悄悄话

- 点「聊天」或「接话」，在气泡下输入。Tab 采用本机建议，回车才发送。默认本地台词，可自行登录 ChatGPT 开启 AI。
- 一段桌宠对话，支持导入、导出、重置。龙娘语气、场景即兴和手动聊天可以分别设置，AI 会使用套餐或点数。
- 新增任务栏钓鱼、纸飞机、吹泡泡和小喷嚏。连续逗她会从赌气到红温，试试递冰袋。
- 喝水和久坐提醒能分别调整或关闭。新增屏幕底边停靠、扒边探头和偷懒打盹。
- 保留双向 360° 转身、原画外观与个人偏好。2.2.0 用户可以点礼盒更新。

[本次更新报告](RELEASE_NOTES.md) · [气泡与账号](docs/GUIDE.md#在气泡里聊天)

## 2.2.0 · 新包裹，请签收

- 重做中央刘海、后发分缝、侧面衣领和裙摆投影。测试覆盖 135°、225°、正侧面和穿过背面的遮挡顺序。
- 增加启动、每 24 小时和手动三种正式版检查。礼盒展示更新说明，确认后按系统和处理器下载、校验、安装并重启。
- 桌面端采用统一的正式版偏好目录。首次迁移保留 2.1 的原画选择和自定义配置。安装后清理旧程序，不保留备份。
- 发布流程汇集 Windows、两种 Mac 安装包和更新清单。Codex 智能伙伴继续使用 2.1 版。

## 2.1.2 · 转一圈，尾巴第二名

- Live2D 支持左右各转 360°。Shift 横拖支持跨过正面、连续多圈、半途反向和松手回正。保留「龙龙 · 原画」。
- 统一肩膀和袖子的旋转点，两侧鬓发各自连到发梢。补齐另一侧的眼口、发饰、翅膀、裙摆和尾巴遮挡。
- 新增背后摸头、转圈庆祝、连转晕乎和放空脸反转。九组本机合成短音沿用轻提示音开关。
- 快速拖动时会等龙龙跟上再结算圈数。开场寒暄会让给转圈彩蛋，等待确认、任务完成和额度消息仍会优先显示。
- Windows、Apple 芯片与 Intel Mac 共用同一模型。直接沿用本机 2.1 偏好。Codex 智能伙伴沿用 2.1 伙伴包。

[下载与更新报告](https://github.com/DoubleD600/CODEX-dragon-companion/releases/tag/v2.1.2) · [有声演示](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.1.2/Longlong-2.1.mp4)

2.1.1 是[转身测试源码](https://github.com/DoubleD600/CODEX-dragon-companion/tree/v2.1.1)。完整安装包从 2.1.0 直接升级到 2.1.2。

## 2.1.0 · 龙龙

- 补充 Apple 芯片和 Intel 的 [macOS 桌宠](docs/MACOS.md)，支持菜单栏唤回、触控板缩放、离线试飞、系统朗读和轻提示音。Windows 和 Codex 智能伙伴仍可分别下载。

[下载与发布说明](https://github.com/DoubleD600/CODEX-dragon-companion/releases/tag/v2.1.0) · [44 秒演示](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.1.0/Longlong-2.1.mp4)

- 新增「龙龙 · Live2D」与独立 Cubism 模型包。Shift 横拖可以停在正面、侧脸、背影之间，保留 2.0「龙龙 · 原画」。
- 按角度重做五官、脸型、头发、饰物、翅膀、尾巴与裙摆。额度用完时同一模型换上放空脸，擦嘴会收起水珠。
- 右键可改名、恢复名字。增加两条独立的本机声音接口，朗读和轻提示音默认均关闭。
- 新增 `--preview` 离线试飞与独立的设置目录。隐藏时暂停绘制和采样，按实际尺寸保留一档纹理，静止时复用画面。
- 详见[更新报告](RELEASE_NOTES.md)、[模型手册](docs/LIVE2D.md)与[验证记录](VALIDATION.md)。

## 2.0.0 · 龙龙

- 两套使用者提供的三视图驱动常态和额度耗尽状态。加入分部位动作、眼神追随、表情、翅膀、尾巴、发丝和手持物。
- 新增摸头、长按、戳脸、摇晃安抚、点心分享、纸巾、接水和两种小剧场。CrossPet 白龙与节日装为可选外观。
- 重构事件跟进、额度状态、气泡回应、定时专注、多屏布局、动作和偏好保存。保留兼容的 JSON 接口、原桌宠与启动项。
- 新增原生渲染器、离屏自检、鼠标交互测试、可移植构建和演示录制。
- 提供隔离的虚构数据演示与空链接禁用设置。新增发布清单和个人文件拦截。完整改动及升级方法见[2.0 更新报告](https://github.com/DoubleD600/CODEX-dragon-companion/blob/v2.0.0/RELEASE_NOTES.md)。

## 1.0.0

- Reorganized into installable src package, configuration, data providers, desktop adapter and renderer.
- Added portable JSON task input and configurable desktop integration.
- Replaced thresholded transparency with Qt alpha compositing; rounded vector surfaces, smoother Chinese fonts.
- Preserved hover controls, click reactions, drag/resize, task links, tray menus and desktop startup watcher.
- Added single instance restore, reproducible build scripts, tests and release workflow.

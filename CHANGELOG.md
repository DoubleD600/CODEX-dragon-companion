# Changelog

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

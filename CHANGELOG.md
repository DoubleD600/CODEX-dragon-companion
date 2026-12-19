# Changelog

## 2.0.0 · 龙龙

- 两套使用者提供的三视图驱动常态和额度耗尽状态。加入分部位动作、眼神追随、表情、翅膀、尾巴、发丝和手持物。
- 新增摸头、长按、戳脸、摇晃安抚、点心分享、纸巾、接水和两种小剧场。CrossPet 白龙与节日装为可选外观。
- 重构事件跟进、额度状态、气泡回应、定时专注、多屏布局、动作和偏好保存。保留兼容的 JSON 接口、原桌宠与启动项。
- 新增原生渲染器、离屏自检、鼠标交互测试、可移植构建和演示录制。
- 提供隔离的虚构数据演示与空链接禁用设置。新增发布清单和个人文件拦截。完整改动及升级方法见[更新报告](RELEASE_NOTES.md)。

## 1.0.0

- Reorganized into installable src package, configuration, data providers, desktop adapter and renderer.
- Added portable JSON task input and configurable desktop integration.
- Replaced thresholded transparency with Qt alpha compositing; rounded vector surfaces, smoother Chinese fonts.
- Preserved hover controls, click reactions, drag/resize, task links, tray menus and desktop startup watcher.
- Added single instance restore, reproducible build scripts, tests and release workflow.

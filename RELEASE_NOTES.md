# 龙龙 v2.0.0 更新报告

> 「Token 用完了。现在只有口水是流式输出。」

![龙龙的三种状态](https://github.com/DoubleD600/CODEX-dragon-companion/raw/v2.0.0/docs/media/longlong.webp)

[下载 Windows x64](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.0.0/DragonCompanion-v2.0.0-windows-x64.zip) · [龙龙的一天](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.0.0/Longlong.mp4) · [额度耗尽小剧场](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.0.0/Longlong-quota.mp4) · [对比 v1.0.0](https://github.com/DoubleD600/CODEX-dragon-companion/compare/v1.0.0...v2.0.0)

## 从 1.0 到 2.0

1.0 的龙娘会在桌面待机、展示任务与用量。2.0 给她起了名字，叫**龙龙**。这次重做了原画驱动、工作状态判断和互动反馈。她会拿起和当前任务相配的小道具，也会记得你刚才是摸了摸她，还是把她拎起来摇晕了。

| 范围 | 变化 | 怎么体验 |
| --- | --- | --- |
| 角色 | 默认采用白发紫瞳、双角、白裙和鳞尾的三视图。眼神、眨眼、口型、翅膀、发丝与尾巴各有动作 | 移动鼠标，试试点呆毛、角和翼尖，再让她转身 |
| 互动 | 新增长按、揉头、连续触碰、拖晃、晕眩和安抚。气泡可继续接话。小泡会抢点心、下雨、送纸巾 | 悬停点「投喂」，再选「分一半」 |
| 工作 | 通过本地事件细分阅读、搜索、写入、执行、测试、绘图、委派、整理上下文、等待确认与异常。旧事件会降级 | 打开跟进，点书签锁定一条会话或整个项目 |
| 额度 | 两个独立窗口，区分余额不足 1%、真正耗尽、等待更新和确认恢复。增加第二套流口水原画 | 右键「陪我一会儿 → 额度耗尽小剧场」 |
| 节奏 | 增加时段问候、闲时小动作、自动打盹、手动小睡、专注计时和三档说话频率 | 右键「陪我专注」或「说话频率」 |
| 桌面 | 支持多屏可用区域布局、边缘探头、滚轮缩放、偏好保存、可选提示音和减少动态效果 | 右键「大小和偏好」 |
| 兼容 | 保留旧版角色、托盘、单实例、快捷方式、启动监视器与 JSON 接入。增加可选白龙动作集和 8 套节日装 | 右键「龙龙的外观」 |
| 分享 | 新增虚构数据配置、离屏演示脚本、文件清单和个人文件拦截测试 | 在解压目录运行 `.\DragonCompanion.exe --config .\examples\demo.json` |

## 两个值得试的场景

**测试进行中。** 龙龙抱起小电脑，遇到工具报错会短暂皱眉，之后的成功事件可以把她带回工作。需要确认时她会优先提醒。任务结束后可以点气泡跳回对应会话。多个项目并行时，书签可把她的注意力留在一个项目上。

**两格额度都用尽。** 白眼、晃脑袋、翅膀耷拉下来。她会转身去背面找额度，接过纸巾和小碗。点「几点回」查询已知的预计重置时间。单独恢复一格时她还会继续等。超过预计时间而没有新读数，旧表显示待更新。两格都得到有效的恢复记录后才庆祝。

## 工程与验证

- PySide6 透明窗口配合 C11 CPU 网格渲染器，关节由阻尼弹簧驱动。未加载原生模块时保留基础动画。
- 本地只读索引配合增量日志游标，处理半条记录、截断、替换和暂时不可用。场景选择与鼠标互动共用一套动作调度，主动问进度才引用标题摘要。
- 在 Windows x64 完成 40 项自动测试。独立自检检查 14 个不同画面、两张原图摘要、透明舞台及备用皮肤。宣传视频为离屏录制，全部任务和用量均为虚构示例。
- 目前转身为正、侧、背分段视角，未包含 Cubism 模型。用量与任务取决于本地最新记录，上下文比例为估算。Windows x64 是本版提供的预构建平台。

## 下载与升级

选择 `DragonCompanion-v2.0.0-windows-x64.zip`，退出旧版后解压至新目录，保留 `_internal` 并双击 `DragonCompanion.exe`。如使用了旧版启动项，请在新目录重新运行 `--install-startup`。源码包 `dragon-companion-v2.0.0-source.zip` 供开发使用。`SHA256SUMS.txt` 对应这两份 ZIP。

[使用手册](https://github.com/DoubleD600/CODEX-dragon-companion/blob/v2.0.0/docs/GUIDE.md) · [架构](https://github.com/DoubleD600/CODEX-dragon-companion/blob/v2.0.0/ARCHITECTURE.md) · [配置与接入](https://github.com/DoubleD600/CODEX-dragon-companion/blob/v2.0.0/docs/INTEGRATION.md) · [验证记录](https://github.com/DoubleD600/CODEX-dragon-companion/blob/v2.0.0/VALIDATION.md) · [素材出处与许可](https://github.com/DoubleD600/CODEX-dragon-companion/blob/v2.0.0/ASSETS.md)

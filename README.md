<div align="center">

# CODEX Dragon Companion · CODEX龙娘桌宠

**龙龙，住在桌角的白龙。负责盯进度，偶尔也盯着你的马卡龙。**

[下载 Windows x64 便携版](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.0.0/DragonCompanion-v2.0.0-windows-x64.zip) · [查看 v2.0 更新报告](RELEASE_NOTES.md) · [使用手册](docs/GUIDE.md) · [开发与接入](docs/INTEGRATION.md)

![摸摸头时的龙龙、陪你翻书的龙龙、额度用完端着碗的龙龙](docs/media/longlong.webp)

[▶ 看她的一天 · 37 秒](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.0.0/Longlong.mp4)　[▶ 额度耗尽小剧场 · 29 秒](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.0.0/Longlong-quota.mp4)

</div>

你在查资料，龙龙就摊开一本书，把身边那朵小云「小泡」按在书页间当书签。你开始跑测试，她搬来小电脑。等结果的几秒钟，试试戳一下龙角。

她会跟着本机 Codex 的工作状态换动作、接话、等你确认。关掉面板，她就安静地待在桌角。没有 Codex 也能摸头、分享点心、开专注计时，或者围观一场严重的口水事故。

## 一分钟把她接到桌面

1. 在 [Releases](https://github.com/DoubleD600/CODEX-dragon-companion/releases/latest) 下载 `DragonCompanion-v2.0.0-windows-x64.zip`，解压**整个文件夹**。保留 `_internal`，双击 `DragonCompanion.exe`。无需另外安装 Python。
2. 鼠标停在她身上，点 **投喂**，等她咬第一口，再点气泡里的 **分一半**。
3. 右键 **陪我一会儿 → 动作预览 · 轮播**。气泡按钮可跳到下一幕，点她或按 Esc 收场。
4. 想看这只龙上班？悬停点 **跟进**，用会话右侧的书签选一条会话或一个项目。

从 1.0 升级，请先从托盘退出旧版，再解压到新目录。快捷方式、开机启动和保留设置的方法见[升级指南](docs/GUIDE.md#安装与升级)。[下载校验清单](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.0.0/SHA256SUMS.txt)。

## 她今天在忙什么

![龙龙读书时的跟进面板，展示虚构的云朵港任务和模拟额度](longlong-preview.png)

| 你这边 | 她那边 |
| --- | --- |
| 阅读、搜索、写代码、画图、测试 | 翻书、举起放大镜、动笔，或抱着小电脑守结果 |
| 好几条会话同时进行 | 在活跃任务间轮换。需要你确认的事情优先 |
| 想知道刚才忙到哪儿了 | 右键 **跟到哪儿了？**。点面板标题可跳回对应会话 |
| 只想安静做事 | 开 **陪我专注**，选 15、25、45 或 60 分钟。也能单独调低说话频率 |
| 暂时离开 | 闲下来会伸懒腰、打哈欠、打盹。手动让她睡，她会等你叫醒 |

面板上方是本地记录的**剩余额度**，每行右侧的 `≈` 是该会话的**上下文占用估算**。两者各有含义。上图与视频均由程序离屏绘制，任务、项目和用量全是虚构示例。

## 「Token 用完了。现在只有口水是流式输出。」

| 小泡赶来擦嘴 | 龙龙提出了新的兑换方案 |
| :---: | :---: |
| ![小泡给龙龙递纸巾](docs/media/wipe.png) | ![龙龙接了一碗口水，想换一个 Token](docs/media/bowl.png) |

任一有效额度窗口的已用比例达到 100%，龙龙就会两眼放空、翅膀下垂，转过身找找背面有没有剩下的额度。点脸颊帮她擦嘴，递碗接住，再问问什么时候恢复。如果只剩一点点，面板会写「剩余 <1%」。到了预计重置时间仍没有新记录时，面板会显示「待更新」。

**现在就能演一遍。** 右键 **陪我一会儿 → 额度耗尽小剧场**，整段演示不改变实际用量。

## 还有几件小事，龙龙没有主动告诉你

- 呆毛、龙角、脸颊、翅膀和尾巴都有各自的反应。摸头可以连点、长按、来回揉。
- 拎起来摇得太厉害，她会晕。再来一次可能扭头生闷气。哄她的办法藏在头顶。
- 小泡也能戳。想让它常驻，右键 **龙龙的外观 → 让小泡一直陪在身边**。
- 拖动换位置，滚轮调整大小。拖到屏幕边缘停一会儿，留意探出来的小脑袋。按 Esc 可收起预览、面板或藏到托盘。
- 可以换成 CrossPet 白龙动作集、八套节日装或初版动画。声音默认关闭，**大小和偏好**里可以减少动态效果。

## 数据与隐私

龙龙默认只读本机 Codex 会话索引和近期事件，用工具类型、部分参数与时间判断工作阶段。她的台词来自本地台词库，不调用聊天模型，不替你发消息，也不把会话上传到外部服务。点击会话后，由系统打开已注册的链接。

跟进面板、书签菜单和主动问进度可能显示真实标题或项目名。录屏前可换成随包的[虚构数据源](docs/GUIDE.md#只用演示数据)。诊断快照、配置、书签和日志请留在本机。客户端日志格式、读写权限和记录时效都会影响结果。

## 从源码运行

推荐在 Windows x64 使用 Python 3.13 或 3.14 及支持 C11 的 GCC、Clang 或 Visual Studio 开发者终端。仓库根目录中执行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe scripts/build_renderer.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe -m dragon_companion
```

2.0 使用 PySide6、原画三视图、自研 CPU 网格与关节动画。转身按三个视角分段呈现，尚无 Cubism 模型。未编译原生模块时保留基础视角与互动。Windows 提供打包版，其他系统可尝试源码运行。

| 想了解 | 从这里读起 |
| --- | --- |
| 安装、日常互动、升级、排错 | [使用手册](docs/GUIDE.md) |
| 配置、命令行、JSON 字段、构建与录制 | [开发与接入](docs/INTEGRATION.md) |
| 事件如何变成动作、渲染和桌面层如何协作 | [架构说明](ARCHITECTURE.md) |
| 本版改动、已知限制、如何复验 | [更新报告](RELEASE_NOTES.md) · [验证记录](VALIDATION.md) · [版本历史](CHANGELOG.md) |

## 许可与鸣谢

非官方社区项目。原创代码采用 [MIT](LICENSE)。默认形象收录于梗鲸 [#4028](https://aigengtu.com/zh/meme/4028) 和 [#2749](https://aigengtu.com/zh/meme/2749)，两页均标注授权不明。可选 [CrossPet 白龙](https://github.com/lokicorvus/crosspet/tree/v1.3.10/characters/gpt) 由 CrossPet / lokicorvus 制作，原型设计 ZipZipPipe，采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans)。感谢 [GPT-Niang](https://github.com/T7moris/GPT-Niang/tree/v1.3.6) 的互动设计启发。完整署名见 [ASSETS.md](ASSETS.md)。

<div align="center">

# 龙龙 2.1 · CODEX Dragon Companion

**「等一下，尾巴还没到。」**

![龙龙转过身来，头发、裙摆和尾巴先后落下](docs/media/live2d.webp)

[使用手册](docs/GUIDE.md) · [本次更新](RELEASE_NOTES.md) · [模型手册](docs/LIVE2D.md) · [接入与开发](docs/INTEGRATION.md) · [验证记录](VALIDATION.md)

</div>

这只白龙在桌角接了三份工作。你翻资料，她替你压书页。你跑测试，她盯着小电脑，叫小泡等结果出来再撒彩纸。最后一份工作是看管抹茶马卡龙。至今库存始终是零。

她叫**龙龙**，也可以叫你起的名字。她能跟进本机 Codex 的项目和会话。没有 Codex，照样可以摸头、分点心、开专注计时，或者去云朵港当一次试飞员。

## 先玩一分钟

将 `DragonCompanion-v2.1.0-windows-x64.zip` **整个解压**，保留 `_internal` 文件夹。Windows x64 便携版无需另装 Python。两个入口可以分开使用。

| 双击 | 你会看到 |
| --- | --- |
| **Preview-Longlong.cmd** | 棉花糖号试飞。她会读资料、写着陆程序、盯测试，然后发现额度用完了。66 秒后，眼神又回来了。演示有自己的偏好，只使用虚构任务 |
| **DragonCompanion.exe** | 日常桌宠。在她身上稍停，点 **跟进**，用书签选一条会话或一个项目。想让她安静一会儿，就开专注或藏到托盘 |

**试试手感。** 按住 Shift 在她身上向左拖，慢慢看过去，再往回拖。松手后她会稍停一下，转回正在忙的事。右键 **陪我一会儿 → 转个身** 也可以看她自己转身再回头。

![从正面经斜角和侧脸到背面，五个角度来自同一个运行模型](docs/media/angles.png)

- **改名字**　右键角色或托盘，选 **改名字…**，输入 1 到 12 个字符，点 **就叫这个**。想念原来的名字，点 **恢复「龙龙」** 再确认。新名字只留在相应的本机设置里。
- **换外观**　默认是 **龙龙 · Live2D**。想要 2.0 的手感，右键 **龙龙的外观 → 龙龙 · 原画**。两套都能跟进任务、投喂、擦嘴。
- **听她说话**　在 Windows 的 **大小和偏好** 里分别开启 **轻提示音**、**本机朗读台词**。初始都关闭。朗读只接收本地编写的台词，包括台词中她自己的名字，跳过任务报告和对话标题。

![龙龙打招呼、被摸头、吃点心、额度用完、小泡擦嘴和接水](docs/media/expressions.png)

### 这次下哪一包

| 文件 | 用途 |
| --- | --- |
| `DragonCompanion-v2.1.0-windows-x64.zip` | 完整桌宠、离线体验、两套主外观、扩展外观与说明 |
| `Longlong-v2.1.0-Cubism.zip` | 独立模型。用兼容的播放器打开 `Longlong.model3.json`，动作组选 `Turn` |
| `dragon-companion-v2.1.0-source.zip` | 应用代码、模型生成代码、测试和演示录制工具 |

[安装、升级与回退](docs/GUIDE.md#安装与升级) · [查看已发布的 2.0](https://github.com/DoubleD600/CODEX-dragon-companion/releases/tag/v2.0.0)

## 她今天在忙什么

![龙龙读书时的跟进面板，展示虚构的云朵港任务和模拟额度](longlong-preview.png)

| 你这边 | 她那边 |
| --- | --- |
| 阅读、搜索、写代码、画图、测试 | 翻书、举起放大镜、动笔，或抱着小电脑守结果 |
| 好几条会话同时进行 | 在活跃任务间轮换。需要你确认的事情优先 |
| 想知道刚才忙到哪儿了 | 右键 **跟到哪儿了？**。点面板标题可跳回对应会话 |
| 只想安静做事 | 开 **陪我专注**，选 15、25、45 或 60 分钟。也能单独调低说话频率 |
| 暂时离开 | 闲下来会伸懒腰、打哈欠、打盹。手动让她睡，她会等你叫醒 |

面板上方是本地记录的**剩余额度**，每行右侧的 `≈` 是该会话的**上下文占用估算**。两者各有含义。这张面板图和下方擦嘴、接水画面展示的是保留的 **原画** 外观。所有演示都由程序离屏绘制，任务、项目和用量全是虚构示例。

## 「Token 用完了。现在只有口水是流式输出。」

| 小泡赶来擦嘴 | 龙龙提出了新的兑换方案 |
| :---: | :---: |
| ![小泡给龙龙递纸巾](docs/media/wipe.png) | ![龙龙接了一碗口水，想换一个 Token](docs/media/bowl.png) |

任一有效额度窗口的已用比例达到 100%，龙龙就会两眼放空、翅膀下垂，转过身找找背面有没有剩下的额度。点脸颊帮她擦嘴，递碗接住，再问问什么时候恢复。如果只剩一点点，面板会写「剩余 <1%」。到了预计重置时间仍没有新记录时，面板会显示「待更新」。

**不用真的等到没额度。** 右键 **陪我一会儿 → 额度耗尽小剧场**，整段演示不改变实际用量。

## 还有几件小事，龙龙没有主动告诉你

- 呆毛、龙角、脸颊、翅膀和尾巴都有各自的反应。摸头可以连点、长按、来回揉。
- 拎起来摇得太厉害，她会晕。再来一次可能扭头生闷气。哄她的办法藏在头顶。
- 小泡也能戳。想让它常驻，右键 **龙龙的外观 → 让小泡一直陪在身边**。
- 拖动换位置，滚轮调整大小。拖到屏幕边缘停一会儿，留意探出来的小脑袋。按 Esc 可收起预览、面板或藏到托盘。
- 可以换成 CrossPet 白龙动作集、八套节日装或初版动画。**大小和偏好**里也可以减少动态效果。

## 数据与隐私

龙龙默认只读本机 Codex 会话索引和近期事件，用工具类型、部分参数与时间判断工作阶段。她的台词来自本地台词库，不调用聊天模型，不替你发消息，也不把会话上传到外部服务。点击会话后，由系统打开已注册的链接。

跟进面板、书签菜单和主动问进度可能显示真实标题或项目名。要分享画面，建议用[离线体验](docs/GUIDE.md#只用演示数据)并保留演示名字。诊断快照、配置、书签和日志请留在本机。客户端日志格式、读写权限和记录时效都会影响结果。

## 从源码运行

推荐在 Windows x64 使用 Python 3.13 或 3.14 及支持 C11 的 GCC、Clang 或 Visual Studio 开发者终端。仓库根目录中执行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe scripts/build_renderer.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe -m dragon_companion
```

2.1 通过 PySide6 显示透明窗口，Purism Core 计算模型网格，本地 CPU 完成绘制。模型可从正面转到背面再原路返回。源码自带已导出的 `.moc3`，无需为运行桌宠安装建模工具。没有原生模块时回退到基础原画。Windows 提供便携版，其他系统可尝试源码运行。

| 2.0 原画回顾 | |
| --- | --- |
| ![原画版的摸头、读书、接水](docs/media/longlong.webp) | [她的一天 · 37 秒](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.0.0/Longlong.mp4) · [额度小剧场 · 29 秒](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.0.0/Longlong-quota.mp4) |

| 想了解 | 从这里读起 |
| --- | --- |
| 安装、日常互动、升级、排错 | [使用手册](docs/GUIDE.md) |
| 配置、命令行、JSON 字段、构建与录制 | [开发与接入](docs/INTEGRATION.md) |
| 事件如何变成动作、渲染和桌面层如何协作 | [架构说明](ARCHITECTURE.md) |
| 本版改动、已知限制、如何复验 | [更新报告](RELEASE_NOTES.md) · [验证记录](VALIDATION.md) · [版本历史](CHANGELOG.md) |

## 许可与鸣谢

非官方社区项目。原创代码采用 [MIT](LICENSE)。默认形象收录于梗鲸 [#4028](https://aigengtu.com/zh/meme/4028) 和 [#2749](https://aigengtu.com/zh/meme/2749)，两页均标注授权不明。可选 [CrossPet 白龙](https://github.com/lokicorvus/crosspet/tree/v1.3.10/characters/gpt) 由 CrossPet / lokicorvus 制作，原型设计 ZipZipPipe，采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans)。感谢 [GPT-Niang](https://github.com/T7moris/GPT-Niang/tree/v1.3.6) 的互动设计启发。完整署名见 [ASSETS.md](ASSETS.md)。

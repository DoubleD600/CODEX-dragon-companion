# 龙龙 2.1 · 更新报告

**「等一下，尾巴还没到。」**

按住 Shift 把龙龙拖到侧脸，停一下，再往回拖。她会先收住脚，发梢和裙摆还会朝刚才的方向飘一点，尾尖随后才跟上。

[![龙龙从正面转到背面再回头，点击下载完整演示](docs/media/live2d.webp)](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.1.0/Longlong-2.1.mp4)

**[下载 Windows x64 便携版](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.1.0/DragonCompanion-v2.1.0-windows-x64.zip)**　·　[下载 44 秒演示](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.1.0/Longlong-2.1.mp4)　·　[独立模型](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.1.0/Longlong-v2.1.0-Cubism.zip)　·　[源码](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.1.0/dragon-companion-v2.1.0-source.zip)　·　[校验清单](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.1.0/SHA256SUMS.txt)

## 2.1 补充发布 · 龙龙上 Mac 了

**[Apple 芯片版 DMG](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.1.0/DragonCompanion-v2.1.0-macOS-arm64.dmg) · [Intel 版 DMG](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.1.0/DragonCompanion-v2.1.0-macOS-x86_64.dmg) · [Mac 校验值](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.1.0/SHA256SUMS-macOS.txt)** · [安装教程](https://github.com/DoubleD600/CODEX-dragon-companion/blob/main/docs/MACOS.md)

在「关于本机」查看芯片，下载对应的 macOS 13+ 安装盘。打开 DMG，把龙龙拖进「应用程序」，推出安装盘后启动。应用使用本地临时签名，未经 Apple Developer ID 签名或公证。首次打开前请核对下载来源与校验值。

从菜单栏点「另开离线试飞」，让龙龙带你看一趟「棉花糖号」。Live2D、原画、改名、跟进和额度小剧场都保留了。双指滑动可缩放，收进菜单栏后暂停绘制和任务刷新。原有 Windows 桌宠、模型和智能伙伴包继续使用各自的下载入口。

## Codex 智能伙伴也来报到了

**[下载 Codex 智能伙伴包](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.1.0/Longlong-2.1-Codex.zip)**　·　[动图和安装教程](https://github.com/DoubleD600/CODEX-dragon-companion#codex-智能伙伴)　·　[智能伙伴包的 SHA-256](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.1.0/Longlong-2.1-Codex.zip.sha256)

龙龙会抱着小电脑守测试，翻书检查代码，等你确认时摊开手。任务失败时，她会放空到嘴角挂两滴水。9 组动作、16 个注视方向和一帧中性站姿，共 74 帧，由客户端按状态播放。

在支持 V2 自定义伙伴的桌面端，把解压出的 `longlong` 文件夹放进 `~/.codex/pets/`，在智能伙伴列表刷新并选中「龙龙」。包内只有 `pet.json` 和透明动画表 `spritesheet.webp`。智能伙伴单独校验，原发布页的 `SHA256SUMS.txt` 仍对应桌宠、模型、源码和演示视频。

## 第一次打开 Windows 桌宠

将便携包**全部解压到新目录**，保留 `_internal`。Windows x64 版无需安装 Python 或建模工具。

- **先试试手感**　双击 `Preview-Longlong.cmd`，看「棉花糖号」试飞。第 23 秒开始测试，第 44 秒模拟额度用完，第 66 秒恢复。可以随时互动、右键重播。
- **开始日常陪伴**　双击 `DragonCompanion.exe`。悬停点「跟进」，用书签选一条会话或一个项目。试飞和日常模式各自保存设置。

## 从 2.0 升级，你会看到什么

| 变化 | 试一试 |
| --- | --- |
| 新增「龙龙 · Live2D」 | 按住 Shift 横拖，或右键「陪我一会儿 → 转个身」。普通拖动仍然调整桌面位置 |
| 保留「龙龙 · 原画」 | 在外观菜单选回 2.0 的平面原画与三视角动作。切换外观保留跟进范围 |
| 可以给桌宠起名 | 右键「改名字…」，输入 1 到 12 个字符。菜单、托盘、窗口、气泡和台词里的自称会跟着变，可恢复「龙龙」 |
| 语音与音效各自开关 | Windows 和 Mac 右键「大小和偏好」，按需开启「本机朗读台词」或「轻提示音」，初始都关闭 |
| 表情、动作、触点一起移动 | 点呆毛看它弹回来，喂马卡龙看星星眼。转到背面时，点后脑勺不会戳到脸 |
| 新增独立试飞入口 | 不需要 Codex 账号，不读取日常配置、会话和额度。日常模式的「额度耗尽小剧场」只预演动作，面板仍是实际数据 |

## 一张脸，怎样从正面转到侧面？

![同一模型的正面、斜前、侧面、斜后和背面](docs/media/angles.png)

这次以两张三视图确定正常和放空时的脸型，再补绘斜前、斜后两个角度。脸颊、下巴、眼睛、鼻尖和鬓发分别控制。侧过脸时远眼逐渐被刘海遮住，转到后方时后发接住轮廓。肩膀、袖口、鞋尖和尾巴也有各自的前后顺序。

同一套 Cubism 运行模型有 **56 个网格部件、38 个参数、29 个转身控制点**。发根和发尾、呆毛、花穗、双翼、尾根和尾尖、两侧裙摆分别响应转向和拖动。中途反向会先减速再折返。转身范围是从正面到背面 180°，沿原路返回。

独立模型包从 `Longlong.model3.json` 打开，播放 `Turn` 可看转身。包含 `.moc3`、两张纹理、6 组动作、7 个表情和 9 组物理设置。生成代码在源码包的 `author/` 中，未附 Cubism Editor 的 `.cmo3` 工程。小泡、手持道具、气泡和任务响应由桌宠绘制。[查看模型参数与制作说明](docs/LIVE2D.md)

## 她还在输出，每秒两滴

![额度耗尽后三个互动动作。放空脸、小泡递纸和端碗接水](docs/media/quota.webp)

2.0 的额度小剧场搬进了新模型。正常脸和放空脸使用同一套身体。正脸能看到两滴，转到侧面只剩一滴。点脸颊时小泡会追着嘴角擦，点「递个碗」会溅出小水花。恢复后她还会嘴硬。

> 眼神回来了！刚才那两滴……是散热液。

仍按本机的有效用量记录判断。任一窗口已用达到 100% 才进入耗尽状态，剩余不足 1% 不会提前触发。预计重置时间到了但还没有新记录时显示「待更新」。曾耗尽的窗口都确认恢复后才庆祝。

## 名字和声音留在本机

![离线体验中把她改名为小梨。她挥手请小泡换名牌](docs/media/nickname.png)

改名只影响桌宠自身，不会改动同名项目、会话标题或书签。Windows 朗读使用本机 SAPI，优先尝试普通话。macOS 调用本机默认语音。系统语音不可用时保留文字气泡。她可以读带有自己昵称的预写台词，动态报告、任务名、路径和用量读数不会交给朗读引擎。提示音由程序合成。没有录音或语音唤醒。口型跟随台词节奏，未做音素同步。[查看语音和音效接口](docs/INTEGRATION.md#语音与提示音接口)

## 流畅度和占用

待机、转身、小睡各有不同的刷新节奏。模型根据实际绘制尺寸只保留一档纹理。语音引擎按需创建，读完就释放。藏进托盘后停止动画、朗读和任务轮询，唤回时重新取数。

| Windows 离屏测试，100% 缩放 | 待机 | 转身 | 小睡 | 隐藏 |
| --- | ---: | ---: | ---: | ---: |
| 每秒重绘次数 | 24.1 | 43.9 | 14.7 | 0 |
| 单帧绘制中位数 | 3.95 ms | 3.89 ms | 4.75 ms | 无重绘 |

待机进程工作集约 67 MiB。上述读数使用空任务快照，屏幕比例、硬件与实际日志量都会影响表现。常态和耗尽态各逐度检查 181 帧，另用独立的 Cubism 环境比对 57 个角度的网格顶点。完整方法、适用范围及复验命令见[验证记录](VALIDATION.md)。

## 升级、回退与分享

- 旧版可以留在原目录。2.1 首次启动日常模式会尝试复制有效的旧偏好，保留原文件。原来使用默认原画的用户会先看到 Live2D，可从外观菜单选回原画。两个版本都在运行时可能重复提示。
- 已有快捷方式仍指向原程序。更新快捷方式、修改开机启动或退回旧版，参见[安装与升级](docs/GUIDE.md#安装与升级)。桌宠和 Codex 智能伙伴分别升级。更换本地伙伴时，先把旧的 `longlong` 文件夹备份到 `pets` 目录外。
- 宣传图与视频均使用虚构内容离屏绘制。准备录屏时请使用离线试飞。日常面板和进度气泡可能显示真实标题，个人配置、诊断快照和日志请留在本机。

[项目介绍](README.md) · [操作手册](docs/GUIDE.md) · [素材与协议](ASSETS.md) · [历次更新](CHANGELOG.md) · [对比 2.0 和 2.1](https://github.com/DoubleD600/CODEX-dragon-companion/compare/v2.0.0...v2.1.0)

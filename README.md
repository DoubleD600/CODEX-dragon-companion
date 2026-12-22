# 龙龙 · Dragon Companion

![龙龙侧身扑翅，借一点风飞到你旁边](docs/media/flight.webp)

**住在桌角的小白龙，会陪你赶工，也会在任务栏钓上一只袜子。**

她能跟进 Codex 会话，提醒你喝水，听你接话。叫她「龙龙」就好，想换个名字也随你。

[观看 44 秒有声短片](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.0/Longlong-3.1.mp4) · [听听哔哔啵啵](docs/media/bubbles.wav) · [3.1.0 更新报告](RELEASE_NOTES.md) · [使用手册](docs/GUIDE.md)

## 下载与安装

用着 2.2 或更新版本？点她手里的礼盒，或右键「检查更新…」，确认后会自动按设备安装，沿用个人偏好。

| 需要的版本 | 下载 | 安装 |
| --- | --- | --- |
| Windows x64 | [便携版 ZIP](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.0/DragonCompanion-v3.1.0-windows-x64.zip) | 完整解压，打开 `DragonCompanion.exe` |
| Mac · Apple 芯片 | [arm64 DMG](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.0/DragonCompanion-v3.1.0-macOS-arm64.dmg) | 将龙龙拖入「应用程序」 |
| Mac · Intel | [x86_64 DMG](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.0/DragonCompanion-v3.1.0-macOS-x86_64.dmg) | [安装与首次打开](docs/MACOS.md) |
| Codex 智能伙伴 | [伙伴包 2.1](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.0/Longlong-2.1-Codex.zip) · [校验值](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.0/Longlong-2.1-Codex.zip.sha256) | 桌宠「选项 → 智能伙伴」可直接部署 |
| 模型与源码 | [Cubism 模型](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.0/Longlong-v3.1.0-Cubism.zip) · [完整源码](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.0/dragon-companion-v3.1.0-source.zip) | [模型手册](docs/LIVE2D.md) · [开发指南](docs/INTEGRATION.md) |

Mac 版适用于 macOS 13 及以上，未经 Apple Developer ID 签名或公证。请确认下载来源及校验值。

[Windows、源码与模型校验](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.0/SHA256SUMS.txt) · [Mac 校验](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.0/SHA256SUMS-macOS.txt) · [更新清单](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.0/update.json) · [历史版本](https://github.com/DoubleD600/CODEX-dragon-companion/releases)

## 先逗逗她

| 你做什么 | 她会怎样 |
| --- | --- |
| 摸头、长按、戳尾巴 | 会蹭手，也可能红着脸闹脾气。递一块冰袋哄哄她 |
| 按住 Shift 左右拖 | Live2D 外观能转一整圈。背对你时再摸摸头 |
| 右键「陪我一会儿 → 飞行与表演」 | 选个方向，看她侧身、扇翅、滑翔、落地。也能鞠躬、小跳或回身偷看 |
| 拖到左、右或底边 | 等你挪开指针，她会偷看、趴着休息，偶尔甩出鱼竿 |
| 悬停后点「跟进」 | 选一条会话或整个项目。工作结束、报错、需要确认时，她会换表情提醒你 |
| 点「接话」 | 在气泡下展开输入框。开启 AI 后可自由聊天，Tab 补全、回车发送 |

<details>
<summary>看她聊天、钓鱼，以及额度耗尽后的「流式输出」</summary>

![气泡里接话与回复，使用虚构对白](docs/media/whisper.webp)

![任务栏钓鱼、接纸飞机和贴边休息](docs/media/playtime.webp)

![额度见底，只有口水还在流式输出](docs/media/quota.webp)

</details>

## 给她一点自己的性格

右键打开 **选项**，试着换一个名字和声音。喜欢旧版的平面效果，可以在「外观与陪伴」选回「原画」。

- **声音**　关闭、轻提示音、预置语音、哔哔啵啵、实时 TTS 五选一。预置语音有 294 段离线录音。哔哔啵啵和实时 TTS 都能读 AI 回复，支持先试听再保存。
- **人格与动作**　默认使用本地台词。打开气泡并选择 AI 后，可以用 ChatGPT 登录，试试「往左飞一点，落地给我鞠个躬」。填写人格卡会暂停预置性格，清空即可恢复。
- **休息提醒**　喝水、站起来走走各有自己的时钟。忙着时点「等十分钟」，也可以单独关闭。

## Codex 智能伙伴

![Codex 里的像素小伙伴龙龙](docs/media/codex-pet.webp)

1. 在独立桌宠中打开「选项 → 智能伙伴」，点 **下载并部署**。已有安装时点 **检查并更新**。
2. 回到 Codex「设置 → 智能伙伴」，刷新并选中龙龙，输入 `/pet` 显示。没有刷新入口时重新打开 Codex。
3. 也可单独下载上表的伙伴包，把 `pet.json` 和 `spritesheet.webp` 一起放进 `~/.codex/pets/longlong/`。设置过 `CODEX_HOME` 时，改用它下面的 `pets/longlong/`。

伙伴包独立编号为 2.1，使用 Codex 自带的动画能力。桌面的 Live2D、语音和气泡功能由独立桌宠提供。部署只更新本机的龙龙，保留其他伙伴和已有自定义名字。

## 数据与隐私

- 本地台词无需登录。跟进功能读取本机任务状态。**AI 默认关闭**，手动聊天会发送消息、近期对话和当前人格，自动场景只带事件描述与人格等必要信息。
- 预置语音、哔哔啵啵和系统朗读在本机运行。自行选择在线 TTS 后，需朗读的文字会发给对应服务，可能产生费用。请勿在公开反馈中粘贴账号、密钥、会话或设置文件。
- 更新和伙伴包优先从 GitHub 下载，连接失败时尝试备用站点，校验大小及 SHA-256。无需提供 GitHub 令牌。
- 本页动图、短片均使用编排的演示。Windows 双击 `Preview-Longlong.cmd`，Mac 在菜单栏选择「另开离线试飞」，就能用虚构任务体验。

## 开发与许可

[架构说明](ARCHITECTURE.md) · [从源码运行与接入](docs/INTEGRATION.md) · [版本历史](CHANGELOG.md) · [素材来源与协议](ASSETS.md)

非官方社区项目，原创代码采用 [MIT](LICENSE)。默认形象来自梗鲸 [#4028](https://aigengtu.com/zh/meme/4028) 与 [#2749](https://aigengtu.com/zh/meme/2749)，收录页标注授权不明。可选 [CrossPet 白龙](https://github.com/lokicorvus/crosspet/tree/v1.3.10/characters/gpt) 由 CrossPet / lokicorvus 制作，原型设计 ZipZipPipe，采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans)。哔哔啵啵改编自 [bibibobo](https://github.com/hakihakii/bibibobo)（MIT）。

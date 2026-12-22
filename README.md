# 龙龙 · Dragon Companion

**一只住在桌角的 Live2D 小白龙，陪你写代码，也陪你等那句「测试通过」。**

[![龙龙侧身扑翅，从屏幕另一头飞来。点开观看 44 秒有声短片](docs/media/flight.webp)](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/Longlong-3.1.mp4)

**下载 3.1.2**　[Windows x64](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/DragonCompanion-v3.1.2-windows-x64.zip)　·　[Mac · Apple 芯片](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/DragonCompanion-v3.1.2-macOS-arm64.dmg)　·　[Mac · Intel](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/DragonCompanion-v3.1.2-macOS-x86_64.dmg)　·　[Codex 智能伙伴](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/Longlong-2.1-Codex.zip)

[看 44 秒有声短片](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/Longlong-3.1.mp4)　·　[听哔哔啵啵](docs/media/bubbles.wav)　·　[安装与使用](docs/GUIDE.md)　·　[更新日志](CHANGELOG.md)

| 试试这样逗她 | 她会怎么接招 |
| --- | --- |
| **Live2D**　按住 Shift 左右拖 | 转身一整圈，头发、翅膀和尾巴跟着摆。等她背过去，再轻点后脑勺 |
| **AI 模式**　「往左飞一点，落地后鞠个躬」 | 她能一边在气泡里回你，一边侧身、拍翅、飞到新位置，接着行礼 |
| **实时语音**　为她挑一副嗓音 | 让她把即兴回复读出来，或者用一串高高低低的「哔哔啵啵」回答 |
| **项目陪伴**　把一条会话交给她盯着 | 写代码、跑测试、等你确认、任务完成，她会用不同表情提醒你 |
| **衍生智能伙伴**　想在 Codex 里也见到她 | 从桌宠一键安装伙伴包。只想养小伙伴，也能单独下载 |

## 3.1.2 小更新 · 动作与对白分离

修复 AI 偶尔在对白末尾追加动作 JSON 时气泡暴露指令的问题。手动聊天和场景即兴均将动作与对白分开；动作仍经过原有白名单校验，文字、朗读和新聊天记录只使用对白。

## 3.1.1 小更新 · 豆包语音 3.0

新增独立的豆包语音 3.0 服务。选择「选项 → 声音 → 实时 TTS → 豆包语音 3.0」，填写新版 API Key，即可使用 3.0 音色。保留原有豆包 1.0 / 2.0 和声音复刻配置。

## 3.1.0 新鲜事 · 借点风，去你那边

> 以前她站在桌角说「我来啦」。现在，给她留块落脚的地方。

- **动作能连起来了。** 新增侧身飞行、回身偷看、小跳、鞠躬和原地扑翅。AI 一句话最多能编排三个动作。
- **声音有五种选择。** 新增 294 段离线语音、可调声线的哔哔啵啵和实时 TTS，保留轻提示音与静音。
- **右键菜单瘦身。** 六页「选项」集中管理外观、声音、人格与动作、休息提醒、智能伙伴和关于。可以写自己的 AI 人格卡了。
- **改进 Mac 的 Shift 拖动识别**，减少高分屏待机绘制开销。新增伙伴部署和备用下载，GitHub 连接或传输失败时自动切换。

[完整更新报告](RELEASE_NOTES.md)　·　[历代更新日志](CHANGELOG.md)　·　[3.1.2 正式发布页](https://github.com/DoubleD600/CODEX-dragon-companion/releases/tag/v3.1.2)

## 转身的时候，尾巴总是慢半拍

![Live2D 双向转身和模型动作展示](docs/media/live2d.webp)

**按住 Shift 横向拖动**，正面、侧面、背面一路转过去。试着转到一半突然往回拖，看看呆毛、发梢、翅膀、尾巴和裙摆怎样跟随身体、再慢慢停稳。

右键 **陪我一会儿 → 飞行与表演**，选「往左飞一段」或「往右飞一段」。她会在当前屏幕内抬升、滑翔、落地，伸手抓住她就能接管。不开 AI 也能玩。

<details>
<summary>看八个角度、表情和保留的原画外观</summary>

![从正面、两侧到背面的八个角度](docs/media/angles.png)

![龙龙的表情变化](docs/media/expressions.png)

喜欢 2.0 的平面效果？在「选项 → 外观与陪伴」切回 **龙龙 · 原画**。还有 CrossPet 白龙等外观可选。滚轮可缩放到 70%～180%，也能开启减少动态效果或精细采样。

![原画版摸头、翻书、端碗](https://raw.githubusercontent.com/DoubleD600/CODEX-dragon-companion/v2.0.0/docs/media/longlong.webp)

[独立模型下载](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/Longlong-v3.1.2-Cubism.zip) · [模型与播放器说明](docs/LIVE2D.md)

</details>

## AI 模式 · 在上一句下面，接着聊

![从桌角气泡唤出输入框，接话后收起，使用虚构对白](docs/media/whisper.webp)

默认使用**本地台词**，无需登录。想听她临场发挥，右键「和龙龙聊天…」，选择 **Continue with ChatGPT**，在浏览器授权后回到气泡，确认开启 AI。聊天和场景即兴会使用账号可用额度。

1. **点「接话」**，输入框就在原气泡下面展开。她钓到一只袜子时，试着打「那另」，按 Tab 接受「那另一只袜子呢？」。补全在本机完成，回车才发送。
2. **看她边说边演。** AI 能调节朝向、目光、歪头、抬爪、扑翅、甩尾和脸红。允许聊天移动后，她可以按你的要求飞一小段。自动场景只在原处表演。
3. **按自己的习惯相处。** 在「人格与动作」打开场景即兴，或只在主动聊天时使用 AI。输入自定义人格卡会暂停预置性格，清空后恢复。用 `{pet}` 指代当前昵称，改名后仍然适用。

桌宠只保留一段当前会话，支持翻看、复制、重置、导入和导出。切回本地台词仍会保留聊天记录。[气泡、账号与用量说明](docs/GUIDE.md#在气泡里聊天)

## 声音 · 听她说话，或者听她哔哔啵啵

打开 **选项 → 声音**，五选一，先试听再保存。默认关闭。

| 模式 | 能听到什么 | 联网情况 |
| --- | --- | --- |
| 实时 TTS | 按当前台词合成声音，本地发言和 AI 回复都能朗读 | 可用离线系统朗读，或自选在线服务 |
| [哔哔啵啵 · 试听](docs/media/bubbles.wav) | 用短音节演出说话节奏。可调声线、音量、音高和语速，也会跟着 AI 回复发声 | 本机合成 |
| 预置语音 | 294 段预先合成的固定台词。改名后录音用「本龙」自称，AI 即兴回复留在气泡 | 离线播放 |
| [轻提示音 · 试听](docs/media/chimes.wav) | 摸头、投喂、完成任务时响一小声 | 本机合成 |
| 关闭 | 保留动作、表情、气泡 | 无音频请求 |

**在线实时朗读**支持豆包语音 1.0 / 2.0 / 3.0、阿里云百炼、小米 MiMo、OpenAI、ElevenLabs 和自定义 OpenAI 兼容接口。选择服务后填写自己的密钥、模型和音色。朗读文字会发给所选服务，可能产生费用。聊天从文本框输入，语音用于龙龙开口回答。

## 她在忙什么？看一眼桌角就知道

悬停后点「跟进」，可以自动跟随进行中的 Codex 会话、只看一条会话，或跟进整个项目。打开「会话与额度」看进度，点目标回到对应会话。需要本机有可用的 Codex 记录。

![使用虚构项目展示任务跟进面板](docs/media/mission.png)

**「额度用完了。现在只有口水是流式输出。」** 额度见底时，她会放空双眼、挂起两滴口水。你可以替她擦擦嘴、拿碗接住，或问问几点重置。想提前看一遍，右键「陪我一会儿 → 额度耗尽小剧场」。

![额度耗尽后擦嘴、端碗的小剧场](docs/media/quota.webp)

## 不赶工的时候，她在任务栏钓鱼

![任务栏钓鱼、纸飞机和贴边休息](docs/media/playtime.webp)

- **摸摸看。** 点呆毛、角、脸、翅膀、尾巴，反应各不相同。长按头顶会蹭手，抱起来摇得太狠会晕，再逗就红温。给她递块冰袋吧。
- **陪她玩。** 等浮漂旁的星星亮起再收线，接住纸飞机，戳破泡泡，或把抹茶马卡龙分一半给她。小泡也可以单独戳，还能设置为常驻。
- **给她留个角落。** 把她拖到左、右或底边，移开指针，过一会儿她会探头偷看或趴着偷懒。想看更多动作，右键选「动作预览 · 轮播」。
- **也照顾一下自己。** 专注计时可选 15、25、45 或 60 分钟。喝水和久坐提醒分别设置，忙时点「等十分钟」。想安静一会儿，可以让她抱着星星睡觉，或收进托盘、菜单栏。

## Codex 智能伙伴

**同一只小白龙，两个住处。** 独立桌宠在桌面上转身、飞行、聊天。衍生伙伴住进 Codex，跟随客户端的伙伴动画。两者可以分开安装。

![龙龙在 Codex 里的伙伴动画](docs/media/codex-pet.webp)

1. 在独立桌宠中打开「选项 → 智能伙伴」，点 **下载并部署**。已有安装时点 **检查并更新**。
2. 回到 Codex「设置 → 智能伙伴」，刷新并选中龙龙，输入 `/pet` 显示。没有刷新入口时重新打开 Codex。
3. 也可单独下载上表的伙伴包，把 `pet.json` 和 `spritesheet.webp` 一起放进 `~/.codex/pets/longlong/`。设置过 `CODEX_HOME` 时，改用它下面的 `pets/longlong/`。

[独立伙伴包 2.1](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/Longlong-2.1-Codex.zip) · [伙伴包校验](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/Longlong-2.1-Codex.zip.sha256)　伙伴独立编号，部署只更新本机的龙龙，保留其他伙伴和自定义名字。

## 下载与安装

用着 2.2 或更新版本？点她手里的礼盒，或右键「检查更新…」，确认后会自动按设备安装，沿用个人偏好。

| 需要的版本 | 下载 | 安装 |
| --- | --- | --- |
| Windows x64 | [便携版 ZIP](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/DragonCompanion-v3.1.2-windows-x64.zip) | 完整解压，打开 `DragonCompanion.exe` |
| Mac · Apple 芯片 | [arm64 DMG](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/DragonCompanion-v3.1.2-macOS-arm64.dmg) | 将龙龙拖入「应用程序」 |
| Mac · Intel | [x86_64 DMG](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/DragonCompanion-v3.1.2-macOS-x86_64.dmg) | [安装与首次打开](docs/MACOS.md) |
| Codex 智能伙伴 | [伙伴包 2.1](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/Longlong-2.1-Codex.zip) · [校验值](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/Longlong-2.1-Codex.zip.sha256) | 桌宠「选项 → 智能伙伴」可直接部署 |
| 模型与源码 | [Cubism 模型](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/Longlong-v3.1.2-Cubism.zip) · [完整源码](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/dragon-companion-v3.1.2-source.zip) | [模型手册](docs/LIVE2D.md) · [开发指南](docs/INTEGRATION.md) |

Mac 版适用于 macOS 13 及以上，未经 Apple Developer ID 签名或公证。请确认下载来源及校验值。

[Windows、源码与模型校验](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/SHA256SUMS.txt) · [Mac 校验](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/SHA256SUMS-macOS.txt) · [更新清单](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/update.json) · [历史版本](https://github.com/DoubleD600/CODEX-dragon-companion/releases)

首次打开可以在 **选项 → 外观与陪伴** 给她起个名字。升级时会自动选择本机对应的正式版并校验文件，完成后清理旧组件。需要回退时可下载历史版本。

## 数据与隐私

- 本地台词无需登录。跟进功能读取本机任务状态。**AI 默认关闭**，手动聊天会发送消息、近期对话和当前人格，自动场景只带事件描述与人格等必要信息。
- 预置语音、哔哔啵啵和系统朗读在本机运行。自行选择在线 TTS 后，需朗读的文字会发给对应服务，可能产生费用。请勿在公开反馈中粘贴账号、密钥、会话或设置文件。
- 更新和伙伴包优先从 GitHub 下载，连接失败时尝试备用站点，校验大小及 SHA-256。无需提供 GitHub 令牌。
- 本页动图、短片均使用编排的演示。Windows 双击 `Preview-Longlong.cmd`，Mac 在菜单栏选择「另开离线试飞」，就能用虚构任务体验。

## 开发与许可

[架构说明](ARCHITECTURE.md) · [从源码运行与接入](docs/INTEGRATION.md) · [版本历史](CHANGELOG.md) · [素材来源与协议](ASSETS.md)

非官方社区项目，原创代码采用 [MIT](LICENSE)。默认形象来自梗鲸 [#4028](https://aigengtu.com/zh/meme/4028) 与 [#2749](https://aigengtu.com/zh/meme/2749)，收录页标注授权不明。可选 [CrossPet 白龙](https://github.com/lokicorvus/crosspet/tree/v1.3.10/characters/gpt) 由 CrossPet / lokicorvus 制作，原型设计 ZipZipPipe，采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans)。哔哔啵啵改编自 [bibibobo](https://github.com/hakihakii/bibibobo)（MIT）。

# 龙龙 3.1.2 · 动作与对白分离

「往左一点。」「再一点。」「……主人，我是龙，不是光标。」

![侧身飞行与落地](docs/media/flight.webp)

[44 秒有声演示](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/Longlong-3.1.mp4) · [哔哔啵啵试听](docs/media/bubbles.wav) · [完整手册](docs/GUIDE.md)

## 更新要点

- 修复 AI 偶尔把动作 JSON 直接追加到对白的问题，自动互动和聊天气泡只显示自然对白。
- 动作仍经过原有白名单校验；流式预览、朗读和新聊天记录不再包含尾部控制指令。
- 保留 3.1.1 中的豆包语音 3.0 兼容以及其他语音服务。

## 如何启用豆包语音 3.0

右键「选项 → 声音 → 实时 TTS」，选择「豆包语音 3.0」。填写已开通对应服务的新版 API Key，默认采用团子 3.0 音色，试听后保存。旧版豆包 TTS 或声音复刻继续选择原来的服务。

下文为 3.1 系列的功能介绍，已有功能保持不变。

## 先试一次飞行

右键「陪我一会儿 → 飞行与表演」，选向左或向右。她会先转向，扇动翅膀抬升，再滑翔落地。手动抓住她即可接管。开启「减少动态效果」时不会移动位置。

AI 对话支持一段回复带最多三个动作。比如「飞到右边，落地后向我挥挥手」。它也能调节目光、歪头、手臂、朝向、翅膀、尾巴和脸红。仅手动聊天允许 AI 移动桌宠，自动场景原地表演。

## 新声音和人格

| 声音 | 怎样使用 |
| --- | --- |
| 关闭 / 轻提示音 | 安静陪伴，或只听互动短音 |
| 预置语音 | 预先合成的本地台词，无需联网。改名后录音用「本龙」自称，AI 即兴回复留在气泡 |
| 哔哔啵啵 | 可调声线、音量、音高、语速，兼顾本地台词与 AI 回复 |
| 实时 TTS | 可选系统朗读、豆包、百炼、MiMo、OpenAI、ElevenLabs 或兼容接口。在线服务使用自己的密钥，朗读文字会发送给所选服务 |

新版保留预置龙娘性格，缩短场景示例。填入自定义人格卡后暂时停用预置风格，清空即可恢复。两种模式均会记住桌宠身份和当前昵称。

## Mac 与更新

拖动开始、进行中和松手时都会检查 Shift，避免漏掉按键或最后一段距离。高分屏自动调节采样，待机与转身使用不同刷新节奏。「选项 → 外观与陪伴」可始终启用精细采样。尚未在原反馈设备上实测待机 CPU 或复现触控板手势。

从 2.2 及以上版本可点礼盒或「检查更新…」。本次升级沿用正式偏好目录。安装 3.1 后，客户端优先请求 GitHub，在连接或下载失败时切换至备用站点。两个来源使用同一平台清单与校验值。如需回退可从历史版本下载。

## 安装包

| 需要的版本 | 下载 | 安装 |
| --- | --- | --- |
| Windows x64 | [便携版 ZIP](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/DragonCompanion-v3.1.2-windows-x64.zip) | 完整解压，打开 `DragonCompanion.exe` |
| Mac · Apple 芯片 | [arm64 DMG](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/DragonCompanion-v3.1.2-macOS-arm64.dmg) | 将龙龙拖入「应用程序」 |
| Mac · Intel | [x86_64 DMG](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/DragonCompanion-v3.1.2-macOS-x86_64.dmg) | [安装与首次打开](docs/MACOS.md) |
| Codex 智能伙伴 | [伙伴包 2.1](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/Longlong-2.1-Codex.zip) · [校验值](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/Longlong-2.1-Codex.zip.sha256) | 桌宠「选项 → 智能伙伴」可直接部署 |
| 模型与源码 | [Cubism 模型](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/Longlong-v3.1.2-Cubism.zip) · [完整源码](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/dragon-companion-v3.1.2-source.zip) | [模型手册](docs/LIVE2D.md) · [开发指南](docs/INTEGRATION.md) |

Mac 版适用于 macOS 13 及以上，未经 Apple Developer ID 签名或公证。请确认下载来源及校验值。

[Windows、源码与模型校验](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/SHA256SUMS.txt) · [Mac 校验](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/SHA256SUMS-macOS.txt) · [更新清单](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v3.1.2/update.json) · [历史版本](https://github.com/DoubleD600/CODEX-dragon-companion/releases)

## 桌角小剧场

<details>
<summary>接话、钓鱼，还有额度见底那一刻</summary>

![气泡接话，虚构对白](docs/media/whisper.webp)

![桌角钓鱼与贴边动画](docs/media/playtime.webp)

![额度耗尽的流口水表情](docs/media/quota.webp)

</details>

[素材与许可](ASSETS.md) · [版本历史](CHANGELOG.md)

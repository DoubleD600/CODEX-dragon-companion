# 龙龙 2.2.0 · 新包裹，请签收

小白龙把新版本装进了蝴蝶结礼盒。先陪她转个身，看看这次藏在背面的细节。

[![龙龙双向转身演示，点击下载 44 秒有声短片](docs/media/live2d.webp)](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.2.0/Longlong-2.2.mp4)

**[Windows x64 便携版](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.2.0/DragonCompanion-v2.2.0-windows-x64.zip)**　·　**[Mac Apple 芯片](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.2.0/DragonCompanion-v2.2.0-macOS-arm64.dmg)**　·　**[Mac Intel](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.2.0/DragonCompanion-v2.2.0-macOS-x86_64.dmg)**

[44 秒有声演示](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.2.0/Longlong-2.2.mp4)　·　[独立 Live2D 模型](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.2.0/Longlong-v2.2.0-Cubism.zip)　·　[源码](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.2.0/dragon-companion-v2.2.0-source.zip)　·　[校验清单](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.2.0/SHA256SUMS.txt)　·　[Mac 校验值](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.2.0/SHA256SUMS-macOS.txt)

## 更新要点

- 中间刘海和两缕后发随头部旋转，改善 135°、225° 附近的停滞。领口、胸前花纹和腰饰会一起转向侧面。
- 左右长裙摆各自跟随同侧髋部，转到背面时从腿后经过。保留原画外观和左右 360° 转身。
- 每次启动和连续运行每 24 小时检查一次正式版。点闪光礼盒查看详情，确认后按系统与芯片下载，校验通过再安装并重启。
- 新版沿用个人偏好。更新成功会清理旧程序和临时文件，回退时请去 GitHub Releases 下载旧版。

## 拆开新版本

![举起礼盒的龙龙](docs/media/parcel.png)

2.1.x 用户需要手动装一次新版。以后可以右键「检查更新…」。客户端匿名读取 [update.json](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.2.0/update.json)，对照 GitHub 正式版标签、文件大小和 SHA-256。网络失败、包损坏或平台不符时会停止更新。源码运行只提供下载入口。

## 转到一半，试试突然往回拖

![龙龙的八个朝向，左侧、背面和右侧依次可见](docs/media/angles.png)

按住 **Shift** 横拖，越过侧身时看腰花，在斜后方看头发中缝，绕过背面再追踪两边的长裙摆。肩袖、翼根、尾巴和后发各有遮挡顺序。[试听九个短音](docs/media/chimes.wav)。

## 这一圈还有彩蛋

| 试一试 | 龙龙的反应 |
| --- | --- |
| 手动转满一圈，松手 | 扇翅庆祝，气泡里还可以选「反着转」 |
| 一次连转两圈再放手 | 晃晃脑袋，怀疑小泡突然多出了两只 |
| 选「背过去一下」，等她转好再轻点后脑勺 | 回头眨眼，揭穿你偷偷顺毛 |
| 额度耗尽时往反方向转 | 「倒带一下……怎么口水不能撤回啊？」 |

开场问候会让给手动转圈的彩蛋。任务完成、等待确认、额度提醒和专注状态仍然优先。快速拖动时，等她实际转完再看气泡。

![额度耗尽，擦嘴，拿碗接水](docs/media/quota.webp)

想随时看放空脸，右键打开「陪我一会儿 → 额度耗尽小剧场」。想看她跟着项目忙，试试[离线试飞](README.md#先陪她试飞-66-秒)。动图和视频都由程序绘制，任务和用量是虚构示例，短片音轨只使用合成短音。

## 轻提示音换成了九句小乐音

在「大小和偏好」中打开「轻提示音」。轻戳是短短一声，投喂时音高跳两下，反向转圈会往下滑。声音由本机合成，和「本机朗读台词」独立开关，新安装默认关闭。

[试听全部九种声音](docs/media/chimes.wav)　依次为摸头、投喂、小泡、左转、右转、完成、休息、轻戳、出错。

## 安装和升级

- **升级与回退**　请先退出旧版和试飞窗口。偏好会自动迁移，手动回退可前往 [历史版本](https://github.com/DoubleD600/CODEX-dragon-companion/releases)。
- **Windows**　完整解压到新文件夹，保留 `_internal`，双击 `DragonCompanion.exe`。已设置快捷方式或开机启动，请按[使用手册](docs/GUIDE.md#安装与升级)更新路径。
- **macOS 13 及以上**　在「关于本机」确认芯片。打开对应的 DMG，把龙龙拖进「应用程序」。安装包使用本地临时签名，未经 Apple Developer ID 签名或公证。首次打开请先核对校验值，再看[Mac 安装说明](docs/MACOS.md)。
- **Codex 智能伙伴**　[伙伴包 2.1](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.2.0/Longlong-2.1-Codex.zip) · [校验文件](https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v2.2.0/Longlong-2.1-Codex.zip.sha256) · [动图与安装教程](https://github.com/DoubleD600/CODEX-dragon-companion#codex-智能伙伴)。这是原有 74 帧伙伴包的同一份文件，已安装的用户可以继续使用。实时转身和轻提示音在独立桌宠中体验。
- **独立模型**　用兼容播放器打开 `Longlong.model3.json`，播放 `Turn`、`Reverse` 或 `Quota`。模型包提供运行文件，源码包带生成工具。未提供 Cubism Editor 的 `.cmo3` 工程。

## 动作核验

三个姿态组合共检查 1,083 帧，相同参数下 0° 和 360° 的画面逐像素一致。再用 Cubism 与桌宠渲染器对比 209 个角度的网格。资源占用和测试条件见[验证记录](VALIDATION.md)。

[项目介绍](README.md) · [模型手册](docs/LIVE2D.md) · [素材与协议](ASSETS.md) · [历次更新](CHANGELOG.md) · [对比 2.1.2 和 2.2.0](https://github.com/DoubleD600/CODEX-dragon-companion/compare/v2.1.2...v2.2.0)

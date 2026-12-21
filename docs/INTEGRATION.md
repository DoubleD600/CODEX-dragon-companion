# 配置与开发接入

[回首页](../README.md) · [使用手册](GUIDE.md) · [架构说明](../ARCHITECTURE.md)

## 配置优先级

未指定 `--config` 时，Windows 从 `%LOCALAPPDATA%\DragonCompanion\config.json` 读取配置。macOS 使用 `~/Library/Application Support/DragonCompanion`，Linux 使用 `$XDG_CONFIG_HOME/dragon-companion` 或 `~/.config/dragon-companion`。文件缺失时使用默认值。可以复制 [config.example.json](../config.example.json) 并只保留想修改的键。未知键会报错，目录和数据文件的相对路径以配置所在目录为基准。

| 字段 | 默认值 | 作用 |
| --- | --- | --- |
| `provider` | `"codex"` | 数据源。可改成 `"json"` |
| `data_root` | `""` | Codex 根目录，未填时依次尝试 `CODEX_HOME` 和 `~/.codex` |
| `database` | `""` | 可指定索引 SQLite 文件。默认寻找版本号最大的 `state_*.sqlite` |
| `snapshot_file` | `""` | 使用 JSON 时填本地快照文件 |
| `refresh_seconds` | `1.5` | 轮询秒数，至少 1 秒。上一轮未结束时不会叠加 |
| `scale` | `1` | 正数。窗口会把比例限制在 0.7 至 1.8 之间 |
| `font_family` | `""` | 优先字体名，缺失时依次尝试可用中文字体和系统字体 |
| `hover_delay_ms` | `380` | 悬停到出现工具条的毫秒数 |
| `sleep_seconds` | `480` | 空闲自动睡眠秒数，设 0 关闭自动小睡 |
| `chatter` | `"normal"` | `quiet` 只回应互动，`normal` 偶尔搭话，`lively` 更主动 |
| `pet_name` | `"龙龙"` | 名字会先去掉首尾空白，按 Unicode NFC 规范化。1 至 12 个码点，需包含可见字符 |
| `skin` | `"live2d"` | `live2d` 模型、`longlong` 原画、`crosspet` 白龙动作集、`classic` 初版 |
| `reduced_motion`、`sound`、`tts` | `false` | 依次为减少动态效果、轻提示音、本机台词朗读。均使用 JSON 布尔值 |
| `desktop_processes` | Windows 为 `["ChatGPT.exe","Codex.exe"]`，Mac 为 `["Codex","ChatGPT"]` | 识别桌面窗口的进程名，Mac 还会按此顺序尝试唤起应用 |
| `desktop_command` | `[]` | 自定义启动命令的参数数组。只使用自己信任的可执行文件 |
| `task_url`、`new_chat_url` | `codex://threads/{id}`、`codex://threads/new` | 系统链接模板，任务 ID 会先 URL 编码。空字符串禁用对应跳转 |

菜单偏好在配置之上生效。日常偏好为 `2.1/companion.json`，自定义配置 `X.json` 对应 `X.2.1.pet.json`。首次使用会从未分版本的旧文件迁移有效项，跳过旧默认外观。`--preview` 使用 `preview-2.1/companion.json`，不迁移、不读默认配置。日常和试飞各有一把实例锁，日常模式更换配置前先从托盘退出该实例。

## 命令行

在源码环境中用 `python -m dragon_companion`，在 Windows 包中用 `.\DragonCompanion.exe`，在 Mac 的默认安装位置用 `/Applications/龙龙.app/Contents/MacOS/DragonCompanion`。均可追加以下参数，Windows 快捷方式命令只在 Windows 可用。

| 参数 | 用途 |
| --- | --- |
| `--preview` | 用内置的 66 秒虚构项目启动。可单独导出模拟快照，不能与 `--config`、监视器或快捷方式安装参数混用 |
| `--config path` | 指定 JSON 配置 |
| `--watch-codex` | 保持监视进程，桌面端从关闭变为打开时拉起桌宠 |
| `--install-shortcut` | 创建或更新 Windows 桌面快捷方式 |
| `--install-startup` / `--remove-startup` | 创建或删除 Windows 登录时启动监视器的快捷方式。自动生成的快捷方式使用默认配置 |
| `--self-test check.json` | 离屏检查内置素材、模型、改名、离线试飞、隐藏与恢复，写入摘要，无需账号 |
| `--snapshot` | 输出一次数据源结果。无标准输出的窗口程序会保存到设置目录的 `snapshot.json` |
| `--snapshot-output path` | 将诊断快照写到指定路径。**含实际任务标题、项目标识与用量，请勿公开** |

## 让另一个工具驱动龙龙

将 [demo.json](../examples/demo.json) 和 [snapshot.json](../examples/snapshot.json) 一起复制到自己的目录，再用 `--config` 指向复制后的 `demo.json`。由任务生产者写入快照，桌宠只负责轮询。建议在同一目录写临时文件，关闭后原子替换正式文件，避免读到半段 JSON。

下面的最小示例用标准库模拟一次正在测试的任务。请在刚才复制出的示例目录运行。

```python
import json
from pathlib import Path
from time import time

now = int(time())
data = {
    "tasks": [{
        "id": "lander", "title": "测试棉花糖飞船的着陆程序",
        "project": "云朵港", "project_key": "cloudport",
        "state": "running", "activity": "test", "turn": "try-1",
        "updated_at": now, "activity_at": now
    }],
    "rate_at": now,
    "rate_limits": {"primary": {
        "window_minutes": 300, "used_percent": 38, "resets_at": now + 3600
    }}
}
tmp = Path("snapshot.tmp")
tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
tmp.replace("snapshot.json")
```

保持 `id` 和 `turn`，将 `state` 改成 `ready`、`activity` 清空并更新 `updated_at` 和 `completed_at`，可以模拟完成。下次开工换一个 `turn`，便于区分不同轮次。将 `used_percent` 改成 100 再写入更新的 `rate_at` 可以在示例模式测试真实的额度逻辑。

### 快照约定

正式字段见 [JSON Schema](../examples/snapshot.schema.json)。输出 UTF-8 对象，时间单位为 Unix 秒。运行时只做基本类型检查，接入方可自行使用 Schema 验证完整取值范围。

| 字段 | 约定 |
| --- | --- |
| `tasks[]` | 每条须有字符串 `id` 和 `title`。ID 在数据源内唯一且稳定 |
| `state` | `idle` 空闲、`running` 进行中、`ready` 已答复、`blocked` 遇阻、`stopped` 已中断、`unavailable` 不可读、`unknown` 未知 |
| `activity` | 空字符串，或 `think/read/write/run/test/draw/search/delegate/compact/ask/oops`，用于细分正在执行的阶段 |
| `project`、`project_key` | 显示名和项目稳定标识。缺少后者时用显示名分组，同名项目应主动提供不同标识 |
| `turn`、`tools`、`hiccups` | 当前轮次标识、工具调用数、异常次数 |
| `updated_at`、`activity_at`、`started_at`、`completed_at` | 分别表示最后更新、最近动作、开工与完成时间。0 表示未知，演示可用，实际接入建议填写 |
| `context_used`、`context_window` | 已使用量与容量。缺失时省略百分比，容量应大于 0 |
| `rate_limits.primary`、`rate_limits.secondary` | 两个独立额度窗口，分别给出已用百分比 `used_percent`、时长 `window_minutes`、预计重置时间 `resets_at`。缺少百分比时忽略该窗口 |
| `rate_at`、`error` | 用量采样时间和可选错误说明。避免把命令、路径和私密原文写进错误说明 |

如需直接接入 Python，在 `src/dragon_companion/models.py` 的 `TaskProvider` 协议下实现 `snapshot() -> Snapshot`，再在 `providers.make_provider` 中注册。耗时读取放在后台，不要在提供器中操作 Qt 界面。

## 语音与提示音接口

`audio.py` 提供两个独立的 Python 协议，Windows 和 macOS 均有内置实现。没有常驻语音进程，也不会查找或运行配置文件中指定的外部插件。

| 接口 | 调用方式 |
| --- | --- |
| `Voice.speak(plain_text)` | 非阻塞开始或替换一句纯文本。`busy()` 返回是否仍在播放，`close()` 停止并释放当前引擎。构造和这三个方法在同一个工作线程中运行 |
| `CuePlayer.play(event)` | 只传事件字符串。此方法由界面调用，须快速返回。内置音色包括 `done`、`break`、`feed`、`boop`、`oops`、`cloud`、`pat`，其他事件使用短音 |

开发者可在 `PetWindow` 创建 `Audio` 的位置注入实现。下例在测试中记录调用次数，全程静音。

```python
from dragon_companion.audio import Audio

counts = {"spoken": 0, "cues": 0}

class SilentVoice:
    def speak(self, plain_text):
        counts["spoken"] += 1

    def busy(self):
        return False

    def close(self):
        pass

class SilentCues:
    def play(self, event):
        counts["cues"] += 1

audio = Audio(voice=SilentVoice, cues=SilentCues())
audio.effect("pat")
# 正常由界面检查开关及专注状态后调用 audio.announce(mind.action)
audio.stop(wait=True)
```

内置音效根据事件名在本机合成，使用 22,050 Hz 单声道 16 位 PCM。摸头、投喂、轻戳、云朵、转圈、反转、完成、休息、出错用九个短乐句。只缓存这些乐句，播放互斥。替换音效时可按 `turn`、`reverse`、`lap`、`spinout`、`rear_pat` 区分新事件。

语音参数接收**工厂**，提示音参数接收**实例**。`announce` 只放行 `Mind.play` 从内置台词库选出的 `speakable` 节拍。传入 `text=` 的报告或其他动态文字会中止朗读，不交给引擎。Windows 通过本机 SAPI 读纯文本，单个声音实例优先选择普通话。Mac 通过标准输入把台词交给 `/usr/bin/say`，提示音由 `/usr/bin/afplay` 播放临时生成的短音。两者都不修改系统首选项。新台词覆盖等待中的旧台词。隐藏、专注和关闭朗读时停止，读完释放。引擎异常通过 `failed` 回调通知界面，回调来自工作线程，需用信号切回主线程。

## 构建和测试

Mac 的[构建步骤](MACOS.md#从源码构建)会生成本机芯片对应的 DMG。在本仓库的 Mac 源码版本中运行 `python3 scripts/build_macos.py --check-download`，可以从发布页下载对应的安装盘，核对仓库中的 SHA-256，再临时挂载、复制、推出并验证应用。检查使用独立的临时主目录，不会替换“应用程序”中的桌宠。

开发用 Python 3.13 或 3.14。Windows 构建要有支持 C11 的 GCC、Clang，或使用 Visual Studio 开发者终端。先在仓库根目录创建虚拟环境。

```powershell
python -m venv .venv
.\scripts\build.ps1 -Python .\.venv\Scripts\python.exe
```

脚本安装项目与构建依赖，编译原生模块、生成图标、执行测试、打包、运行离屏自检并校验桌宠、模型、源码三份 ZIP。输出目录为 `dist`，请先退出正在占用该目录的桌宠。依赖已经安装时可加 `-SkipInstall`。只开发源码时参见[首页命令](../README.md#从源码运行)。

持续集成对主分支、拉取请求和版本标签执行测试。Windows 与 Ubuntu 均通过后，在 Windows 执行 `scripts/build.ps1 -ReleaseMedia`。该开关额外生成离线演示和发布页说明，演示视频与三份 ZIP 都列在校验清单里。版本号匹配的 `v*` 标签触发 GitHub Release，说明来自 `RELEASE_NOTES.md`。`scripts/release_notes.py` 将文档和配图链接固定到相应版本。

## 复现演示

先按源码运行步骤编译，再在激活的虚拟环境执行下列命令。录制使用 Qt 离屏绘制和 FFmpeg，无需桌面录像。演示脚本自建固定场景与虚构数据，跳过个人配置、桌面客户端和真实数据提供器。

```powershell
python -m pip install imageio-ffmpeg
python scripts/stage_show.py --loop --video
python scripts/press.py --loop
python scripts/identity_preview.py
python scripts/render_preview.py --output preview --video
python scripts/render_preview.py --output preview --video --quota
python scripts/render_readme.py
```

`stage_show.py` 生成 2.1 的角度、表情图、首页动图和 `dist/Longlong-2.1.mp4`，视频为 44 秒 H.264，配以程序合成的 AAC 短音。`docs/media/chimes.wav` 可单独试听九种提示音。单用 `--film-only` 可在发布时只渲染视频，不改动仓库里的图。`press.py --loop` 从四条虚构任务生成跟进面板和额度三联动图。`identity_preview.py` 演示把角色改名为「小梨」。`render_preview.py` 的两条命令录制原画外观，`render_readme.py` 复现原画三联动图。不同系统的字体和编码器可能改变像素细节。

模型单独导出与 Cubism 交叉检查见[模型手册](LIVE2D.md)。命令 `python scripts/measure.py --seconds 8 --output build/measure.json` 用空快照驱动离屏窗口，测量绘制、内存、刷新次数。加 `--skin longlong` 测原画，`--scale 1.5` 可检查放大场景。读数含义和限制见[验证记录](../VALIDATION.md)。

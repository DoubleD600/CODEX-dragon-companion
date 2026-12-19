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
| `reduced_motion`、`sound` | `false` | 降低动态效果、Windows 轻提示音 |
| `desktop_processes` | `["ChatGPT.exe","Codex.exe"]` | 识别桌面窗口的进程名 |
| `desktop_command` | `[]` | 自定义启动命令的参数数组。只使用自己信任的可执行文件 |
| `task_url`、`new_chat_url` | `codex://threads/{id}`、`codex://threads/new` | 系统链接模板，任务 ID 会先 URL 编码。空字符串禁用对应跳转 |

菜单偏好在配置之上生效。默认偏好写入 `companion.json`，自定义配置写入同名 `.pet.json`。一个用户通常只运行一个桌宠，更换配置前请从托盘退出旧实例。

## 命令行

在源码环境中用 `python -m dragon_companion`，在 Windows 包中用 `.\DragonCompanion.exe`，均可追加以下参数。

| 参数 | 用途 |
| --- | --- |
| `--config path` | 指定 JSON 配置 |
| `--watch-codex` | 保持监视进程，桌面端从关闭变为打开时拉起桌宠 |
| `--install-shortcut` | 创建或更新 Windows 桌面快捷方式 |
| `--install-startup` / `--remove-startup` | 创建或删除 Windows 登录时启动监视器的快捷方式。自动生成的快捷方式使用默认配置 |
| `--self-test check.json` | 只检查内置图像与渲染器并写入摘要，无需账号 |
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

如需直接接入 Python，在 [models.py](https://github.com/DoubleD600/CODEX-dragon-companion/blob/v2.0.0/src/dragon_companion/models.py) 的 `TaskProvider` 协议下实现 `snapshot() -> Snapshot`，再在 `providers.make_provider` 中注册。耗时读取放在后台，不要在提供器中操作 Qt 界面。

## 构建和测试

开发用 Python 3.13 或 3.14。Windows 构建要有支持 C11 的 GCC、Clang，或使用 Visual Studio 开发者终端。先在仓库根目录创建虚拟环境。

```powershell
python -m venv .venv
.\scripts\build.ps1 -Python .\.venv\Scripts\python.exe
```

脚本安装项目与构建依赖，编译原生模块、生成图标、执行测试、打包、运行离屏自检并校验两份 ZIP。输出目录为 `dist`，请先退出正在占用该目录的桌宠。依赖已经安装时可加 `-SkipInstall`。只开发源码时参见[首页命令](../README.md#从源码运行)。

持续集成对主分支、拉取请求和版本标签执行测试。Windows 与 Ubuntu 均通过后，在 Windows 构建便携包。版本号匹配的 `v*` 标签触发 GitHub Release，说明取自 `RELEASE_NOTES.md`。演示视频单独录制。

## 复现演示

先按源码运行步骤编译，再在激活的虚拟环境执行下列命令。录制使用 Qt 离屏绘制和 FFmpeg，无需桌面录像。演示脚本自建固定场景与虚构数据，跳过个人配置、桌面客户端和真实数据提供器。

```powershell
python -m pip install imageio-ffmpeg
python scripts/render_preview.py --output preview --video
python scripts/render_preview.py --output preview --video --quota
python scripts/render_readme.py
```

前两次录制生成两段无声 MP4 和关键帧 PNG。省略 `--video` 只输出静帧。最后一条生成首页循环动图，使用 `--proof` 可只检查若干静帧。不同系统的字体和编码器可能改变像素细节。

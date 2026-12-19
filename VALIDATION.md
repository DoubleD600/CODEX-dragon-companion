# v2.0.0 验证记录

## 本地检查

Windows x64，Python 3.14.7，PySide6 6.11.2，PyInstaller 6.22.3。测试在 Qt 离屏模式运行，使用临时数据库、合成日志、固定时钟与虚构任务。

| 检查 | 可复现的方法与预期 |
| --- | --- |
| 40 项自动测试 | 编译原生渲染器后用 `python -m unittest discover -s tests -v`。覆盖增量读取、过期事件、项目与单会话书签、工作阶段、互动、布局、额度和发布文件 |
| 真实控件事件 | `tests/test_pet.py` 通过 Qt 鼠标事件覆盖不同缩放、部位命中、摇晃安抚、菜单、换装、演示与小屏布局 |
| 额度状态 | `tests/test_quota.py` 覆盖不足 1%、真正耗尽、重复读数、双窗口、过期、乱序、部分恢复与安静模式，无需真实消耗额度 |
| 隔离检查 | `tests/test_public.py` 禁止演示配置构造 Codex 数据源和外部链接，校验固定示例、文档清单、个人数据文件拦截 |
| 冻结程序 | `.\DragonCompanion.exe --self-test check.json` 返回 `ok=true`、`native=true`、`distinct_frames=14`、`webp=57` 和至少 32 张初版动画图。覆盖普通与耗尽三视角、互动道具、透明背景和两套备用外观 |
| 发布包 | `scripts/package.py` 比较冻结程序与源码两张原图的 SHA-256，验证 ZIP 内每个文件的 CRC，输出两个 ZIP 与 `SHA256SUMS.txt` |
| 宣传素材 | 首页 WebP 为 108 帧。两段 1280 × 800、30 fps 的无声视频分别为 1,119 帧和 864 帧。任务、项目、用量和时刻使用演示数据，画面由程序离屏渲染 |

## 可手动复验

1. 退出旧实例，从解压目录运行 `.\DragonCompanion.exe --config .\examples\demo.json`。打开跟进面板，确认显示「云朵港」与模拟数据。点击任务不会打开实际会话。
2. 右键 **陪我一会儿 → 动作预览 · 轮播**，检查举手、翻书、测试与入睡。点下一幕或按 Esc，动画回到当前任务。
3. 打开 **额度耗尽小剧场**，观察白眼、纸巾、接水与恢复表演。演示结束后实际面板用量应与之前相同。
4. 按[接入示例](docs/INTEGRATION.md)写入两个已用 100% 的时间窗口，随后逐个恢复，确认只在最后一个恢复时庆祝。

## 边界

离屏结果不覆盖所有 DPI、显示器、系统链接注册、桌面客户端版本或未来的数据格式。没有用实际账号耗尽额度做验证。持续集成在 Windows 与 Ubuntu 运行测试，发布包只面向 Windows x64。可查看 [Actions 记录](https://github.com/DoubleD600/CODEX-dragon-companion/actions/workflows/ci.yml)。

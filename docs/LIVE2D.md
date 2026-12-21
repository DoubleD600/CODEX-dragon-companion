# 龙龙 2.2.0 · 模型手册

把 `ParamTurn` 从 0 慢慢推到 360。先看远侧那只眼睛怎样藏到刘海后面，再看鬓边的花结如何绕过耳朵。最后，在侧脸的位置试一下 `Empty`。两滴口水应该只剩近侧的一滴。

## 打开模型

- **桌宠内**　右键选择「龙龙的外观 → 龙龙 · Live2D」。按住 Shift 在身体上左右拖动，或选「陪我一会儿 → 向左转一圈 / 向右转一圈」。普通拖动仍然移动桌宠。名字改过之后菜单会跟着改名。
- **独立模型**　解压 `Longlong-v2.2.0-Cubism.zip` 的整个目录，在兼容的播放器中打开 `Longlong/Longlong.model3.json`。将动作、表情和两张纹理保留在各自的子目录。动作组 `Turn` 从 0° 走到 360°，`Reverse` 反着走，`Quota` 用放空脸转一圈。如果播放器只映射标准头部参数，需要单独绑定 `ParamTurn`。
- **开发目录**　源码中的入口在 `src/dragon_companion/assets/models/Longlong`。Windows 便携版中的模型位于 `_internal/dragon_companion/assets/models/Longlong`。
- **可编辑内容**　模型包交付 Cubism 运行数据 `.moc3`，另有生成这些文件的源代码，见源码包 `author/`。不含 Cubism Editor 的 `.cmo3` 工程、分层 PSD 或编辑器。要修改网格和角度，请在源码副本中改动后重新导出。参阅 [Cubism 文件类型](https://docs.live2d.com/zh-CHS/cubism-editor-manual/file-type-and-extension/)。

模型本体包含角色、两种脸、关节与物理参数。小泡、纸巾、碗、书、电脑、台词、计时和会话响应由桌宠叠加。把模型装进别的播放器时，这些桌面互动不会自动带过去。

## 为什么要画中间角度

Q 版的面部面积很小。把整张正脸压窄会挤坏远眼、拉长下巴，头上的龙角也容易黏到一起。这里用三视图确定正面、侧面和背面的轮廓，再用约 43° 和 135° 两幅补图校正斜角。脸颊、鼻尖、刘海、眼睛、耳朵、龙角和花结分别找位置，手、脚、裙边与尾巴分别处理前后遮挡。角度之间由网格插值。局部有遮挡和透明度变化，全身始终由同一份模型驱动。

| 模型项 | 数据 |
| --- | --- |
| 画布 | 1280 × 1360，640 pixels/unit |
| 结构 | 72 个 ArtMesh，9,116 个网格顶点，4 个 Warp 变形器，38 个参数 |
| 角度 | 正面 0° 或 360°，面朝画面左侧 90°，背面 180°，面朝右侧 270° |
| 控制点 | 一圈共 105 个候选角度，含首尾。每个部件单独保留需要的角度，转侧脸和发梢交叠时最密为 3° |
| 资源 | 两张 2048 × 2048 透明纹理，18,482 个 ArtMesh 关键形态 |
| 附件 | `.cdi3.json` 参数名，`.physics3.json` 物理设置，`.pins.json` 桌宠自用的头顶、嘴角与肩袖连接点索引 |

### 从侧面转向背面

中间刘海的根部跟随前额，转到侧后方时由鬓发挡住。后脑勺中间的两缕分别沿头部曲面投影，经过 135°、225° 时保持横向位移。领口、胸前花纹和腰花同时随躯干转向，近侧衣料逐渐遮住前襟。两片长裙摆各自固定在同侧腰部，绕过侧面时通过深度排序切换腿前、腿后的遮挡。手动拖动可以暂停观察，快速反向会看到发尾与裙边的惯性。

### 调参速查

下表中每个名字均加前缀 `Param`，如 `Turn` 对应 `ParamTurn`。未绑定时保留模型默认值，两眼默认睁开。

| 要控制的部位 | 参数 |
| --- | --- |
| 整体、呼吸、歪头与视线 | Turn、Breath、BodyAngleZ、AngleX、AngleY、AngleZ、EyeBallX、EyeBallY |
| 左右眼与表情 | EyeLOpen、EyeROpen、EyeLSmile、EyeRSmile、Cheek、Shine、Brow |
| 张嘴与嘴角 | MouthOpenY、MouthForm |
| 放空脸 | Depleted 从 0 到 1，Drip 控制水珠伸缩，Dab 控制擦去水珠 |
| 头发、呆毛与花穗 | HairBack、HairTip、HairFront、HairL、HairR、Ahoge、Tassel |
| 翅膀、龙尾、裙摆 | WingL、WingR、TailRoot、TailTip、SkirtL、SkirtR |
| 伸手、曲肘和换重心 | ArmL、ArmR、ElbowL、ElbowR、Step |

**动作组**有 Idle 待机、Turn 正转、Reverse 反转、Wave 挥手、Pat 摸头、Quota 额度见底、Flight 扇翅。**表情**有 Calm 平静、Delight 星星眼、Smile 笑眼、Wink 眨眼、Surprise 惊讶、Sleep 睡觉、Empty 放空。互动时如有自动眨眼、口型或表情覆盖，先暂停其他驱动再单独检查参数。

### 惯性与手势

通用播放器可加载 9 组物理设置，覆盖后发、两侧鬓发、刘海、呆毛、花穗、翅膀、尾巴与裙摆。播放器需要启用物理模拟。桌宠使用自己的实时驱动，输入包括拖动速度、角速度、身体起落与头部偏转。发根带着发尾、尾根带着尾尖走，衣摆和翅膀左右分别回弹。桌宠不会再叠加一次播放器物理。两种宿主的回弹细节可有区别。

`performance.py` 以经过的秒数推进转身，加速、刹车与反向都保留速度。停顿超过半秒时重置积分，避免电脑唤醒后甩动。手与书、碗等道具的接触由肩肘解算，擦嘴使用变形后的嘴角位置。点击部位在渲染时按可见网格记录，背对屏幕时不能穿过头发戳到脸。

### 让转身接得上

头部的遮挡随朝向变化。两侧鬓发各用一张从根到尖的网格，发簪与流苏固定在同侧。上臂和袖子共用肩关节，腰带、裙摆与鞋按身体的投影移动。脚部只在两脚分开时交换前后顺序。翅根固定，翼尖响应拍动。转到背面时尾巴以弯曲的截面通过正后方。

接入其他播放器时，可以先维护一个不限圈数的角度，再把它对 360 取正余数写给 `ParamTurn`。不要在 359° 与 1° 之间直接对参数做线性渐变，否则中间会经过 180°。正反转动作已经预留收势时间。两端角度在相同姿态下等价，跨圈时无需额外混合。独立播放器里的物理输入取自身的头部与身体倾角，避免把 360° 重置成 0° 时拉扯头发。

## 从源码重新制作

在源码根目录使用已安装项目及 C11 编译器的环境，另装 NumPy。下面的导出会重写源码目录内的模型，请在开发副本中操作。

```powershell
python -m pip install numpy
python scripts/build_renderer.py
python author/publish.py
python author/quality.py
python -m unittest discover -s tests
```

- `studio.py` 管理参数、网格、变形器和纹理图集。`portrait.py` 处理眼口和脸型，`hair.py` 管理发型，`regalia.py` 与 `flight.py` 处理饰物、角、翼和尾，`costume.py` 处理服饰、手脚。`clips.py` 输出动作、表情和播放器物理。
- `stations.py` 在每张网格的候选角度上枚举其余控制参数组合。保留进入和离开遮挡的边界，并限制可见顶点的单轴插值误差与透明度误差。相同几何数据在导出时共用一份坐标。
- `quality.py` 将常态、耗尽态和抬手叠加摆动各从 0° 到 360° 每度渲染一次，核对肩袖连接点和首尾帧，输出 `build/sweep.json`。重点复查侧脸露出、头发掩住脸颊、尾尖从裙后出现的时刻。
- 可选互验使用单独的、可合法使用的 Cubism 运行环境和 OpenGL。本次使用 live2d-py 1.1.1、PyOpenGL、NumPy，运行 `python author/check_cubism.py`。此环境仅用于核对，程序及模型压缩包均未打包 Cubism SDK。
- 绘图依据与授权情况见 `ASSETS.md`。补图和生成提示词在源码 `author/assets/` 内。背景资料可参阅 [Live2D 素材拆分](https://docs.live2d.com/zh-CHS/cubism-editor-manual/divide-the-material/) 与 [物理设置](https://docs.live2d.com/zh-CHS/cubism-editor-manual/physical-operation-setting/)。

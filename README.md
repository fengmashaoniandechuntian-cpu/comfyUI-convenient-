# ComfyUI-Wan

**下载 → 解压 → 双击，就能用 AI 生成图片和视频。**

ComfyUI-Wan 是 [ComfyUI](https://github.com/Comfy-Org/ComfyUI) 的 Windows 免安装整合包，专门为**没接触过 AI 绘画、不懂电脑**的人准备：
不用装 Python，不用敲命令，不用自己找模型。打开后左边就有现成的模板，点一下下载模型，改一句提示词，点「运行」就出结果。
熟练以后，它就是一个完整的原版 ComfyUI，所有高级功能都还在。

[English](#english) · [下载](#-下载与安装) · [第一次使用](#-第一次使用) · [常见问题](#-常见问题)

![第一次打开的样子](docs/images/first-run.png)

> 📌 **关于版本**：本整合包基于 **ComfyUI v0.37.0**（前端 1.52.7）修改而成。ComfyUI 官方已有更新的版本，
> 这里**特意没有跟进**：预设模板、侧边栏工具箱和下载器都是在 v0.37.0 上逐项测试过的，先保证"能稳定用"。
> 后续会单独升级并重新测试后再发布新版本。
> *Based on ComfyUI v0.37.0 (frontend 1.52.7). Newer upstream releases exist; this package intentionally stays on the tested version and will be upgraded in a later release.*

---

## ✨ 能做什么

| | 功能 | 需要什么 |
|---|---|---|
| 🖼 | **文字生成写实图片**（Z-Image Turbo，可以直接写中文，图里能写中文字） | NVIDIA 显卡 8 GB+ |
| 🎨 | **文字生成动漫插画**（Anima Turbo，几秒一张） | NVIDIA 显卡 6 GB+ |
| 🎬 | **文字 / 图片生成视频**（Wan 2.2，本地免费） | NVIDIA 显卡 8 GB+ |
| ☁ | **云端生成视频**（阿里云万相 3.0，画质更高） | 不需要显卡；阿里云账号，按次付费 |

和直接用原版 ComfyUI 相比，多了这些：

- **双击启动的桌面程序**：一个窗口，没有黑色命令行；关掉窗口就彻底退出，不在后台残留。
- **「预设模板」面板**：6 个调好参数的模板，每个都带中英文说明卡片；还缺什么（模型 / API Key）会直接告诉你，一个按钮解决。
- **一键下载模型**：国内走魔搭 ModelScope、海外走 Hugging Face，自动放进正确的文件夹，断网可续传，下载完自动校验文件；也可以点链接用浏览器下载。
- **阿里云百炼设置页**：一个按钮跳到官网登录拿 API Key，粘贴保存即可。Key 用 Windows 加密只保存在你自己的电脑上。
- **启动前自动检查**：显卡、硬盘空间、路径（中文路径 / OneDrive 会提醒）；没有 NVIDIA 显卡也能打开，自动切换成只用云端。
- **中英双语**：跟随 Windows 的语言。

---

## 📥 下载与安装

1. 打开本页右侧的 **[Releases](../../releases)**，下载最新版本：
   - 只有一个 `ComfyUI-Wan-win64-nvidia-版本号.7z` 时，下载它；
   - 如果分成了 `.7z.001`、`.7z.002`……**每一个都要下载**，放在同一个文件夹里。
2. 用 [7-Zip](https://www.7-zip.org/)（免费）解压：右键 `.7z`（分卷的话右键 `.7z.001`）→ **7-Zip → 解压到当前位置**。
   请放在**纯英文路径**下，例如 `D:\ComfyUI-Wan`。不要放在桌面、`C:\Program Files`、OneDrive 或带中文的文件夹里。
3. 双击文件夹里的 **`ComfyUI-Wan.exe`**。
   如果 Windows 提示「Windows 已保护你的电脑」，点 **更多信息 → 仍要运行**（程序没有购买代码签名证书，所以会有这个提示）。

> 💡 可以右键 `ComfyUI-Wan.exe` →「发送到 → 桌面快捷方式」，以后从桌面打开。

### 电脑要求

| | 要求 |
|---|---|
| 系统 | Windows 10 / 11，64 位 |
| 本地生成 | NVIDIA 显卡（建议 RTX 30 系及以上，8 GB 显存以上），[显卡驱动](https://www.nvidia.cn/drivers/)保持较新 |
| 内存 | 16 GB 以上 |
| 硬盘 | 软件约 6 GB；模型按需下载：动漫 5.6 GB / 写实图片 12 GB / 视频 18 GB。建议留出 40 GB |
| 只用云端 | 任何能上网的 Windows 电脑都行，不需要显卡 |

---

## 🚀 第一次使用

第一次打开时，左边会自动弹出 **「预设模板」** 面板，照着做：

1. **选一个模板。** 推荐先试 **「文字 → 动漫图」**：要下载的模型最小（约 5.6 GB），几秒出一张图。
2. **第一次用这个模板，点「⬇ 一键下载所需模型」**，等进度条走完（只需要下载一次）。
3. **点「打开这个模板」**，在画布上找到写着「提示词」的框，改成你想要的画面。
4. **点右上角蓝色的「运行」**。结果会显示在画布上，同时保存在程序文件夹的 `output` 里。

| 模板 | 能做什么 | 第一次需要 |
|---|---|---|
| 文字 → 图片（Z-Image） | 中文描述直接生成写实照片，图里能写中文字 | 下载约 12 GB |
| 文字 → 动漫图（Anima） | 二次元插画，几秒一张；**提示词要用英文** | 下载约 5.6 GB |
| 文字 → 视频（Wan 2.2） | 用一段话生成几秒钟的短视频 | 下载约 18 GB |
| 图片 → 视频（Wan 2.2） | 上传一张图，让它动起来 | 同上（共用） |
| 文字 → 视频（云端万相 3.0） | 云端生成，画质更高，不占显卡；**按次付费** | 填阿里云 API Key |
| 图片 → 视频（云端万相 3.0） | 云端让图片动起来；**按次付费** | 同上 |

每个模板打开后，画布左边都有一张中英文说明卡片，写了这个模板怎么用、参数改哪里。

### 使用云端万相 3.0

点左边竖排图标里的 **「Wan 工具箱」→ ② 万相 3.0**：

1. 点「前往百炼控制台」，登录阿里云账号；
2. 在控制台创建 **API Key**，在「业务空间管理」里复制 **业务空间 ID**；
3. 选择地域（默认 华北2 北京），把 Key 和 ID 粘贴回来，点「保存」。

云端每次生成都会在阿里云扣费，清晰度越高、时长越长越贵，建议先用 480P、5 秒试。费用以阿里云账单为准。

![Wan 工具箱](docs/images/toolkit.png)

### 提示词怎么写

写清楚：**主体 + 动作 + 环境 + 光线 / 风格 + 镜头**。

> 一只白色的小狗坐在木质门廊上，慢慢抬起头看向镜头，微风轻轻吹动毛发，阳光明亮，写实风格，镜头固定。

- **Anima（动漫）只认英文**，开头保留 `masterpiece, best quality, score_7, safe.`，后面用英文描述人物外貌、衣服、动作、场景。
- **Z-Image 可以直接写中文**。想让图里出现文字，用引号写出来，例如：招牌上写着“开业大吉”。
- **视频一次只写一个简单动作**，动作太复杂容易变形。文生视频里不要写「图中的人物……」（没有图片时会生成一团乱码）。
- 想要同一张图稳定复现：把「K 采样器」里的 `生成后控制` 从 `randomize` 改成 `fixed`。

---

## 📂 文件放在哪里

```
ComfyUI-Wan\
├─ ComfyUI-Wan.exe   ← 双击启动
├─ output\           ← 生成的图片和视频都在这里
├─ models\           ← 下载的模型
├─ input\            ← 上传的素材图片
├─ user_data\        ← 你的设置、API Key（已加密）、登录状态
├─ logs\             ← 出问题时，把这里的文件发给开发者
└─ ComfyUI\  python_embeded\   ← 程序本体，不用动
```

- **升级**：把新版本解压到一个新文件夹，再把旧文件夹里的 `models`、`output`、`input`、`user_data` 四个文件夹复制过去。
- **卸载**：直接删除整个文件夹，不会在电脑别处留下东西。

---

## ❓ 常见问题

**打开后一直显示「正在启动」，或者显示启动失败？**
第一次启动会慢一些（Windows 安全中心会扫描新文件），可能要一两分钟。如果显示失败，点「打开日志文件夹」，把 `logs` 里的文件发到 [Issues](../../issues)。常见原因：没有完整解压、路径里有中文、杀毒软件拦截了 `python.exe`。

**提示没有检测到 NVIDIA 显卡？**
先到 NVIDIA 官网更新显卡驱动。AMD / Intel 显卡目前只能用云端万相 3.0。

**模型下载失败 / 很慢？**
在「Wan 工具箱」里切换「下载线路」（国内优先 / 海外优先）后点「重试」，会从断开的地方继续。也可以点文件下面的浏览器链接下载，再放进它提示的文件夹（点文件夹名可以直接打开）。

**点「运行」后提示缺少模型、节点变红？**
这个模板的模型还没下载完。回到「预设模板」面板点「一键下载所需模型」；下载完按键盘 `R` 刷新。

**显存不足（out of memory）？**
把图片或视频的宽高调小，视频还可以把长度（帧数）调小。

**生成的视频一团乱码 / 很糊？**
多半是提示词太抽象或尺寸太小。用模板里的默认设置（960×544、20 步），提示词写具体的主体和动作。

**万相 3.0 报错「DataInspectionFailed」？**
这是阿里云的内容安全审核没通过：输入的图片或提示词被判定为不合规。换一张图片、去掉敏感描述再试。

**万相 3.0 其他报错？**
确认 API Key、业务空间 ID、地域属于同一个阿里云账号，并且账号已开通万相、有余额。

---

## 🧭 熟练以后

这就是完整的原版 ComfyUI（本包基于 v0.37.0，不是最新版），所有功能都可以用：

- 顶部菜单的 **「模板」** 里有官方几百个工作流（图片编辑、放大、3D、音频……），缺的模型按提示下载到 `models` 对应文件夹即可。
- 双击画布空白处可以搜索并添加节点，自己连线搭工作流。
- 想装第三方节点（自定义节点），可以把它放进 `ComfyUI\custom_nodes`，重启程序。
- 高级启动参数：在 `user_data\extra_args.txt` 里写一行（例如 `--lowvram`），下次启动生效。

ComfyUI 官方文档：<https://docs.comfy.org/>

---

## English

**Download, extract, double-click.** ComfyUI-Wan is a portable Windows build of [ComfyUI](https://github.com/Comfy-Org/ComfyUI) for complete beginners: no Python install, no console window, no hunting for model files.

- **Desktop app**: one window; closing it quits everything.
- **Templates panel**: 6 ready-made workflows (photoreal images with Z-Image, anime with Anima, local video with Wan 2.2, cloud video with Wan 3.0), each with a bilingual guide card. Each card tells you what is missing and fixes it with one button.
- **One-click model downloads** from official sources (ModelScope or Hugging Face), placed in the right folder, resumable and checksum-verified; browser links are offered too.
- **Alibaba Cloud Model Studio settings** for Wan 3.0: one button to the console; the API key is stored encrypted with Windows DPAPI on your PC only.
- **Pre-start checks** for GPU, disk space and folder path; without an NVIDIA GPU it starts in CPU mode and cloud generation still works.

**Install:** download the latest `.7z` from **[Releases](../../releases)** (download every part if it is split into `.7z.001`, `.7z.002`…), extract with [7-Zip](https://www.7-zip.org/) to a plain path such as `D:\ComfyUI-Wan`, double-click **`ComfyUI-Wan.exe`**. If SmartScreen appears: **More info → Run anyway** (the exe is not code-signed).

**First use:** the **Templates** panel opens on the left. Pick a template, click **Download the models** once, then **Open template**, edit the prompt and click the blue **Run** button. Results are saved in `output`.

**Requirements:** Windows 10/11 x64, 16 GB RAM; NVIDIA GPU with 8 GB+ VRAM for local generation (6 GB for Anima); disk: ~6 GB for the app plus 5.6–18 GB per model set. Wan 3.0 cloud runs are billed by Alibaba Cloud.

**Upgrade:** copy `models`, `output`, `input` and `user_data` into the new folder. **Uninstall:** delete the folder.

---

## 🛠 开发者 / For developers

```
launcher/        ComfyUI-Wan.exe 源码（C#，.NET Framework 4.7.2 + WebView2）
toolkit/         ComfyUI-Wan-Toolkit 自定义节点：预设模板面板、模型下载器、万相 3.0 节点与设置页
  ├─ models_catalog.json   可下载模型列表（文件、大小、SHA-256、下载源）
  ├─ templates_index.json  「预设模板」面板的分组和说明
  └─ example_workflows/    6 个模板（由 scripts/make_templates.py 生成）
build/build.ps1  组装便携包：Python 3.13（python-build-standalone）+ PyTorch 2.11 cu128 + ComfyUI + 工具包 + 启动器 → 7z
.github/         GitHub Actions：推送 v* 标签自动构建并发布 Release；手动运行发布 dev 预发布版
templates-src/   模板的原始工作流
```

- 本地构建（需要 git、7-Zip、Visual Studio Build Tools）：`pwsh build\build.ps1 -Version dev`
- 增加一个可下载的模型：在 `models_catalog.json` 加一组文件（名称、目标文件夹、字节数、SHA-256、下载地址）。
- 增加一个模板：把工作流放进 `example_workflows/`，在 `templates_index.json` 里登记，并写明它依赖哪组模型。

欢迎提 Issue 和 Pull Request。

## 📄 许可证 / License

本项目以 **GPL-3.0** 发布（与 ComfyUI 相同），见 [LICENSE](LICENSE)。安装包内的第三方组件及其许可证见 `package/THIRD_PARTY_NOTICES.txt`。

模型**不随安装包分发**，由用户从官方页面下载，遵循各自的许可证：Wan 2.2 和 Z-Image Turbo 为 Apache-2.0；Anima 为 CircleStone Labs 非商业许可（模型本身不可商用，生成的图片可以商用）。

本项目与 ComfyUI 官方、阿里云、通义实验室、CircleStone Labs 均无隶属关系。

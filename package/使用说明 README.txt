ComfyUI-Wan 使用说明（English below）
======================================

1. 双击 ComfyUI-Wan.exe 启动。
   如果 Windows 提示“已保护你的电脑”，点“更多信息”→“仍要运行”。
2. 打开后，左边会自动弹出「预设模板」面板：
   - 选一个模板，第一次用时点「一键下载所需模型」，等它下载完；
   - 下载完点「打开这个模板」；
   - 在画布里改提示词，点右上角蓝色的「运行」。
   推荐第一次先试「文字 → 动漫图」：模型最小（约 5.6 GB），几秒出一张图。
   电脑没有 NVIDIA 显卡：用云端模板，需要先在「Wan 工具箱」里填阿里云 API Key（按次付费）。
3. 生成的图片和视频在 output 文件夹。关闭窗口即完全退出。

请把整个文件夹放在纯英文路径（例如 D:\ComfyUI-Wan），不要放在桌面、OneDrive、Program Files 里。
升级：把 models、output、input、user_data 四个文件夹复制到新版本里。
出现问题：把 logs 文件夹里的文件发给开发者。

------------------------------------------------------------

ComfyUI-Wan quick start

1. Double-click ComfyUI-Wan.exe. If SmartScreen appears, click "More info" -> "Run anyway".
2. The "Templates" panel opens on the left: pick a template, click "Download the models"
   the first time, then "Open template", edit the prompt and click the blue "Run" button.
   No NVIDIA GPU? Use the cloud templates (enter your Alibaba Cloud API key in "Wan Toolkit").
3. Results are saved in the output folder. Closing the window quits everything.

Keep this folder on a plain path such as D:\ComfyUI-Wan.
To upgrade, copy models, output, input and user_data into the new version.
If something goes wrong, send the files in the logs folder.

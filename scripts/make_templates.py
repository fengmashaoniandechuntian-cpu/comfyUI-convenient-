"""Generate the preset workflows in toolkit/ComfyUI-Wan-Toolkit/example_workflows.

Run from the repo root:  python scripts/make_templates.py <source-dir>
<source-dir> holds the hand-made workflows this was derived from.
"""
import copy, json, sys
from pathlib import Path

src = Path(sys.argv[1])
out = Path("toolkit/ComfyUI-Wan-Toolkit/example_workflows")
out.mkdir(parents=True, exist_ok=True)

def set_view(wf, scale=0.75):
    """Open with the top-left of the workflow just right of the sidebar panel (~420 px wide)."""
    xs = [n["pos"][0] for n in wf["nodes"]] + [g["bounding"][0] for g in wf.get("groups", [])]
    ys = [n["pos"][1] for n in wf["nodes"]] + [g["bounding"][1] for g in wf.get("groups", [])]
    wf.setdefault("extra", {})["ds"] = {"scale": scale, "offset": [430 / scale - min(xs), 90 / scale - min(ys)]}


def save(name, wf):
    set_view(wf)
    (out / name).write_text(json.dumps(wf, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", name)

def node(wf, type_):
    return next(n for n in wf["nodes"] if n["type"] == type_)

def note(wf, text, pos, size=(420, 300)):
    nid = max(n["id"] for n in wf["nodes"]) + 1
    wf["nodes"].append({"id": nid, "type": "MarkdownNote", "pos": list(pos), "size": list(size),
                        "flags": {}, "order": 0, "mode": 0, "inputs": [], "outputs": [],
                        "properties": {}, "widgets_values": [text], "color": "#432", "bgcolor": "#653"})
    wf["last_node_id"] = max(wf.get("last_node_id", 0), nid)

base22 = json.loads((src / "Wan22-5B-画质测试.json").read_text(encoding="utf-8"))
for n in base22["nodes"]:
    if n["type"] == "MarkdownNote":
        base22["nodes"].remove(n)
        break
node(base22, "CreateVideo")["widgets_values"] = [24]

# ---- 1. Local Wan 2.2 text-to-video
t2v = copy.deepcopy(base22)
li = node(t2v, "LoadImage")
t2v["nodes"].remove(li)
t2v["links"] = [l for l in t2v["links"] if l[1] != li["id"]]
lat = node(t2v, "Wan22ImageToVideoLatent")
for i in lat["inputs"]:
    if i["name"] == "start_image":
        i["link"] = None
t2v["groups"] = [g for g in t2v["groups"] if not g["title"].startswith("For i2v")]
for g in t2v["groups"]:
    g["title"] = {"Step1 - Load models": "① 模型 Models", "Step3 - Prompt": "② 提示词 Prompt",
                  "Video Size & length": "③ 尺寸与长度 Size & length"}.get(g["title"], g["title"])
node(t2v, "SaveVideo")["widgets_values"][0] = "Wan2.2/T2V"
note(t2v, """## 本地 Wan 2.2 文生视频 · Local text-to-video

**中文**
1. 第一次使用：左侧「Wan 工具箱」→ 下载 Wan 2.2 的 3 个模型（约 17 GB）。
2. 在 **② 提示词** 的上面一个框里写画面：主体 + 动作 + 环境 + 光线 + 镜头。
3. 点右上角 **运行**。8 GB 显卡约 1–3 分钟（960×544，33 帧）。
4. 想更长：长度改 49 / 65（4 的倍数 + 1）。显存不足就调小。
5. 成片在包根目录的 `output/Wan2.2`。

**English**
1. First time: sidebar "Wan Toolkit" → download the 3 Wan 2.2 models (~17 GB).
2. Describe subject, action, scene, light and camera in the upper prompt box.
3. Click **Run**. Videos are saved to `output/Wan2.2`.
""", (-500, 0))
save("1_本地Wan2.2_文生视频_Local-Text-to-Video.json", t2v)

# ---- 2. Local Wan 2.2 image-to-video
i2v = copy.deepcopy(base22)
li = node(i2v, "LoadImage")
li["mode"] = 0
li["widgets_values"] = ["", "image"]
for g in i2v["groups"]:
    g["title"] = {"Step1 - Load models": "① 模型 Models", "Step3 - Prompt": "③ 提示词 Prompt",
                  "For i2v, use Ctrl + B to enable": "② 首帧图片 First frame",
                  "Video Size & length": "④ 尺寸与长度 Size & length"}.get(g["title"], g["title"])
node(i2v, "CLIPTextEncode")  # first positive/negative pair
for n in i2v["nodes"]:
    if n["type"] == "CLIPTextEncode" and "Positive" in (n.get("title") or ""):
        n["widgets_values"] = ["图中的人物自然地微笑，轻轻挥手，头发随微风轻轻飘动，镜头固定，动作自然流畅。"]
node(i2v, "SaveVideo")["widgets_values"][0] = "Wan2.2/I2V"
note(i2v, """## 本地 Wan 2.2 图生视频 · Local image-to-video

**中文**
1. 在 **② 首帧图片** 点「选择文件上传」，选一张图。
2. 提示词写“图里的内容怎么动”，不要写和图片无关的东西。
3. 在 **④** 把宽高改成接近图片的比例（都取 32 的倍数，如竖图 544×960）。
4. 点 **运行**。成片在 `output/Wan2.2`。

**English**
1. Upload a picture in **② First frame**.
2. Describe how the picture should move.
3. Set width/height in **④** to match the picture's aspect ratio (multiples of 32).
4. Click **Run**. Videos go to `output/Wan2.2`.
""", (-500, 0))
save("2_本地Wan2.2_图生视频_Local-Image-to-Video.json", i2v)

# ---- 3. Cloud Wan 3.0 text-to-video
w3t = json.loads((src / "Wan30-Text-to-Video.json").read_text(encoding="utf-8"))
node(w3t, "SaveVideo")["widgets_values"][0] = "Wan3.0/T2V"
note(w3t, """## 云端万相 3.0 文生视频 · Cloud text-to-video

**中文**
1. 第一次使用：左侧「Wan 工具箱」→ 前往百炼控制台登录，创建 API Key，填好业务空间 ID 并保存。
2. 改提示词，点 **运行**。云端排队生成，通常需要几分钟。
3. **每次运行都会在阿里云计费**（清晰度、时长、声音越高越贵）。建议先用 480P、5 秒试。
4. 成片在 `output/Wan3.0`。

**English**
1. First time: sidebar "Wan Toolkit" → open the Model Studio console, create an API key, save it with your Workspace ID.
2. Edit the prompt and click **Run**; cloud generation usually takes a few minutes.
3. **Every run is billed by Alibaba Cloud.** Start with 480P / 5 s.
""", (80, 430), (430, 300))
save("3_云端Wan3.0_文生视频_Cloud-Text-to-Video.json", w3t)

# ---- 4. Cloud Wan 3.0 image-to-video
w3i = json.loads((src / "Wan30-ComfyUI-Image-to-Video.json").read_text(encoding="utf-8"))
for n in list(w3i["nodes"]):
    if n["type"] == "MarkdownNote":
        w3i["nodes"].remove(n)
sv = node(w3i, "SaveVideo")
sv["widgets_values"][0] = "Wan3.0/I2V"
note(w3i, """## 云端万相 3.0 图生视频 · Cloud image-to-video

**中文**
1. 第一次使用：左侧「Wan 工具箱」里填好 API Key 和业务空间 ID。
2. 在左边「加载图像」上传首帧图片，按需修改提示词（描述图片怎么动）。
3. 需要指定结尾画面时，再加一个「加载图像」连到 last_frame。
4. 点 **运行**。**每次运行都会在阿里云计费。** 成片在 `output/Wan3.0`。

**English**
1. First time: enter the API key and Workspace ID in the "Wan Toolkit" sidebar.
2. Upload the first frame in "Load Image" and describe the motion.
3. Optional: connect another "Load Image" to last_frame for the ending frame.
4. Click **Run**. **Every run is billed by Alibaba Cloud.**
""", (48, 485), (330, 330))
save("4_云端Wan3.0_图生视频_Cloud-Image-to-Video.json", w3i)

# ---- 5. Local Z-Image Turbo text-to-image (flattened from the official int8 template)
zt = json.loads((src / "image_z_image_turbo_int8.json").read_text(encoding="utf-8"))
sg = zt["definitions"]["subgraphs"][0]
nodes = copy.deepcopy(sg["nodes"])
for n in nodes:
    n.pop("properties", None)
    n["properties"] = {"Node name for S&R": n["type"]}
    for i in n.get("inputs", []):
        if i.get("link") is not None and any(l["id"] == i["link"] and l["origin_id"] == -10 for l in sg["links"]):
            i["link"] = None
links = [[l["id"], l["origin_id"], l["origin_slot"], l["target_id"], l["target_slot"], l["type"]]
         for l in sg["links"] if l["origin_id"] != -10 and l["target_id"] != -20]
save_id, save_link = 9, 16
links.append([save_link, 8, 0, save_id, 0, "IMAGE"])
nodes.append({"id": save_id, "type": "SaveImage", "pos": [1250, 120], "size": [520, 560], "flags": {}, "order": 20, "mode": 0,
              "inputs": [{"name": "images", "type": "IMAGE", "link": save_link}], "outputs": [],
              "properties": {"Node name for S&R": "SaveImage"}, "widgets_values": ["Z-Image/z-image"]})
byid = {n["id"]: n for n in nodes}
byid[27]["widgets_values"] = ["一只橘色的小猫趴在木质窗台上，窗外是下雨的城市夜景，霓虹灯倒映在玻璃上，暖色台灯光，照片级写实，浅景深，细节丰富"]
byid[27]["title"] = "提示词 Prompt（可以直接写中文）"
byid[13]["widgets_values"] = [1024, 1024, 1]
# simple left-to-right layout
layout = {28: (0, 0), 30: (0, 160), 29: (0, 320), 11: (380, 0), 27: (380, 160), 33: (380, 480),
          13: (380, 600), 3: (820, 0), 8: (820, 520)}
for nid, (x, y) in layout.items():
    byid[nid]["pos"] = [x, y]
byid[27]["size"] = [400, 280]
zw = {"id": "a1b2c3d4-0005-4000-8000-000000000005", "revision": 0, "last_node_id": 40, "last_link_id": 80,
      "nodes": nodes, "links": links, "groups": [], "config": {}, "extra": {"ds": {"scale": 0.8, "offset": [560, 80]}}, "version": 0.4}
note(zw, """## 本地 Z-Image Turbo 文生图 · Local text-to-image

**中文**
1. 第一次使用：左侧「Wan 工具箱」→ 下载 **Z-Image Turbo** 的 3 个模型（约 12 GB）。
2. 在「提示词」框里**直接写中文**：主体 + 场景 + 光线 + 风格。想让图里出现文字，用引号写出来，例如 招牌上写着“开业大吉”。
3. 点右上角 **运行**，8 GB 显卡一张大约几十秒。成片在 `output/Z-Image`。
4. 宽高在「EmptySD3LatentImage」里改，常用 1024×1024、832×1216（竖图）、1216×832（横图）。

**English**
1. First time: sidebar "Wan Toolkit" → download the 3 **Z-Image Turbo** files (~12 GB).
2. Write the prompt (Chinese or English), then click **Run**. Images go to `output/Z-Image`.
""", (-500, 0), (440, 340))
save("5_本地Z-Image_文生图_Local-Text-to-Image.json", zw)

# ---- 6. Local Anima Turbo anime text-to-image
an = json.loads((src / "Anima-Turbo-8GB.json").read_text(encoding="utf-8"))
for n in an["nodes"]:
    if n["type"] == "PreviewImage":
        n["type"] = "SaveImage"
        n["properties"] = {"Node name for S&R": "SaveImage"}
        n["widgets_values"] = ["Anima/anima"]
    if n["type"] == "CLIPTextEncode" and n["widgets_values"][0].startswith("masterpiece"):
        n["title"] = "提示词 Prompt（必须用英文）"
        n["widgets_values"] = ["masterpiece, best quality, score_7, safe. 1girl, solo. An anime girl with long silver hair and blue eyes, wearing a white hoodie, sitting by a window in a cozy room, warm afternoon sunlight, smiling at the viewer."]
    if n["type"] == "CLIPTextEncode" and n["widgets_values"][0].startswith("worst"):
        n["title"] = "不想要的内容 Negative"
for n in list(an["nodes"]):
    if n["type"] == "MarkdownNote":
        an["nodes"].remove(n)
note(an, """## 本地 Anima 动漫文生图 · Local anime text-to-image

**中文**
1. 第一次使用：左侧「Wan 工具箱」→ 下载 **Anima Turbo** 的 3 个模型（约 5.6 GB）。
2. 提示词**必须用英文**（这个模型看不懂中文）。保留开头的 `masterpiece, best quality, score_7, safe.`，后面写：人物外貌、衣服、动作、场景、光线。不会写英文可以先用翻译软件。
3. 点 **运行**，几秒一张。成片在 `output/Anima`。
4. 想让结果固定下来：把 KSampler 里的 `control_after_generate` 改成 `fixed`。

**English**
1. First time: download the 3 **Anima Turbo** files (~5.6 GB) in the "Wan Toolkit" sidebar.
2. Prompts must be in English (Danbooru tags work). Click **Run**; images go to `output/Anima`.
""", (-520, 0), (460, 340))
save("6_本地Anima_动漫文生图_Local-Anime-Image.json", an)

import base64
import io
import json
import logging
import os
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

import requests
from PIL import Image

import comfy.model_management
from comfy_api.latest import InputImpl

from . import settings_store
from .settings_store import REGIONS

LOGGER = logging.getLogger(__name__)


def connection_settings():
    cfg = settings_store.load_wan3()
    workspace, region, key = cfg["workspace"], cfg["region"], cfg["key"]
    if not key:
        raise RuntimeError(
            "尚未填写百炼 API Key：请在左侧边栏「Wan 工具箱」的「② 万相 3.0」中填写（点“前往百炼控制台”登录并创建 API Key）。\n"
            "Bailian API key is not set. Open \"Wan Toolkit\" in the left sidebar, section ② "
            "(create a key in the Alibaba Cloud Model Studio console)."
        )
    if not re.fullmatch(r"[A-Za-z0-9-]{1,63}", workspace):
        raise RuntimeError(
            "尚未填写百炼业务空间 ID（在百炼控制台「业务空间管理」中查看）。\n"
            "Bailian workspace ID is missing (see \"Workspace management\" in the Model Studio console)."
        )
    if region not in REGIONS:
        raise RuntimeError(f"不支持的地域 / Unsupported region: {region}")
    return f"https://{workspace}.{region}.maas.aliyuncs.com/api/v1", key


def image_as_data_url(batch):
    if len(batch) != 1:
        raise ValueError("每个首帧/尾帧输入需要恰好一张图片。")
    pixels = batch[0].detach().cpu().clamp(0, 1).mul(255).byte().numpy()
    image = Image.fromarray(pixels).convert("RGB")
    width, height = image.size
    if min(width, height) < 240 or max(width, height) > 8000 or max(width, height) > min(width, height) * 8:
        raise ValueError("首帧/尾帧每边须为 240–8000 像素，长边不得超过短边 8 倍。")
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=95)
    if buffer.tell() > 20_000_000:
        raise ValueError("首帧/尾帧压缩后超过 20 MB，请缩小图片。")
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def api_json(session, method, url, **kwargs):
    try:
        response = session.request(method, url, timeout=(15, 90), allow_redirects=False, **kwargs)
    except requests.RequestException:
        if method == "POST":
            raise RuntimeError("提交连接中断，百炼可能已接收任务。请先在百炼控制台确认，再决定是否重跑。") from None
        raise RuntimeError("查询任务时连接百炼失败。") from None

    try:
        payload = response.json()
    except ValueError:
        raise RuntimeError(f"百炼返回了非 JSON 响应（HTTP {response.status_code}）。") from None
    if not response.ok or response.is_redirect or payload.get("code"):
        code = payload.get("code") or str(response.status_code)
        request_id = payload.get("request_id", "未知")
        action = "提交任务" if method == "POST" else "查询任务"
        message = " ".join(str(payload.get("message") or "").split())
        key = session.headers.get("Authorization", "").removeprefix("Bearer ")
        if key:
            message = message.replace(key, "[已隐藏]")
        message = re.sub(r"sk-[A-Za-z0-9_.-]{16,}", "[已隐藏]", message)[:500]
        detail = f"百炼返回：{message}" if message else "请检查地域、业务空间和模型权限。"
        raise RuntimeError(
            f"百炼{action}失败（HTTP {response.status_code}，{code}，请求 ID {request_id}）。{detail}"
        )
    return payload.get("output", {})


def wait_for_video(session, base, task_id):
    deadline = time.monotonic() + 20 * 60
    while time.monotonic() < deadline:
        for _ in range(15):
            comfy.model_management.throw_exception_if_processing_interrupted()
            time.sleep(1)
        status = api_json(session, "GET", f"{base}/tasks/{task_id}")
        state = status.get("task_status")
        if state == "SUCCEEDED" and status.get("video_url"):
            return status["video_url"]
        if state not in {"PENDING", "RUNNING"}:
            raise RuntimeError(f"百炼任务结束（{state}，错误码 {status.get('code', '无')}，任务 ID {task_id}）。")
    raise RuntimeError(f"等待百炼任务超时。到百炼控制台查看该任务，任务 ID {task_id}。")


def download_video(url):
    if urlsplit(url).scheme != "https" or not urlsplit(url).hostname:
        raise RuntimeError("百炼返回了无效的成片链接。")
    data = io.BytesIO()
    try:
        with requests.get(url, stream=True, timeout=(15, 90), allow_redirects=False) as response:
            if response.status_code != 200:
                raise RuntimeError(f"下载成片失败（HTTP {response.status_code}）。")
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                comfy.model_management.throw_exception_if_processing_interrupted()
                data.write(chunk)
    except requests.RequestException:
        raise RuntimeError("连接百炼成片地址失败，请用控制台中的任务记录取回成片。") from None
    if data.tell() == 0:
        raise RuntimeError("百炼返回的成片为空。")
    data.seek(0)
    return InputImpl.VideoFromFile(data)


class Wan3BailianVideo:
    CATEGORY = "video/Wan 3.0"
    FUNCTION = "generate"
    RETURN_TYPES = ("VIDEO",)
    DESCRIPTION = "直连阿里云百炼。可连接一张首帧图或首尾帧图。不接图时按提示词生成视频。"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (["wan3.0-video", "wan3.0-video-prime"],),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "resolution": (["480P", "720P", "1080P"],),
                "ratio": (["adaptive", "16:9", "9:16", "4:3", "3:4", "1:1", "21:9"],),
                "duration": ("INT", {"default": 5, "min": 2, "max": 30}),
                "audio": ("BOOLEAN", {"default": False}),
            },
            "optional": {
                "first_frame": ("IMAGE",),
                "last_frame": ("IMAGE",),
                "prompt_extend": ("BOOLEAN", {"default": True}),
                "seed": ("INT", {"default": -1, "min": -1, "max": 2147483647, "control_after_generate": False}),
                "watermark": ("BOOLEAN", {"default": False}),
            },
        }

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")

    def generate(
        self, model, prompt, resolution, ratio, duration, audio,
        first_frame=None, last_frame=None, prompt_extend=True, seed=-1, watermark=False,
    ):
        base, key = connection_settings()
        if last_frame is not None and first_frame is None:
            raise ValueError("使用尾帧时，请同时连接首帧。")
        prompt = prompt.strip()
        if not prompt:
            raise ValueError("请输入视频提示词。")
        inputs = {"prompt": prompt}
        media = [
            {"type": kind, "url": image_as_data_url(image)}
            for kind, image in (("first_frame", first_frame), ("last_frame", last_frame))
            if image is not None
        ]
        if media:
            inputs["media"] = media

        request = {
            "model": model,
            "input": inputs,
            "parameters": {
                "resolution": resolution,
                "ratio": ratio,
                "duration": duration,
                "audio": audio,
                "prompt_extend": prompt_extend,
                "seed": seed,
                "watermark": watermark,
            },
        }
        with requests.Session() as session:
            session.headers.update({"Authorization": f"Bearer {key}"})
            output = api_json(
                session, "POST", f"{base}/services/aigc/video-generation/video-synthesis",
                json=request, headers={"X-DashScope-Async": "enable"},
            )
            task_id = output.get("task_id")
            if not task_id or not re.fullmatch(r"[A-Za-z0-9_-]+", task_id):
                raise RuntimeError("百炼没有返回可查询的任务 ID，请先检查百炼控制台。")
            LOGGER.info("Wan 3.0 Bailian task ID: %s", task_id)
            video_url = wait_for_video(session, base, task_id)
        return (download_video(video_url),)


NODE_CLASS_MAPPINGS = {"Wan3BailianVideo": Wan3BailianVideo}
NODE_DISPLAY_NAME_MAPPINGS = {"Wan3BailianVideo": "Wan 3.0 Video (Bailian API)"}


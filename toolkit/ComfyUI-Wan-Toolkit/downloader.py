"""Model downloader: official sources, resume, SHA-256 check, saved straight into models/<folder>.

Sources are tried in order: ModelScope first for users in mainland China, else Hugging Face first. A partial
download is kept as <name>.part and resumed with an HTTP Range request. The file is
only renamed to its final name after the SHA-256 matches the catalog.
"""

import hashlib
import json
import logging
import os
import shutil
import threading
import time
from pathlib import Path

import requests

import folder_paths

LOGGER = logging.getLogger(__name__)
CATALOG_FILE = Path(__file__).with_name("models_catalog.json")
CHUNK = 4 * 1024 * 1024

_lock = threading.Lock()
_jobs = {}  # name -> dict(state, done, total, error, source, cancel(Event))


def catalog():
    return json.loads(CATALOG_FILE.read_text(encoding="utf-8"))


def _files():
    for group in catalog()["groups"]:
        for f in group["files"]:
            yield f


def _find(name):
    return next((f for f in _files() if f["name"] == name), None)


def target_path(f) -> Path:
    return Path(folder_paths.models_dir) / f["folder"] / f["name"]


def _installed(f) -> bool:
    if target_path(f).is_file():
        return True
    try:  # also accept the file in any other configured models folder
        return folder_paths.get_full_path(f["folder"], f["name"]) is not None
    except Exception:
        return False


def status():
    result = {}
    with _lock:
        for f in _files():
            job = _jobs.get(f["name"])
            part = target_path(f).with_name(f["name"] + ".part")
            if job and job["state"] in ("downloading", "verifying", "queued"):
                entry = {k: job[k] for k in ("state", "done", "total", "source")}
                entry["speed"] = job.get("speed", 0)
            elif _installed(f):
                entry = {"state": "installed"}
            elif job and job["state"] == "error":
                entry = {"state": "error", "error": job["error"],
                         "done": part.stat().st_size if part.is_file() else 0, "total": f["size"]}
            else:
                entry = {"state": "missing", "done": part.stat().st_size if part.is_file() else 0, "total": f["size"]}
            result[f["name"]] = entry
    return result


def _ordered(sources, prefer):
    """prefer='cn' tries ModelScope first (faster in mainland China), otherwise Hugging Face first."""
    cn = [u for u in sources if "modelscope" in u]
    other = [u for u in sources if "modelscope" not in u]
    return cn + other if prefer == "cn" else other + cn


def start(name, prefer="global"):
    f = _find(name)
    if not f:
        raise KeyError(name)
    with _lock:
        job = _jobs.get(name)
        if job and job["state"] in ("downloading", "verifying", "queued"):
            return
        if _installed(f):
            return
        _jobs[name] = {"state": "queued", "done": 0, "total": f["size"], "error": "",
                       "source": "", "speed": 0, "cancel": threading.Event()}
    f = dict(f, sources=_ordered(f["sources"], prefer))
    threading.Thread(target=_run, args=(f,), daemon=True, name=f"wan-dl-{name}").start()


def cancel(name):
    with _lock:
        job = _jobs.get(name)
        if job:
            job["cancel"].set()


def _set(name, **kw):
    with _lock:
        _jobs[name].update(kw)


def _run(f):
    name = f["name"]
    job = _jobs[name]
    target = target_path(f)
    part = target.with_name(name + ".part")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        need = f["size"] - (part.stat().st_size if part.is_file() else 0)
        free = shutil.disk_usage(target.parent).free
        if free < need + 512 * 1024 * 1024:
            raise RuntimeError(f"磁盘空间不足 / Not enough disk space: need {need / 1e9:.1f} GB, free {free / 1e9:.1f} GB")

        errors = []
        for url in f["sources"]:
            if job["cancel"].is_set():
                break
            host = url.split("/")[2]
            try:
                _download(url, part, f, job)
                break
            except _Cancelled:
                break
            except Exception as exc:  # try the next source
                errors.append(f"{host}: {exc}")
                LOGGER.warning("Wan Toolkit: download of %s from %s failed: %s", name, host, exc)
        if job["cancel"].is_set():
            _set(name, state="error", error="已取消 / Cancelled")
            return
        if not part.is_file() or part.stat().st_size != f["size"]:
            raise RuntimeError(_friendly(errors))

        _set(name, state="verifying")
        digest = hashlib.sha256()
        with open(part, "rb") as fh:
            for chunk in iter(lambda: fh.read(CHUNK), b""):
                if job["cancel"].is_set():
                    _set(name, state="error", error="已取消 / Cancelled")
                    return
                digest.update(chunk)
        if digest.hexdigest() != f["sha256"]:
            part.unlink(missing_ok=True)
            raise RuntimeError("校验失败，文件已删除，请重新下载 / Checksum mismatch, file removed - please retry")
        os.replace(part, target)
        _set(name, state="done")
        LOGGER.info("Wan Toolkit: %s installed to %s", name, target)
    except Exception as exc:
        _set(name, state="error", error=str(exc)[:400])


def _friendly(errors):
    """Plain-language message for beginners, with a short technical hint at the end."""
    text = " ".join(errors)
    if any(k in text for k in ("ConnectionError", "Max retries", "proxy", "Proxy", "timed out", "Timeout", "NameResolution", "getaddrinfo")):
        msg = ("下载失败：连不上模型网站。请检查网络后点「重试」；一直失败的话，在「Wan 工具箱」里换一个下载线路，或用文件下面的浏览器链接下载。"
               " / Download failed: cannot reach the model site. Check your network and retry, switch the download source, or use the browser links.")
    elif "HTTP 4" in text:
        msg = "下载失败：网站拒绝了请求（文件可能已改名或需要登录）。请用「模型主页」按钮到官网手动下载。 / Download refused by the site; please download from the model page."
    elif "HTTP 5" in text:
        msg = "下载失败：模型网站暂时出错，请稍后点「重试」。 / The model site had a temporary error; retry later."
    elif errors:
        msg = "下载中断，请点「重试」，会从断开的位置继续。 / Download interrupted; retry to continue where it stopped."
    else:
        msg = "下载未完成 / Download incomplete"
    detail = errors[0][:120] if errors else ""
    return msg + (f" / {detail}" if detail else "")


class _Cancelled(Exception):
    pass


def _download(url, part, f, job):
    name = f["name"]
    have = part.stat().st_size if part.is_file() else 0
    if have > f["size"]:
        part.unlink()
        have = 0
    if have == f["size"]:
        return
    headers = {"User-Agent": "ComfyUI-Wan-Toolkit"}
    if have:
        headers["Range"] = f"bytes={have}-"
    host = url.split("/")[2]
    _set(name, state="downloading", done=have, source=host, error="")
    with requests.get(url, headers=headers, stream=True, timeout=(20, 60), allow_redirects=True) as r:
        if r.status_code == 200 and have:
            have = 0  # server ignored Range: start over
            mode = "wb"
        elif r.status_code == 206:
            mode = "ab"
        elif r.status_code == 200:
            mode = "wb"
        else:
            raise RuntimeError(f"HTTP {r.status_code}")
        last_t, last_n = time.monotonic(), have
        with open(part, mode) as out:
            for chunk in r.iter_content(chunk_size=CHUNK):
                if job["cancel"].is_set():
                    raise _Cancelled()
                if not chunk:
                    continue
                out.write(chunk)
                have += len(chunk)
                now = time.monotonic()
                if now - last_t >= 1:
                    _set(name, done=have, speed=int((have - last_n) / (now - last_t)))
                    last_t, last_n = now, have
        _set(name, done=have)
    if have != f["size"]:
        raise RuntimeError(f"连接中断 / Connection dropped at {have}/{f['size']}")

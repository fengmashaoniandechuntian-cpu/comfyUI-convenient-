"""ComfyUI-Wan-Toolkit: Wan 2.2 (local) and Wan 3.0 (Alibaba Cloud Bailian) helpers.

- Node "Wan 3.0 Video (Bailian API)"
- Preset workflows in ./example_workflows (sidebar "Templates" tab, also in ComfyUI's Templates dialog)
- Sidebar "Wan Toolkit" tab: model downloads, Bailian API key / workspace / region, shortcuts
"""

import json
import logging
import re
from pathlib import Path

from .wan3_bailian import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS
from . import settings_store

WEB_DIRECTORY = "./web"
__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]

LOGGER = logging.getLogger(__name__)


def _mask(key: str) -> str:
    if not key:
        return ""
    return key[:3] + "…" + key[-4:] if len(key) > 10 else "…"


def _templates_index():
    return json.loads((Path(__file__).parent / "templates_index.json").read_text(encoding="utf-8"))


def _register_routes():
    try:
        from aiohttp import web
        from server import PromptServer
    except Exception:  # running outside ComfyUI (tests)
        return
    routes = PromptServer.instance.routes

    @routes.get("/wan_toolkit/wan3/settings")
    async def get_settings(request):
        try:
            cfg = settings_store.load_wan3()
            error = ""
        except RuntimeError as exc:
            cfg, error = {"workspace": "", "region": "cn-beijing", "key": ""}, str(exc)
        # The key itself is never sent back to the page.
        return web.json_response({
            "workspace": cfg["workspace"],
            "region": cfg["region"],
            "has_key": bool(cfg["key"]),
            "key_hint": _mask(cfg["key"]),
            "regions": list(settings_store.REGIONS),
            "error": error,
        })

    @routes.post("/wan_toolkit/wan3/settings")
    async def post_settings(request):
        try:
            body = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "invalid json"}, status=400)
        workspace = str(body.get("workspace", "")).strip()
        region = str(body.get("region", "")).strip()
        key = body.get("key")
        if workspace and not re.fullmatch(r"[A-Za-z0-9-]{1,63}", workspace):
            return web.json_response({"ok": False, "error": "workspace"}, status=400)
        if region not in settings_store.REGIONS:
            return web.json_response({"ok": False, "error": "region"}, status=400)
        if key is not None:
            key = str(key).strip()
            if key and not re.fullmatch(r"[A-Za-z0-9_.\-]{8,200}", key):
                return web.json_response({"ok": False, "error": "key"}, status=400)
            if not key:
                key = None  # empty field = keep the saved key
        try:
            settings_store.save_wan3(workspace=workspace, region=region, key=key)
        except Exception as exc:
            LOGGER.warning("Saving Wan 3.0 settings failed: %s", type(exc).__name__)
            return web.json_response({"ok": False, "error": "save"}, status=500)
        return web.json_response({"ok": True})

    # ---------------- models

    @routes.get("/wan_toolkit/models")
    async def get_models(request):
        from . import downloader
        return web.json_response({"catalog": downloader.catalog(), "status": downloader.status()})

    @routes.post("/wan_toolkit/models/{action}")
    async def post_models(request):
        from . import downloader
        action = request.match_info["action"]
        try:
            body = await request.json()
            name = str(body.get("name", ""))
            prefer = "cn" if body.get("prefer") == "cn" else "global"
        except Exception:
            return web.json_response({"ok": False}, status=400)
        try:
            if action == "download":
                downloader.start(name, prefer)
            elif action == "cancel":
                downloader.cancel(name)
            else:
                return web.json_response({"ok": False}, status=404)
        except KeyError:
            return web.json_response({"ok": False, "error": "unknown model"}, status=404)
        return web.json_response({"ok": True})

    # ---------------- preset templates

    @routes.get("/wan_toolkit/templates")
    async def list_templates(request):
        from . import downloader
        index = _templates_index()
        status = downloader.status()
        groups = {g["id"]: g for g in downloader.catalog()["groups"]}
        try:
            cfg = settings_store.load_wan3()
            cloud_ready = bool(cfg["key"] and cfg["workspace"])
        except Exception:
            cloud_ready = False
        items = []
        for tpl in index["templates"]:
            item = {k: v for k, v in tpl.items() if k != "file"}
            if tpl["kind"] == "cloud":
                item["ready"] = cloud_ready
            else:
                files = groups[tpl["group"]]["files"]
                item["ready"] = all(status[f["name"]]["state"] == "installed" for f in files)
                item["size"] = sum(f["size"] for f in files)
                item["group_title"] = groups[tpl["group"]]["title"]
            items.append(item)
        return web.json_response({"sections": index["sections"], "templates": items})

    @routes.get("/wan_toolkit/templates/{tid}")
    async def get_template(request):
        tpl = next((t for t in _templates_index()["templates"] if t["id"] == request.match_info["tid"]), None)
        if not tpl:
            return web.json_response({"ok": False}, status=404)
        path = Path(__file__).parent / "example_workflows" / tpl["file"]
        return web.json_response({"name": Path(tpl["file"]).stem, "workflow": json.loads(path.read_text(encoding="utf-8"))})

    # ---------------- open folders in Explorer (fixed locations only)

    @routes.post("/wan_toolkit/open/{which}")
    async def open_folder(request):
        import os
        import folder_paths
        from . import downloader
        which = request.match_info["which"]
        path = {"models": folder_paths.models_dir,
                "output": folder_paths.get_output_directory(),
                "input": folder_paths.get_input_directory()}.get(which)
        if not path:
            return web.json_response({"ok": False}, status=404)
        sub = request.query.get("sub", "")
        if which == "models" and sub:
            if sub not in {f["folder"] for g in downloader.catalog()["groups"] for f in g["files"]}:
                return web.json_response({"ok": False}, status=400)
            path = os.path.join(path, sub)
        os.makedirs(path, exist_ok=True)
        if hasattr(os, "startfile"):
            os.startfile(path)
        return web.json_response({"ok": True})


_register_routes()

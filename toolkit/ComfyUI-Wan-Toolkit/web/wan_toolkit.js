// ComfyUI-Wan-Toolkit: two sidebar tabs added on top of the stock ComfyUI interface.
//   "预设模板 / Templates"  – ready-made workflows, one click to open, one click to fetch their models
//   "Wan 工具箱 / Toolkit"  – model downloads, Wan 3.0 (Bailian) API settings, shortcuts
// Nothing in the original UI is changed.
import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const DOCS_URL = "https://github.com/fengmashaoniandechuntian-cpu/comfyUI-convenient-#readme";
const TAB_TEMPLATES = "wan-templates";
const TAB_TOOLKIT = "wan-toolkit";
const FIRST_RUN_KEY = "wanToolkit.firstRunDone.v1";
const ROUTE_KEY = "wanToolkit.downloadRoute";

function isZh() {
  let locale = "";
  try { locale = app.ui?.settings?.getSettingValue?.("Comfy.Locale") || ""; } catch (e) { /* ignore */ }
  return (locale || navigator.language || "en").toLowerCase().startsWith("zh");
}

const TEXT = {
  tabTemplates: ["预设模板", "Templates"],
  tabToolkit: ["Wan 工具箱", "Wan Toolkit"],
  // templates tab
  stepsTitle: ["三步上手", "Get started in 3 steps"],
  step1: ["① 在下面选一个模板，点「打开」", "① Pick a template below and click “Open”"],
  step2: ["② 在画布里找到「提示词」框，写你想要的画面", "② Find the prompt box on the canvas and describe what you want"],
  step3: ["③ 点右上角蓝色的「运行」按钮，等结果出来", "③ Click the blue “Run” button at the top right and wait"],
  firstTip: [
    "第一次用？推荐先试「文字 → 动漫图」：要下载的模型最小（约 5.6 GB），几秒出一张图。电脑没有 NVIDIA 显卡的话，请用最下面的云端模板。",
    "New here? Try “Text → anime image” first: smallest download (~5.6 GB), an image in seconds. No NVIDIA GPU? Use the cloud templates at the bottom.",
  ],
  readyBadge: ["✓ 可以直接用", "✓ Ready"],
  needModels: ["需要先下载模型（只需一次，约 {size}）", "Download models first (once, about {size})"],
  needKey: ["需要先填写阿里云 API Key（只需一次）", "Enter your Alibaba Cloud API key first (once)"],
  open: ["打开这个模板", "Open template"],
  openAnyway: ["先打开看看", "Open anyway"],
  getModels: ["⬇ 一键下载所需模型", "⬇ Download the models"],
  goKey: ["去填写 API Key", "Enter API key"],
  downloading: ["正在下载 {pct}%（{done} / {total}）", "Downloading {pct}% ({done} / {total})"],
  verifyingAll: ["正在校验文件…", "Verifying files…"],
  loaded: ["模板已打开", "Template opened"],
  loadedDetail: ["改好提示词后，点右上角的「运行」。", "Edit the prompt, then click “Run” at the top right."],
  loadFailed: ["打开模板失败：", "Could not open the template: "],
  welcome: [
    "# 👋 欢迎使用 ComfyUI Wan\n\n**请看左边的「预设模板」面板**（左侧竖排图标里的 🖼 图标）。\n\n1. 选一个模板，点「打开这个模板」\n2. 第一次用某个模板时，先点「一键下载所需模型」，等它下载完\n3. 在画布里改提示词，点右上角蓝色的 **运行**\n\n生成的图片和视频都保存在程序文件夹里的 `output` 文件夹。\n\n---\n\n**Welcome!** Open the **Templates** panel on the left, pick a template, download its models once, edit the prompt and click **Run**.",
    "# 👋 Welcome to ComfyUI Wan\n\n**Open the “Templates” panel on the left.**\n\n1. Pick a template and click “Open template”\n2. The first time, click “Download the models” and wait\n3. Edit the prompt on the canvas and click the blue **Run** button\n\nResults are saved in the `output` folder next to the program.",
  ],
  // toolkit tab
  modelsHeader: ["① 模型下载（本地生成用）", "① Model downloads (for local generation)"],
  modelsIntro: [
    "点「全部下载」，程序会自动下载并放到正确的文件夹，断网后可以继续下载。也可以点文件下面的链接用浏览器下载，再手动放进对应文件夹。",
    "Click “Download all”: files are fetched and placed in the right folder automatically, and downloads can resume. You can also use the browser links and put the files into the folder shown.",
  ],
  route: ["下载线路", "Download source"],
  routeCn: ["国内优先（魔搭 ModelScope）", "China first (ModelScope)"],
  routeGlobal: ["海外优先（Hugging Face）", "Global first (Hugging Face)"],
  apiHeader: ["② 万相 3.0 云端生成（阿里云百炼）", "② Wan 3.0 cloud generation (Alibaba Cloud Model Studio)"],
  apiIntro: [
    "云端生成按次计费，费用以百炼账单为准。第一次使用：① 点下面的按钮登录百炼控制台；② 创建 API Key；③ 在“业务空间管理”里复制业务空间 ID；④ 填到下面并保存。",
    "Cloud generation is billed per task by Alibaba Cloud. First time: (1) sign in to the Model Studio console, (2) create an API key, (3) copy your Workspace ID, (4) paste them below and save.",
  ],
  openConsole: ["前往百炼控制台（登录并创建 API Key）", "Open Model Studio console (sign in, create API key)"],
  region: ["地域", "Region"],
  workspace: ["业务空间 ID", "Workspace ID"],
  key: ["API Key", "API key"],
  keyPlaceholderNew: ["粘贴 sk- 开头的 API Key", "Paste your API key (starts with sk-)"],
  keyPlaceholderSaved: ["已保存（{hint}），留空则保持不变", "Saved ({hint}); leave empty to keep it"],
  save: ["保存", "Save"],
  saved: ["已保存。现在可以使用云端模板了。", "Saved. You can now use the cloud templates."],
  failed: ["保存失败：", "Save failed: "],
  badWorkspace: ["业务空间 ID 格式不对", "Invalid workspace ID"],
  badKey: ["API Key 格式不对", "Invalid API key"],
  keyNote: [
    "API Key 只加密保存在本机（Windows 加密），不会显示出来，也不会上传到别处。",
    "The key is stored only on this computer, encrypted by Windows, and is never shown again.",
  ],
  shortcutsHeader: ["③ 快捷入口", "③ Shortcuts"],
  download: ["下载", "Download"],
  resume: ["继续下载", "Resume"],
  cancel: ["取消", "Cancel"],
  retry: ["重试", "Retry"],
  installed: ["✓ 已安装", "✓ Installed"],
  verifying: ["正在校验文件…", "Verifying…"],
  queued: ["排队中…", "Queued…"],
  from: ["来源", "from"],
  downloadAll: ["全部下载", "Download all"],
  officialPage: ["模型主页", "Model page"],
  browserLinks: ["浏览器下载：", "Browser download: "],
  putInto: ["下载后放进", "then put it in"],
  modelsDone: ["模型已就绪。如果节点里的下拉框没更新，按键盘 R 刷新。", "Models ready. If a node's list is not updated, press R to refresh."],
  openOutput: ["打开成片文件夹（output）", "Open output folder"],
  openModels: ["打开模型文件夹（models）", "Open models folder"],
  openInput: ["打开素材文件夹（input）", "Open input folder"],
  docs: ["使用说明（网页）", "User guide (web)"],
  regionNames: {
    "cn-beijing": ["华北2（北京）", "China (Beijing)"],
    "cn-hongkong": ["中国香港", "China (Hong Kong)"],
    "ap-southeast-1": ["新加坡", "Singapore"],
    "ap-northeast-1": ["日本（东京）", "Japan (Tokyo)"],
    "eu-central-1": ["德国（法兰克福）", "Germany (Frankfurt)"],
    "us-east-1": ["美国（弗吉尼亚）", "US (Virginia)"],
  },
};

function t(key, vars) {
  const pair = TEXT[key];
  let s = pair ? pair[isZh() ? 0 : 1] : key;
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.replace(`{${k}}`, v);
  return s;
}

function pick(pair) { return Array.isArray(pair) ? pair[isZh() ? 0 : 1] : pair; }

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "style") Object.assign(node.style, v);
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v);
  }
  for (const c of children) if (c !== null && c !== undefined) node.append(c);
  return node;
}

const css = {
  wrap: { padding: "12px 14px", display: "flex", flexDirection: "column", gap: "10px", fontSize: "13px", lineHeight: "1.5", overflowY: "auto", height: "100%", boxSizing: "border-box" },
  h: { fontSize: "14px", fontWeight: "600", margin: "8px 0 0" },
  p: { margin: "0", opacity: "0.8" },
  small: { margin: "0", opacity: "0.7", fontSize: "12px" },
  label: { display: "flex", flexDirection: "column", gap: "4px" },
  input: { padding: "6px 8px", borderRadius: "6px", border: "1px solid var(--border-color, #444)", background: "var(--comfy-input-bg, #222)", color: "var(--input-text, #ddd)" },
  btn: { padding: "7px 10px", borderRadius: "6px", border: "1px solid var(--border-color, #444)", background: "var(--comfy-menu-bg, #333)", color: "var(--fg-color, #eee)", cursor: "pointer", textAlign: "left" },
  primary: { background: "#2f6fed", borderColor: "#2f6fed", color: "#fff", textAlign: "center", fontWeight: "600" },
  link: { color: "#6ea8ff", cursor: "pointer", textDecoration: "underline", background: "none", border: "none", padding: "0", font: "inherit" },
  card: { border: "1px solid var(--border-color, #444)", borderRadius: "8px", padding: "10px", display: "flex", flexDirection: "column", gap: "6px", background: "var(--comfy-menu-secondary-bg, #ffffff08)" },
  box: { border: "1px solid #2f6fed88", borderRadius: "8px", padding: "10px", background: "#2f6fed14", display: "flex", flexDirection: "column", gap: "4px" },
  msg: { minHeight: "18px", margin: "0" },
  ok: { color: "#4caf50", fontWeight: "600" },
  warn: { color: "#f0b35a" },
  err: { color: "#f08a80", fontSize: "12px", wordBreak: "break-word" },
};

function fmtBytes(n) {
  if (!n) return "0";
  const u = ["B", "KB", "MB", "GB"];
  let i = 0;
  while (n >= 1000 && i < u.length - 1) { n /= 1000; i++; }
  return n.toFixed(i >= 3 ? 1 : 0) + " " + u[i];
}

function bar(pct) {
  return el("div", { style: { height: "6px", background: "#0004", borderRadius: "3px", overflow: "hidden" } },
    el("div", { style: { width: pct + "%", height: "100%", background: "#2f6fed" } }));
}

function route() {
  try { return localStorage.getItem(ROUTE_KEY) || (isZh() ? "cn" : "global"); } catch (e) { return isZh() ? "cn" : "global"; }
}

async function getJson(path) {
  const res = await api.fetchApi(path);
  if (!res.ok) throw new Error("HTTP " + res.status);
  return res.json();
}

async function postModel(action, name) {
  await api.fetchApi(`/wan_toolkit/models/${action}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name, prefer: route() }),
  });
}

function toast(severity, summary, detail) {
  try { app.extensionManager?.toast?.add?.({ severity, summary, detail, life: 6000 }); } catch (e) { /* ignore */ }
}

function openTab(id, anchor) {
  try {
    const sb = app.extensionManager?.sidebarTab;
    if (sb && sb.activeSidebarTabId !== id) sb.toggleSidebarTab(id);
  } catch (e) { /* ignore */ }
  if (anchor) {
    setTimeout(() => document.querySelector(`[data-wan-anchor="${anchor}"]`)?.scrollIntoView({ behavior: "smooth", block: "start" }), 300);
  }
}

const BUSY = ["downloading", "queued", "verifying"];

// Server messages are "中文 / English[ / technical detail]": show one language, keep the detail as a tooltip.
function errorEl(text) {
  const parts = String(text || "").split(" / ");
  const main = parts.length > 1 ? parts[isZh() ? 0 : 1] : parts[0];
  return el("div", { style: css.err, title: parts.slice(2).join(" / ") }, main);
}

// The frontend may reuse one container element for several custom tabs:
// a refresh only runs while the container still belongs to the tab that started it.
function owns(container, tab) { return container.isConnected && container.dataset.wanTab === tab; }

// ===================================================================== Templates tab

async function loadTemplate(id) {
  try {
    const data = await getJson(`/wan_toolkit/templates/${encodeURIComponent(id)}`);
    await app.loadGraphData(data.workflow, true, true, data.name);
    toast("success", t("loaded"), t("loadedDetail"));
  } catch (e) {
    toast("error", t("loadFailed"), String(e));
  }
}

let templatesTimer = null;

async function renderTemplates(container) {
  clearTimeout(templatesTimer);
  let data, models;
  try {
    [data, models] = await Promise.all([getJson("/wan_toolkit/templates"), getJson("/wan_toolkit/models")]);
  } catch (e) {
    container.replaceChildren(el("div", { style: css.wrap }, el("p", { style: css.p }, String(e))));
    templatesTimer = setTimeout(() => owns(container, TAB_TEMPLATES) && renderTemplates(container), 3000);
    return;
  }
  const status = models.status || {};
  const groups = Object.fromEntries(models.catalog.groups.map((g) => [g.id, g]));
  const byId = Object.fromEntries(data.templates.map((x) => [x.id, x]));
  let busy = false;

  const wrap = el("div", { style: css.wrap });
  wrap.append(el("div", { style: css.box },
    el("div", { style: { fontWeight: "600" } }, t("stepsTitle")),
    el("div", {}, t("step1")), el("div", {}, t("step2")), el("div", {}, t("step3")),
    el("p", { style: { ...css.small, marginTop: "4px" } }, t("firstTip")),
  ));

  for (const section of data.sections) {
    wrap.append(el("div", { style: css.h }, pick(section.title)));
    for (const id of section.items) {
      const tpl = byId[id];
      if (!tpl) continue;
      const card = el("div", { style: css.card },
        el("div", { style: { fontWeight: "600", fontSize: "14px" } }, pick(tpl.title)),
        el("p", { style: css.p }, pick(tpl.desc)));

      if (tpl.ready) {
        card.append(el("div", { style: css.ok }, t("readyBadge")),
          el("button", { style: { ...css.btn, ...css.primary }, onclick: () => loadTemplate(tpl.id) }, t("open")));
      } else if (tpl.kind === "cloud") {
        card.append(el("div", { style: css.warn }, t("needKey")),
          el("button", { style: { ...css.btn, ...css.primary }, onclick: () => openTab(TAB_TOOLKIT, "api") }, t("goKey")),
          el("button", { style: css.link, onclick: () => loadTemplate(tpl.id) }, t("openAnyway")));
      } else {
        const files = groups[tpl.group]?.files || [];
        const sts = files.map((f) => status[f.name] || { state: "missing" });
        const active = sts.some((s) => BUSY.includes(s.state));
        if (active) {
          busy = true;
          const total = files.reduce((a, f) => a + f.size, 0);
          const done = files.reduce((a, f, i) => a + (sts[i].state === "installed" ? f.size : (sts[i].done || 0)), 0);
          const pct = total ? Math.floor((done / total) * 100) : 0;
          const verifying = sts.some((s) => s.state === "verifying");
          card.append(bar(pct), el("div", { style: css.small },
            verifying ? t("verifyingAll") : t("downloading", { pct, done: fmtBytes(done), total: fmtBytes(total) })));
        } else {
          const errors = sts.filter((s) => s.state === "error").map((s) => s.error);
          card.append(el("div", { style: css.warn }, t("needModels", { size: fmtBytes(tpl.size) })));
          if (errors.length) card.append(errorEl(errors[0]));
          card.append(el("button", {
            style: { ...css.btn, ...css.primary },
            onclick: async () => {
              for (let i = 0; i < files.length; i++) if (sts[i].state !== "installed") await postModel("download", files[i].name);
              renderTemplates(container);
            },
          }, t("getModels")));
        }
        card.append(el("button", { style: css.link, onclick: () => loadTemplate(tpl.id) }, t("openAnyway")));
      }
      wrap.append(card);
    }
  }
  if (!owns(container, TAB_TEMPLATES)) return;
  container.replaceChildren(wrap);
  templatesTimer = setTimeout(() => owns(container, TAB_TEMPLATES) && renderTemplates(container), busy ? 1500 : 6000);
}

// ===================================================================== Toolkit tab

function consoleUrl(region) {
  return region === "cn-beijing" || region === "cn-hongkong"
    ? "https://bailian.console.aliyun.com/"
    : "https://modelstudio.console.alibabacloud.com/";
}

function folderButton(which, label) {
  return el("button", { style: css.btn, onclick: () => api.fetchApi(`/wan_toolkit/open/${which}`, { method: "POST" }) }, "📂 " + label);
}

async function renderToolkit(container) {
  if (!owns(container, TAB_TOOLKIT)) return;
  container.innerHTML = "";
  const wrap = el("div", { style: css.wrap });
  container.append(wrap);

  // ---- models
  const routeSel = el("select", { style: css.input, onchange: () => { try { localStorage.setItem(ROUTE_KEY, routeSel.value); } catch (e) { /* ignore */ } } },
    el("option", { value: "cn" }, t("routeCn")), el("option", { value: "global" }, t("routeGlobal")));
  routeSel.value = route();
  const modelsBox = el("div", { style: { display: "flex", flexDirection: "column", gap: "8px" } });
  wrap.append(
    el("div", { style: css.h, "data-wan-anchor": "models" }, t("modelsHeader")),
    el("p", { style: css.small }, t("modelsIntro")),
    el("label", { style: css.label }, t("route"), routeSel),
    modelsBox,
  );
  renderModels(modelsBox, container);

  // ---- Wan 3.0 settings
  let state = { workspace: "", region: "cn-beijing", has_key: false, key_hint: "", regions: Object.keys(TEXT.regionNames) };
  try { state = { ...state, ...(await getJson("/wan_toolkit/wan3/settings")) }; } catch (e) { /* server not ready */ }

  const regionSel = el("select", { style: css.input });
  for (const r of state.regions) {
    const names = TEXT.regionNames[r];
    const opt = el("option", { value: r }, names ? names[isZh() ? 0 : 1] + ` (${r})` : r);
    if (r === state.region) opt.selected = true;
    regionSel.append(opt);
  }
  const wsInput = el("input", { style: css.input, value: state.workspace || "", placeholder: "ws-xxxxxxxx", spellcheck: "false" });
  const keyInput = el("input", {
    style: css.input, type: "password", autocomplete: "off", spellcheck: "false",
    placeholder: state.has_key ? t("keyPlaceholderSaved", { hint: state.key_hint }) : t("keyPlaceholderNew"),
  });
  const msg = el("p", { style: css.msg });
  const saveBtn = el("button", {
    style: { ...css.btn, ...css.primary },
    onclick: async () => {
      msg.textContent = "";
      const workspace = wsInput.value.trim();
      const key = keyInput.value.trim();
      if (workspace && !/^[A-Za-z0-9-]{1,63}$/.test(workspace)) { msg.textContent = t("badWorkspace"); return; }
      if (key && !/^[A-Za-z0-9_.\-]{8,200}$/.test(key)) { msg.textContent = t("badKey"); return; }
      saveBtn.disabled = true;
      try {
        const res = await api.fetchApi("/wan_toolkit/wan3/settings", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ workspace, region: regionSel.value, key: key || null }),
        });
        const data = await res.json().catch(() => ({}));
        if (res.ok && data.ok) {
          keyInput.value = "";
          toast("success", t("saved"), "");
          await renderToolkit(container);
          return;
        }
        msg.textContent = t("failed") + (data.error || res.status);
      } catch (e) {
        msg.textContent = t("failed") + e;
      } finally {
        saveBtn.disabled = false;
      }
    },
  }, t("save"));

  wrap.append(
    el("div", { style: css.h, "data-wan-anchor": "api" }, t("apiHeader")),
    el("p", { style: css.small }, t("apiIntro")),
    el("button", { style: css.btn, onclick: () => window.open(consoleUrl(regionSel.value), "_blank") }, "↗ " + t("openConsole")),
    el("label", { style: css.label }, t("region"), regionSel),
    el("label", { style: css.label }, t("workspace"), wsInput),
    el("label", { style: css.label }, t("key"), keyInput),
    el("p", { style: css.small }, t("keyNote")),
    saveBtn,
    msg,
    el("div", { style: css.h }, t("shortcutsHeader")),
    folderButton("output", t("openOutput")),
    folderButton("models", t("openModels")),
    folderButton("input", t("openInput")),
    el("button", { style: css.btn, onclick: () => window.open(DOCS_URL, "_blank") }, "↗ " + t("docs")),
  );
}

let modelsTimer = null;

async function renderModels(box, container) {
  clearTimeout(modelsTimer);
  let data;
  try {
    data = await getJson("/wan_toolkit/models");
  } catch (e) {
    box.replaceChildren(el("p", { style: css.p }, String(e)));
    return;
  }
  if (!owns(container, TAB_TOOLKIT)) return;
  const st = data.status || {};
  const frag = [];
  let busy = false;
  let anyNewlyDone = false;
  const refresh = () => renderModels(box, container);

  for (const group of data.catalog.groups) {
    const missing = [];
    const files = [];
    for (const f of group.files) {
      const s = st[f.name] || { state: "missing" };
      const row = el("div", { style: { border: "1px solid var(--border-color, #444)", borderRadius: "6px", padding: "6px 8px", display: "flex", flexDirection: "column", gap: "4px" } });
      row.append(el("div", {}, `${pick(f.role)} · ${fmtBytes(f.size)}`),
                 el("div", { style: { fontSize: "11px", opacity: "0.6", wordBreak: "break-all" } }, f.name));
      const line = el("div", { style: { display: "flex", gap: "6px", alignItems: "center", flexWrap: "wrap" } });
      if (s.state === "installed") {
        line.append(el("span", { style: { color: "#4caf50" } }, t("installed")));
      } else if (BUSY.includes(s.state)) {
        busy = true;
        const pct = s.total ? Math.floor((s.done / s.total) * 100) : 0;
        const label = s.state === "verifying" ? t("verifying") : s.state === "queued" ? t("queued")
          : `${pct}% · ${fmtBytes(s.done)} / ${fmtBytes(s.total)} · ${fmtBytes(s.speed)}/s · ${t("from")} ${s.source}`;
        row.append(bar(pct));
        line.append(el("span", { style: { fontSize: "12px" } }, label),
          el("button", { style: css.btn, onclick: async () => { await postModel("cancel", f.name); refresh(); } }, t("cancel")));
      } else {
        missing.push(f.name);
        if (s.state === "error") line.append(errorEl(s.error));
        const label = s.state === "error" ? t("retry") : s.done ? t("resume") + ` (${fmtBytes(s.done)})` : t("download");
        line.append(el("button", { style: css.btn, onclick: async () => { await postModel("download", f.name); refresh(); } }, "⬇ " + label));
      }
      row.append(line);
      if (s.state !== "installed") {
        const ms = f.sources.find((u) => u.includes("modelscope"));
        const hf = f.sources.find((u) => !u.includes("modelscope"));
        row.append(el("div", { style: { fontSize: "11px", opacity: "0.8", display: "flex", gap: "6px", flexWrap: "wrap", alignItems: "center" } },
          t("browserLinks"),
          ms ? el("button", { style: css.link, onclick: () => window.open(ms, "_blank") }, isZh() ? "国内（魔搭）" : "ModelScope") : null,
          hf ? el("button", { style: css.link, onclick: () => window.open(hf, "_blank") }, "Hugging Face") : null,
          `· ${t("putInto")}`,
          el("button", { style: css.link, onclick: () => api.fetchApi(`/wan_toolkit/open/models?sub=${encodeURIComponent(f.folder)}`, { method: "POST" }) }, `models/${f.folder}`)));
      }
      files.push(row);
    }
    const allDone = group.files.every((f) => (st[f.name] || {}).state === "installed");
    const head = el("div", { style: { display: "flex", flexDirection: "column", gap: "2px", marginTop: "6px" } },
      el("div", { style: { fontWeight: "600" } }, pick(group.title) + (allDone ? "  ✓" : "")),
      el("p", { style: css.small }, pick(group.note)),
      group.vram ? el("p", { style: css.small }, "💻 " + pick(group.vram)) : null);
    const actions = el("div", { style: { display: "flex", gap: "6px", flexWrap: "wrap" } });
    if (missing.length > 0) {
      actions.append(el("button", {
        style: { ...css.btn, ...css.primary },
        onclick: async () => { for (const n of missing) await postModel("download", n); refresh(); },
      }, "⬇ " + t("downloadAll") + " (" + fmtBytes(group.files.filter((f) => missing.includes(f.name)).reduce((a, f) => a + f.size, 0)) + ")"));
    }
    const page = route() === "cn" && group.page_cn ? group.page_cn : group.page;
    actions.append(el("button", { style: css.btn, onclick: () => window.open(page, "_blank") }, "↗ " + t("officialPage")));
    frag.push(head, actions, ...(allDone ? [] : files));
    if (allDone && box.dataset["busy_" + group.id] === "1") anyNewlyDone = true;
    box.dataset["busy_" + group.id] = group.files.some((f) => BUSY.includes((st[f.name] || {}).state)) ? "1" : "0";
  }
  box.replaceChildren(...frag);
  if (anyNewlyDone) {
    try { app.refreshComboInNodes?.(); } catch (e) { /* ignore */ }
    toast("success", t("modelsDone"), "");
  }
  if (busy && owns(container, TAB_TOOLKIT)) {
    modelsTimer = setTimeout(() => owns(container, TAB_TOOLKIT) && refresh(), 1500);
  }
}

// ===================================================================== first run

function welcomeGraph() {
  return {
    last_node_id: 1, last_link_id: 0, links: [], groups: [], config: {}, extra: { ds: { scale: 1, offset: [440, 90] } }, version: 0.4,
    nodes: [{
      id: 1, type: "MarkdownNote", pos: [0, 0], size: [620, 460], flags: {}, order: 0, mode: 0, inputs: [], outputs: [],
      properties: {}, widgets_values: [t("welcome")], color: "#233", bgcolor: "#355",
    }],
  };
}

async function firstRun() {
  let done = false;
  try { done = localStorage.getItem(FIRST_RUN_KEY) === "1"; } catch (e) { /* ignore */ }
  if (done) return;
  try { localStorage.setItem(FIRST_RUN_KEY, "1"); } catch (e) { /* ignore */ }
  try { await app.loadGraphData(welcomeGraph(), true, true, isZh() ? "欢迎" : "Welcome"); } catch (e) { /* ignore */ }
  openTab(TAB_TEMPLATES);
}

app.registerExtension({
  name: "WanToolkit.Sidebar",
  async setup() {
    const manager = app.extensionManager;
    if (!manager?.registerSidebarTab) {
      console.warn("[Wan Toolkit] This ComfyUI frontend has no sidebar API.");
      return;
    }
    manager.registerSidebarTab({
      id: TAB_TEMPLATES,
      icon: "pi pi-images",
      title: t("tabTemplates"),
      tooltip: t("tabTemplates"),
      label: t("tabTemplates"),
      type: "custom",
      render: (container) => { container.dataset.wanTab = TAB_TEMPLATES; container.style.height = "100%"; clearTimeout(modelsTimer); renderTemplates(container); },
    });
    manager.registerSidebarTab({
      id: TAB_TOOLKIT,
      icon: "pi pi-video",
      title: t("tabToolkit"),
      tooltip: t("tabToolkit"),
      label: t("tabToolkit"),
      type: "custom",
      render: (container) => { container.dataset.wanTab = TAB_TOOLKIT; container.style.height = "100%"; clearTimeout(templatesTimer); renderToolkit(container); },
    });
    // Let the stock startup restore its workflow first, then show the welcome note once.
    setTimeout(firstRun, 2000);
  },
});

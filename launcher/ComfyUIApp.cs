// ComfyUI Wan - desktop launcher (Windows, .NET Framework 4.7.2 + WebView2)
//
// Double-click to start: runs the ComfyUI server hidden in the background and shows the
// unmodified ComfyUI web interface inside this window. Closing the window ends every process.
//
// Layouts it understands (relative to this exe):
//   portable:  python_embeded\python.exe + ComfyUI\main.py   (the release package)
//   dev:       .venv\Scripts\python.exe   + ComfyUI\main.py   (a manual install)
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.NetworkInformation;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: System.Reflection.AssemblyTitle("ComfyUI Wan")]
[assembly: System.Reflection.AssemblyProduct("ComfyUI Wan")]
[assembly: System.Reflection.AssemblyVersion("1.0.0.0")]

internal static class Program
{
    internal static readonly string Root = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\') + "\\";
    // One instance per install folder; a stable id derived from the folder path.
    internal static readonly string InstanceId = BitConverter.ToString(
        System.Security.Cryptography.MD5.Create().ComputeHash(Encoding.UTF8.GetBytes(Root.ToLowerInvariant()))).Replace("-", "").Substring(0, 12);
    internal static readonly string ShowEventName = @"Local\ComfyUI_Wan_show_" + InstanceId;
    internal static readonly string LogDir = Path.Combine(Root, "logs");
    internal static readonly bool Zh = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "zh";

    /// <summary>Pick the Chinese or English text depending on the Windows display language.</summary>
    internal static string L(string zh, string en) { return Zh ? zh : en; }

    internal static void Trace(string msg)
    {
        try
        {
            Directory.CreateDirectory(LogDir);
            File.AppendAllText(Path.Combine(LogDir, "launcher.log"),
                DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff") + "  " + msg + "\r\n", Encoding.UTF8);
        }
        catch { }
    }

    internal static void Crash(object ex)
    {
        Trace("CRASH " + ex);
        try
        {
            MessageBox.Show(L("程序出错了，详情已写入 logs\\launcher.log：\r\n\r\n", "The launcher crashed. Details are in logs\\launcher.log:\r\n\r\n") + ex,
                "ComfyUI Wan", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
        catch { }
    }

    [STAThread]
    private static void Main()
    {
        AppDomain.CurrentDomain.UnhandledException += delegate (object s, UnhandledExceptionEventArgs e) { Crash(e.ExceptionObject); };
        Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
        Application.ThreadException += delegate (object s, ThreadExceptionEventArgs e) { Crash(e.Exception); };
        try { Run(); } catch (Exception ex) { Crash(ex); }
    }

    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    private static void Run()
    {
        bool created;
        using (var mutex = new Mutex(true, @"Local\ComfyUI_Wan_app_" + InstanceId, out created))
        {
            if (!created)
            {
                // Already running from this folder: bring that window to the front.
                try { EventWaitHandle.OpenExisting(ShowEventName).Set(); } catch { }
                return;
            }
            Trace("start  root=" + Root + "  clr=" + Environment.Version + "  ui=" + CultureInfo.CurrentUICulture.Name);
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new MainForm());
        }
    }
}

/// <summary>Kills every child process when the launcher exits, even if it crashes.</summary>
internal sealed class KillOnCloseJob : IDisposable
{
    [StructLayout(LayoutKind.Sequential)]
    private struct BASIC_LIMIT
    {
        public long PerProcessUserTimeLimit, PerJobUserTimeLimit;
        public uint LimitFlags;
        public UIntPtr MinimumWorkingSetSize, MaximumWorkingSetSize;
        public uint ActiveProcessLimit;
        public UIntPtr Affinity;
        public uint PriorityClass, SchedulingClass;
    }
    [StructLayout(LayoutKind.Sequential)]
    private struct IO_COUNTERS { public ulong a, b, c, d, e, f; }
    [StructLayout(LayoutKind.Sequential)]
    private struct EXTENDED_LIMIT
    {
        public BASIC_LIMIT Basic;
        public IO_COUNTERS Io;
        public UIntPtr ProcessMemoryLimit, JobMemoryLimit, PeakProcessMemoryUsed, PeakJobMemoryUsed;
    }
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] private static extern IntPtr CreateJobObject(IntPtr a, string name);
    [DllImport("kernel32.dll")] private static extern bool SetInformationJobObject(IntPtr job, int cls, ref EXTENDED_LIMIT info, int len);
    [DllImport("kernel32.dll")] private static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
    [DllImport("kernel32.dll")] private static extern bool TerminateJobObject(IntPtr job, uint code);
    [DllImport("kernel32.dll")] private static extern bool CloseHandle(IntPtr h);

    private IntPtr handle;

    public KillOnCloseJob()
    {
        handle = CreateJobObject(IntPtr.Zero, null);
        var info = new EXTENDED_LIMIT();
        info.Basic.LimitFlags = 0x2000; // JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        SetInformationJobObject(handle, 9, ref info, Marshal.SizeOf(typeof(EXTENDED_LIMIT)));
    }

    public bool Add(Process p) { return handle != IntPtr.Zero && AssignProcessToJobObject(handle, p.Handle); }
    public void KillAll() { if (handle != IntPtr.Zero) TerminateJobObject(handle, 1); }
    public void Dispose()
    {
        if (handle != IntPtr.Zero) { KillAll(); CloseHandle(handle); handle = IntPtr.Zero; }
    }
}

/// <summary>Environment checks done before starting ComfyUI.</summary>
internal static class Checks
{
    internal sealed class Gpu
    {
        public string Name = "";
        public string Driver = "";
        public int VramMB;
    }

    /// <summary>Instant check: the NVIDIA driver installs nvcuda.dll into System32.</summary>
    internal static bool HasNvidiaDriver()
    {
        try { return File.Exists(Path.Combine(Environment.SystemDirectory, "nvcuda.dll")); } catch { return false; }
    }

    /// <summary>Asks nvidia-smi for the first NVIDIA GPU (slow, 1–5 s); null when there is none.</summary>
    internal static Gpu DetectNvidia()
    {
        try
        {
            string exe = Path.Combine(Environment.SystemDirectory, "nvidia-smi.exe");
            if (!File.Exists(exe)) exe = "nvidia-smi";
            var psi = new ProcessStartInfo(exe, "--query-gpu=name,driver_version,memory.total --format=csv,noheader,nounits")
            {
                UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true,
                StandardOutputEncoding = Encoding.UTF8
            };
            using (var p = Process.Start(psi))
            {
                string first = p.StandardOutput.ReadLine();
                if (!p.WaitForExit(8000)) { try { p.Kill(); } catch { } return null; }
                if (p.ExitCode != 0 || string.IsNullOrWhiteSpace(first)) return null;
                var parts = first.Split(',').Select(x => x.Trim()).ToArray();
                var gpu = new Gpu { Name = parts[0] };
                if (parts.Length > 1) gpu.Driver = parts[1];
                int mb;
                if (parts.Length > 2 && int.TryParse(parts[2], out mb)) gpu.VramMB = mb;
                return gpu;
            }
        }
        catch { return null; }
    }

    internal static bool HasNonAscii(string s) { return s.Any(c => c > 127); }

    internal static bool CanWrite(string dir)
    {
        try
        {
            Directory.CreateDirectory(dir);
            string probe = Path.Combine(dir, ".write_test");
            File.WriteAllText(probe, "ok");
            File.Delete(probe);
            return true;
        }
        catch { return false; }
    }

    internal static long FreeBytes(string path)
    {
        try { return new DriveInfo(Path.GetPathRoot(path)).AvailableFreeSpace; } catch { return -1; }
    }
}

/// <summary>Remembers which one-time notices were already shown (user_data\launcher_state.txt).</summary>
internal static class State
{
    private static string FilePath { get { return Path.Combine(Program.Root, "user_data", "launcher_state.txt"); } }

    internal static bool Seen(string key)
    {
        try { return File.Exists(FilePath) && File.ReadAllLines(FilePath).Contains(key); } catch { return false; }
    }

    internal static void Mark(string key)
    {
        try { File.AppendAllText(FilePath, key + "\r\n", Encoding.UTF8); } catch { }
    }
}

internal sealed class MainForm : Form
{
    private readonly string root = Program.Root;
    private readonly string serverLog;
    private readonly object logLock = new object();
    private readonly Queue<string> recent = new Queue<string>();
    private readonly KillOnCloseJob job = new KillOnCloseJob();
    private readonly EventWaitHandle showEvent;

    private readonly Panel splash;
    private readonly Label status;
    private readonly Label info;
    private readonly TextBox logBox;
    private readonly FlowLayoutPanel buttons;
    private readonly System.Windows.Forms.Timer poll;
    private WebView2 web;
    private CoreWebView2Environment env;

    private Process server;
    private int port;
    private DateTime startedAt;
    private bool ready, closing;
    private Checks.Gpu gpu;
    private bool hasNvidia;
    private bool portable;

    private static readonly Color Bg = Color.FromArgb(0x16, 0x16, 0x18);
    private static readonly Color Fg = Color.FromArgb(0xE8, 0xE8, 0xEA);
    private static readonly Color Muted = Color.FromArgb(0x8A, 0x8D, 0x94);

    private static string L(string zh, string en) { return Program.L(zh, en); }

    public MainForm()
    {
        serverLog = Path.Combine(Program.LogDir, "comfyui.log");

        Text = "ComfyUI Wan";
        BackColor = Bg;
        StartPosition = FormStartPosition.CenterScreen;
        Size = new Size(1440, 900);
        MinimumSize = new Size(900, 600);
        WindowState = FormWindowState.Maximized;
        try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

        splash = new Panel { Dock = DockStyle.Fill, BackColor = Bg };
        var title = new Label
        {
            Text = "ComfyUI Wan", ForeColor = Fg, AutoSize = false, Dock = DockStyle.Top, Height = 90,
            TextAlign = ContentAlignment.BottomCenter, Font = new Font("Segoe UI", 28f, FontStyle.Bold)
        };
        status = new Label
        {
            Text = L("正在启动…", "Starting…"), ForeColor = Muted, AutoSize = false, Dock = DockStyle.Top, Height = 60,
            TextAlign = ContentAlignment.MiddleCenter, Font = new Font("Microsoft YaHei UI", 11f)
        };
        info = new Label
        {
            Text = "", ForeColor = Muted, AutoSize = false, Dock = DockStyle.Top, Height = 28,
            TextAlign = ContentAlignment.MiddleCenter, Font = new Font("Microsoft YaHei UI", 9f)
        };
        buttons = new FlowLayoutPanel
        {
            Dock = DockStyle.Top, Height = 48, FlowDirection = FlowDirection.LeftToRight,
            Visible = false, Padding = new Padding(0, 6, 0, 0)
        };
        buttons.Controls.Add(MakeButton(L("重新启动", "Restart"), delegate { Restart(); }));
        buttons.Controls.Add(MakeButton(L("打开日志文件夹", "Open logs folder"), delegate { OpenExternal(Program.LogDir); }));
        buttons.Controls.Add(MakeButton(L("退出", "Quit"), delegate { Close(); }));
        buttons.Resize += delegate { CenterButtons(); };
        logBox = new TextBox
        {
            Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, Dock = DockStyle.Fill,
            BackColor = Color.FromArgb(0x0E, 0x0E, 0x10), ForeColor = Muted, BorderStyle = BorderStyle.None,
            Font = new Font("Consolas", 9f), Visible = false, WordWrap = false
        };
        var logHolder = new Panel { Dock = DockStyle.Fill, Padding = new Padding(40, 10, 40, 30), BackColor = Bg };
        logHolder.Controls.Add(logBox);
        var spacer = new Panel { Dock = DockStyle.Top, Height = 110, BackColor = Bg };
        splash.Controls.Add(logHolder);
        splash.Controls.Add(buttons);
        splash.Controls.Add(info);
        splash.Controls.Add(status);
        splash.Controls.Add(title);
        splash.Controls.Add(spacer);
        Controls.Add(splash);

        poll = new System.Windows.Forms.Timer { Interval = 400 };
        poll.Tick += OnPoll;

        showEvent = new EventWaitHandle(false, EventResetMode.AutoReset, Program.ShowEventName);
        var watcher = new Thread(delegate ()
        {
            while (showEvent.WaitOne())
            {
                if (closing) return;
                try { BeginInvoke(new Action(BringToFront2)); } catch { return; }
            }
        });
        watcher.IsBackground = true;
        watcher.Start();
    }

    private Button MakeButton(string text, EventHandler click)
    {
        var b = new Button
        {
            Text = text, AutoSize = true, FlatStyle = FlatStyle.Flat, ForeColor = Fg,
            BackColor = Color.FromArgb(0x26, 0x27, 0x2B), Font = new Font("Microsoft YaHei UI", 9.5f),
            Padding = new Padding(10, 3, 10, 3), Margin = new Padding(6, 0, 6, 0)
        };
        b.FlatAppearance.BorderColor = Color.FromArgb(0x3A, 0x3C, 0x42);
        b.Click += click;
        return b;
    }

    private void CenterButtons()
    {
        int w = 0;
        foreach (Control c in buttons.Controls) w += c.Width + c.Margin.Horizontal;
        buttons.Padding = new Padding(Math.Max(0, (buttons.ClientSize.Width - w) / 2), 6, 0, 0);
    }

    private void BringToFront2()
    {
        if (WindowState == FormWindowState.Minimized) WindowState = FormWindowState.Maximized;
        Activate();
    }

    [DllImport("dwmapi.dll")] private static extern int DwmSetWindowAttribute(IntPtr h, int attr, ref int val, int size);
    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        int on = 1; // dark title bar on Windows 10 1809+ / 11
        try { if (DwmSetWindowAttribute(Handle, 20, ref on, 4) != 0) DwmSetWindowAttribute(Handle, 19, ref on, 4); } catch { }
    }

    protected override async void OnShown(EventArgs e)
    {
        base.OnShown(e);
        Application.DoEvents();

        if (!PreflightChecks()) return;

        // Start Python first; WebView2 and the GPU details load while ComfyUI boots.
        StartServer();
        DescribeGpuAsync();
        try
        {
            var options = new CoreWebView2EnvironmentOptions { Language = Program.Zh ? "zh-CN" : "en-US" };
            env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(root, "user_data", "webview2"), options);
            await PrepareWeb();
        }
        catch (Exception ex)
        {
            Program.Trace("WebView2 failed: " + ex.Message);
            StopServer();
            Fail(L("找不到 Microsoft Edge WebView2 运行时（Windows 组件）。请在打开的网页里下载“常青版引导程序”并安装，然后重新打开本程序。",
                   "Microsoft Edge WebView2 Runtime is missing. Install the \"Evergreen Bootstrapper\" from the page that just opened, then start this program again."),
                 ex.Message);
            OpenExternal("https://developer.microsoft.com/microsoft-edge/webview2/");
        }
    }

    private async void DescribeGpuAsync()
    {
        if (!hasNvidia) return;
        var g = await Task.Run(new Func<Checks.Gpu>(Checks.DetectNvidia));
        if (closing || g == null) return;
        gpu = g;
        info.Text = string.Format(L("显卡：{0} · {1:0.#} GB 显存 · 驱动 {2}", "GPU: {0} · {1:0.#} GB VRAM · driver {2}"),
                                  g.Name, g.VramMB / 1024.0, g.Driver);
        Program.Trace("gpu " + g.Name + " vram=" + g.VramMB + " driver=" + g.Driver);
    }

    // ---------------- checks before start

    private bool PreflightChecks()
    {
        string userData = Path.Combine(root, "user_data");
        if (!Checks.CanWrite(userData))
        {
            Fail(L("无法在当前文件夹写入文件。请把整个文件夹移到其他位置（例如 D:\\ComfyUI-Wan），不要放在 C:\\Program Files 或压缩包里直接打开。",
                   "Cannot write to this folder. Move the whole folder somewhere else (e.g. D:\\ComfyUI-Wan); do not run it from Program Files or from inside the zip."),
                 root);
            return false;
        }

        if ((Checks.HasNonAscii(root) || root.IndexOf("OneDrive", StringComparison.OrdinalIgnoreCase) >= 0) && !State.Seen("path:" + root))
        {
            State.Mark("path:" + root);
            MessageBox.Show(this,
                L("当前位置的路径含有中文、特殊字符或位于 OneDrive 中：\r\n" + root + "\r\n\r\n部分组件在这种路径下可能出错。如果启动或生成失败，请把整个文件夹移到纯英文路径，例如 D:\\ComfyUI-Wan。",
                  "This folder's path contains non-English characters or is inside OneDrive:\r\n" + root + "\r\n\r\nSome components may fail there. If anything goes wrong, move the whole folder to a plain path such as D:\\ComfyUI-Wan."),
                "ComfyUI Wan", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }

        long free = Checks.FreeBytes(root);
        if (free >= 0 && free < 25L * 1024 * 1024 * 1024 && !State.Seen("lowdisk"))
        {
            State.Mark("lowdisk");
            MessageBox.Show(this,
                L(string.Format("这个磁盘只剩 {0:0.0} GB。本地视频模型约需 17 GB，生成的视频也会占用空间，建议至少留出 25 GB。", free / 1073741824.0),
                  string.Format("Only {0:0.0} GB free on this drive. The local video models need about 17 GB; keep at least 25 GB free.", free / 1073741824.0)),
                "ComfyUI Wan", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }

        hasNvidia = Checks.HasNvidiaDriver();
        if (!hasNvidia)
        {
            info.Text = L("未检测到 NVIDIA 显卡：本地生成不可用，云端万相 3.0 可以正常使用。", "No NVIDIA GPU found: local generation is unavailable; Wan 3.0 cloud generation still works.");
            Program.Trace("gpu none -> --cpu");
            if (!State.Seen("nogpu"))
            {
                State.Mark("nogpu");
                MessageBox.Show(this,
                    L("没有检测到 NVIDIA 显卡（或显卡驱动没有安装好）。\r\n\r\n程序会以 CPU 模式启动：本地视频/图片生成会极慢、基本不可用，但云端万相 3.0 不受影响。\r\n\r\n如果你确实有 NVIDIA 显卡，请先到 NVIDIA 官网更新显卡驱动。",
                      "No NVIDIA graphics card was found (or its driver is not installed).\r\n\r\nThe program will start in CPU mode: local generation will be extremely slow, but Wan 3.0 cloud generation works normally.\r\n\r\nIf you do have an NVIDIA card, update its driver from nvidia.com first."),
                    "ComfyUI Wan", MessageBoxButtons.OK, MessageBoxIcon.Information);
            }
        }
        return true;
    }

    // ---------------- server process

    private static int FindPort()
    {
        var used = new HashSet<int>();
        try { foreach (var ep in IPGlobalProperties.GetIPGlobalProperties().GetActiveTcpListeners()) used.Add(ep.Port); } catch { }
        for (int p = 8188; p <= 8207; p++) if (!used.Contains(p)) return p;
        return 0;
    }

    private static string Quote(string s) { return "\"" + s.TrimEnd('\\') + "\""; }

    private string Dir(string name)
    {
        string d = Path.Combine(root, name);
        Directory.CreateDirectory(d);
        return d;
    }

    private void StartServer()
    {
        ready = false;
        lock (logLock) recent.Clear();
        logBox.Visible = false;
        buttons.Visible = false;
        status.ForeColor = Muted;

        string core = Path.Combine(root, "ComfyUI");
        string main = Path.Combine(core, "main.py");
        string python = Path.Combine(root, @"python_embeded\python.exe");
        portable = File.Exists(python);
        if (!portable) python = Path.Combine(root, @".venv\Scripts\python.exe");
        if (!File.Exists(python) || !File.Exists(main))
        {
            Fail(L("程序文件不完整：找不到 Python 或 ComfyUI。请重新下载并完整解压安装包（不要只解压一部分）。",
                   "Program files are incomplete: Python or ComfyUI is missing. Download the package again and extract all of it."),
                 L("应有：", "Expected: ") + Path.Combine(root, @"python_embeded\python.exe") + "\r\n" + main);
            return;
        }
        port = FindPort();
        if (port == 0) { Fail(L("8188–8207 端口都被占用，无法启动。", "Ports 8188–8207 are all busy."), null); return; }

        var args = new StringBuilder();
        if (portable) args.Append("-s ");
        args.Append("-u ").Append(Quote(main))
            .Append(" --listen 127.0.0.1 --port ").Append(port)
            .Append(" --disable-auto-launch");

        if (portable)
        {
            // Keep everything the user creates outside the ComfyUI folder, so updates never touch it.
            args.Append(" --models-directory ").Append(Quote(Dir("models")))
                .Append(" --output-directory ").Append(Quote(Dir("output")))
                .Append(" --input-directory ").Append(Quote(Dir("input")))
                .Append(" --user-directory ").Append(Quote(Dir(@"user_data\comfyui")));
        }
        else
        {
            // Manual install: also load the Wan 2.2 / Wan 3.0 folders next to the exe, if present.
            var extra = new[] { @"Wan22-Local\wan22_paths.yaml", @"Wan30\wan3_paths.yaml" }
                .Select(f => Path.Combine(root, f)).Where(File.Exists).ToList();
            if (extra.Count > 0)
            {
                args.Append(" --extra-model-paths-config");
                foreach (var f in extra) args.Append(' ').Append(Quote(f));
            }
        }
        if (!hasNvidia) args.Append(" --cpu");
        if (port != 8188)
            args.Append(" --temp-directory ").Append(Quote(Path.Combine(Path.GetTempPath(), "ComfyUI-Wan-" + port)));

        // Optional extra arguments for advanced users: user_data\extra_args.txt (one line).
        try
        {
            string extraArgs = Path.Combine(root, @"user_data\extra_args.txt");
            if (File.Exists(extraArgs)) args.Append(' ').Append(File.ReadAllText(extraArgs).Trim());
        }
        catch { }

        var psi = new ProcessStartInfo(python, args.ToString())
        {
            WorkingDirectory = core,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8
        };
        psi.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
        psi.EnvironmentVariables["PYTHONUNBUFFERED"] = "1";
        psi.EnvironmentVariables["COMFYUI_WAN_DATA"] = Path.Combine(root, "user_data");
        psi.EnvironmentVariables["HF_HUB_DISABLE_TELEMETRY"] = "1";

        try
        {
            Directory.CreateDirectory(Program.LogDir);
            File.WriteAllText(serverLog, "ComfyUI " + DateTime.Now + "  port " + port + Environment.NewLine +
                                         python + " " + args + Environment.NewLine, new UTF8Encoding(true));
            server = new Process { StartInfo = psi, EnableRaisingEvents = true };
            server.OutputDataReceived += delegate (object s, DataReceivedEventArgs ev) { AppendLog(ev.Data); };
            server.ErrorDataReceived += delegate (object s, DataReceivedEventArgs ev) { AppendLog(ev.Data); };
            server.Start();
            job.Add(server);
            server.BeginOutputReadLine();
            server.BeginErrorReadLine();
            Program.Trace("server started pid=" + server.Id + " port=" + port + " portable=" + portable + " cpu=" + (!hasNvidia));
        }
        catch (Exception ex)
        {
            Fail(L("无法启动 Python。", "Could not start Python."), ex.ToString());
            return;
        }
        startedAt = DateTime.Now;
        status.Text = L("正在启动 ComfyUI…", "Starting ComfyUI…");
        poll.Start();
    }

    private void AppendLog(string line)
    {
        if (line == null) return;
        lock (logLock)
        {
            try { File.AppendAllText(serverLog, line + Environment.NewLine, Encoding.UTF8); } catch { }
            recent.Enqueue(line);
            while (recent.Count > 400) recent.Dequeue();
        }
    }

    private string RecentLog() { lock (logLock) return string.Join("\r\n", recent.ToArray()); }

    private string LastLine()
    {
        lock (logLock)
        {
            var arr = recent.ToArray();
            for (int i = arr.Length - 1; i >= 0; i--)
            {
                string t = arr[i].Trim();
                if (t.Length > 0) return t.Length > 110 ? t.Substring(0, 110) + "…" : t;
            }
        }
        return "";
    }

    private bool ServerReady()
    {
        try
        {
            var req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:" + port + "/system_stats");
            req.Timeout = 600;
            req.Proxy = null;
            using (var resp = (HttpWebResponse)req.GetResponse()) return resp.StatusCode == HttpStatusCode.OK;
        }
        catch { return false; }
    }

    private async void OnPoll(object sender, EventArgs e)
    {
        if (server != null && server.HasExited)
        {
            poll.Stop();
            if (!closing)
                Fail(ready ? L("ComfyUI 意外退出（代码 ", "ComfyUI stopped unexpectedly (code ") + server.ExitCode + ")."
                           : L("ComfyUI 启动失败（代码 ", "ComfyUI failed to start (code ") + server.ExitCode + ").",
                     RecentLog());
            return;
        }
        if (ready) return;

        int secs = (int)(DateTime.Now - startedAt).TotalSeconds;
        string last = LastLine();
        status.Text = L("正在启动 ComfyUI… ", "Starting ComfyUI… ") + secs + L(" 秒", " s") +
                      (secs > 20 ? L("（第一次启动会慢一些）", " (the first start takes longer)") : "") +
                      (last.Length > 0 ? "\r\n" + last : "");

        poll.Stop();
        bool ok = await Task.Run(new Func<bool>(ServerReady));
        if (closing) return;
        if (ok && web != null) { ready = true; Program.Trace("ready after " + (int)(DateTime.Now - startedAt).TotalSeconds + " s"); await ShowWeb(); }
        poll.Start();
    }

    // ---------------- embedded web page

    private string LocalOrigin { get { return "http://127.0.0.1:" + port; } }

    private bool IsLocal(string url)
    {
        Uri u;
        if (!Uri.TryCreate(url, UriKind.Absolute, out u)) return true;
        if (u.Scheme == "about" || u.Scheme == "data" || u.Scheme == "blob") return true;
        return (u.Host == "127.0.0.1" || u.Host == "localhost") && u.Port == port;
    }

    // Sign-in pop-ups stay inside the app so the result can reach the page.
    private static bool IsAuthPopup(string url)
    {
        Uri u;
        if (!Uri.TryCreate(url, UriKind.Absolute, out u)) return false;
        string h = u.Host.ToLowerInvariant();
        return h.EndsWith(".firebaseapp.com") || h.EndsWith(".web.app") || h == "accounts.google.com" ||
               (h == "github.com" && (u.AbsolutePath.StartsWith("/login") || u.AbsolutePath.StartsWith("/session")));
    }

    // Created while ComfyUI is still starting, so the page appears as soon as the server answers.
    private async Task PrepareWeb()
    {
        if (web != null) return;
        var w = new WebView2 { Dock = DockStyle.Fill, DefaultBackgroundColor = Bg, Visible = false };
        Controls.Add(w);
        w.SendToBack();
        await w.EnsureCoreWebView2Async(env);
        var core = w.CoreWebView2;
        core.Settings.IsStatusBarEnabled = false;
        core.DocumentTitleChanged += delegate { Text = string.IsNullOrEmpty(core.DocumentTitle) ? "ComfyUI Wan" : core.DocumentTitle; };
        core.NavigationStarting += OnNavigationStarting;
        core.NewWindowRequested += OnNewWindowRequested;
        core.ProcessFailed += delegate (object s, CoreWebView2ProcessFailedEventArgs a)
        {
            if (a.ProcessFailedKind == CoreWebView2ProcessFailedKind.BrowserProcessExited) return;
            try { w.Reload(); } catch { }
        };
        web = w;
    }

    private async Task ShowWeb()
    {
        status.Text = L("正在打开界面…", "Opening…");
        if (web == null) await PrepareWeb();
        web.CoreWebView2.Navigate(LocalOrigin + "/");
        web.Visible = true;
        web.BringToFront();
        splash.Visible = false;
    }

    private void OnNavigationStarting(object sender, CoreWebView2NavigationStartingEventArgs e)
    {
        if (IsLocal(e.Uri)) return;
        e.Cancel = true; // external sites open in the normal browser
        OpenExternal(e.Uri);
    }

    private void OnNewWindowRequested(object sender, CoreWebView2NewWindowRequestedEventArgs e)
    {
        if (IsAuthPopup(e.Uri) || IsLocal(e.Uri))
        {
            var deferral = e.GetDeferral();
            var popup = new PopupForm(env, this);
            popup.Ready += delegate (CoreWebView2 wv)
            {
                e.NewWindow = wv;
                e.Handled = true;
                deferral.Complete();
            };
            popup.Show(this);
            return;
        }
        e.Handled = true;
        OpenExternal(e.Uri);
    }

    internal static void OpenExternal(string target)
    {
        try { Process.Start(new ProcessStartInfo(target) { UseShellExecute = true }); } catch { }
    }

    // ---------------- failure / restart / exit

    private void Fail(string message, string detail)
    {
        poll.Stop();
        if (web != null) web.Visible = false;
        splash.Visible = true;
        splash.BringToFront();
        status.Text = message;
        status.Height = 80;
        status.ForeColor = Color.FromArgb(0xF0, 0x8A, 0x80);
        Program.Trace("FAIL " + message);
        if (!string.IsNullOrEmpty(detail))
        {
            logBox.Text = detail;
            logBox.Visible = true;
            logBox.SelectionStart = logBox.TextLength;
            logBox.ScrollToCaret();
        }
        buttons.Visible = true;
        CenterButtons();
    }

    private void StopServer()
    {
        job.KillAll();
        if (server != null)
        {
            try { if (!server.HasExited) server.Kill(); } catch { }
            try { if (!server.HasExited) server.WaitForExit(3000); } catch { }
            server.Dispose();
            server = null;
        }
    }

    private void Restart()
    {
        StopServer();
        if (env == null) { OnShown(EventArgs.Empty); return; }
        StartServer();
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        closing = true;
        poll.Stop();
        StopServer();
        base.OnFormClosing(e);
    }

    protected override void OnFormClosed(FormClosedEventArgs e)
    {
        try { if (web != null) web.Dispose(); } catch { }
        job.Dispose();
        try { showEvent.Set(); showEvent.Dispose(); } catch { }
        Program.Trace("exit");
        base.OnFormClosed(e);
        Environment.Exit(0);
    }
}

/// <summary>In-app pop-up (sign-in, image viewer); shares the login state with the main window.</summary>
internal sealed class PopupForm : Form
{
    public event Action<CoreWebView2> Ready;
    private readonly WebView2 view;
    private readonly CoreWebView2Environment env;

    public PopupForm(CoreWebView2Environment environment, Form owner)
    {
        env = environment;
        Text = "ComfyUI Wan";
        Size = new Size(560, 720);
        StartPosition = FormStartPosition.CenterScreen;
        BackColor = Color.FromArgb(0x16, 0x16, 0x18);
        try { Icon = owner.Icon; } catch { }
        view = new WebView2 { Dock = DockStyle.Fill };
        Controls.Add(view);
    }

    protected override async void OnShown(EventArgs e)
    {
        base.OnShown(e);
        await view.EnsureCoreWebView2Async(env);
        var core = view.CoreWebView2;
        core.WindowCloseRequested += delegate { Close(); };
        core.DocumentTitleChanged += delegate { if (!string.IsNullOrEmpty(core.DocumentTitle)) Text = core.DocumentTitle; };
        if (Ready != null) Ready(core);
    }
}

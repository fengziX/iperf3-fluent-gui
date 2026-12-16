#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""iperf3 带宽测试 — Win11 浅色风格 GUI（CustomTkinter）"""

import csv
import json
import queue
import re
import shutil
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path

import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog
import customtkinter as ctk

APP_NAME = "iperf3 带宽测试"
APP_VERSION = "1.1.2"
BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
HISTORY_PATH = BASE_DIR / "history.json"
HISTORY_LIMIT = 50

# 设计令牌：Win11 浅色
PAGE_BG = "#F3F3F3"
CARD_BG = "#FFFFFF"
ACCENT = "#0067C0"
ACCENT_HOVER = "#005A9E"
TEXT = "#1A1A1A"
TEXT_SECONDARY = "#6B6B6B"
DIVIDER = "#E5E5E5"

PAGE_MARGIN = 24
RADIUS_CARD = 12
RADIUS_CTRL = 8
PAGES_HEIGHT = 248

IS_WIN = sys.platform == "win32"
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if IS_WIN else 0

FORMAT_MAP = {"自动": "", "K": "k", "M": "m", "G": "g", "T": "t"}

SHOW_TABS = ["基础配置", "高级选项", "服务器选项", "输出选项", "历史记录"]
OPTION_TABS = SHOW_TABS[:4]

TAB_SCHEMA = {
    "基础配置": {
        "fields": [
            {"key": "bandwidth", "label": "带宽限制 (-b)", "type": "combo",
             "values": ["", "1M", "10M", "100M", "1G", "10G"], "placeholder": "如 100M / 1G"},
            {"key": "window_size", "label": "窗口大小 (-w)", "type": "combo",
             "values": ["", "32K", "64K", "128K", "256K", "512K", "1M", "2M", "4M", "8M"], "placeholder": "如 64K"},
            {"key": "mss", "label": "MSS (-M)", "type": "entry", "placeholder": "默认", "num": "int"},
            {"key": "length", "label": "缓冲区长度 (-l)", "type": "combo",
             "values": ["", "64K", "128K", "256K", "512K", "1M"], "placeholder": "如 128K"},
            {"key": "bytes", "label": "传输数据量 (-n)", "type": "entry", "placeholder": "如 100M / 1G"},
            {"key": "blockcount", "label": "块数量 (-k)", "type": "entry", "placeholder": "如 1000", "num": "int"},
            {"key": "interval", "label": "报告间隔 (-i 秒)", "type": "entry", "placeholder": "1", "num": "float", "default": "1"},
            {"key": "format", "label": "单位格式 (--format)", "type": "combo",
             "values": ["自动", "K", "M", "G", "T"], "readonly": True, "default": "自动"},
        ],
        "checks": [],
    },
    "高级选项": {
        "fields": [
            {"key": "connect_timeout", "label": "连接超时 (--connect-timeout ms)", "type": "entry", "placeholder": "默认", "num": "int"},
            {"key": "bind_dev", "label": "绑定设备 (--bind-dev)", "type": "entry", "placeholder": "如 eth0"},
            {"key": "bind_host", "label": "绑定主机 (-B)", "type": "entry", "placeholder": "IP 或主机名"},
            {"key": "cport", "label": "客户端端口 (--cport)", "type": "entry", "placeholder": "如 50000", "num": "int"},
            {"key": "omit", "label": "省略时间 (-O 秒)", "type": "entry", "placeholder": "0", "num": "int"},
            {"key": "title", "label": "输出标题 (-T)", "type": "entry", "placeholder": "输出行前缀"},
            {"key": "extra_data", "label": "额外数据 (--extra-data)", "type": "entry", "placeholder": "写入 JSON 的附加数据"},
            {"key": "ipver", "label": "IP 版本", "type": "choice", "values": ["自动", "仅 IPv4", "仅 IPv6"], "default": "自动"},
            {"key": "tos", "label": "TOS (-S)", "type": "entry", "placeholder": "0", "num": "int"},
            {"key": "dscp", "label": "DSCP (--dscp)", "type": "entry", "placeholder": "0", "num": "int"},
            {"key": "pacing_timer", "label": "定时器 (--pacing-timer μs)", "type": "entry", "placeholder": "如 1000", "num": "int"},
            {"key": "rcv_timeout", "label": "接收超时 (--rcv-timeout ms)", "type": "entry", "placeholder": "默认", "num": "int"},
        ],
        "checks": [
            {"key": "reverse", "label": "反向测试 (-R)"},
            {"key": "bidir", "label": "双向测试 (--bidir)"},
            {"key": "no_delay", "label": "禁用 Nagle (-N)"},
            {"key": "dont_fragment", "label": "不分片 (--dont-fragment)"},
            {"key": "zerocopy", "label": "零拷贝 (-Z)"},
            {"key": "skip_rx_copy", "label": "跳过接收拷贝 (--skip-rx-copy)"},
            {"key": "udp_counters_64bit", "label": "UDP 64 位计数器"},
            {"key": "repeating_payload", "label": "重复负载"},
            {"key": "get_server_output", "label": "获取服务器输出"},
        ],
    },
    "服务器选项": {
        "fields": [
            {"key": "server_bitrate_limit", "label": "比特率限制 (--server-bitrate-limit)", "type": "entry", "placeholder": "如 100M"},
            {"key": "idle_timeout", "label": "空闲超时 (--idle-timeout 秒)", "type": "entry", "placeholder": "0", "num": "int"},
            {"key": "server_max_duration", "label": "最大持续时间 (--server-max-duration 秒)", "type": "entry", "placeholder": "0", "num": "int"},
            {"key": "time_skew_threshold", "label": "时间偏差阈值 (--time-skew-threshold 秒)", "type": "entry", "placeholder": "0", "num": "float"},
            {"key": "username", "label": "用户名 (--username)", "type": "entry", "placeholder": "客户端认证用户名"},
            {"key": "rsa_private_key_path", "label": "RSA 私钥路径 (--rsa-private-key-path)", "type": "entry", "browse": "open"},
            {"key": "rsa_public_key_path", "label": "RSA 公钥路径 (--rsa-public-key-path)", "type": "entry", "browse": "open"},
            {"key": "authorized_users_path", "label": "授权用户路径 (--authorized-users-path)", "type": "entry", "browse": "open"},
            {"key": "pid_file", "label": "PID 文件 (-I)", "type": "entry", "browse": "save"},
            {"key": "file", "label": "文件传输 (-F)", "type": "entry", "browse": "open"},
            {"key": "affinity", "label": "CPU 亲和性 (-A)", "type": "entry", "placeholder": "如 0 或 0,1"},
        ],
        "checks": [
            {"key": "one_off", "label": "单次连接 (-1)"},
            {"key": "daemon", "label": "守护进程 (-D)"},
            {"key": "use_pkcs1_padding", "label": "使用 PKCS1 填充"},
        ],
    },
    "输出选项": {
        "fields": [
            {"key": "logfile", "label": "日志文件 (--logfile)", "type": "entry", "browse": "save"},
            {"key": "timestamps_format", "label": "时间戳格式 (--timestamps=…)", "type": "entry", "placeholder": "如 %H:%M:%S"},
            {"key": "debug_level", "label": "调试级别 (--debug=N)", "type": "combo",
             "values": ["1", "2", "3", "4"], "readonly": True, "default": "4"},
        ],
        "checks": [
            {"key": "json_output", "label": "JSON 输出 (-J)"},
            {"key": "json_stream", "label": "JSON 流 (--json-stream)"},
            {"key": "json_stream_full_output", "label": "完整 JSON 流"},
            {"key": "verbose", "label": "详细输出 (-V)"},
            {"key": "debug", "label": "调试模式 (-d / --debug)"},
            {"key": "version", "label": "显示版本 (-v)"},
            {"key": "forceflush", "label": "强制刷新 (--forceflush)"},
            {"key": "timestamps", "label": "时间戳 (--timestamps)"},
        ],
    },
}

INPUT_FIELDS = {
    "mode": {"values": ["客户端", "服务器"], "default": "客户端"},
    "server_ip": {"default": ""},
    "server_port": {"default": "5201"},
    "protocol": {"values": ["TCP", "UDP"], "default": "TCP"},
    "time": {"default": "10"},
    "parallel": {"default": "1"},
}

SPEC_BY_KEY = dict(INPUT_FIELDS)
TAB_OF_KEY = {}
NUM_FIELDS = {}
for _tab, _conf in TAB_SCHEMA.items():
    for _f in _conf["fields"]:
        SPEC_BY_KEY[_f["key"]] = _f
        TAB_OF_KEY[_f["key"]] = _tab
        if _f.get("num"):
            NUM_FIELDS[_f["key"]] = (_f["num"], _f["label"])
    for _c in _conf.get("checks", []):
        SPEC_BY_KEY[_c["key"]] = _c
        TAB_OF_KEY[_c["key"]] = _tab

HIST_COLS = [
    ("ts", "时间", 148),
    ("mode", "模式", 52),
    ("protocol", "协议", 44),
    ("server", "服务器", 160),
    ("bandwidth", "带宽", 96),
    ("jitter", "抖动", 72),
    ("loss", "丢包", 60),
    ("duration", "持续时间", 60),
    ("parallel", "并行流", 48),
    ("note", "备注", 60),
]

STAT_DEFS = [
    ("带宽", "bandwidth"),
    ("抖动", "jitter"),
    ("丢包", "loss"),
    ("重传", "retransmits"),
    ("数据量", "bytes"),
]

RE_BITS = re.compile(r"([\d.]+)\s+(G|M|K)?bits/sec")
RE_UDP = re.compile(r"([\d.]+)\s+(G|M|K)bits/sec\s+([\d.]+)\s+ms\s+(\d+)/(\d+)\s+\(([\d.]+)%\)")
RE_BYTES = re.compile(r"([\d.]+)\s+(G|M|K)?Bytes")
RE_RETR = re.compile(r"bits/sec\s+(\d+)\s+sender")
RE_INTERVAL = re.compile(r"\[\s*\d+\]\s+[\d.]+-([\d.]+)\s+sec")
BITRATE_UNIT = {"G": "Gbps", "M": "Mbps", "K": "Kbps", None: "bps"}

HELP_TEXT = """iperf3 带宽测试 — 使用说明

常用流程
  1. 客户端模式：填写服务器地址与端口，点击“开始测试”。
  2. 服务器模式：本机选择“服务器”后点击“开始测试”进入监听，另台机器用客户端连接本机 IP。
  3. 结果区实时显示 iperf3 原始输出，右上角统计栏提取带宽、抖动、丢包、重传与数据量。
  4. 完成的测试自动记入“历史记录”，点击某一行可回看当次输出；支持导出/加载 CSV。

常用选项
  基础配置  带宽限制 -b（UDP 必填）、窗口大小 -w、MSS -M、缓冲区 -l、传输量 -n、块数 -k、间隔 -i
  高级选项  反向 -R、双向 --bidir、禁用 Nagle -N、不分片 --dont-fragment、零拷贝 -Z、
            IPv4/IPv6 -4/-6、TOS -S、DSCP --dscp、省略时间 -O、标题 -T、获取服务器输出
  服务器    单次连接 -1、守护进程 -D、比特率限制、空闲超时、RSA 认证相关、PID 文件、文件传输 -F、CPU 亲和性 -A
  输出      JSON 输出 -J、JSON 流、日志文件 --logfile、时间戳、详细输出 -V、调试模式 --debug、强制刷新

提示
  - iperf3 可执行文件位置：程序目录下的 iperf3.exe 优先，其次为 PATH 中的 iperf3。
  - 配置自动保存在程序目录 config.json，窗口关闭时也会保存；历史记录保存在 history.json。
  - 防火墙需放行测试端口（默认 5201）。
"""


HELP_TEXTS = {
    "mode": "选“客户端”去测别的服务器；选“服务器”让本机当靶子，等别的电脑来测它。",
    "server_ip": "要测试哪台电脑（或服务器），填它的 IP 或域名；服务器模式下不用填。",
    "server_port": "iperf3 测速用的“门牌号”，两端必须一致，默认 5201 就行。",
    "protocol": "TCP 像打电话（可靠、会重发）；UDP 像广播（快、会丢包）。测 UDP 时必须填带宽。",
    "time": "一次测试跑多少秒，时间越长结果越稳定。与“传输数据量”“块数量”三选一：填了后者，这项自动忽略。",
    "parallel": "同时开几条连接一起测：1 条测单连接速度，多条测总带宽上限。",
    "bandwidth": "UDP 模式必填：按这个速度发送，如 100M 表示每秒 100 兆比特。TCP 模式不用填。",
    "window_size": "一次能连续发多少数据不用等对方确认；延迟高的网络调大（如 1M）更快。一般留空自动。",
    "mss": "每个 TCP 数据包里最多装多少字节；一般留空，做路径 MTU 测试才用（如 1400）。",
    "length": "每次读写用的缓冲区大小，如 64K 表示每次读写 64KB 数据；默认让 iperf3 自动处理。",
    "bytes": "不按时间，传完这么多数据就停，如 1G = 传完 1GB 停止。填了它就自动忽略“时长”；和“块数量”只能填一个。",
    "blockcount": "发完指定数量的数据块就停（每块大小由缓冲区长度决定），如 1000。填了它同样忽略“时长”；和“传输数据量”只能填一个。",
    "interval": "每隔几秒打印一次速度，默认 1 秒一条。",
    "format": "结果显示用的单位：自动按大小选 K/M/G，也可以固定按 M 或 G 显示。",
    "connect_timeout": "等对方连上的最长时间（毫秒），如 5000 = 5 秒内连不上就报错。",
    "bind_dev": "指定从哪块网卡发数据，如 eth0；Windows 上一般不用填。",
    "bind_host": "指定用本机的哪个 IP 地址发数据；多网卡或想指定线路时用。",
    "cport": "指定客户端使用的源端口；一般留空，由系统自动分配。",
    "omit": "开头前几秒不统计（如 2 表示前 2 秒算热身，不计入结果），跳过刚连上时的不稳定期。",
    "title": "在输出结果前加一行自己写的标题，方便区分不同测试。",
    "extra_data": "随便写一段文字，会附加到 JSON 输出里，方便脚本读取时打标签。",
    "ipver": "走 IPv4 还是 IPv6；“自动”由系统决定，测 IPv6 网络选“仅 IPv6”。",
    "tos": "IP 头里的服务类型标记（0-255），给数据包设优先级用；家用一般不用填。",
    "dscp": "给数据包打 QoS 优先级标签（0-63），如 46 是高优先级语音；配合路由器限速/优先策略用。",
    "pacing_timer": "UDP 发包的节拍器间隔（微秒），控制发包节奏的精度；一般留空。",
    "rcv_timeout": "测试中超过多少毫秒没收到数据就判定失败退出；默认不设。",
    "reverse": "反过来测：让服务器发给客户端（测下载速度）；默认是客户端发给服务器。",
    "bidir": "两个方向同时测，一次看到上传和下载两个速度。",
    "no_delay": "关掉 TCP 攒包机制，小数据包立刻发出，适合测延迟敏感的场景。",
    "dont_fragment": "数据包不允许被拆开（带 DF 标志），用来探测路径上会不会分片。",
    "zerocopy": "减少数据在系统内核和程序之间的拷贝次数来省 CPU；一般不用开，对比测试时才用。",
    "skip_rx_copy": "接收数据时少做一次内存拷贝，配合零拷贝类测试用；一般不用开。",
    "udp_counters_64bit": "UDP 流量特别大时用 64 位计数防止数字溢出；普通测试不用开。",
    "repeating_payload": "用固定重复的数据填充发送内容，省 CPU，测极限速度时更稳。",
    "get_server_output": "把服务器看到的测试结果也一起拉回来显示，方便对比两端数据是否一致。",
    "server_bitrate_limit": "限制服务器上每个客户端最多能用多少带宽，如 100M。",
    "idle_timeout": "客户端多少秒没动静就把它踢掉；0 表示不限制。",
    "server_max_duration": "每个连接最多测多少秒就自动断开，防止一直占着；0 表示不限。",
    "time_skew_threshold": "两端时钟相差超过多少秒就拒绝连接（防重放攻击）；默认不检查。",
    "username": "开启 RSA 认证时，客户端用来说明“我是谁”的用户名。",
    "rsa_private_key_path": "服务器用来验签的私钥文件（PEM 格式）；开启认证才需要。",
    "rsa_public_key_path": "客户端用来验证服务器的公钥文件（和服务器上的私钥配对）。",
    "authorized_users_path": "允许连接的“用户名+公钥”名单文件（JSON 格式）；服务器端用。",
    "pid_file": "后台运行时把进程号写进这个文件，方便以后找到并关闭它。",
    "file": "把指定文件的内容当作测试数据来发，比如测真实文件传输速度。",
    "affinity": "指定程序跑在哪几个 CPU 核心上，如 0 或 0,1；避免多核干扰测速。",
    "one_off": "服务器只接受一次测试，测完自动退出；适合临时当一次靶机。",
    "daemon": "后台运行：程序窗口关掉后仍在后台工作。",
    "use_pkcs1_padding": "RSA 认证时用旧式 PKCS1 填充方式；只有对方是老版本才需要开。",
    "logfile": "把测试输出同时保存到这个文件里。",
    "timestamps_format": "时间戳怎么写，按 C 语言的时间格式，如 %H:%M:%S；勾选“时间戳”后生效。",
    "debug_level": "调试信息打印多详细：1 最少，4 最多；一般不用动。",
    "json_output": "用 JSON 格式输出结果，方便脚本或程序自动解析。",
    "json_stream": "边测边按行输出 JSON，不用等测试结束就能读到中间结果。",
    "json_stream_full_output": "JSON 流里连每个瞬间的采样数据也全部输出，数据量很大。",
    "verbose": "打印更详细的运行信息，比如连接过程和出错原因。",
    "debug": "打印程序内部的调试信息；排查问题时才开。",
    "version": "只打印 iperf3 的版本号然后退出。",
    "forceflush": "每打印一行就立刻刷出缓冲区；别的程序实时读输出时用。",
    "timestamps": "在每条输出前面加上当前时间。",
}


class Tooltip:
    def __init__(self, widget, text, font, wraplength=300, delay=200):
        self.widget = widget
        self.text = text
        self.font = font
        self.wraplength = wraplength
        self.delay = delay
        self._after_id = None
        self._tip = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<Button-1>", self._toggle, add="+")

    def _schedule(self, _e=None):
        self._cancel()
        self._after_id = self.widget.after(self.delay, self._show)

    def _toggle(self, _e=None):
        if self._tip is not None:
            self._hide()
        else:
            self._cancel()
            self._show()

    def _cancel(self):
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

    def _show(self):
        self._after_id = None
        if self._tip is not None:
            return
        x = self.widget.winfo_rootx() + 4
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        tip = tk.Toplevel(self.widget)
        tip.wm_overrideredirect(True)
        tip.attributes("-topmost", True)
        tip.configure(bg=DIVIDER)
        frame = ctk.CTkFrame(tip, fg_color=CARD_BG, corner_radius=8)
        frame.pack(padx=1, pady=1)
        ctk.CTkLabel(frame, text=self.text, font=self.font, text_color=TEXT, justify="left",
                     anchor="w", wraplength=self.wraplength).pack(padx=12, pady=8)
        tip.update_idletasks()
        w, h = tip.winfo_reqwidth(), tip.winfo_reqheight()
        if x + w > tip.winfo_screenwidth() - 8:
            x = tip.winfo_screenwidth() - 8 - w
        if y + h > tip.winfo_screenheight() - 8:
            y = self.widget.winfo_rooty() - h - 6
        tip.wm_geometry(f"+{x}+{y}")
        self._tip = tip

    def _hide(self, _e=None):
        self._cancel()
        if self._tip is not None:
            try:
                self._tip.destroy()
            except Exception:
                pass
            self._tip = None


class PlaceholderCombo(ctk.CTkComboBox):
    def __init__(self, master, placeholder="", **kwargs):
        super().__init__(master, **kwargs)
        self._placeholder = placeholder
        self._ph_active = False
        self._entry.bind("<FocusIn>", self._focus_in, add="+")
        self._entry.bind("<FocusOut>", self._focus_out, add="+")
        if placeholder:
            self.set("")

    @property
    def placeholder_active(self):
        return self._ph_active

    def _focus_in(self, _e=None):
        if self._ph_active:
            self._ph_active = False
            self.configure(text_color=TEXT)
            ctk.CTkComboBox.set(self, "")

    def _focus_out(self, _e=None):
        if self._ph_active or not self.get().strip():
            if self._placeholder:
                self._ph_active = True
                self.configure(text_color=TEXT_SECONDARY)
                ctk.CTkComboBox.set(self, self._placeholder)

    def set(self, value):
        if self._placeholder and (value == self._placeholder or value == ""):
            self._ph_active = True
            self.configure(text_color=TEXT_SECONDARY)
            ctk.CTkComboBox.set(self, self._placeholder)
        else:
            self._ph_active = False
            self.configure(text_color=TEXT)
            ctk.CTkComboBox.set(self, value)

    def text(self):
        return "" if self._ph_active else self.get().strip()


def find_iperf3():
    exe_name = "iperf3.exe" if IS_WIN else "iperf3"
    local = BASE_DIR / exe_name
    if local.is_file():
        return str(local)
    return shutil.which("iperf3")


def parse_output_line(stats, line):
    m = RE_BITS.search(line)
    if m:
        stats["bandwidth"] = f"{m.group(1)} {BITRATE_UNIT.get(m.group(2))}"
    m = RE_UDP.search(line)
    if m:
        stats["jitter"] = f"{m.group(3)} ms"
        stats["loss"] = f"{m.group(6)}%"
    if "sender" in line or "receiver" in line:
        mb = RE_BYTES.search(line)
        if mb:
            unit = f" {mb.group(2)}B" if mb.group(2) else " B"
            stats["bytes"] = f"{mb.group(1)}{unit}"
        mr = RE_RETR.search(line)
        if mr:
            stats["retransmits"] = mr.group(1)


def parse_elapsed(line):
    m = RE_INTERVAL.search(line)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return None
    return None


def build_command(p, exe):
    cmd = [exe]
    if p["mode"] == "server":
        cmd.append("-s")
        if p["server_port"]:
            cmd += ["-p", p["server_port"]]
        if p["one_off"]:
            cmd.append("-1")
        if p["daemon"]:
            cmd.append("-D")
        if p["pid_file"]:
            cmd += ["-I", p["pid_file"]]
        if p["server_bitrate_limit"]:
            cmd += ["--server-bitrate-limit", p["server_bitrate_limit"]]
        if p["idle_timeout"]:
            cmd += ["--idle-timeout", p["idle_timeout"]]
        if p["server_max_duration"]:
            cmd += ["--server-max-duration", p["server_max_duration"]]
        if p["rsa_private_key_path"]:
            cmd += ["--rsa-private-key-path", p["rsa_private_key_path"]]
        if p["authorized_users_path"]:
            cmd += ["--authorized-users-path", p["authorized_users_path"]]
        if p["time_skew_threshold"]:
            cmd += ["--time-skew-threshold", p["time_skew_threshold"]]
        if p["use_pkcs1_padding"]:
            cmd.append("--use-pkcs1-padding")
        return cmd

    cmd += ["-c", p["server_ip"]]
    if p["server_port"]:
        cmd += ["-p", p["server_port"]]
    if p["protocol"] == "udp":
        cmd.append("-u")
        if p["bandwidth"]:
            cmd += ["-b", p["bandwidth"]]
        if p["udp_counters_64bit"]:
            cmd.append("--udp-counters-64bit")
        if p["repeating_payload"]:
            cmd.append("--repeating-payload")
    if p["connect_timeout"]:
        cmd += ["--connect-timeout", p["connect_timeout"]]
    if p["bind_dev"]:
        cmd += ["--bind-dev", p["bind_dev"]]
    if p["bind_host"]:
        cmd += ["-B", p["bind_host"]]
    if p["reverse"]:
        cmd.append("-R")
    if p["bidir"]:
        cmd.append("--bidir")
    if p["bytes"]:
        cmd += ["-n", p["bytes"]]
    elif p["blockcount"]:
        cmd += ["-k", p["blockcount"]]
    elif p["time"]:
        cmd += ["-t", p["time"]]
    if p["parallel"]:
        cmd += ["-P", p["parallel"]]
    if p["window_size"]:
        cmd += ["-w", p["window_size"]]
    if p["mss"]:
        cmd += ["-M", p["mss"]]
    if p["no_delay"]:
        cmd.append("-N")
    if p["length"]:
        cmd += ["-l", p["length"]]
    if p["cport"]:
        cmd += ["--cport", p["cport"]]
    if p["interval"]:
        cmd += ["-i", p["interval"]]
    if p["format"]:
        cmd += ["--format", p["format"]]
    if p["pacing_timer"]:
        cmd += ["--pacing-timer", p["pacing_timer"]]
    if p["omit"]:
        cmd += ["-O", p["omit"]]
    if p["title"]:
        cmd += ["-T", p["title"]]
    if p["extra_data"]:
        cmd += ["--extra-data", p["extra_data"]]
    if p["get_server_output"]:
        cmd.append("--get-server-output")
    if p["dont_fragment"]:
        cmd.append("--dont-fragment")
    if p["ipv4_only"]:
        cmd.append("-4")
    if p["ipv6_only"]:
        cmd.append("-6")
    if p["tos"]:
        cmd += ["-S", p["tos"]]
    if p["dscp"]:
        cmd += ["--dscp", p["dscp"]]
    if p["zerocopy"]:
        cmd.append("-Z")
    if p["skip_rx_copy"]:
        cmd.append("--skip-rx-copy")
    if p["username"]:
        cmd += ["--username", p["username"]]
    if p["rsa_public_key_path"]:
        cmd += ["--rsa-public-key-path", p["rsa_public_key_path"]]
    if p["file"]:
        cmd += ["-F", p["file"]]
    if p["affinity"]:
        cmd += ["-A", p["affinity"]]
    if p["json_output"]:
        cmd.append("-J")
    if p["json_stream"]:
        cmd.append("--json-stream")
    if p["json_stream_full_output"]:
        cmd.append("--json-stream-full-output")
    if p["logfile"]:
        cmd += ["--logfile", p["logfile"]]
    if p["forceflush"]:
        cmd.append("--forceflush")
    if p["timestamps"]:
        if p["timestamps_format"]:
            cmd.append(f"--timestamps={p['timestamps_format']}")
        else:
            cmd.append("--timestamps")
    if p["rcv_timeout"]:
        cmd += ["--rcv-timeout", p["rcv_timeout"]]
    if p["verbose"]:
        cmd.append("-V")
    if p["debug"]:
        if p["debug_level"]:
            cmd.append(f"--debug={p['debug_level']}")
        else:
            cmd.append("-d")
    if p["version"]:
        cmd.append("-v")
    return cmd


def to_params(cfg):
    p = dict(cfg)
    p["mode"] = "server" if cfg["mode"] == "服务器" else "client"
    p["protocol"] = "udp" if cfg["protocol"] == "UDP" else "tcp"
    p["ipv4_only"] = cfg["ipver"] == "仅 IPv4"
    p["ipv6_only"] = cfg["ipver"] == "仅 IPv6"
    p["format"] = FORMAT_MAP.get(cfg["format"], "")
    for key in NUM_FIELDS:
        t = cfg.get(key, "").strip()
        if t:
            try:
                if float(t) == 0:
                    t = ""
            except ValueError:
                t = ""
        p[key] = t
    return p


def build_defaults():
    d = {}
    for key, spec in INPUT_FIELDS.items():
        d[key] = spec["default"]
    for tab in OPTION_TABS:
        conf = TAB_SCHEMA[tab]
        for f in conf["fields"]:
            d[f["key"]] = f.get("default", "")
        for c in conf.get("checks", []):
            d[c["key"]] = False
    return d


class IperfWorker(threading.Thread):
    def __init__(self, cmd, out_queue):
        super().__init__(daemon=True)
        self.cmd = cmd
        self.q = out_queue
        self.proc = None
        self._stop_event = threading.Event()

    def run(self):
        try:
            self.proc = subprocess.Popen(
                self.cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=CREATE_NO_WINDOW,
            )
        except FileNotFoundError:
            self.q.put(("error", "未找到 iperf3：请把 iperf3.exe 放到程序目录，或把它所在目录加入 PATH"))
            return
        except Exception as exc:
            self.q.put(("error", f"启动失败：{exc}"))
            return
        try:
            for raw in self.proc.stdout:
                if self._stop_event.is_set():
                    break
                self.q.put(("line", raw.rstrip("\r\n")))
            rc = self.proc.wait()
        except Exception as exc:
            self.q.put(("error", f"读取输出失败：{exc}"))
            return
        self.q.put(("stopped" if self._stop_event.is_set() else "exit", rc))

    def stop(self):
        self._stop_event.set()
        proc = self.proc
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass


class IperfFluentApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.configure(fg_color=PAGE_BG)
        self._pick_fonts()

        self.widgets = {}
        self.stats = {}
        self.cur_output = []
        self.run_cfg = None
        self.run_total = 0.0
        self.running = False
        self.worker = None
        self.out_queue = queue.Queue()

        self.cfg = self._load_config()
        self.history = self._load_history()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_topbar()
        self._build_card()
        self.apply_config(self.cfg)
        self.render_history()
        self._show_welcome()

        self.bind("<Return>", self._on_return)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.geometry(self.cfg.get("geometry") or "1180x840")
        self.minsize(1080, 816)
        self.after(60, self._poll_queue)

    # ---------- 外观 ----------

    def _pick_fonts(self):
        try:
            fams = set(tkfont.families(self))
        except Exception:
            fams = set()
        fam = next((n for n in ("苹方-简", "PingFang SC", "Microsoft YaHei UI", "Microsoft YaHei") if n in fams), "Microsoft YaHei UI")
        mono = "Consolas" if "Consolas" in fams else "Courier New"
        self.f_title = ctk.CTkFont(family=fam, size=22, weight="bold")
        self.f_body = ctk.CTkFont(family=fam, size=14)
        self.f_body_bold = ctk.CTkFont(family=fam, size=14, weight="bold")
        self.f_caption = ctk.CTkFont(family=fam, size=12)
        self.f_caption_bold = ctk.CTkFont(family=fam, size=12, weight="bold")
        self.f_mono = ctk.CTkFont(family=mono, size=12)

    def _entry(self, parent, width=140, placeholder=""):
        return ctk.CTkEntry(
            parent, width=width, height=36, corner_radius=RADIUS_CTRL, border_width=1,
            fg_color=CARD_BG, border_color=DIVIDER, text_color=TEXT,
            placeholder_text=placeholder, placeholder_text_color=TEXT_SECONDARY, font=self.f_body,
        )

    def _seg(self, parent, values, width=140, command=None):
        return ctk.CTkSegmentedButton(
            parent, values=values, width=width, height=36, corner_radius=RADIUS_CTRL, font=self.f_body,
            fg_color=DIVIDER, unselected_color=DIVIDER, unselected_hover_color=PAGE_BG,
            selected_color=CARD_BG, selected_hover_color=CARD_BG,
            text_color=TEXT, text_color_disabled=TEXT_SECONDARY, command=command,
        )

    def _secondary_btn(self, parent, text, command, width=96, height=40, small=False):
        return ctk.CTkButton(
            parent, text=text, command=command, width=width, height=height, corner_radius=RADIUS_CTRL,
            fg_color=CARD_BG, hover_color=PAGE_BG, border_width=1, border_color=DIVIDER,
            text_color=TEXT, text_color_disabled=TEXT_SECONDARY,
            font=self.f_caption if small else self.f_body,
        )

    def _make_badge(self, parent, key):
        lbl = ctk.CTkLabel(
            parent, text="!", width=16, height=16, corner_radius=8,
            fg_color=DIVIDER, text_color=TEXT_SECONDARY, font=self.f_caption_bold,
        )
        Tooltip(lbl, HELP_TEXTS[key], self.f_caption)
        lbl.bind("<Enter>", lambda _e, w=lbl: w.configure(fg_color=ACCENT, text_color="#FFFFFF"), add="+")
        lbl.bind("<Leave>", lambda _e, w=lbl: w.configure(fg_color=DIVIDER, text_color=TEXT_SECONDARY), add="+")
        return lbl

    def _cap(self, parent, text, key):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        ctk.CTkLabel(frame, text=text, font=self.f_caption, text_color=TEXT_SECONDARY).pack(side="left")
        if key in HELP_TEXTS:
            self._make_badge(frame, key).pack(side="left", padx=(6, 0))
        return frame

    # ---------- 布局 ----------

    def _build_topbar(self):
        bar = ctk.CTkFrame(self, fg_color=PAGE_BG, corner_radius=0, height=56)
        bar.grid(row=0, column=0, sticky="ew", padx=PAGE_MARGIN, pady=(8, 0))
        bar.grid_propagate(False)
        bar.grid_rowconfigure(0, weight=1)
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(bar, text=APP_NAME, font=self.f_title, text_color=TEXT).grid(row=0, column=0, sticky="w")
        self.top_status = ctk.CTkLabel(bar, text="就绪", font=self.f_caption, text_color=TEXT_SECONDARY)
        self.top_status.grid(row=0, column=1, sticky="e")

    def _build_card(self):
        card = ctk.CTkFrame(self, fg_color=CARD_BG, corner_radius=RADIUS_CARD)
        card.grid(row=1, column=0, sticky="nsew", padx=PAGE_MARGIN, pady=(8, PAGE_MARGIN))
        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=PAGE_MARGIN, pady=PAGE_MARGIN)
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(6, weight=1)

        self._build_input_row(body)
        self._divider(body, 1)

        self.tabs = self._seg(body, SHOW_TABS, width=100, command=self.show_tab)
        self.tabs.grid(row=2, column=0, sticky="w")
        self.tabs.set("基础配置")

        pages_host = ctk.CTkFrame(body, fg_color="transparent", height=PAGES_HEIGHT, corner_radius=0)
        pages_host.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        pages_host.grid_propagate(False)
        pages_host.grid_rowconfigure(0, weight=1)
        pages_host.grid_columnconfigure(0, weight=1)
        self.pages = {}
        for tab in OPTION_TABS:
            self.pages[tab] = self._build_option_page(pages_host, tab)
        self.pages["历史记录"] = self._build_history_page(pages_host)

        self._divider(body, 4)
        self._build_result_header(body)

        self.output_box = ctk.CTkTextbox(
            body, font=self.f_mono, fg_color=PAGE_BG, text_color=TEXT, corner_radius=RADIUS_CTRL,
            border_width=0, wrap="word", height=140,
            scrollbar_button_color=DIVIDER, scrollbar_button_hover_color="#CCCCCC",
        )
        self.output_box.grid(row=6, column=0, sticky="nsew", pady=(8, 0))

        self.progress_bar = ctk.CTkProgressBar(body, height=6, corner_radius=3, fg_color=DIVIDER, progress_color=ACCENT)
        self.progress_bar.set(0)
        self.progress_bar.grid(row=7, column=0, sticky="ew", pady=(8, 0))
        self.progress_bar.grid_remove()

        self._build_footer(body)
        self.show_tab("基础配置")

    def _divider(self, parent, row):
        ctk.CTkFrame(parent, height=1, fg_color=DIVIDER).grid(row=row, column=0, sticky="ew", pady=16)

    def _build_input_row(self, body):
        row = ctk.CTkFrame(body, fg_color="transparent")
        row.grid(row=0, column=0, sticky="ew")
        row.grid_columnconfigure(2, weight=1)

        mode_box = ctk.CTkFrame(row, fg_color="transparent")
        mode_box.grid(row=0, column=0, sticky="w")
        self.mode_seg = self._seg(mode_box, INPUT_FIELDS["mode"]["values"], width=148)
        self.mode_seg.pack(side="left")
        self._make_badge(mode_box, "mode").pack(side="left", padx=(6, 0))
        self.widgets["mode"] = ("seg", self.mode_seg)

        self._cap(row, "服务器地址", "server_ip").grid(row=0, column=1, sticky="w", padx=(12, 8))
        self.ip_entry = self._entry(row, width=160, placeholder="IP 或主机名")
        self.ip_entry.grid(row=0, column=2, sticky="ew")
        self.widgets["server_ip"] = ("entry", self.ip_entry)

        self._cap(row, "端口", "server_port").grid(row=0, column=3, sticky="w", padx=(12, 8))
        self.port_entry = self._entry(row, width=72)
        self.port_entry.grid(row=0, column=4, sticky="w")
        self.widgets["server_port"] = ("entry", self.port_entry)

        proto_box = ctk.CTkFrame(row, fg_color="transparent")
        proto_box.grid(row=0, column=5, sticky="w", padx=(12, 0))
        self.proto_seg = self._seg(proto_box, INPUT_FIELDS["protocol"]["values"], width=118)
        self.proto_seg.pack(side="left")
        self._make_badge(proto_box, "protocol").pack(side="left", padx=(6, 0))
        self.widgets["protocol"] = ("seg", self.proto_seg)

        self._cap(row, "时长(秒)", "time").grid(row=0, column=6, sticky="w", padx=(12, 8))
        self.time_entry = self._entry(row, width=56)
        self.time_entry.grid(row=0, column=7, sticky="w")
        self.widgets["time"] = ("entry", self.time_entry)

        self._cap(row, "并行流", "parallel").grid(row=0, column=8, sticky="w", padx=(12, 8))
        self.par_entry = self._entry(row, width=56)
        self.par_entry.grid(row=0, column=9, sticky="w")
        self.widgets["parallel"] = ("entry", self.par_entry)

    def _build_option_page(self, host, tab):
        conf = TAB_SCHEMA[tab]
        page = ctk.CTkScrollableFrame(
            host, fg_color="transparent", corner_radius=0, height=PAGES_HEIGHT,
            scrollbar_fg_color=CARD_BG, scrollbar_button_color=DIVIDER, scrollbar_button_hover_color="#CCCCCC",
        )
        page.grid(row=0, column=0, sticky="nsew")
        for c in range(3):
            page.grid_columnconfigure(c, weight=1, uniform="optcol")
        fields = conf["fields"]
        for i, spec in enumerate(fields):
            self._make_field_block(page, spec, row=i // 3, col=i % 3)
        checks = conf.get("checks", [])
        if checks:
            crow = (len(fields) + 2) // 3
            cframe = ctk.CTkFrame(page, fg_color="transparent")
            cframe.grid(row=crow, column=0, columnspan=3, sticky="ew", pady=(8, 0))
            for c in range(3):
                cframe.grid_columnconfigure(c, weight=1, uniform="chkcol")
            for i, spec in enumerate(checks):
                cell = ctk.CTkFrame(cframe, fg_color="transparent")
                cell.grid(row=i // 3, column=i % 3, sticky="w", padx=(0, 16), pady=(0, 12))
                cb = ctk.CTkCheckBox(
                    cell, text=spec["label"], font=self.f_body, text_color=TEXT,
                    fg_color=ACCENT, hover_color=ACCENT_HOVER, border_color=TEXT_SECONDARY,
                    checkmark_color="#FFFFFF", checkbox_width=18, checkbox_height=18,
                    corner_radius=4, border_width=2,
                )
                cb.pack(side="left")
                if spec["key"] in HELP_TEXTS:
                    self._make_badge(cell, spec["key"]).pack(side="left", padx=(6, 0))
                self.widgets[spec["key"]] = ("check", cb)
        return page

    def _make_field_block(self, parent, spec, row, col):
        key, kind = spec["key"], spec["type"]
        block = ctk.CTkFrame(parent, fg_color="transparent")
        block.grid(row=row, column=col, sticky="ew", padx=(0, 16), pady=(0, 16))
        block.grid_columnconfigure(0, weight=1)
        head = ctk.CTkFrame(block, fg_color="transparent")
        head.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        ctk.CTkLabel(head, text=spec["label"], font=self.f_caption, text_color=TEXT_SECONDARY).pack(side="left")
        if key in HELP_TEXTS:
            self._make_badge(head, key).pack(side="left", padx=(6, 0))

        if kind == "combo":
            combo_kwargs = dict(
                values=[v for v in spec["values"] if v] if spec.get("placeholder") else spec["values"],
                font=self.f_body, dropdown_font=self.f_body,
                height=36, corner_radius=RADIUS_CTRL, border_width=1, fg_color=CARD_BG,
                border_color=DIVIDER, button_color=CARD_BG, button_hover_color=PAGE_BG,
                dropdown_fg_color=CARD_BG, dropdown_hover_color=PAGE_BG, dropdown_text_color=TEXT,
                text_color=TEXT, state="readonly" if spec.get("readonly") else "normal",
            )
            if spec.get("placeholder") and not spec.get("readonly"):
                w = PlaceholderCombo(block, placeholder=spec["placeholder"], **combo_kwargs)
            else:
                w = ctk.CTkComboBox(block, **combo_kwargs)
            w.grid(row=1, column=0, columnspan=2, sticky="ew")
            self.widgets[key] = ("combo", w)
        elif kind == "choice":
            w = self._seg(block, spec["values"], width=120)
            w.grid(row=1, column=0, columnspan=2, sticky="ew")
            self.widgets[key] = ("seg", w)
        else:
            w = ctk.CTkEntry(
                block, font=self.f_body, height=36, corner_radius=RADIUS_CTRL, border_width=1,
                fg_color=CARD_BG, border_color=DIVIDER, text_color=TEXT,
                placeholder_text=spec.get("placeholder", ""), placeholder_text_color=TEXT_SECONDARY,
            )
            if spec.get("browse"):
                w.grid(row=1, column=0, sticky="ew")
                btn = self._secondary_btn(block, "浏览…", lambda k=key, m=spec["browse"]: self._browse(k, m), width=64, height=36)
                btn.grid(row=1, column=1, sticky="e", padx=(8, 0))
            else:
                w.grid(row=1, column=0, columnspan=2, sticky="ew")
            self.widgets[key] = ("entry", w)

    def _build_history_page(self, host):
        frame = ctk.CTkFrame(host, fg_color="transparent", corner_radius=0)
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_propagate(False)
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        bar = ctk.CTkFrame(frame, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(bar, text="点击任意一行可在下方回看该次输出", font=self.f_caption, text_color=TEXT_SECONDARY).grid(
            row=0, column=0, sticky="w")
        self.hist_load_btn = self._secondary_btn(bar, "加载 CSV", self.import_history_csv, width=88, height=32, small=True)
        self.hist_load_btn.grid(row=0, column=1, padx=(12, 0))
        self.hist_export_btn = self._secondary_btn(bar, "导出 CSV", self.export_history_csv, width=88, height=32, small=True)
        self.hist_export_btn.grid(row=0, column=2, padx=(12, 0))
        self.hist_clear_btn = self._secondary_btn(bar, "清空历史", self.clear_history, width=88, height=32, small=True)
        self.hist_clear_btn.grid(row=0, column=3, padx=(12, 0))

        self.hist_list = ctk.CTkScrollableFrame(
            frame, fg_color="transparent", corner_radius=0, height=228,
            scrollbar_fg_color=CARD_BG, scrollbar_button_color=DIVIDER, scrollbar_button_hover_color="#CCCCCC",
        )
        self.hist_list.grid(row=1, column=0, sticky="nsew")
        return frame

    def _build_result_header(self, body):
        hdr = ctk.CTkFrame(body, fg_color="transparent")
        hdr.grid(row=5, column=0, sticky="ew")
        hdr.grid_columnconfigure(6, weight=1)
        ctk.CTkLabel(hdr, text="测试结果", font=self.f_body_bold, text_color=TEXT).grid(row=0, column=0, sticky="w")

        self.stat_labels = {}
        for i, (cap, key) in enumerate(STAT_DEFS):
            cell = ctk.CTkFrame(hdr, fg_color="transparent")
            cell.grid(row=0, column=1 + i, sticky="w", padx=(24, 0))
            ctk.CTkLabel(cell, text=cap, font=self.f_caption, text_color=TEXT_SECONDARY, anchor="w").pack(anchor="w")
            val = ctk.CTkLabel(cell, text="--", font=self.f_body_bold, text_color=TEXT, anchor="w")
            val.pack(anchor="w")
            self.stat_labels[key] = val

        self.save_result_btn = self._secondary_btn(hdr, "保存结果", self.save_result, width=88, height=32, small=True)
        self.save_result_btn.grid(row=0, column=7, sticky="e")

    def _build_footer(self, body):
        foot = ctk.CTkFrame(body, fg_color="transparent")
        foot.grid(row=8, column=0, sticky="ew", pady=(16, 0))
        foot.grid_columnconfigure(0, weight=1)
        self.footer_msg = ctk.CTkLabel(foot, text="就绪", font=self.f_caption, text_color=TEXT_SECONDARY, anchor="w")
        self.footer_msg.grid(row=0, column=0, sticky="w")
        self.help_btn = self._secondary_btn(foot, "帮助", self.show_help, width=80)
        self.help_btn.grid(row=0, column=1, padx=(12, 0))
        self.reset_btn = self._secondary_btn(foot, "重置配置", self.reset_config, width=96)
        self.reset_btn.grid(row=0, column=2, padx=(12, 0))
        self.stop_btn = self._secondary_btn(foot, "停止测试", self.stop_test, width=96)
        self.stop_btn.grid(row=0, column=3, padx=(12, 0))
        self.stop_btn.configure(state="disabled")
        self.start_btn = ctk.CTkButton(
            foot, text="开始测试", command=self.start_test, width=120, height=40,
            corner_radius=RADIUS_CTRL, fg_color=ACCENT, hover_color=ACCENT_HOVER,
            text_color="#FFFFFF", text_color_disabled=TEXT_SECONDARY, font=self.f_body_bold,
        )
        self.start_btn.grid(row=0, column=4, padx=(12, 0))

    # ---------- 配置读写 ----------

    def collect_cfg(self):
        cfg = {}
        for key, (kind, w) in self.widgets.items():
            if kind == "check":
                cfg[key] = bool(w.get())
            elif isinstance(w, PlaceholderCombo):
                cfg[key] = w.text()
            else:
                cfg[key] = w.get().strip()
        return cfg

    def apply_config(self, cfg):
        defaults = build_defaults()
        for key, (kind, w) in self.widgets.items():
            val = cfg.get(key, defaults.get(key, ""))
            if kind == "check":
                if val:
                    w.select()
                else:
                    w.deselect()
            elif kind == "seg":
                v = str(val)
                if v in SPEC_BY_KEY.get(key, {}).get("values", []):
                    w.set(v)
                elif key in defaults:
                    w.set(defaults[key])
            elif kind == "combo":
                text = "" if val is None else str(val)
                values = SPEC_BY_KEY.get(key, {}).get("values", [])
                if text not in values and SPEC_BY_KEY.get(key, {}).get("readonly"):
                    text = defaults.get(key, values[0] if values else "")
                w.set(text)
            else:
                w.delete(0, "end")
                text = "" if val is None else str(val)
                if text:
                    w.insert(0, text)
                else:
                    w._activate_placeholder()

    def validate_cfg(self, cfg):
        if cfg["mode"] == "客户端" and not cfg["server_ip"]:
            return "请输入服务器地址", "server_ip"
        port = cfg["server_port"]
        if port and (not port.isdigit() or not (1 <= int(port) <= 65535)):
            return "端口必须是 1-65535 的数字", "server_port"
        if cfg.get("bytes") and cfg.get("blockcount"):
            return "“传输数据量 (-n)”和“块数量 (-k)”只能填一个", "bytes"
        if not cfg["parallel"].isdigit() or int(cfg["parallel"]) < 1:
            return "并行流必须是不小于 1 的整数", "parallel"
        use_time = not (cfg.get("bytes") or cfg.get("blockcount"))
        if use_time and cfg["mode"] == "客户端" and (not cfg["time"].isdigit() or int(cfg["time"]) < 1):
            return "时长必须是不小于 1 的整数（或改用传输数据量 / 块数量结束）", "time"
        for key, (num, label) in NUM_FIELDS.items():
            t = cfg.get(key, "")
            if t == "":
                continue
            try:
                v = float(t) if num == "float" else int(t)
            except ValueError:
                return f"“{label}”需要填写数字", key
            if v < 0:
                return f"“{label}”不能为负数", key
        return None, None

    def _load_config(self):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save_config(self):
        cfg = self.collect_cfg()
        cfg["geometry"] = self.geometry()
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _load_history(self):
        try:
            with open(HISTORY_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save_history(self):
        try:
            with open(HISTORY_PATH, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    # ---------- 控件辅助 ----------

    def show_tab(self, name):
        self.tabs.set(name)
        for tab, frame in self.pages.items():
            if tab == name:
                frame.grid()
            else:
                frame.grid_remove()

    def _browse(self, key, mode):
        if mode == "open":
            path = filedialog.askopenfilename(parent=self, title="选择文件")
        else:
            path = filedialog.asksaveasfilename(parent=self, title="选择保存位置")
        if path:
            _, w = self.widgets[key]
            w.delete(0, "end")
            w.insert(0, path)

    def _set_footer(self, text):
        self.footer_msg.configure(text=text)

    def _set_top_status(self, text):
        self.top_status.configure(text=text)

    def _focus_field(self, key):
        tab = TAB_OF_KEY.get(key)
        if tab:
            self.show_tab(tab)
        kind, w = self.widgets[key]
        try:
            w.focus_set()
        except Exception:
            pass

    def _append_output(self, text):
        self.output_box.insert("end", text)
        self.output_box.see("end")

    def _refresh_stats(self):
        for key, lbl in self.stat_labels.items():
            lbl.configure(text=self.stats.get(key, "--"))

    def _show_welcome(self):
        exe = find_iperf3()
        line = f"iperf3：{exe}" if exe else "未检测到 iperf3 —— 请把 iperf3.exe 放到程序目录或加入 PATH"
        self.output_box.delete("1.0", "end")
        self._append_output(f"{APP_NAME} v{APP_VERSION}\n{line}\n\n")

    # ---------- 测试流程 ----------

    def _on_return(self, event):
        if isinstance(event.widget, tk.Text):
            return
        self.start_test()

    def start_test(self):
        if self.running:
            return
        cfg = self.collect_cfg()
        err, key = self.validate_cfg(cfg)
        if err:
            self._set_footer(err)
            self._focus_field(key)
            return

        exe = find_iperf3()
        if not exe:
            self._set_footer("未找到 iperf3：请把 iperf3.exe 放到程序目录，或把它所在目录加入 PATH")
            self.top_status.configure(text="缺少 iperf3")
            return

        self._save_config()
        self.run_cfg = cfg
        params = to_params(cfg)
        cmd = build_command(params, exe)

        self.stats = {key: "--" for _, key in STAT_DEFS}
        self._refresh_stats()
        self.cur_output = []
        self.output_box.delete("1.0", "end")
        self._append_output("$ " + " ".join(cmd) + "\n\n")

        is_client = cfg["mode"] == "客户端"
        end_cond = ""
        if is_client:
            if cfg["bytes"]:
                end_cond = f"传输数据量 {cfg['bytes']}"
            elif cfg["blockcount"]:
                end_cond = f"块数量 {cfg['blockcount']}"
        self.run_total = float(cfg["time"]) if (is_client and not end_cond) else 0.0

        self.out_queue = queue.Queue()
        self.worker = IperfWorker(cmd, self.out_queue)
        self.worker.start()

        self.running = True
        self.start_btn.configure(state="disabled", fg_color=DIVIDER)
        self.stop_btn.configure(state="normal")
        self._set_top_status("测试中")
        if is_client and not end_cond:
            self.progress_bar.set(0)
            self.progress_bar.grid()
            self._set_footer(f"测试进行中：客户端 → {cfg['server_ip']}:{cfg['server_port'] or '5201'}")
        elif is_client:
            self.progress_bar.grid_remove()
            self._set_footer(f"测试进行中：客户端 → {cfg['server_ip']}:{cfg['server_port'] or '5201'}（结束条件：{end_cond}，忽略时长）")
        else:
            self.progress_bar.grid_remove()
            self._set_footer(f"服务器监听中：端口 {cfg['server_port'] or '5201'}（点击“停止测试”结束）")

    def stop_test(self):
        if self.running and self.worker:
            self._set_footer("正在停止…")
            self.worker.stop()

    def _end_run(self):
        self.running = False
        self.start_btn.configure(state="normal", fg_color=ACCENT)
        self.stop_btn.configure(state="disabled")
        self.progress_bar.grid_remove()

    def _poll_queue(self):
        try:
            while True:
                kind, payload = self.out_queue.get_nowait()
                if kind == "line":
                    self._on_line(payload)
                elif kind == "exit":
                    self._on_exit(payload)
                elif kind == "stopped":
                    self._on_stopped()
                elif kind == "error":
                    self._on_error(payload)
        except queue.Empty:
            pass
        self.after(60, self._poll_queue)

    def _on_line(self, line):
        self.cur_output.append(line)
        self._append_output(line + "\n")
        parse_output_line(self.stats, line)
        self._refresh_stats()
        if self.run_total > 0:
            elapsed = parse_elapsed(line)
            if elapsed is not None:
                self.progress_bar.set(max(0.0, min(elapsed / self.run_total, 1.0)))

    def _on_exit(self, rc):
        self._end_run()
        if rc == 0:
            self.progress_bar.set(1.0)
            self._set_top_status("测试完成")
            self._set_footer("测试完成")
            self._add_history()
        else:
            self._set_top_status("测试失败")
            self._set_footer(f"测试失败（返回码 {rc}）")
            self._append_output(f"\n[退出码 {rc}]\n")

    def _on_stopped(self):
        self._end_run()
        self._set_top_status("已停止")
        self._set_footer("测试已停止")

    def _on_error(self, msg):
        self._end_run()
        self._set_top_status("失败")
        self._set_footer(msg)
        self._append_output(f"\n[错误] {msg}\n")

    # ---------- 历史记录 ----------

    def _add_history(self):
        if self.stats.get("bandwidth", "--") == "--":
            return
        cfg = self.run_cfg or {}
        note = ""
        if cfg.get("reverse"):
            note += "反向 "
        if cfg.get("bidir"):
            note += "双向 "
        use_time = not (cfg.get("bytes") or cfg.get("blockcount"))
        rec = {
            "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "mode": cfg.get("mode", ""),
            "protocol": cfg.get("protocol", ""),
            "server": cfg.get("server_ip", "") if cfg.get("mode") == "客户端" else "本机",
            "bandwidth": self.stats.get("bandwidth", "--"),
            "jitter": self.stats.get("jitter", "--"),
            "loss": self.stats.get("loss", "--"),
            "duration": cfg.get("time", "") if use_time else "",
            "parallel": cfg.get("parallel", ""),
            "note": note.strip(),
            "output": "\n".join(self.cur_output),
        }
        self.history.insert(0, rec)
        del self.history[HISTORY_LIMIT:]
        self._save_history()
        self.render_history()

    def render_history(self):
        for child in self.hist_list.winfo_children():
            child.destroy()
        for c, (_, title, width) in enumerate(HIST_COLS):
            ctk.CTkLabel(self.hist_list, text=title, font=self.f_caption_bold, text_color=TEXT_SECONDARY,
                         anchor="w", width=width).grid(row=0, column=c, sticky="w", padx=(0, 8))
        if not self.history:
            ctk.CTkLabel(self.hist_list, text="暂无历史记录", font=self.f_caption, text_color=TEXT_SECONDARY).grid(
                row=1, column=0, columnspan=len(HIST_COLS), sticky="w", pady=(8, 0))
            return
        for r, rec in enumerate(self.history, start=1):
            for c, (key, _, width) in enumerate(HIST_COLS):
                val = str(rec.get(key, "") or "--")
                lbl = ctk.CTkLabel(self.hist_list, text=val, font=self.f_caption, text_color=TEXT,
                                   anchor="w", width=width)
                lbl.grid(row=r, column=c, sticky="w", padx=(0, 8))
                lbl.bind("<Button-1>", lambda _e, rec=rec: self._show_history_output(rec))

    def _show_history_output(self, rec):
        self.output_box.delete("1.0", "end")
        header = (f"# {rec.get('ts', '')}  {rec.get('mode', '')}  {rec.get('protocol', '')}  "
                  f"{rec.get('server', '')}  {rec.get('bandwidth', '')}\n\n")
        body = rec.get("output") or "（该记录无输出文本，可能来自 CSV 导入）"
        self._append_output(header + body + "\n")
        self._set_footer(f"已回看历史输出：{rec.get('ts', '')}")

    def export_history_csv(self):
        if not self.history:
            self._set_footer("没有历史记录可导出")
            return
        path = filedialog.asksaveasfilename(parent=self, title="导出历史记录", defaultextension=".csv",
                                            filetypes=[("CSV 文件", "*.csv"), ("所有文件", "*.*")])
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                w.writerow([title for _, title, _ in HIST_COLS])
                for rec in self.history:
                    w.writerow([rec.get(key, "") for key, _, _ in HIST_COLS])
            self._set_footer(f"已导出 {len(self.history)} 条历史到 {path}")
        except Exception as exc:
            self._set_footer(f"导出失败：{exc}")

    def import_history_csv(self):
        path = filedialog.askopenfilename(parent=self, title="加载历史记录",
                                          filetypes=[("CSV 文件", "*.csv"), ("所有文件", "*.*")])
        if not path:
            return
        loaded = []
        try:
            with open(path, "r", encoding="utf-8-sig", newline="") as f:
                for i, row in enumerate(csv.reader(f)):
                    if i == 0 or len(row) < 10:
                        continue
                    loaded.append({
                        "ts": row[0], "mode": row[1], "protocol": row[2], "server": row[3],
                        "bandwidth": row[4], "jitter": row[5], "loss": row[6],
                        "duration": row[7], "parallel": row[8], "note": row[9], "output": "",
                    })
        except Exception as exc:
            self._set_footer(f"加载失败：{exc}")
            return
        self.history = (loaded + self.history)[:HISTORY_LIMIT]
        self._save_history()
        self.render_history()
        self._set_footer(f"已加载 {len(loaded)} 条记录")

    def clear_history(self):
        self.history = []
        self._save_history()
        self.render_history()
        self._set_footer("历史记录已清空")

    # ---------- 其他按钮 ----------

    def save_result(self):
        text = self.output_box.get("1.0", "end").strip()
        if not text:
            self._set_footer("没有可保存的测试结果")
            return
        path = filedialog.asksaveasfilename(parent=self, title="保存测试结果", defaultextension=".txt",
                                            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text + "\n")
            self._set_footer(f"测试结果已保存到 {path}")
        except Exception as exc:
            self._set_footer(f"保存失败：{exc}")

    def show_help(self):
        self.output_box.delete("1.0", "end")
        self._append_output(HELP_TEXT)
        self._set_footer("已在结果区显示使用说明")

    def reset_config(self):
        self.apply_config(build_defaults())
        self._save_config()
        self._set_footer("配置已重置为默认值")

    def _on_close(self):
        if self.worker and self.worker.is_alive():
            self.worker.stop()
            self.worker.join(timeout=2)
        self._save_config()
        self.destroy()


def main():
    ctk.set_appearance_mode("light")
    app = IperfFluentApp()
    app.mainloop()


if __name__ == "__main__":
    main()

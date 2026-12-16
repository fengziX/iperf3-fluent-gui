# iperf3 带宽测试

Windows 桌面版 iperf3 图形界面：填好地址点“开始测试”，实时看到速度、抖动、丢包和完整输出；每个选项旁有“!”说明，不用背命令行参数。

![界面截图](docs/screenshot.png)

版本：v1.1.2

## 运行

双击 `run.bat`。

- 首次运行会自动查找本机 Python（`py -3` 启动器 / PATH 中的 `python` / 常见安装目录），在项目内创建 `.venv` 并安装 `customtkinter`（清华镜像，失败自动回退官方 PyPI），然后启动；不写死任何路径。
- `.venv` 失效时（例如整个文件夹拷到另一台电脑）会自动重建；也可以手动运行 `setup_venv.bat`。
- 环境要求：Windows 10/11 x64，系统已安装 Python 3.10+（含 tkinter，官方安装包默认自带）。
- 也可以直接运行 `.venv\Scripts\python.exe iperf3_gui.py`。

## iperf3 可执行文件

本仓库不包含 iperf3 程序。请自行下载官方 Windows 版（cygwin 构建，含 `iperf3.exe` 与 `cygwin1.dll`，两个文件都要）放到本目录。

程序按以下顺序查找：

1. 本目录下的 `iperf3.exe`（推荐）
2. PATH 中的 `iperf3`

找不到时界面会提示。

## 功能

| 区域 | 说明 |
|---|---|
| 顶部输入行 | 客户端/服务器、服务器地址、端口、TCP/UDP、时长、并行流 |
| 选项说明 | 每个选项和复选框旁有“!”图标，鼠标悬停或点击弹出通俗解释；空输入框和下拉框显示灰色示例占位 |
| 基础配置 | `-b` `-w` `-M` `-l` `-n` `-k` `-i` `--format` |
| 高级选项 | 连接超时、绑定设备/主机、客户端端口、`-O` `-T` `--extra-data`、IPv4/IPv6、TOS、DSCP、pacing-timer、接收超时、`-R` `--bidir` `-N` `--dont-fragment` `-Z` `--skip-rx-copy` `--udp-counters-64bit` `--repeating-payload` `--get-server-output` |
| 服务器选项 | 比特率限制、空闲超时、最大持续时间、时间偏差阈值、用户名、RSA 私钥/公钥、授权用户、PID 文件、文件传输 `-F`、CPU 亲和性 `-A`、`-1` `-D` `--use-pkcs1-padding` |
| 输出选项 | `--logfile`、时间戳格式、调试级别、`-J` `--json-stream` `--json-stream-full-output` `-V` `--debug` `-v` `--forceflush` `--timestamps` |
| 测试结果 | 实时 iperf3 输出 + 统计栏（带宽/抖动/丢包/重传/数据量）+ 进度条；可保存为 txt |
| 历史记录 | 成功测试自动记录（最多 50 条，`history.json`），点击行回看输出，可导出/加载 CSV、清空 |
| 结束条件 | 时长 / 传输数据量 / 块数量三选一：填了后两者会自动忽略时长 |

快捷键：`Enter` 开始测试（焦点在输出框时除外）。

## 文件

| 文件 | 作用 |
|---|---|
| `iperf3_gui.py` | 主程序（单文件） |
| `run.bat` | 一键启动 |
| `setup_venv.bat` | 重建 `.venv` 并安装 customtkinter |
| `LICENSE` | MIT 许可证 |
| `.venv/` | 虚拟环境（运行 `setup_venv.bat` 生成，不入库） |
| `config.json` | 运行后自动生成：保存的选项 + 窗口位置（不入库） |
| `history.json` | 运行后自动生成：历史记录（不入库） |
| `docs/screenshot.png` | README 界面截图 |

## 说明与致谢

- 功能参考 [duma520/Iperf_GUI](https://github.com/duma520/Iperf_GUI)（v6.0.6）。
- 相比参考版：修复了 UDP 抖动/丢包解析、历史记录持久化、配置文件损坏时不删除原文件。

## 许可

MIT，见 [LICENSE](LICENSE)。

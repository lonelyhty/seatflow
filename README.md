# SeatFlow · 座流

[![Windows tests](https://github.com/lonelyhty/seatflow/actions/workflows/tests.yml/badge.svg)](https://github.com/lonelyhty/seatflow/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

SeatFlow 是 Windows 上的**单账号网页预约工具**。你可以先在学习通的图书馆预约页确认规则，在电脑上选好日期、时段和候选座位。程序通过可见的 Chromium 浏览器完成页面操作，并在提交后核对本人的预约记录。

[图文操作指南](docs/SCHOOLS.md) · [安装与启动](#安装与启动) · [使用须知与免责声明](#使用须知与免责声明)

## 使用须知与免责声明

> SeatFlow 是独立开发的开源项目，与超星、学习通及各高校没有官方合作或隶属关系。公开版仅支持本人单账号、网页操作。
>
> 使用前请确认学校、图书馆及平台允许此类自动化操作。规则不明确时，请先咨询管理方。请勿代约、批量占座、转售座位、共享账号、规避验证或干扰服务。请按需预约，按时到馆，行程有变请通过官方渠道及时取消。
>
> 不同学校的页面和规则可能变化。项目不保证兼容性、耗时或预约成功，结果以学习通的实际有效记录为准。使用者应自行核对设置并依法承担相应责任。本说明不排除依法不能免除的责任。源码许可见 [MIT License](LICENSE)。

## 能做什么

- 保存本人的一套设置。学校入口、馆名、楼层和放号规则按校方网页填写。
- 先测试读取座位，再选最多 8 个候选，按意愿排序。候选列表按学校和房间分别记忆，用于选择一个座位。
- 在本人启动的任务中等待开放，遇到需要本人确认的验证时请在网页上处理。结果不明确时先查预约记录，避免重复操作。

支持的入口是 `office.chaoxing.com` 下的学习通座位预约页面。其他预约系统或特殊认证流程可能无法使用，详见[如何核对入口](docs/SCHOOLS.md#核对入口)。

![SeatFlow 单账号窗口，示例数据来自离线演示](docs/images/saved.png)

## 安装与启动

需要 Windows 10 或 11、Git 和 Python 3.11 或更高版本。安装 Python 时保留 Tcl/Tk，确保命令行中可以使用 `python`。在 PowerShell 中逐行执行以下六条命令，等每一步完成再继续。

```powershell
git clone https://github.com/lonelyhty/seatflow.git
cd seatflow
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe .\seat_reserver_app.py
```

以后在 `seatflow` 文件夹里执行最后一行即可。若本地已有旧版，请先备份个人文件，在新目录重新下载并建虚拟环境，避免混用旧的启动程序和依赖。保留旧数据的用户第一次启动建议加 `--no-autostart`，先核对设置。

## 初次使用

1. 在主窗口填自己的学习通账号和密码。点右上角的「学校与放号规则…」。
2. 从学习通复制本校完整的座位预约入口。按页面原文填写校区或馆名、楼层等信息，核对开放规则后点「应用」。
3. 回到主窗口，核对预约日期、使用时段和开放预约时间。点「测试并读取本层座位」，这一步会登录，不会提交预约。
4. 点「从本层座位中选」，双击添加座位，按意愿排序，点「使用这些候选座位」。只想保存时点「保存配置」。
5. 确认准备正式预约后，再点「保存并启动预约」。保持网络连接、程序和浏览器开启，避免电脑休眠。如已经开放，任务可能立即执行。
6. 「停止 / 关闭浏览器」会结束运行，已经成功的预约需在官方渠道另行取消。不要根据进度提示判断是否已经约到。

## 启动选项与隐私

在上面最后一条命令后加选项，或使用已安装的 `seatflow`、`seatflow-single`、`seatflow-gui` 或 `python -m seat_reserver`。这些入口均打开同一个单账号程序。

| 选项 | 作用 |
| --- | --- |
| `--preview` | 离线预览空白界面，不读取账号、不保存、不联网 |
| `--no-autostart` | 读取设置，本次等待手动启动 |
| `--test-seats` | 用已保存的设置登录并测试读座，不提交预约 |

仅当你主动勾选并保存「下次打开程序自动启动预约」时，正常打开程序才会按已保存的设置自动执行。共享电脑上请勿保存账号。

配置及日志默认位于 `%LOCALAPPDATA%\SeatFlow`，可用环境变量 `SEATFLOW_DATA_DIR` 指定其他目录。账号、密码使用 Windows DPAPI 加密，绑定当前 Windows 用户。入口、座位偏好和日志可能包含个人信息，请勿公开这些文件或将其上传至 Issue。

开发与离线测试见 [CONTRIBUTING.md](CONTRIBUTING.md)。依赖许可见 [THIRD_PARTY.md](THIRD_PARTY.md)。

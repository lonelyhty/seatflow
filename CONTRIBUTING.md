# 参与 SeatFlow

公开版范围为本人单账号、可见浏览器中的网页操作。提交变更时请保持测试和正式预约分离，遇到验证交给用户，结果不明时只核对记录。

## 报告问题

请说明系统版本、Python 版本、界面步骤和脱敏后的错误提示。请使用虚构数据复现，勿上传账号、密码、完整入口、Cookie、预约记录、日志、配置文件、网页快照或其他个人资料。

## 本地检查

按 [README](README.md#安装与启动) 安装 Python 包和 Chromium。在项目目录里运行以下命令。

```powershell
.\.venv\Scripts\python.exe .\scripts\check.py
.\.venv\Scripts\python.exe -m pip wheel --no-deps . --wheel-dir dist
```

测试使用临时数据目录、模拟页面及本地浏览器。完整测试需要 Windows 的 DPAPI 和 Tk 支持。不得使用真实账号或在线预约页面进行测试。模拟测试只能验证演示流程。

提交前检查分发包及文档图片，确认不含个人数据、第三方网页源码或无权分发的素材。原创代码采用 MIT 许可。

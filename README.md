# 电视盒子应用测试平台

面向 Android 电视盒子的本地测试平台：确认设备 → 选择应用 → 选择测试类型 → 查看执行结果。

## 运行

需要 Python 3.11+、Android Platform Tools，并保证 `adb` 已加入 PATH。盒子须开启调试并授权。

```powershell
python -m pip install -r requirements.txt
python server.py
```

浏览器访问 http://127.0.0.1:8765 。服务仅监听本机；可用 PORT 环境变量修改端口。

## 当前功能

- 持久化设备池、一键连接、连接超时、实际通信检查和在线状态轮询。
- 应用名称、图标、搜索选择；app-aliases.json 可补充显示名称。
- 稳定性测试：配置时长及间隔，选择持续监控、随机遥控器或指定操作步骤。
- 随机模式支持方向、确认、返回、菜单；指定步骤示例：右、右、确认、返回、菜单。
- 任务进度、停止、进程与内存采样、异常日志和按键记录。
- 其他专项模块和本机 Codex 集成待接入；AI 模块当前禁用。

随机操作可能触发业务状态变化，应使用测试账号和设备。返回离开目标应用时脚本会重新打开应用。持续监控模式也会启动一次应用。

## 代码组织

- server.py：启动入口及基础 ADB 工具。
- console.py：设备、应用接口和任务调度。
- index.html：四步测试流程。
- test_modules/stability/runner.py：独立稳定性脚本、参数校验和结果判断。
- 未来专项脚本分别置于 test_modules/network、upgrade 等目录。

## 测试结果

每个任务的数据保存在 data/任务ID/：logcat.txt、samples.jsonl、config.json，操作模式另有 actions.jsonl。data 目录不提交到 Git。

当前属于基础稳定性检测，未发现异常时标为待确认，不代表播放质量、性能或内存泄漏全部通过。真实设备兼容性需进一步验证。

## 检查

```powershell
python -m unittest discover -s . -p test_console.py
```

设备池、任务记录、日志、密钥及本地IDE配置不应提交。API密钥只保存在服务内存中。

## 报告与更新

任务结束后在执行台点击“查看 HTML 测试报告”。报告与原始证据位于本地data目录；历史任务可以按需生成报告。

更新记录见 [CHANGELOG.md](CHANGELOG.md)。

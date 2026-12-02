# 盒子 AI 测试助手

Python 3.11+，无第三方依赖。

## 启动

```powershell
cd C:\Users\yuanxinming\PycharmProjects\tv-ai-test-platform
python server.py
```

浏览器打开 http://127.0.0.1:8765 。更新代码后请停止旧进程，再重新启动。

## 页面操作

1. 电脑安装 Android Platform Tools，确保 adb 在 PATH；盒子开启网络调试。
2. 输入盒子 IPv4 地址（可带端口，默认5555），点击连接，在盒子上确认授权。
3. 下拉选择第三方应用（目前显示包名），可以刷新画面、手动遥控。
4. 展开AI设置，填写HTTPS接口基础地址、支持图片的模型名称和API密钥。使用 Chat Completions 兼容协议。
5. 输入目标，开始测试。AI启动应用，循环截图、分析和按键，最多20步。
6. 页面显示每一步的截图和判断依据，支持停止。正在进行的网络请求最长等待60秒；停止后不发出后续动作。结果和截图保存在data目录。

## 范围与限制

- AI设置只保存在服务内存中，重启需重新填写。测试目标和截图会发送至配置的模型服务。
- 目前支持方向键、确认、返回、主页、等待；不支持输入文本、安装升级和网络模拟。
- 结果是AI判断，不等同于人工验收；截图不能准确测量音频、卡顿或长期稳定性。
- 系统提示要求遇到支付、账号修改等敏感操作停止，但模型可能误判，请使用测试账号和测试环境。
- 服务监听0.0.0.0，支持局域网访问。单次只允许运行一个AI任务，运行期间禁止手动按键和切换设备。
- 历史AI任务保存在data/runs.json，证据在data/任务ID目录；旧版任务仍保留在platform.db。
- 未连接真实设备和付费模型完成端到端验收。自动测试使用模拟设备与模型。

## 测试

```powershell
python -m unittest discover -s . -p test_console.py
```

接口实现参考：https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create


## AI探索测试

选择设备及应用后选择AI探索测试，设置探索范围、检查项目和时间/步数预算。默认使用服务器电脑上的Codex CLI及ChatGPT登录（先运行 `codex login`），无需API密钥，消耗该账号订阅额度。Windows下继承已启用的系统代理。也可选择模型API，填写支持图片和Chat Completions的HTTPS接口、模型和密钥。

测试按截图逐步分析并执行遥控，遇到危险操作跳过或停止，结束后可查看、下载独立HTML覆盖报告。报告是AI已发现功能的覆盖记录，不代表应用全部功能或人工验收结果。当前每步启动独立Codex进程，模型分析存在等待时间；回归测试仍在开发中。

新任务记录执行时间并按北京时间展示。修改Python代码后需重启服务；界面修改刷新网页即可。运行测试：`python -m unittest discover -s . -p "test_*.py"`。

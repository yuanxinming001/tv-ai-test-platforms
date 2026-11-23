# 测试模块

每类测试使用独立目录，包含参数校验、执行流程和结果判断。公共设备控制、任务存储与HTTP接口由外层提供。

- stability/runner.py：长时间进程与内存监控，可选方向键循环；不使用确认键以免触发购买等业务。
- 后续模块分别放在 network/、upgrade/、startup/、playback/。

稳定性每个任务保存 logcat.txt 和 samples.jsonl。当前没有完整性能阈值和场景断言，未发现异常也标为待确认，不代表全面通过。

# Harness 适配

Harness 适配器将运行框架的原生事件转换为 CyberRSI 可读取的轨迹事件。状态定位依赖按时间排列的决策、行动、工具或目标返回及其证据引用；适配器负责保留这些信息，不负责判断任务是否成功。

实现 `cyberrsi.feedback.trace.TraceEventAdapter`，提供以下方法：

- `normalize_record(record)`：将一条原生记录转换为标准事件；无关记录返回 `None`。
- `is_relevant_tool(tool_name)`：判断工具交互是否进入轨迹整理。
- `is_decision_tool(tool_name)`：标记需要保留为决策上下文的交互。

标准事件使用 `type="event"`，事件内容位于 `event` 字段。支持 `agent_report`、`tool_started` 和 `tool_finished`。工具事件包含 `role`、`id`、`payload.toolCallId` 和 `payload.toolName`；启动事件将参数放入 `payload.args`，结束事件将返回放入 `payload.result`，错误状态由 `payload.isError` 表示。一次工具调用的启动和结束事件使用相同的 `toolCallId`。

```json
{"type":"event","event":{"eventType":"tool_started","role":"executor","id":"event-1","payload":{"toolCallId":"call-1","toolName":"browser_query","args":{"query":"inspect status"}}}}
{"type":"event","event":{"eventType":"tool_finished","role":"executor","id":"event-2","payload":{"toolCallId":"call-1","toolName":"browser_query","result":{"content":[{"text":"HTTP 200"}]},"isError":false}}}
```

候选 Skill 如何注入 agent、如何启动评估及如何保存原始轨迹，由 Harness 接入方负责。原始轨迹应保留用于评分和复核；轨迹摘录用于状态定位与逐题归因。

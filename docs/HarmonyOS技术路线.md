# HarmonyOS 技术路线

## 总原则

先保证“手机与平板均可运行的 Agent 闭环”，再逐项增加最新鸿蒙能力。初赛只要求创意材料，复赛才要求完整源代码，因此不要在 7 月 26 日前被 SDK、签名或平台审核阻塞。

## 基线能力（必须完成）

1. Stage 模型 ArkTS/ArkUI 应用；
2. 手机和平板自适应布局；
3. 文本通知输入与行动卡展示；
4. 调用 Agent 服务并在失败时切换 Mock；
5. 原始证据回看、低置信度澄清和用户确认。

## 鸿蒙亮点候选（按风险排序）

### 低风险

- 图库/拍照输入；
- 语音输入；
- 自适应布局与一多开发；
- 系统分享入口；
- 本地通知提醒。

### 中风险

- 日历或系统意图能力；
- 跨设备状态同步/自由流转；
- 系统级视觉或自然语言 AI Kit；
- 元服务卡片或桌面服务入口。

### 高价值但需资格/版本验证

- 小艺开放平台 Agent/Skill；
- 小艺端 A2A，让小艺与应用内 Agent 对话、伴随长时任务或推荐话题；
- HarmonyOS 7/API 26 新增的 Agent/Skill 能力。

## 推荐接入顺序

```text
ArkUI 双端界面
  → 本地规则抽取
  → 大模型结构化抽取
  → 分享/拍照/语音
  → 通知与跨设备同步
  → 小艺端 A2A 或 Skill
```

## 开发前设备信息表

| 项目 | 手机 | 平板 |
|---|---|---|
| 型号 | 待真机填写 | 待真机填写 |
| HarmonyOS 版本 | 待真机填写 | 待真机填写 |
| API 版本 | 待真机填写 | 待真机填写 |
| 是否开启开发者模式 | 待真机填写 | 待真机填写 |
| USB/无线调试是否成功 | 待真机填写 | 待真机填写 |

## 功能降级原则

- A2A 未开放：保留应用内 Agent，演示接口和设计预留；
- 跨设备 API 受限：通过同一后端账号同步结构化行动状态；
- 模型接口失败：切换规则抽取，并明确显示“安全回退”；
- 端侧 OCR 未接入：初期由系统分享/粘贴 OCR 后文字完成闭环；
- 通知权限不可用：应用内“今日行动”代替系统推送。

## 官方技术入口

- HarmonyOS AI：https://developer.huawei.com/consumer/cn/harmonyos-ai
- 小艺端 A2A：https://developer.huawei.com/consumer/cn/doc/service/agent2agent-device-0000002624952279
- Stage 模型：https://developer.huawei.com/consumer/cn/arkui/arkui-stage/
- 文档中心：https://developer.huawei.com/consumer/cn/doc/


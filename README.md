# 校园事务证据链智能体（CampusFlow）

> 把群聊、通知、图片转写和语音转写中的校园事务，变成有据、可问、可控、可回退的跨端行动卡。

## 参赛定位

- 赛事：第九届（2026）中国高校计算机大赛—人工智能创意赛
- 赛道：鸿蒙赛道
- 方向：Agent 创新
- 正式作品名：**校园事务证据链智能体**
- 形态：HarmonyOS 手机/平板应用 + FastAPI Agent 服务
- 初赛截止：2026 年 7 月 26 日 24:00

CampusFlow 不做“聊天框套模型”。它围绕校园通知建立完整行动闭环：

```text
粘贴/分享/OCR/语音转写
        ↓
规则 + 可选大模型结构化抽取
        ↓
时间、地点、材料、置信度、字段证据
        ↓
冲突检测 / 最小化澄清 / 用户确认门控
        ↓
行动卡持久化 / 手机即时处理 / 平板全局规划
```

## 已完成能力

### Agent 服务

- 文本通知抽取：绝对日期、相对日期、24:00、地点、材料；
- 每个字段保存原文片段、来源和字符位置；
- 模糊或非法时间进入澄清状态，禁止直接确认；
- 30 分钟窗口冲突检测和临近截止预警；
- 澄清、确认、完成、忽略的状态机与操作历史；
- SQLite 持久化，服务重启后行动卡仍存在；
- OpenAI 兼容模型适配器，模型不可用时安全回退规则；
- FastAPI 接口、Swagger 文档、CORS 和概览统计；
- 17 项自动化测试与真实 HTTP 冒烟脚本。

### HarmonyOS 客户端

- Stage 模型，支持 phone/tablet；
- ArkUI 自适应双栏：手机聚焦当前行动，平板展示驾驶舱；
- 通知输入、行动卡、状态、材料、警告和字段级证据；
- 澄清、确认、完成、忽略按钮真实调用服务端；
- 断网或服务异常时切换内置 Mock，不中断演示。

尚需 DevEco Studio/真机完成的能力：系统分享入口、图片 OCR、语音采集、系统通知和真正的跨设备流转。当前版本已经预留数据接口，但不会把未验证能力冒充成已实现。

## 项目结构

```text
campusflow-agent/
├─ agent-service/
│  ├─ src/campusflow/       抽取器、模型适配、状态机、SQLite、API
│  ├─ tests/                单元测试和接口测试
│  └─ examples/             可直接发送的 HTTP 请求
├─ harmony-app/             HarmonyOS Stage/ArkUI 工程
├─ scripts/                 一键启动与 HTTP 冒烟测试
├─ design/                  交互流程与双端效果稿
├─ docs/                    方案、测试、演示、提交材料
└─ README.md
```

## 一键运行 Agent 服务

需要 Python 3.11+。

```powershell
cd "E:\竞赛\C4-AI 人工智能创意赛\campusflow-agent"
.\scripts\run-demo.ps1
```

启动后打开：

- Swagger：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/health>

另开一个 PowerShell 验证完整流程：

```powershell
.\scripts\smoke-test.ps1
```

手动安装与运行：

```powershell
cd agent-service
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m uvicorn campusflow.api:app --reload --port 8000
```

## 运行测试

```powershell
cd agent-service
.\.venv\Scripts\python.exe -m pytest -q
```

当前基线：**17 passed**。

## 主要 API

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/health` | 服务、抽取模式和存储健康状态 |
| POST | `/api/v1/captures` | 采集通知并生成行动卡 |
| GET | `/api/v1/actions` | 查询行动卡，可按状态过滤 |
| GET | `/api/v1/actions/{id}` | 获取单张行动卡 |
| POST | `/api/v1/actions/{id}/clarify` | 补充明确时间/地点/材料 |
| POST | `/api/v1/actions/{id}/confirm` | 用户确认 |
| POST | `/api/v1/actions/{id}/complete` | 标记完成 |
| POST | `/api/v1/actions/{id}/dismiss` | 忽略但保留记录 |
| GET | `/api/v1/overview` | 驾驶舱统计 |

示例请求见 [demo_requests.http](agent-service/examples/demo_requests.http)。

## 可选大模型配置

默认不需要密钥，规则模式可离线演示。需要使用 OpenAI 兼容接口时复制 `agent-service/.env.example` 中的变量到当前终端环境：

```powershell
$env:CAMPUSFLOW_LLM_BASE_URL="https://your-provider.example/v1"
$env:CAMPUSFLOW_LLM_API_KEY="..."
$env:CAMPUSFLOW_LLM_MODEL="..."
```

只有同时提供地址、密钥和模型时才启用。模型返回的证据必须逐字存在于原文，否则结果被拒绝并保留规则结果。

## 打开 HarmonyOS 应用

1. 使用 DevEco Studio 打开 `harmony-app/`；
2. 让 IDE 根据本机 SDK 完成迁移和签名；
3. 电脑启动 Agent 服务，并确认手机/平板与电脑在同一局域网；
4. 将 `CampusFlowApi.ets` 的默认地址改成电脑局域网 IP，例如 `http://192.168.1.8:8000`；
5. 分别运行 phone 和 tablet，完成真机联调；
6. 服务未连接时应用会显示 Mock 行动卡，可先检查界面。

## 文档入口

- [详细技术实现方案](docs/详细技术实现方案.md)
- [产品与技术方案](docs/产品与技术方案.md)
- [测试报告](docs/测试报告.md)
- [演示与答辩脚本](docs/演示与答辩脚本.md)
- [提交检查清单](docs/提交检查清单.md)
- [开发路线图](docs/开发路线图.md)
- [初赛正式材料](docs/初赛提交材料/)

## 安全边界

- 未经用户确认，不写入外部日历、不发送消息、不代替用户提交；
- 大模型输出必须有原文证据，缺少证据就回退；
- 手机号、邮箱和报名表仅保存在私有仓库与正式材料中；
- 演示数据不得使用未经授权的真实群聊或他人隐私；
- 仓库若改为公开，必须先删除正式报名文档和所有个人信息。

## 初赛前仍需人工完成

- 队长补充参赛学校、团队名称和指导教师；
- 两名成员核对毕业时间等报名信息；
- 全体成员和指导教师签名并填写日期；
- 在 DevEco Studio 完成一次真机编译/安装；
- 平台预提交并核对 PDF 显示、文件名和截止时间。

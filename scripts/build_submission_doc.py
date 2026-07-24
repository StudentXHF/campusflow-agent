"""Build the final C4-AI submission document from the team-provided DOCX.

The source document remains untouched. This script writes only the final copy
and keeps technical claims aligned with the verified implementation.
"""

from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "01-作品说明文档-Agent.docx"
OUTPUT = ROOT / "docs" / "初赛提交材料" / "01-作品说明文档+Agent.docx"


UPDATES = {
    81: "本作品当前以文本通知的粘贴采集为核心入口，将校园事务转化为带来源的行动卡，提取时间、地点和材料；对时间接近的事务进行冲突检测，并为每个字段标注原文证据片段与置信度。信息缺失时先向用户追问，关键状态变更均需确认，支持完成、忽略与回看证据。",
    84: "系统采用“采集—理解—核验—确认—执行”Agent 闭环。鸿蒙端以 ArkTS/ArkUI 实现行动卡、状态操作和手机/平板自适应界面；服务端以 FastAPI、SQLite、规则解析、字段级证据索引和冲突规则完成任务编排。手机承担即时采集与确认，平板展示全局驾驶舱和字段证据。OCR、语音和真实大模型服务已预留接入位置，当前不作为已完成能力宣称。隐私数据遵循最小采集与用户确认原则。",
    87: "创新点不是再做一个聊天机器人，而是让 Agent 的每一步行动都“有据、可问、可控、可回退”，并利用鸿蒙多设备协同把同一事务在不同场景连续推进。当前版本已完成 17 项后端自动化测试，并在 HarmonyOS 手机真机与 HarmonyOS 平板模拟器上验证通知采集、字段证据、冲突提醒、状态流转、重启持久化与跨端同步。",
}


def replace_paragraph(paragraph, text: str) -> None:
    for run in paragraph.runs:
        run.text = ""
    paragraph.runs[0].text = text


def main() -> None:
    document = Document(SOURCE)
    for paragraph_index, text in UPDATES.items():
        replace_paragraph(document.paragraphs[paragraph_index], text)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUTPUT)
    print(f"Generated: {OUTPUT}")


if __name__ == "__main__":
    main()

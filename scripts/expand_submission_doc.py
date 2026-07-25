"""Expand the final C4-AI submission document with verified design details.

The script edits only the final submission copy.  It intentionally describes
implemented capabilities and keeps OCR, voice and live LLM integration as
future extension points rather than completed features.
"""

import argparse
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "docs" / "初赛提交材料" / "01-作品说明文档+Agent.docx"


def set_font(run, *, size=10.5, bold=False, color=None):
    run.font.name = "宋体"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = color


def set_paragraph(paragraph, text, *, bold=False, size=10.5, align=None):
    paragraph.clear()
    run = paragraph.add_run(text)
    set_font(run, size=size, bold=bold)
    fmt = paragraph.paragraph_format
    fmt.line_spacing = 1.28
    fmt.space_after = Pt(5)
    if align is not None:
        paragraph.alignment = align
    return paragraph


def insert_after(paragraph, text, *, bold=False, size=10.5, align=None):
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    from docx.text.paragraph import Paragraph

    result = Paragraph(new_p, paragraph._parent)
    return set_paragraph(result, text, bold=bold, size=size, align=align)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=TARGET)
    args = parser.parse_args()
    output = args.out

    document = Document(TARGET)
    p = document.paragraphs

    # 一、创意描述：扩展为可独立阅读的价值说明。
    set_paragraph(
        p[64],
        "CampusFlow 面向高校中“通知很多、事项容易遗漏、处理过程难追溯”的真实问题，将群聊、教务通知等碎片文本转化为有证据来源的行动卡。它不替用户擅自决定，而是在提取到时间、地点、材料等关键信息后，呈现原文依据、提示潜在冲突，并把最终确认权保留给用户。",
    )
    anchor = insert_after(
        p[64],
        "作品以“把碎片校园通知变成可追溯的跨端行动”为核心创意：学生在手机上快速捕获信息，在平板上查看全局事项与冲突提示；每一条行动均可回看字段证据、确认状态和处理结果，从而减少遗漏、误读和重复确认。",
    )

    # 二、设计稿与交互逻辑：以两张既有设计图为锚点，补足设计目标、流程和跨端说明。
    set_paragraph(p[66], "设计目标与交互原则：让 Agent 的自动化处理始终可见、可问、可控。界面不把解析结果隐藏在对话里，而是将其组织为能被用户逐项核验的行动卡；信息不完整时，先追问再执行；发现时间接近或可能冲突时，先提示再确认。", bold=False)
    set_paragraph(p[68], "图1  校园事务证据链 Agent 核心交互闭环", bold=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
    anchor = p[68]
    for text, bold in [
        ("（1）随手采集：用户将一段通知文本粘贴到输入区。当前版本以文本通知为稳定入口，后续可接入系统分享、OCR 和语音转写，但不将这些扩展能力作为当前已完成能力宣传。", False),
        ("（2）Agent 理解与核验：服务端从文本中抽取事项标题、截止时间、地点和材料，并为每个字段保留对应的原文片段与置信度。若字段缺失、格式不清或时间表达存在歧义，系统生成追问，而不是凭空补全。", False),
        ("（3）确认行动：解析后的事项以行动卡呈现，用户可检查证据、确认、忽略或补充信息；只有在用户确认后，事项才进入后续执行状态。", False),
        ("（4）主动服务：系统将已确认事项放入行动驾驶舱，根据状态显示待确认、已确认、已完成或已忽略，并对时间接近的任务给出冲突提醒。", False),
        ("这一流程的关键不是“自动生成更多待办”，而是让每次自动化都有来源、有边界、有用户确认和可回退的状态记录。", True),
    ]:
        anchor = insert_after(anchor, text, bold=bold)

    set_paragraph(p[70], "图1体现的交互逻辑是一个“采集—解析—证据核验—用户决策—状态流转”的闭环。用户无须学习复杂的指令式操作，只需提供通知原文；系统负责将散乱信息组织成结构化候选项，并通过字段级证据降低黑箱感。")

    set_paragraph(p[73], "图2  鸿蒙手机—平板双端协同效果稿", bold=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
    anchor = p[73]
    for text, bold in [
        ("手机端强调“在信息出现的当下完成采集与确认”。首页保留一块连续输入区，生成后以紧凑列表展示当前最需要处理的事项，适合学生从群聊、课程通知等场景快速进入。", False),
        ("平板端强调“在更大视野下完成核验与规划”。界面采用左侧行动驾驶舱、右侧可信行动卡的双栏布局：左侧用于浏览全部事项及状态，右侧完整展示证据字段、冲突提示和确认按钮，避免在多个页面之间反复跳转。", False),
        ("两端共享同一后端状态：手机采集的信息可在平板查看；平板完成确认或标记完成后，手机重新同步即可看到相同结果。实际测试中已在 HarmonyOS 6.1 手机真机和 MatePad Pro 13 HarmonyOS 6.1 模拟器上完成该链路验证。", False),
        ("视觉设计采用深青色作为产品主色、薄荷绿作为可执行与已确认状态色、浅黄色作为风险提示色。卡片采用低干扰的圆角留白和分层信息结构，使“标题—截止时间—地点—材料—证据—操作”按重要性自然展开。", False),
    ]:
        anchor = insert_after(anchor, text, bold=bold)

    # 三、介绍文档：在原有五部分基础上补足论证和实现边界。
    set_paragraph(p[78], "高校通知常分散在班群、课程平台、公众号、图片和文件中。学生面对的难题不只是“信息太多”，而是难以判断某条消息是否需要行动、关键字段是否完整、结论来自哪里，以及多个事项是否会发生时间冲突。传统日历和待办工具依赖手工录入；普通聊天助手则常只给出结论，难以保留可复核依据。")
    insert_after(p[78], "CampusFlow 将问题定义为“校园事务从非结构化通知到可信行动”的转换问题：既要提高处理效率，也要避免 Agent 在信息不足时越权决策。因此，系统把原始文本、字段证据、用户追问和状态变更连接为一条可追溯链路。")

    set_paragraph(p[81], "当前版本以文本通知粘贴为核心入口。系统生成行动卡时会抽取时间、地点、材料等字段，并展示其原文证据片段与置信度；当事项时间接近时，系统在卡片中给出冲突提醒。用户可对事项执行确认、补充、完成或忽略操作，所有关键状态变化均需由用户触发。")
    insert_after(p[81], "核心功能包括：① 通知文本采集与事项生成；② 字段级证据展示和置信度提示；③ 缺失信息追问；④ 时间接近的冲突检测；⑤ 待确认、已确认、已完成、已忽略的状态管理；⑥ 手机—平板共享后端状态与重新进入后的持久化恢复。")

    set_paragraph(p[84], "系统遵循“采集—理解—核验—确认—执行”的 Agent 闭环。鸿蒙端采用 ArkTS/ArkUI 构建行动卡、状态操作和自适应布局；服务端采用 FastAPI、SQLite、规则解析、字段级证据索引和冲突规则完成事项编排。系统架构将界面展示、业务状态与解析规则分离，便于后续替换解析模块或接入真实大模型服务。")
    insert_after(p[84], "在实现边界上，OCR、语音输入和真实大模型服务已预留接入位置，但当前提交版本的可验证能力以文本解析、证据链、冲突规则、状态流转与跨端同步为准。这样既保留后续演进空间，也确保所有已写入文档的功能均能通过演示与测试材料复核。")

    set_paragraph(p[87], "本作品的创新不在于再增加一个“会聊天的校园助手”，而在于建立可追溯、可追问、可控制、可回退的 Agent 行动机制。每个结构化字段都可对应回原始证据；不确定信息会进入追问，而不是直接执行；关键决策由用户确认；完成或忽略后的状态可被保存和再次查看。")
    insert_after(p[87], "项目还将鸿蒙多设备形态转化为明确分工：手机承担即时捕获与轻量确认，平板承担全局规划、冲突核验和证据阅读。当前版本已通过 17 项后端自动化测试，并完成手机真机、平板模拟器、跨端状态同步与重启持久化验证。")

    set_paragraph(p[90], "CampusFlow 可从竞赛报名、课程作业、讲座活动、实验室预约和社团任务等高频场景切入。其价值不止于提醒，更在于帮助学生在有限注意力下形成“知道什么、依据是什么、下一步做什么、是否已经完成”的闭环。")
    insert_after(p[90], "后续可在学校授权和隐私保护前提下接入更多通知来源，并将证据链与确认机制迁移到教务协作、科研流程、政务通知和企业事务等高信息密度场景。产品将坚持最小采集与用户确认原则，避免把便利性建立在不透明的数据处理之上。")

    document.save(output)
    print(f"Updated: {output}")


if __name__ == "__main__":
    main()

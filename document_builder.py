import os
import re
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from models import ExecutionPlan, AgentState
from loguru import logger


def parse_inline_formatting(paragraph, text):
    pattern = r'(\*\*.*?\*\*|\*.*?\*)'
    parts = re.split(pattern, text)

    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        elif part.startswith('*') and part.endswith('*'):
            run = paragraph.add_run(part[1:-1])
            run.italic = True
        else:
            paragraph.add_run(part)


def build_word_document(state: AgentState):
    plan: ExecutionPlan = state["plan"]
    title = plan.document_title
    sections = state["completed_sections"]
    file_name = f"{title.replace(' ', '_').replace('/', '_').replace(':', '_')}.docx"

    doc = Document()

    # Title Page
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_p.add_run(title)
    title_run.font.size = Pt(24)
    title_run.font.bold = True
    title_p.paragraph_format.space_after = Pt(12)

    # Table of Contents
    toc_p = doc.add_paragraph()
    toc_run = toc_p.add_run("Table of Contents")
    toc_run.font.size = Pt(16)
    toc_run.font.bold = True
    toc_p.paragraph_format.space_after = Pt(12)

    for i, task in enumerate(plan.tasks, 1):
        toc_item = doc.add_paragraph(style="List Bullet")
        toc_item.add_run(f"{i}. {task.title}").font.size = Pt(11)
    doc.add_paragraph()

    # Body Sections
    for section_text in sections:
        lines = section_text.split("\n", 1)
        heading = lines[0].strip()
        body = lines[1] if len(lines) > 1 else ""

        # Main Section Heading
        h = doc.add_heading(level=1)
        h_run = h.add_run(heading)
        h_run.font.size = Pt(16)
        h_run.font.bold = True
        h.paragraph_format.space_after = Pt(12)

        # Parse body line by line
        for line in body.split("\n"):
            stripped = line.strip()
            if not stripped:
                continue

            header_match = re.match(r'^(#{2,4})\s+(.*)', stripped)
            if header_match:
                level = min(len(header_match.group(1)) + 1, 3)
                h = doc.add_heading(level=level)
                h_run = h.add_run(header_match.group(2))
                h_run.font.size = Pt(14 if level == 3 else 12)
                h_run.font.bold = True
                continue

            bullet_match = re.match(r'^[-*]\s+(.*)', stripped)
            if bullet_match:
                p = doc.add_paragraph(style="List Bullet")
                parse_inline_formatting(p, bullet_match.group(1))
                p.paragraph_format.space_after = Pt(6)
                continue

            num_match = re.match(r'^(\d+)\.\s+(.*)', stripped)
            if num_match:
                p = doc.add_paragraph(style="List Number")
                parse_inline_formatting(p, num_match.group(2))
                p.paragraph_format.space_after = Pt(6)
                continue

            # Regular paragraph
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.line_spacing = 1.15
            parse_inline_formatting(p, stripped)

        doc.add_page_break()

    doc.save(file_name)
    abs_path = os.path.abspath(file_name)
    logger.info(f"[BUILDER] Document saved to: {abs_path}")
    return {"final_doc_path": abs_path}
"""Convert supported office/text documents into Markdown."""
from __future__ import annotations

import io
from pathlib import Path

from app.core.exceptions import BusinessError


def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _docx_to_markdown(data: bytes) -> str:
    try:
        from docx import Document
    except ImportError as exc:
        raise BusinessError(
            "服务器缺少 DOCX 转换依赖",
            code=50021,
            http_status=500,
        ) from exc

    document = Document(io.BytesIO(data))
    lines: list[str] = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if not text:
            if lines and lines[-1] != "":
                lines.append("")
            continue
        style = (paragraph.style.name if paragraph.style else "").lower()
        if style.startswith("heading"):
            try:
                level = int(style.replace("heading", "").strip())
            except ValueError:
                level = 2
            lines.append(f"{'#' * min(max(level, 1), 6)} {text}")
        elif style.startswith("title"):
            lines.append(f"# {text}")
        else:
            lines.append(text)
        lines.append("")

    for table in document.tables:
        if table.rows:
            rows = ["| " + " | ".join(cell.text.strip() for cell in row.cells) + " |" for row in table.rows]
            if len(rows) >= 2:
                header = rows[0]
                divider = "| " + " | ".join("---" for _ in table.rows[0].cells) + " |"
                lines.extend([header, divider, *rows[1:], ""])
    return "\n".join(lines).strip()


def _pdf_to_markdown(data: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise BusinessError(
            "服务器缺少 PDF 转换依赖",
            code=50022,
            http_status=500,
        ) from exc

    reader = PdfReader(io.BytesIO(data))
    sections: list[str] = []
    for index, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        sections.append(f"## 第 {index} 页")
        sections.append(text or "_本页没有可提取文本，可能为扫描图片。_")
        sections.append("")
    return "\n".join(sections).strip()


def convert_to_markdown(
    filename: str | None,
    data: bytes,
) -> tuple[str, str]:
    """Return ``(default_title, markdown)`` for a supported upload."""
    safe_name = Path((filename or "document").replace("\\", "/")).name
    extension = Path(safe_name).suffix.lower()
    if not data:
        raise BusinessError("不能上传空文件", code=40020)
    if extension in {".md", ".markdown", ".txt"}:
        markdown = _decode_text(data).strip()
    elif extension == ".docx":
        markdown = _docx_to_markdown(data)
    elif extension == ".pdf":
        markdown = _pdf_to_markdown(data)
    else:
        raise BusinessError(
            "仅支持 Markdown、TXT、PDF 和 DOCX 文档",
            code=41520,
            http_status=415,
        )
    if not markdown:
        raise BusinessError("文档中没有可保存的文本内容", code=40021)
    return Path(safe_name).stem or "未命名文档", markdown

"""Private local storage for normalized Markdown documents."""
from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.core.config import settings


@dataclass(frozen=True, slots=True)
class StoredMarkdown:
    key: str
    size: int


class MarkdownStorage:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if self.root not in path.parents:
            raise ValueError("非法文档路径")
        return path

    async def save(self, markdown: str) -> StoredMarkdown:
        data = markdown.encode("utf-8")
        day = datetime.now(timezone.utc).strftime("%Y%m%d")
        key = f"{day}/{uuid4().hex}.md"
        target = self._path(key)
        target.parent.mkdir(parents=True, exist_ok=True)

        def write() -> None:
            temporary = target.with_suffix(".md.part")
            try:
                temporary.write_bytes(data)
                os.replace(temporary, target)
            except Exception:
                temporary.unlink(missing_ok=True)
                target.unlink(missing_ok=True)
                raise

        await asyncio.to_thread(write)
        return StoredMarkdown(key=key, size=len(data))

    async def read_text(self, key: str) -> str:
        return await asyncio.to_thread(
            lambda: self._path(key).read_text(encoding="utf-8")
        )

    async def delete(self, key: str) -> bool:
        def remove() -> bool:
            try:
                self._path(key).unlink()
                return True
            except FileNotFoundError:
                return False

        return await asyncio.to_thread(remove)

    async def exists(self, key: str) -> bool:
        return await asyncio.to_thread(self._path(key).is_file)


document_storage = MarkdownStorage(settings.DOCUMENT_UPLOAD_DIR)

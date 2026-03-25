import typing

from .models import CrawlerDataEntry


class ProtoCrawler(typing.Protocol):
    @property
    def data(self) -> tuple[CrawlerDataEntry, ...]: ...

    async def sync(self) -> typing.Self: ...

    async def confirm(self) -> None: ...

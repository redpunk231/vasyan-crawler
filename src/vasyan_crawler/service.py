import asyncio
import functools

import vasyan_core as core

from .config import CrawlerServiceConfig
from .models import CrawlerDataEntry
from .protocols import ProtoCrawler


class CrawlerService(core.ProtoService[CrawlerServiceConfig]):
    __service_name__ = 'crawler'
    __class_config__ = CrawlerServiceConfig

    @functools.cached_property
    def _broker(self) -> core.protocols.Broker:
        return core.brokers.broker_nats()

    @functools.cached_property
    def _crawlers(self) -> tuple[ProtoCrawler, ...]:
        crawlers = []
        if self._config.exchange is not None:
            from .exchange import ExchangeCrawler
            crawlers.append(ExchangeCrawler(self._config.exchange))

        return tuple(crawlers)

    async def _prepare_service(self) -> None:
        await self._broker.connect()

    async def _cleanup_service(self) -> None:
        await self._broker.disconnect()

    def _stop_service(self) -> None:
        return

    async def _broadcast_crawler_data(self, entry: CrawlerDataEntry) -> None:
        for subject in entry.subjects:
            await self._broker.send(
                subject=f'{self._service_name}.{subject}',
                payload=entry.payload
            )

    async def _run_service(self) -> None:
        tasks = [
            asyncio.create_task(crawler.sync())
            for crawler in self._crawlers
        ]
        for task in asyncio.as_completed(tasks):
            crawler = await task
            for entry in crawler.data:
                core.logger.info(entry)
                await self._broadcast_crawler_data(entry)
            await crawler.confirm()

import concurrent.futures
import functools
import itertools
import re
import typing

import exchangelib
import vasyan_core as core

from ..config import ExchangeCrawlerConfig, ExchangeRule
from ..models import CrawlerDataEntry
from .subscription import Subscription, SubscriptionItem


class ExchangeCrawler:
    def __init__(self, config: ExchangeCrawlerConfig) -> None:
        self._config = config
        self._data = []

    @functools.cached_property
    def _exchange_account(self) -> exchangelib.Account:
        core.logger.info('Initialization of the Exchange account')
        try:
            account = exchangelib.Account(
                primary_smtp_address=self._config.account.email,
                credentials=exchangelib.Credentials(
                    username=self._config.account.login,
                    password=self._config.account.password
                ),
                autodiscover=True,
            )
            account.protocol.TIMEOUT = 5  # type: ignore
        except Exception as error:
            core.utils.terminate(f'Initialization of Exchange account failed: {error}')

        core.logger.info('Initialization of the Exchange account finished')
        return account

    @functools.cached_property
    def _subscriptions(self) -> tuple[Subscription, ...]:
        return tuple(
            Subscription(
                account=self._exchange_account,
                folder=folder,
                var_path=self._config.sync_states_path
            )
            for folder in self._config.folders
        )

    def _detect_data_entry(self, rule: ExchangeRule, item: SubscriptionItem) -> CrawlerDataEntry | None:
        if rule.folder is not None and rule.folder != item.folder:
            return None

        data = {}
        for field in rule.fields:
            field_value = None
            if field.regex is not None:
                regex = re.compile(field.regex)
                field_value = next(core.utils.extract_by_regex(item.content, regex, group=field.regex_group), None)
            field_value = field_value or field.default
            if field_value is None:
                return None
            data[field.name] = field_value

        return CrawlerDataEntry(tag=rule.tag, subjects=rule.subjects, data=data)

    @core.utils.asynchronous
    def _receive_data(self) -> None:
        self._config.sync_states_path.mkdir(parents=True, exist_ok=True)
        core.logger.info('Start exchange subscriptions sync')
        with concurrent.futures.ThreadPoolExecutor() as executor:
            for sub in self._subscriptions:
                executor.submit(sub.receive_data)

        core.logger.info('Exchange subscriptions was syncronized')
        items_iter = itertools.chain.from_iterable(sub.items for sub in self._subscriptions)
        for rule, item in itertools.product(self._config.rules, items_iter):
            if rule.folder is not None and rule.folder != item.folder:
                continue

            if (entry := self._detect_data_entry(rule, item)) is None:
                continue

            self._data.append(entry)

    @property
    def data(self) -> tuple[CrawlerDataEntry, ...]:
        return tuple(self._data)

    async def sync(self) -> typing.Self:
        await self._receive_data()
        return self

    async def confirm(self):
        for sub in self._subscriptions:
            sub.confirm()

import contextlib
import dataclasses
import functools
import pathlib
import typing

import exchangelib

from ..config import ExchangeFolderConfig

ITEMID_GETTERS = {
    'create': lambda x: x._id,
    'update': lambda x: x._id,
    'read_flag_change': lambda x: x[0] if not x[1] else None,
}


@dataclasses.dataclass
class SubscriptionItem:
    folder: str
    subject: str
    body: str

    @property
    def content(self) -> tuple[str, ...]:
        return (
            self.subject,
            *self.body.splitlines()
        )


class Subscription:
    def __init__(self, account: exchangelib.Account, folder: ExchangeFolderConfig, var_path: pathlib.Path) -> None:
        self._account = account
        self._folder = folder
        self._sync_state_path = var_path.joinpath(f'{folder.name}.sync')
        self._items = []

    def __getitem__(self, index: int) -> SubscriptionItem:
        return self._items[index]

    @property
    def items(self) -> tuple[SubscriptionItem, ...]:
        return tuple(self._items)

    @functools.cached_property
    def _exchange_folder(self) -> exchangelib.Folder:
        folder = self._account.inbox / self._folder.name  # type: ignore
        folder.item_sync_state = self._read_sync_state()  # type: ignore
        return folder  # type: ignore

    def _read_sync_state(self) -> str | None:
        with contextlib.suppress(Exception):
            return self._sync_state_path.read_text()
        return None

    def _get_item_id(self, event_type: str, item: typing.Any) -> exchangelib.ItemId | None:
        return ITEMID_GETTERS.get(event_type, lambda _: None)(item)

    def receive_data(self) -> None:
        exchange_items = tuple(
            item_id for event_type, item in self._exchange_folder.sync_items()  # type: ignore
            if (item_id := self._get_item_id(event_type, item)) is not None
        )
        if exchange_items := exchange_items[:self._folder.depth]:
            for msg in self._account.fetch(exchange_items):
                if msg.is_read:
                    continue

                self._items.append(
                    SubscriptionItem(
                        folder=self._folder.name,
                        subject=msg.subject,
                        body=msg.body,
                    )
                )

    def confirm(self) -> None:
        self._sync_state_path.write_text(self._exchange_folder.item_sync_state)

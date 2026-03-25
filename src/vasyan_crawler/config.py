import pathlib

import pydantic
import vasyan_core as core


class ExchangeRuleField(pydantic.BaseModel):
    name: str
    regex: str | None = None
    regex_group: int = 0
    default: str | None = None


class ExchangeRule(pydantic.BaseModel):
    tag: str
    subjects: list[str]
    folder: str | None = None
    fields: list[ExchangeRuleField] = pydantic.Field(default_factory=list)


class ExchangeFolderConfig(pydantic.BaseModel):
    name: str
    depth: int = pydantic.Field(gt=0, default=20)


class ExchangeAccountConfig(pydantic.BaseModel):
    login: str
    password: str
    email: str


class BaseCrawlerConfig(pydantic.BaseModel):
    pass


class ExchangeCrawlerConfig(pydantic.BaseModel):
    account: ExchangeAccountConfig
    sync_states_path: pathlib.Path = pathlib.Path('/tmp')
    folders: list[ExchangeFolderConfig] = pydantic.Field(default_factory=list)
    rules: list[ExchangeRule] = pydantic.Field(default_factory=list)

    def get_folder(self, name: str) -> ExchangeFolderConfig | None:
        for folder in self.folders:
            if folder.name == name:
                return folder
        return None


class CrawlerServiceConfig(core.Config):
    exchange: ExchangeCrawlerConfig | None = None

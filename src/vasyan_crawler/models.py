import json

import pydantic


class CrawlerDataEntry(pydantic.BaseModel):
    tag: str
    subjects: tuple[str, ...]
    data: dict[str, str] = pydantic.Field(default_factory=dict)

    @property
    def payload(self) -> bytes:
        payload = json.dumps({
            'tag': self.tag,
            'data': self.data
        })
        return payload.encode()

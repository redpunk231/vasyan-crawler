import fire

from .cli import Cli
from .service import CrawlerService


def main() -> None:
    cli = Cli(CrawlerService)
    fire.Fire(cli)

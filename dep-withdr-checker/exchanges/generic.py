from asyncio import Event
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Mapping, List, Tuple


class Status:
    class Mark(StrEnum):
        SUCCESS = 'SUCCESS'
        FAIL = 'FAIL'
        MAINTENANCE = 'MAINTENANCE'

    def __init__(self, status: Mark = Mark.SUCCESS, about: str = 'OK'):
        self.mark = status
        self.about = about

    @staticmethod
    def fail(about: str):
        return Status(Status.Mark.FAIL, about)

    def __str__(self):
        return f'{self.mark} status: {self.about}'

    def __repr__(self):
        return f"Status(Status.Mark.{self.mark}, {repr(self.about)})"


class TokenToNetwork:
    def __init__(self, exchange: str, ticker: str, networks: List[Mapping]):
        self.status = Status()
        self.exchange = exchange
        self.ticker = ticker
        self.networks: List[Mapping] = networks

    @staticmethod
    def fail(exchange, about):
        result = TokenToNetwork(exchange, 'None', [])
        result.status = Status.fail(about)
        return result

    @staticmethod
    def maintenance(exchange, ticker, about='Local maintenance'):
        result = TokenToNetwork(exchange, ticker, [])
        result.status = Status(Status.Mark.MAINTENANCE, about)
        return result

    def __repr__(self):
        return f'TokenToNetwork({self.exchange}, {self.ticker}, {self.networks})'


class Cache:
    def __init__(self, timeout: timedelta):
        self.timeout = timeout

        self.tokens = {}
        self.exp = datetime.now()
        self.fetch = Event()
        self.fetch.set()
        self.fail_state = False
        self.msg = 'Ok'

    def is_valid(self) -> bool:
        return self.exp > datetime.now()

    def is_waiting(self) -> bool:
        return not self.fetch.is_set()

    def is_failed(self) -> bool:
        return self.fail_state

    async def get_tokens(self):
        await self.fetch.wait()
        if self.fail_state:
            return None
        return self.tokens

    async def get_token(self, token: str):
        await self.fetch.wait()
        if self.fail_state:
            return None
        return self.tokens.get(token, [])

    def start_waiting(self):
        self.fetch = Event()
        self.fail_state = False
        self.msg = 'Ok'

    def set_tokens(self, tokens: dict, msg: str):
        self.tokens = tokens
        self.msg = msg
        self.exp = datetime.now() + self.timeout
        self.fetch.set()

    def set_fail(self, msg: str):
        self.fail_state = True
        self.msg = msg
        self.exp = datetime.now() + self.timeout
        self.fetch.set()

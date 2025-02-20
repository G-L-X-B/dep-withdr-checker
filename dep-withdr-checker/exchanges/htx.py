import logging
from aiohttp import ClientSession
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Tuple

from .generic import Cache, TokenToNetwork


EXCHANGE = 'HTX'
HOST = None
PREFIX = None


# random cache lifetime, just to comply with other exchanges
_cache = Cache(timedelta(milliseconds=250))


def configure(section: Mapping):
    global HOST, PREFIX #, API_KEY, API_SECRET
    HOST = section['EndPoint']
    PREFIX = section['Prefix']


async def get_token_network_availability(token: str) -> TokenToNetwork:
    if _cache.is_valid() or _cache.is_waiting():
        logging.debug(
            f'{EXCHANGE}: Retrieving cached value or waiting for inbound request')
        token_data = await _cache.get_token(token)
        logging.debug(f'{EXCHANGE}: Retrieved cached value.')
        if token_data is None:
            res = TokenToNetwork.fail(EXCHANGE, _cache.msg)
        else:
            res = TokenToNetwork(
                EXCHANGE,
                token,
                token_data
            )
    else:
        logging.debug(f'{EXCHANGE}: Cache expired, getting fresh new')
        _cache.start_waiting()
        tokens, msg = await fetch_data()
        if msg != 'Ok':
            _cache.set_fail(msg)
            res = TokenToNetwork.fail(
                EXCHANGE,
                _cache.msg
            )
        else:
            _cache.set_tokens(tokens, msg)
            res = TokenToNetwork(
                EXCHANGE,
                token,
                await _cache.get_token(token)
            )
    return res


async def fetch_data() -> Tuple[dict, str]:
    method = '/reference/currencies'

    async with ClientSession() as session:
        start = datetime.now()
        # timestamp = int(start.timestamp() * 1000)
        headers = {
            # 'x-auth-key': API_KEY,
            # 'x-auth-signature': create_signature(),
            # 'x-auth-timestamp': timestamp,
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
        async with session.get(
            f'{HOST}{PREFIX}{method}',
            headers=headers
        ) as response:
            finish = datetime.now()
            logging.debug(f'{EXCHANGE} timings: {start} - {(finish - start).total_seconds()} - {finish}')

            if response.status != 200:
                msg = f'{response.status}: {response.reason}'
                logging.error(msg)
                return {}, msg
            json = await response.json()
            logging.debug(f'{EXCHANGE}: code={json['code']}')
            tokens = await parse_json(json)
            return tokens, 'Ok'


async def parse_json(json: dict) -> dict:
    tokens = {
        token['currency'].upper(): [{
                'net': net['displayName'],
                'dep': net['depositStatus'] == 'allowed',
                'wit': net['withdrawStatus'] == 'allowed'
            } for net in token['chains']
        ]
        for token in json['data']
    }
    return tokens

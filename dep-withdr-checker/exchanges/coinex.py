import logging
from aiohttp import ClientSession
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Tuple

from .generic import Cache, TokenToNetwork


EXCHANGE = 'CoinEx'
HOST = None
PREFIX = None


_cache = Cache(timedelta(milliseconds=200))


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
    method = '/assets/all-deposit-withdraw-config'

    async with ClientSession() as session:
        start = datetime.now()
        headers = {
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
            logging.debug(f'{EXCHANGE}: code={json['code']} message={json['message']}')
            tokens = await parse_json(json)
            return tokens, 'Ok'


async def parse_json(json: dict) -> dict:
    tokens = {
        pair['asset']['ccy']: [{
                'net': net['chain'],
                'dep': net['deposit_enabled'],
                'wit': net['withdraw_enabled']
            } for net in pair['chains']
        ]
        for pair in json['data']
    }
    return tokens

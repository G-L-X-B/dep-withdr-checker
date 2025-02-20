import hmac
import logging
from aiohttp import ClientSession
from collections.abc import Mapping
from datetime import datetime, timedelta
from hashlib import sha256
from typing import Tuple

from .generic import Cache, TokenToNetwork


EXCHANGE = 'Bybit'
HOST = None
PREFIX = None
API_KEY = None
API_SECRET: str | None = None


_limits = {}
_cache = Cache(timedelta(milliseconds=250))


def configure(section: Mapping):
    global HOST, PREFIX, API_KEY, API_SECRET
    HOST = section['EndPoint']
    PREFIX = section['Prefix']
    API_KEY = section['APIKey']
    API_SECRET = section['APISecret']


async def get_token_network_availability(token: str) -> TokenToNetwork:
    if _cache.is_valid() or _cache.is_waiting():
        logging.debug(f'{EXCHANGE}: Retrieving cached value or waiting for inbound request')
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
    method = '/asset/coin/query-info'
    if _limits.get(method) is not None and _limits[method]['reset'] > datetime.now():
        msg = f'Rate limit exceeded, wait till {_limits[method]['reset']}'
        logging.error(msg)
        return {}, msg
    async with ClientSession() as session:
        params = {}
        start = datetime.now()
        timestamp = int(start.timestamp() * 1000)
        headers = {
            'X-BAPI-API-KEY': API_KEY,
            'X-BAPI-SIGN': create_signature(
                timestamp,
                '&'.join(f'{key}={value}' for key, value in params.items())
            ),
            'X-BAPI-TIMESTAMP': str(timestamp),
            'Content-Type': 'application/json'
        }
        async with session.get(
            f'{HOST}{PREFIX}{method}',
            params=params,
            headers=headers
        ) as response:
            finish = datetime.now()
            logging.debug(f'{EXCHANGE} timings: {start} - {(finish - start).total_seconds()} - {finish}')
            _limits[method] = {
                'reset': datetime.fromtimestamp(
                    int(response.headers['X-Bapi-Limit-Reset-Timestamp']) / 1000
                ),
                'limit': response.headers['X-Bapi-Limit-Status']
            }
            logging.debug(f'{EXCHANGE} {_limits[method]['limit']} requests left until {_limits[method]['reset']}')

            if response.status != 200:
                msg = f'{response.status}: {response.reason}'
                logging.error(msg)
                return {}, msg
            json = await response.json()
            logging.debug(f'{EXCHANGE}: retCode={json['retCode']} retMsg={json['retMsg']}')
            tokens = await parse_json(json)
            return tokens, 'Ok'


def create_signature(timestamp, payload: str):
    sign_str = f'{timestamp}{API_KEY}{payload}'
    return hmac.new(API_SECRET.encode(), sign_str.encode(), sha256).hexdigest()


async def parse_json(json: dict) -> dict:
    tokens = {
        coin['coin']: [{
                'net': net['chain'],
                'dep': net['chainDeposit'] == '1',
                'wit': net['chainWithdraw'] == '1'
            } for net in coin['chains']
        ]
        for coin in json['result']['rows']
    }
    return tokens

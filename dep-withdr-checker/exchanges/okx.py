import hmac
import logging
from aiohttp import ClientSession
from base64 import b64encode
from collections.abc import Mapping
from datetime import datetime, timedelta, UTC
from hashlib import sha256
from itertools import groupby

from .generic import Cache, TokenToNetwork


EXCHANGE = 'OKX'
HOST = None
PREFIX = None
API_KEY = None
API_SECRET: str | None = None
PASSPHRASE: str | None = None


_limits = {}
_cache = Cache(timedelta(milliseconds=200))


def configure(section: Mapping):
    global HOST, PREFIX, API_KEY, API_SECRET, PASSPHRASE
    HOST = section['EndPoint']
    PREFIX = section['Prefix']
    API_KEY = section['APIKey']
    API_SECRET = section['APISecret']
    PASSPHRASE = section['Passphrase']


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


async def fetch_data():
    method = '/asset/currencies'
    limit_per_second = 6
    if (_limits.get(method) is not None
            and _limits[method]['reset'] > datetime.now()
            and _limits[method]['limit'] <= 0):
        msg = f'Rate limit exceeded, wait till {_limits[method]['reset']}'
        logging.error(msg)
        return {}, msg
    async with ClientSession() as session:
        params = {}
        start = datetime.now()
        timestamp = datetime.now(UTC).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
        headers = {
            'OK-ACCESS-KEY': API_KEY,
            'OK-ACCESS-SIGN': create_signature(
                timestamp,
                f'{PREFIX}{method}',
                params
            ),
            'OK-ACCESS-TIMESTAMP': timestamp,
            'OK-ACCESS-PASSPHRASE': PASSPHRASE,
            'Content-Type': 'application/json'
        }
        async with session.get(
            f'{HOST}{PREFIX}{method}',
            params=params,
            headers=headers
        ) as response:
            finish = datetime.now()
            logging.debug(f'{EXCHANGE} timings: {start} - {(finish - start).total_seconds()} - {finish}')
            try:
                lim_dict = _limits[method]
                if lim_dict['reset'] > finish:
                    limit = lim_dict['limit']
                    reset = lim_dict['reset']
                else:
                    limit = limit_per_second
                    reset = finish + timedelta(seconds=1)
            except KeyError:
                limit = limit_per_second
                reset = finish + timedelta(seconds=1)
            finally:
                limit -= 1

            _limits[method] = {
                'reset': reset,
                'limit': limit
            }
            logging.debug(f'{EXCHANGE} {limit} requests left until {reset}')
            if response.status != 200:
                msg = f'{response.status}: {response.reason}'
                logging.error(msg)
                return {}, msg

            json = await response.json()
            # print([(k, tuple(map(lambda x: (x['chain'], x['canDep'], x['canWd']), g))) for k, g in groupby(json['data'], lambda x: x['ccy'])])
            logging.debug(f'{EXCHANGE}:{json['code']}: {json['msg']}')
            tokens = await parse_json(json)
            return tokens, 'Ok'


def create_signature(timestamp, method: str, params: dict, body: str = ''):
    """Only works for GET requests rn, can change later if needed."""
    path = method
    if params:
        path += '?' + '&'.join(f'{key}={value}' for key, value in params.items())
    sign_str = f'{timestamp}GET{path}{body}'
    return b64encode(
        hmac.new(
            API_SECRET.encode(),
            sign_str.encode(),
            sha256
        ).digest()
    ).decode()


async def parse_json(json: dict) -> dict:
    tokens = {
        k: [{
                'net': net['chain'],
                'dep': net['canDep'],
                'wit': net['canWd']
            } for net in g
        ]
        for k, g in groupby(json['data'], lambda r: r['ccy'])
    }
    return tokens

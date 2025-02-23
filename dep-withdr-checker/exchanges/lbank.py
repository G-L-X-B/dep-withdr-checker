import logging
from aiohttp import ClientSession
from collections.abc import Mapping
from datetime import datetime, timedelta

from .generic import TokenToNetwork


EXCHANGE = 'LBank'
HOST = None
PREFIX = None


_limits = {}


def configure(section: Mapping):
    global HOST, PREFIX
    HOST = section['Endpoint']
    PREFIX = section['Prefix']


async def get_token_network_availability(token: str) -> TokenToNetwork:
    method = '/assetConfigs.do'
    if (_limits.get(method) is not None
        and _limits[method]['reset'] > datetime.now()
        and _limits[method]['limit'] == 0):
        return TokenToNetwork.fail(
            EXCHANGE,
            f'Rate limit exceeded, wait till {_limits[method]['reset']}')
    async with ClientSession() as session:
        start = datetime.now()
        async with session.get(
            f'{HOST}{PREFIX}{method}',
            params={'assetCode': token},
            headers={'Content-Type': 'application/json'}
        ) as response:
            finish = datetime.now()
            logging.debug(f'{EXCHANGE} timings: {start} - {(finish - start).total_seconds()} - {finish}')
            if _limits.get(method) is None or _limits[method]['reset'] < start:
                _limits[method] = {
                    'reset': datetime.now() + timedelta(seconds=10),
                    'limit': 200 - 1
                }
            else:
                _limits[method]['limit'] -= 1

            if response.status != 200:
                return TokenToNetwork.fail(EXCHANGE, response.reason)
            json = await response.json()
            if json['result'] == 'false':
                msg = f'{json['error_code']}: {json['msg']}'
                logging.debug(f'{EXCHANGE}: {msg}')
                return TokenToNetwork.fail(EXCHANGE, msg)
            return TokenToNetwork(
                EXCHANGE,
                token,
                [{
                        'net': net['chainName'],
                        'dep': net['canDeposit'],
                        'wit': net['canDraw']
                    } for net in json['data']
                ]
            )

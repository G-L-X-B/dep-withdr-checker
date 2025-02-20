import logging
from aiohttp import ClientSession
from collections.abc import Mapping
from datetime import datetime

from .generic import TokenToNetwork


EXCHANGE = 'gate.io'
HOST = None
PREFIX = None


_limits = {}


def configure(section: Mapping):
    global HOST, PREFIX
    HOST = section['EndPoint']
    PREFIX = section['Prefix']


async def get_token_network_availability(token: str) -> TokenToNetwork:
    method = '/wallet/currency_chains'
    if _limits.get(method) is not None and _limits[method]['reset'] > datetime.now():
        return TokenToNetwork.fail(
            EXCHANGE,
            f'Rate limit exceeded, wait till {_limits[method]['reset']}')
    async with ClientSession() as session:
        start = datetime.now()
        async with session.get(
            f'{HOST}{PREFIX}{method}',
            params={'currency': token},
            headers={'Content-Type': 'application/json'}
        ) as response:
            finish = datetime.now()
            server_in = datetime.fromtimestamp(
                int(response.headers['X-In-Time']) / 1000000
            )
            server_out = datetime.fromtimestamp(
                int(response.headers['X-Out-Time']) / 1000000
            )
            logging.debug(f'{EXCHANGE} timings: {start} - {(server_in - start).total_seconds()} - {(server_out - server_in).total_seconds()} - {(finish - server_out).total_seconds()} - {finish}')
            _limits[method] = {
                'reset': datetime.fromtimestamp(
                    int(response.headers['X-Gate-RateLimit-Reset-Timestamp'])
                ),
                'limit': response.headers['X-Gate-RateLimit-Requests-Remain']
            }
            logging.debug(f'{EXCHANGE} {_limits[method]['limit']} requests left until {_limits[method]['reset']}')
            if response.status != 200:
                return TokenToNetwork.fail(EXCHANGE, response.reason)
            return TokenToNetwork(
                EXCHANGE,
                token,
                [{
                        'net': net['chain'],
                        'dep': net['is_deposit_disabled'] == 0,
                        'wit': net['is_withdraw_disabled'] == 0
                    } for net in await response.json()
                ]
            )

from asyncio import gather
# from typing import List

from . import ascendex
from . import binance
# from . import binanceus
# from . import bingx
from . import bitget
from . import bybit
# from . import coinbase
# from . import cryptocom
from . import coinex
from . import gateio
from . import htx
# from . import kraken
from . import kucoin
from . import lbank
# from . import mexc
from . import okx


async def fetch_token_network_availability(token: str):
    tasks = (
        ascendex.get_token_network_availability,
        binance.get_token_network_availability,
        # binanceus.get_token_network_availability,
        # bingx.get_token_network_availability,
        bitget.get_token_network_availability,
        bybit.get_token_network_availability,
        # coinbase.get_token_network_availability,
        coinex.get_token_network_availability,
        # cryptocom.get_token_network_availability,
        gateio.get_token_network_availability,
        htx.get_token_network_availability,
        # kraken.get_token_network_availability,
        kucoin.get_token_network_availability,
        lbank.get_token_network_availability,
        # mexc.get_token_network_availability,
        okx.get_token_network_availability,
    )
    return await gather(*(task(token) for task in tasks))

from collections.abc import Mapping

from . import ascendex
from . import binance
from . import bitget
from . import bybit
from . import coinex
from . import gateio
from . import htx
from . import kucoin
from . import lbank
# from . import mexc
from . import okx


def configure(config: Mapping):
    ascendex.configure(config[ascendex.EXCHANGE])
    binance.configure(config[binance.EXCHANGE])
    bitget.configure(config[bitget.EXCHANGE])
    bybit.configure(config[bybit.EXCHANGE])
    coinex.configure(config[coinex.EXCHANGE])
    gateio.configure(config[gateio.EXCHANGE])
    htx.configure(config[htx.EXCHANGE])
    kucoin.configure(config[kucoin.EXCHANGE])
    lbank.configure(config[lbank.EXCHANGE])
    # mexc.configure(config[mexc.EXCHANGE])
    okx.configure(config[okx.EXCHANGE])

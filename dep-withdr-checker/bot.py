import logging
from asyncio import run
from itertools import chain
from configparser import ConfigParser

from aiogram import Bot, Dispatcher
from aiogram import html
from aiogram.enums.parse_mode import ParseMode
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import Message
from aiohttp import ClientSession
from prettytable import HRuleStyle, PrettyTable, VRuleStyle


dp = Dispatcher()


@dp.message(CommandStart())
async def greet(message: Message):
    await message.answer('''Добро пожаловать!
Бот показывает доступность ввода/вывода токенов в разных сетях на разных биржах.
Для получения информации по конкретному токену используй комманду <b>!status</b>.
Например: <code>!status USDT</code>''', ParseMode.HTML)


@dp.message(Command('status', prefix='!'))
async def display_token_status(message: Message, command: CommandObject):
    global config
    if command.args is None:
        await message.answer(
            f'''Не вижу токен, который надо найти!
Вот формат команды: <code>!status {html.quote('<token>')}</code>.''',
            ParseMode.HTML)
        return

    ticker = command.args.split()[0].upper()
    async with ClientSession() as session:
        async with session.get(f'{config['Bot']['Endpoint']}{ticker}') as response:
            results = await response.json()
    net_width = max(
        map(
            lambda k: len(k['net']),
            chain(*results.values())
        ),
        default=0
    )

    queue = []
    for exchange, data in results.items():
        block = make_table(exchange, ticker, data, net_width)
        if sum(map(lambda t: len(t), queue)) + len(block) + 2 * len(queue) > 4096:
            await message.answer(f'<pre>{'\n\n'.join(queue)}</pre>', ParseMode.HTML)
            queue = []
        queue.append(block)
    await message.answer(f'<pre>{'\n\n'.join(queue)}</pre>', ParseMode.HTML)


def make_table(exchange: str, ticker: str, data: list[dict], net_width: int = None):
    table = PrettyTable(
        [ticker, 'Dep', 'Wit'],
        align='l',
        hrules=HRuleStyle.HEADER,
        vrules=VRuleStyle.NONE,
        padding_width=0,
        left_padding_width=0,
        right_padding_width=1,
        sortby=ticker
    )
    if net_width is not None:
        table.min_width[ticker] = net_width
    table.add_rows(
        [net['net'], '✅' if net['dep'] else '❌', '✅' if net['wit'] else '❌']
        for net in data
    )
    res_str = f'{exchange}\n{table}'
    return res_str


async def main(config):
    bot = Bot(config['Bot']['Token'])

    await bot.delete_webhook(drop_pending_updates=True)

    logging.info('Booting test bot environment')
    await dp.start_polling(bot)


if __name__ == '__main__':
    config = ConfigParser()
    config.read('config.cfg')
    logging.basicConfig(
        level=config['Bot']['LogLevel'],
        filename=config['Bot']['LogFile']
    )
    run(main(config))

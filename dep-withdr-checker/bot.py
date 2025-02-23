# Да выкинуть этого бота в другой сервис нафиг
import logging
from asyncio import run
from itertools import chain
from configparser import ConfigParser

from aiogram import Bot, Dispatcher
from aiogram import html
from aiogram.enums.parse_mode import ParseMode
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import Message
from prettytable import HRuleStyle, PrettyTable, VRuleStyle

from exchanges import configure
from exchanges.aggregate import fetch_token_network_availability
from exchanges.generic import Status


dp = Dispatcher()


@dp.message(CommandStart())
async def greet(message: Message):
    await message.answer('''Добро пожаловать!
Бот показывает доступность ввода/вывода токенов в разных сетях на разных биржах.
Для получения информации по конкретному токену используй комманду <b>!status</b>.
Например: <code>!status USDT</code>''', ParseMode.HTML)


@dp.message(Command('status', prefix='!'))
async def display_token_status(message: Message, command: CommandObject):
    if command.args is None:
        await message.answer(
            f'''Не вижу токен, который надо найти!
Вот формат команды: <code>!status {html.quote('<token>')}</code>.''',
            ParseMode.HTML)
        return

    results = await fetch_token_network_availability(command.args.split()[0].upper())
    net_width = max(
        map(
            lambda x: len(x['net']),
            chain(*map(
                lambda ttn: ttn.networks,
                results
            ))
        ),
        default=0
    )

    queue = []
    for result in results:
        block = make_table(result, net_width)
        if sum(map(lambda t: len(t), queue)) + len(block) + 2 * len(queue) > 4096:
            await message.answer(f'<pre>{'\n\n'.join(queue)}</pre>', ParseMode.HTML)
            queue = []
        queue.append(block)
    await message.answer(f'<pre>{'\n\n'.join(queue)}</pre>', ParseMode.HTML)


def make_table(entry, net_width: int = None):
    if entry.status.mark != Status.Mark.SUCCESS:
        res_str = f'{entry.exchange}: Ошибка при получении токена: {entry.status}.'
    else:
        table = PrettyTable(
            [entry.ticker, 'Dep', 'Wit'],
            align='l',
            hrules=HRuleStyle.HEADER,
            vrules=VRuleStyle.NONE,
            padding_width=0,
            left_padding_width=0,
            right_padding_width=1,
            sortby=entry.ticker
        )
        if net_width is not None:
            table.min_width[entry.ticker] = net_width
        table.add_rows(
            [net['net'], '✅' if net['dep'] else '❌', '✅' if net['wit'] else '❌']
            for net in entry.networks
        )
        res_str = f'{entry.exchange}\n{table}'
    return res_str


async def create_bot(config):
    bot = Bot(config['Bot']['Token'])
    await bot.delete_webhook(drop_pending_updates=True)
    return bot


async def main(config):
    configure(config)

    bot = Bot(config['Bot']['Token'])

    await bot.delete_webhook(drop_pending_updates=True)

    logging.info('Booting test bot environment')
    await dp.start_polling(bot)


if __name__ == '__main__':
    config = ConfigParser()
    config.read('config.cfg')
    logging.basicConfig(
        level={
            'Debug': logging.DEBUG
        }[config['DEFAULT']['LogLevel']],
        filename=config['DEFAULT']['Filename']
    )
    run(main(config))

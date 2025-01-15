# Пока только хук на бота, но вместо этого тут должен быть ендпоинт,
# а бот нафиг в отдельном сервисе на этот эндпоинт запросы кидает
import logging
from configparser import ConfigParser
from contextlib import asynccontextmanager

from aiogram.types import Update
from fastapi import FastAPI, Request

import exchanges
from bot import dp
from bot import create_bot


config = ConfigParser()
config.read('config.cfg')
logging.basicConfig(
    level={
        'Debug': logging.DEBUG
    }[config['DEFAULT']['LogLevel']]
)

WEBHOOK_PATH = f'/bot/{config['Bot']['Token']}'
bot = None


@asynccontextmanager
async def lifespan(application: FastAPI):
    global bot
    exchanges.configure(config)
    webhook_url = f'{config['DEFAULT']['Host']}{WEBHOOK_PATH}'
    bot = await create_bot(config)
    await bot.set_webhook(
        url=webhook_url,
        allowed_updates=dp.resolve_used_update_types(),
        drop_pending_updates=True
    )
    yield
    bot.delete_webhook()


app = FastAPI(lifespan=lifespan)


@app.post(WEBHOOK_PATH)
async def bot_webhook(request: Request):
    update = Update.model_validate(await request.json(), context={'bot': bot})
    print(update)
    await dp.feed_update(bot, update)

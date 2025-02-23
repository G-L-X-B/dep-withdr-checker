import logging
from configparser import ConfigParser
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

import exchanges
from exchanges.aggregate import fetch_token_network_availability


config = ConfigParser()
config.read('config.cfg')
logging.basicConfig(
    level=config['Server']['LogLevel'],
    filename = config['Server']['LogFile']
)


@asynccontextmanager
async def lifespan(application: FastAPI):
    exchanges.configure(config)
    yield


app = FastAPI(lifespan=lifespan)


@app.get('/ping')
def ping():
    return b'pong'


@app.get('/token/{token}')
async def get_token(token: str):
    results = await fetch_token_network_availability(token.upper())
    return {
        ttn.exchange: ttn.networks
        for ttn in results
    }


if __name__ == '__main__':
    uvicorn.run(
        'main:app',
        host=config['Server']['Host'],
        port=int(config['Server']['Port']),
        log_config={
            "version": 1,
            "disable_existing_loggers": False,
            # "formatters": {
            #     "standard": {"format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"},
            # },
            "handlers": {
                "default": {
                    "level": "INFO",
                    # "formatter": "standard",
                    "class": "logging.handlers.RotatingFileHandler",
                    "filename": config['Server']['UvicornLog'],
                    "maxBytes": 10485760,
                    "encoding": "utf-8"
                },
            },
            "loggers": {
                "": {  # root logger
                    "level": config['Server']['LogLevel'],
                    "handlers": ["default"],
                    "propagate": False,
                },
                # "uvicorn.error": {
                #     "level": "DEBUG",
                #     "handlers": ["default"],
                # },
                # "uvicorn.access": {
                #     "level": "DEBUG",
                #     "handlers": ["default"],
                # },
            },
        }
    )

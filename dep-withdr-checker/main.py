import logging
from configparser import ConfigParser
from contextlib import asynccontextmanager

from fastapi import FastAPI

import exchanges
from exchanges.aggregate import fetch_token_network_availability


config = ConfigParser()
config.read('config.cfg')
logging.basicConfig(
    level={
        'Debug': logging.DEBUG
    }[config['DEFAULT']['LogLevel']],
    filename = config['DEFAULT']['Filename']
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

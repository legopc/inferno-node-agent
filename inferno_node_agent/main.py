from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from inferno_node_agent import auth
from inferno_node_agent.config import BIND_HOST, BIND_PORT
from inferno_node_agent.routes import (
    bootc,
    bootstrap,
    config,
    hardware,
    health,
    info,
    logs,
    metrics,
    ota,
    services,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    auth.load_token()
    yield


app = FastAPI(title="inferno-node-agent", version="0.1.0", lifespan=lifespan)

app.include_router(info.router)
app.include_router(bootstrap.router)
app.include_router(health.router)
app.include_router(config.router)
app.include_router(services.router)
app.include_router(ota.router, prefix="/ota")
app.include_router(metrics.router)
app.include_router(logs.router)
app.include_router(bootc.router, prefix="/bootc")
app.include_router(hardware.router)


def run() -> None:
    uvicorn.run("inferno_node_agent.main:app", host=BIND_HOST, port=BIND_PORT)


if __name__ == "__main__":
    run()

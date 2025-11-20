from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from serial import SerialException

from mcf_sdk import MCFDevice


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """
    Initializes the MCF device at startup and closes it gracefully at shutdown.
    """
    print("Initializing MCF device...")

    try:
        mcf = MCFDevice(port="COM9")
        _app.state.mcf = mcf
        print("MCF initialized successfully.")

    except SerialException as se:
        print("Serial communication error:", se)
        raise

    except OSError as oe:
        print("OS error while opening serial port:", oe)
        raise

    except ValueError as ve:
        print("Configuration error:", ve)
        raise

    yield  # ------ app is running ------

    # Shutdown: close serial port cleanly
    mcf = _app.state.mcf
    try:
        mcf.close()
        print("MCF serial port closed cleanly.")
    except SerialException as se:
        print("Error while closing MCF serial port:", se)


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def homepage():
    return {"message": "ok: service is running"}


@app.get("/mc/status/mcf")
async def mcf_status(request: Request):
    mcf: MCFDevice = request.app.state.mcf
    result, ok = mcf.get_mcf_status()
    if ok != "OK":
        raise HTTPException(status_code=500, detail=f"MCF Error: {ok}")
    return result

@app.get("/mc/status/server")
async def server_status(request: Request):
    mcf: MCFDevice = request.app.state.mcf
    result, ok = mcf.get_server_status()
    if ok != "OK":
        raise HTTPException(status_code=500, detail=f"MCF error: {ok}")
    return result

@app.get("/mc/taxpayer")
async def taxpayer_full_info(request: Request):
    mcf: MCFDevice = request.app.state.mcf
    result, ok = mcf.get_full_taxpayer_info()
    if ok != "OK":
        raise HTTPException(status_code=500, detail=f"MCF error: {ok}")
    return result

if __name__ == '__main__':
    uvicorn.run('main:app', host='0.0.0.0', port=8089)

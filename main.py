from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Request

from mcf_sdk import MCFDevice

@asynccontextmanager
async def lifespan(_app: FastAPI):
    # -------------------------
    # STARTUP
    # -------------------------
    print("Initializing MCF...")
    mcf = MCFDevice(port="COM9")
    _app.state.mcf = mcf
    print("MCF initialized.")

    yield  # <-- server is running

    # -------------------------
    # SHUTDOWN
    # -------------------------
    if mcf.port.is_open:
        mcf.port.close()
        print("MCF serial port closed.")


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


if __name__ == '__main__':
    uvicorn.run('main:app', host='0.0.0.0', port=8089)


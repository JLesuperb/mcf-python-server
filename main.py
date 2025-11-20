from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from serial import SerialException

from mcf_sdk import MCFDevice
from models import ClientInfo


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

@app.post("/mc/invoice/client")
async def set_invoice_client(info: ClientInfo, request: Request):
    mcf: MCFDevice = request.app.state.mcf

    ctype = info.ctype.strip().upper()
    allowed_types = {"PP", "PM", "PC", "PL", "AO"}

    if ctype not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid CTYPE '{info.ctype}'. Must be one of {', '.join(allowed_types)}."
        )

    # -----------------------------
    # VALIDATION RULES BY CLIENT TYPE
    # -----------------------------

    # PP = Personne Physique → name only
    if ctype == "PP":
        if not info.name.strip():
            raise HTTPException(status_code=400, detail="Name is required for CTYPE = PP.")
        # CNIF optional
        # rccm optional
        # address optional
        # phone optional
        # email optional

    # PM / PC / PL = need name + nif
    elif ctype in {"PM", "PC", "PL"}:
        if not info.name.strip():
            raise HTTPException(status_code=400, detail=f"Name is required for CTYPE = {ctype}.")
        if not info.nif.strip():
            raise HTTPException(status_code=400, detail=f"NIF is required for CTYPE = {ctype}.")

    # AO = embassy/organization → name + RCCM
    elif ctype == "AO":
        if not info.name.strip():
            raise HTTPException(status_code=400, detail="Name is required for CTYPE = AO.")
        if not info.rccm.strip():
            raise HTTPException(status_code=400, detail="RCCM is required for CTYPE = AO.")

    # -----------------------------
    # SEND COMMAND
    # -----------------------------
    result, ok = mcf.set_client_info(
        nif=(info.nif or "").strip(),
        name=info.name.strip(),
        address=(info.address or "").strip(),
        phone=(info.phone or "").strip(),
        email=(info.email or "").strip(),
        rccm=(info.rccm or "").strip(),
        ctype=ctype
    )

    if ok != "OK":
        raise HTTPException(status_code=500, detail=f"MCF error: {ok}")

    return result

if __name__ == '__main__':
    uvicorn.run('main:app', host='0.0.0.0', port=8089)

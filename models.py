from pydantic import BaseModel


class ClientInfo(BaseModel):
    name: str
    nif: str | None = ""
    address: str | None = ""
    phone: str | None = ""
    email: str | None = ""
    rccm: str | None = ""
    ctype: str = "PP"

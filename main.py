import uvicorn
from fastapi import FastAPI, HTTPException

app = FastAPI()

@app.get("/")
async def homepage():
    return {"message": f"ok: service is running"}

# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    uvicorn.run('main:app', host='0.0.0.0', port=8089)


from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()


class EchoIn(BaseModel):
    message: str = Field(min_length=1)


class EchoOut(BaseModel):
    echo: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/echo")
def echo(payload: EchoIn) -> EchoOut:
    return EchoOut(echo=payload.message)

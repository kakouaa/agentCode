from fastapi import FastAPI

from .api import router

app = FastAPI(title="Medical Agent Prototype")

app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


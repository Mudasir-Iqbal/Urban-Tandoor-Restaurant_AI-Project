"""Application-level exceptions and HTTP error mapping."""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(PyMongoError)
    async def mongo_error_handler(_: Request, exc: PyMongoError):
        return JSONResponse(
            status_code=503,
            content={
                "error": "database_unavailable",
                "message": "The database service is temporarily unavailable.",
                "type": type(exc).__name__,
            },
        )

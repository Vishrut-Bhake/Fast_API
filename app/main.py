from fastapi import FastAPI

from app.api import api_router
from app.core.exception import register_exception_handlers
from app.core.middleware import register_cors

# The schema and the data are created by Alembic (`alembic upgrade head`), not by the app.
app = FastAPI(title="Financial Dashboard API")
app.include_router(api_router)
register_exception_handlers(app)
register_cors(app)

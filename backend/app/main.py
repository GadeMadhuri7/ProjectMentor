import logging

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import text

from app.config import FRONTEND_ORIGIN
from app.database import Base, engine
from app.routes.projects import router as projects_router


logger = logging.getLogger(__name__)

try:
    Base.metadata.create_all(bind=engine)
except SQLAlchemyError as error:
    logger.error('Database initialization failed: %s', error)

app = FastAPI(title='ProjectMentor API')

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(projects_router, prefix='/api')


@app.get('/api/health')
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text('SELECT 1'))
        return {'status': 'ok', 'service': 'ProjectMentor API', 'database': 'ok'}
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                'status': 'degraded',
                'service': 'ProjectMentor API',
                'database': 'unavailable',
            },
        ) from None
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from assistant_app.core.settings import settings

jobstores = {"default": SQLAlchemyJobStore(url=settings.DATABASE_URL)}
scheduler = BackgroundScheduler(jobstores=jobstores)

from typing import ClassVar

from arq import cron

from app.core.logging import configure_logging
from app.worker.pool import redis_settings
from app.worker.tasks import (
    expire_external_erasure_challenges,
    expire_unpaid_orders,
    notify_supplier_new_order,
    notify_supplier_status_change,
)

configure_logging()


class WorkerSettings:
    """arq worker entrypoint. Run with: arq app.worker.worker.WorkerSettings

    Chosen over Celery given this app's actual job volume (supplier email/
    WhatsApp notifications only) - see the migration plan's background-jobs
    section for the reasoning. Requires the persistent-server deploy target
    (confirmed) rather than the old app's serverless cron-drain pattern."""

    functions: ClassVar = [
        notify_supplier_new_order,
        notify_supplier_status_change,
        expire_unpaid_orders,
        expire_external_erasure_challenges,
    ]
    cron_jobs: ClassVar = [cron(expire_unpaid_orders, minute=0), cron(expire_external_erasure_challenges, minute=15)]
    redis_settings = redis_settings()

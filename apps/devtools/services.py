from __future__ import annotations

from typing import Any

from celery import current_app
from django.conf import settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

import redis


class InfraStatusService:
    @classmethod
    def get_status(cls) -> dict[str, Any]:
        return {
            "postgresql": cls.get_postgresql_status(),
            "redis": cls.get_redis_status(),
            "celery": cls.get_celery_status(),
            "queues": cls.get_queue_status(),
        }

    @staticmethod
    def get_postgresql_status() -> dict[str, Any]:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT current_database();")
                database = cursor.fetchone()[0]

                cursor.execute("""
                    SELECT count(*)
                    FROM information_schema.tables
                    WHERE table_schema = 'public';
                """)
                table_count = cursor.fetchone()[0]

                cursor.execute("""
                    SELECT count(*)
                    FROM pg_stat_activity
                    WHERE datname = current_database();
                """)
                active_connections = cursor.fetchone()[0]

            executor = MigrationExecutor(connection)
            targets = executor.loader.graph.leaf_nodes()
            migration_plan = executor.migration_plan(targets)

            return {
                "status": "ok",
                "database": database,
                "table_count": table_count,
                "active_connections": active_connections,
                "has_pending_migrations": bool(migration_plan),
                "pending_migration_count": len(migration_plan),
            }

        except Exception as exc:
            return {
                "status": "error",
                "error": str(exc),
            }

    @staticmethod
    def get_redis_client() -> redis.Redis:
        redis_url = getattr(settings, "REDIS_URL", None)

        if not redis_url:
            redis_url = getattr(settings, "CELERY_BROKER_URL", "redis://redis:6379/0")

        return redis.Redis.from_url(redis_url, decode_responses=True)

    @classmethod
    def get_redis_status(cls) -> dict[str, Any]:
        try:
            client = cls.get_redis_client()
            client.ping()

            info = client.info()

            db_index = 0
            redis_url = getattr(settings, "REDIS_URL", None) or getattr(
                settings,
                "CELERY_BROKER_URL",
                "redis://redis:6379/0",
            )

            if redis_url.rstrip("/").split("/")[-1].isdigit():
                db_index = int(redis_url.rstrip("/").split("/")[-1])

            keyspace = info.get("db%s" % db_index, {})
            key_count = keyspace.get("keys", 0) if isinstance(keyspace, dict) else 0

            return {
                "status": "ok",
                "redis_version": info.get("redis_version"),
                "role": info.get("role"),
                "used_memory_human": info.get("used_memory_human"),
                "used_memory_peak_human": info.get("used_memory_peak_human"),
                "connected_clients": info.get("connected_clients"),
                "uptime_in_seconds": info.get("uptime_in_seconds"),
                "total_commands_processed": info.get("total_commands_processed"),
                "instantaneous_ops_per_sec": info.get("instantaneous_ops_per_sec"),
                "expired_keys": info.get("expired_keys"),
                "evicted_keys": info.get("evicted_keys"),
                "key_count": key_count,
            }

        except Exception as exc:
            return {
                "status": "error",
                "error": str(exc),
            }

    @staticmethod
    def get_celery_status() -> dict[str, Any]:
        try:
            inspect = current_app.control.inspect(timeout=1)

            active = inspect.active() or {}
            reserved = inspect.reserved() or {}
            scheduled = inspect.scheduled() or {}
            registered = inspect.registered() or {}
            stats = inspect.stats() or {}
            active_queues = inspect.active_queues() or {}

            workers = sorted(
                set(active.keys())
                | set(reserved.keys())
                | set(scheduled.keys())
                | set(registered.keys())
                | set(stats.keys())
                | set(active_queues.keys())
            )

            active_task_count = sum(len(tasks) for tasks in active.values())
            reserved_task_count = sum(len(tasks) for tasks in reserved.values())
            scheduled_task_count = sum(len(tasks) for tasks in scheduled.values())

            active_task_details = []

            for worker_name, tasks in active.items():
                for task in tasks:
                    active_task_details.append(
                        {
                            "worker": worker_name,
                            "id": task.get("id"),
                            "name": task.get("name"),
                            "args": task.get("args"),
                            "kwargs": task.get("kwargs"),
                            "time_start": task.get("time_start"),
                            "delivery_info": task.get("delivery_info"),
                        }
                    )

            worker_stats = {}

            for worker_name, worker_stat in stats.items():
                total_tasks_processed = sum(
                    worker_stat.get("total", {}).values()
                )

                pool = worker_stat.get("pool", {})
                broker = worker_stat.get("broker", {})

                worker_stats[worker_name] = {
                    "pool": {
                        "implementation": pool.get("implementation"),
                        "max_concurrency": pool.get("max-concurrency"),
                        "processes": pool.get("processes"),
                        "writes": pool.get("writes"),
                    },
                    "broker": {
                        "hostname": broker.get("hostname"),
                        "port": broker.get("port"),
                        "transport": broker.get("transport"),
                        "userid": broker.get("userid"),
                        "virtual_host": broker.get("virtual_host"),
                    },
                    "uptime": worker_stat.get("uptime"),
                    "pid": worker_stat.get("pid"),
                    "total_tasks_processed": total_tasks_processed,
                }

            queue_details = []

            for worker_name, queues in active_queues.items():
                for queue in queues:
                    queue_details.append(
                        {
                            "worker": worker_name,
                            "name": queue.get("name"),
                            "exchange": queue.get("exchange", {}).get("name"),
                            "routing_key": queue.get("routing_key"),
                        }
                    )

            registered_task_names = sorted(
                {
                    task_name
                    for worker_tasks in registered.values()
                    for task_name in worker_tasks
                }
            )

            return {
                "status": "ok" if workers else "warning",
                "workers": workers,
                "worker_count": len(workers),
                "active_tasks": active_task_count,
                "reserved_tasks": reserved_task_count,
                "scheduled_tasks": scheduled_task_count,
                "registered_task_count": len(registered_task_names),
                "registered_tasks": registered_task_names,
                "active_task_details": active_task_details,
                "worker_stats": worker_stats,
                "active_queues": queue_details,
            }

        except Exception as exc:
            return {
                "status": "error",
                "error": str(exc),
            }

    @classmethod
    def get_queue_status(cls) -> list[dict[str, Any]]:
        queue_names = getattr(settings, "DEVTOOLS_CELERY_QUEUES", ["celery"])

        try:
            client = cls.get_redis_client()

            queues = []

            for queue_name in queue_names:
                pending_tasks = client.llen(queue_name)

                queues.append(
                    {
                        "name": queue_name,
                        "pending_tasks": pending_tasks,
                    }
                )

            return queues

        except Exception as exc:
            return [
                {
                    "name": "unknown",
                    "status": "error",
                    "error": str(exc),
                }
            ]
"""Starts a throwaway postgres for the test session.

The container is started when this module is imported rather than from a fixture or
`pytest_configure`. `indexd.utils.IndexdConfig` reads its environment variables at import time,
and `tests/integration/conftest.py` imports it while pytest loads initial conftests, which is
before any hook or fixture runs. This parent conftest is always imported first.

The container is skipped when postgres is provided externally: in GitLab CI (`CI` is set and
a postgres service is attached) or whenever `PG_INDEXD_HOST` is already set.
"""

import os
from pathlib import Path

import pytest
from testcontainers import compose

COMPOSE_DIR = Path(__file__).parent
_containers: compose.DockerCompose | None = None


def _use_external_postgres() -> bool:
    return bool(os.getenv("CI") or os.getenv("PG_INDEXD_HOST"))


def _start_postgres() -> None:
    global _containers
    if _use_external_postgres():
        return

    _containers = compose.DockerCompose(
        str(COMPOSE_DIR), "docker-compose.yaml", pull=True, wait=True
    )
    _containers.start()
    port = _containers.get_service_port("postgres", 5432)

    # PG_INDEXD_HOST is interpolated directly into the connection URL, so it may carry a port.
    os.environ["PG_INDEXD_HOST"] = f"localhost:{port}"
    os.environ.setdefault("PG_INDEXD_ROOT_USER", "test")
    os.environ.setdefault("PG_INDEXD_ROOT_PASS", "test")
    os.environ.setdefault("PG_INDEXD_USER", "test")
    os.environ.setdefault("PG_INDEXD_PASS", "test")
    # The container is discarded afterwards, and dropping the DB fails while pooled connections remain.
    os.environ.setdefault("PG_INDEXD_DROP_DB", "false")


def pytest_unconfigure(config: pytest.Config) -> None:
    """Stop the postgres container."""
    global _containers
    if _containers is not None:
        _containers.stop()
        _containers = None


_start_postgres()

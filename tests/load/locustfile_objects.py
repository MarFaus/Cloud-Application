"""СРСП № 33, задание 2: только чтение списка объектов (GET /objects, запрос к PostgreSQL).

Отдельный файл, чтобы статистика не смешивалась с прогонами /status.
"""
import os

from locust import HttpUser, task, between

import _resolve  # noqa: F401


class ObjectsReader(HttpUser):
    wait_time = between(1, 2)

    @task
    def list_objects(self):
        with self.client.get(
                "/objects", verify=os.environ["CLOUDAPP_CA"],
                timeout=5, allow_redirects=False,
                catch_response=True) as response:
            if response.status_code != 200:
                response.failure(f"HTTP {response.status_code}")
                return
            try:
                data = response.json()
            except ValueError:
                response.failure("Invalid JSON")
                return
            if not isinstance(data, list):
                response.failure("Unexpected response body")

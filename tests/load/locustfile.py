import os

from locust import HttpUser, task, between

import _resolve  # noqa: F401  (подстановка IP стенда, если задан CLOUDAPP_RESOLVE)


class CloudUser(HttpUser):
    wait_time = between(1, 2)

    @task
    def check_status(self):
        with self.client.get(
                "/status", verify=os.environ["CLOUDAPP_CA"],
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
            if not isinstance(data, dict) or data.get("status") != "ok":
                response.failure("Unexpected response body")

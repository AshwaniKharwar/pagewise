"""Local smoke load only. No billable or mutating endpoints."""

from locust import HttpUser, between, task


class ReadOnly(HttpUser):
    host = "http://127.0.0.1:8000"
    wait_time = between(0.1, 0.3)

    @task
    def session(self):
        self.client.get("/api/auth/get-session")

    @task
    def availability(self):
        self.client.get("/api/bots/check-name/locust-benchmark")

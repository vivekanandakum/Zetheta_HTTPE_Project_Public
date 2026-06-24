import uuid
import random
from locust import HttpUser, task, between, events

class PayScaleLoadTestUser(HttpUser):
    wait_time = between(0.1, 0.5)

    def on_start(self):
        # Setup test accounts
        self.user_account = str(uuid.uuid4())
        self.target_account = str(uuid.uuid4())
        self.jwt_token = "mock_jwt_token_for_testing"

    @task(60) # 60% of traffic is P2P
    def simulate_p2p_payment(self):
        headers = {
            "Authorization": f"Bearer {self.jwt_token}",
            "Idempotency-Key": str(uuid.uuid4()), # Generate unique key per attempt
            "Content-Type": "application/json"
        }
        
        payload = {
            "source_account_id": self.user_account,
            "destination_account_id": self.target_account,
            "amount": round(random.uniform(1.0, 5000.0), 2)
        }
        
        # Simulate payment request
        with self.client.post("/v1/payments", json=payload, headers=headers, catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            elif response.status_code == 409:
                response.failure("Conflict - Idempotency Key Reuse")
            elif response.status_code == 429:
                response.failure("Rate Limited")
            elif response.status_code >= 500:
                response.failure(f"Server Error: {response.text}")
                
    @task(20) # 20% of traffic is balance checks
    def simulate_balance_check(self):
        headers = {
            "Authorization": f"Bearer {self.jwt_token}"
        }
        # Simulate retrieving transaction history
        self.client.get(f"/v1/accounts/{self.user_account}/transactions", headers=headers, name="/accounts/[id]/transactions")

# Hook to fail the test run if specific thresholds are breached
@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    if environment.stats.total.fail_ratio > 0.01:
        print("TEST FAILED: Error rate exceeded 1%")
        environment.process_exit_code = 1

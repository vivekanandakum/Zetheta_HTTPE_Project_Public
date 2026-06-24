import time
from enum import Enum
import logging

class State(Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"

class CircuitBreaker:
    def __init__(self, name, failure_threshold=3, reset_timeout_sec=15, fallback_func=None):
        self.name = name
        self.failure_threshold = failure_threshold
        self.reset_timeout_sec = reset_timeout_sec
        self.fallback_func = fallback_func
        
        self.state = State.CLOSED
        self.failure_count = 0
        self.last_failure_time = None

    def execute(self, func, *args, **kwargs):
        # 1. Check State
        if self.state == State.OPEN:
            if time.time() - self.last_failure_time > self.reset_timeout_sec:
                # Transition to HALF_OPEN after timeout
                self.state = State.HALF_OPEN
                logging.info(f"CircuitBreaker[{self.name}] transitioning to HALF_OPEN.")
            else:
                # Circuit is OPEN, execute fallback immediately without hitting downstream
                logging.warning(f"CircuitBreaker[{self.name}] is OPEN. Executing fallback.")
                return self._trigger_fallback()

        # 2. Attempt Execution
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure(e)
            return self._trigger_fallback()

    def _on_success(self):
        if self.state == State.HALF_OPEN:
            # Probe succeeded, close the circuit
            self.state = State.CLOSED
            logging.info(f"CircuitBreaker[{self.name}] probe succeeded. Transitioning to CLOSED.")
        
        # Reset counters
        self.failure_count = 0

    def _on_failure(self, exception):
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        logging.error(f"CircuitBreaker[{self.name}] failure recorded. Count: {self.failure_count}")

        if self.state == State.HALF_OPEN:
            # Probe failed, immediately re-open
            self.state = State.OPEN
            logging.warning(f"CircuitBreaker[{self.name}] probe failed. Transitioning back to OPEN.")
        elif self.failure_count >= self.failure_threshold:
            # Threshold reached, open the circuit
            self.state = State.OPEN
            logging.critical(f"CircuitBreaker[{self.name}] threshold reached. Transitioning to OPEN.")

    def _trigger_fallback(self):
        if self.fallback_func:
            return self.fallback_func()
        raise Exception(f"CircuitBreaker[{self.name}] is OPEN and no fallback provided.")

# --- Usage Example for Fraud Service ---
def fraud_check_fallback():
    # Allow transaction but flag for manual review
    return {"status": "FLAGGED_FOR_REVIEW", "reason": "FRAUD_SERVICE_UNAVAILABLE"}

fraud_cb = CircuitBreaker(
    name="CB-FRAUD",
    failure_threshold=3, # Trip after 3 failures
    reset_timeout_sec=15, # Wait 15s before probing
    fallback_func=fraud_check_fallback
)

# payment_result = fraud_cb.execute(external_fraud_api_call, transaction_data)

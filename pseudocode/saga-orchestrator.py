import uuid
from payment_client import debit_shard, credit_shard # Mock inter-service clients

class SagaOrchestrator:
    def __init__(self, db, kafka):
        self.db = db
        self.kafka = kafka

    def process_p2p_transfer(self, sender_id, receiver_id, amount):
        saga_id = uuid.uuid4()
        
        # Step 1: Log Saga Initiation
        self._log_event(saga_id, "SAGA_STARTED", {"sender": sender_id, "receiver": receiver_id, "amount": amount})
        
        try:
            # Step 2: Debit Sender (Shard A)
            debit_result = debit_shard(sender_id, amount, saga_id)
            if not debit_result.success:
                self._log_event(saga_id, "SAGA_ABORTED", {"reason": debit_result.error})
                return {"status": "FAILED", "reason": debit_result.error}
                
            self._log_event(saga_id, "SENDER_DEBITED", debit_result.details)

            # Step 3: Credit Receiver (Shard B)
            credit_result = credit_shard(receiver_id, amount, saga_id)
            if not credit_result.success:
                # CRITICAL: Compensation Logic
                self._log_event(saga_id, "RECEIVER_CREDIT_FAILED", {"reason": credit_result.error})
                self._compensate_debit(sender_id, amount, saga_id)
                return {"status": "FAILED", "reason": credit_result.error}
                
            self._log_event(saga_id, "RECEIVER_CREDITED", credit_result.details)
            
            # Step 4: Complete Saga
            self._log_event(saga_id, "SAGA_COMPLETED", {})
            return {"status": "SUCCESS"}
            
        except Exception as e:
            # Catch unexpected network/system errors during the saga
            self._handle_unknown_failure(saga_id, sender_id, amount, e)
            return {"status": "UNKNOWN", "reason": "System error, requires manual reconciliation"}

    def _compensate_debit(self, sender_id, amount, saga_id):
        self._log_event(saga_id, "COMPENSATION_STARTED", {})
        # Issue a credit to reverse the previous debit
        comp_result = credit_shard(sender_id, amount, saga_id, is_compensation=True)
        
        if comp_result.success:
            self._log_event(saga_id, "COMPENSATION_SUCCESSFUL", {})
        else:
            # ALARM: Compensation failed. Requires manual intervention.
            self._log_event(saga_id, "COMPENSATION_FAILED_CRITICAL", {"reason": comp_result.error})
            self.kafka.publish("sys.alerts.critical", {"saga_id": saga_id, "type": "COMPENSATION_FAILURE"})

    def _log_event(self, saga_id, event_type, payload):
        # Writes to the transaction_events table for event sourcing
        self.db.execute(
            "INSERT INTO transaction_events (event_id, saga_id, event_type, payload, created_at) VALUES (%s, %s, %s, %s, NOW())",
            (uuid.uuid4(), saga_id, event_type, payload)
        )

    def _handle_unknown_failure(self, saga_id, sender_id, amount, exception):
        # In a real system, we'd check the state of the sender debit to see if compensation is needed.
        self._log_event(saga_id, "SYSTEM_ERROR", {"error": str(exception)})
        self.kafka.publish("sys.alerts.critical", {"saga_id": saga_id, "type": "UNKNOWN_SAGA_STATE"})

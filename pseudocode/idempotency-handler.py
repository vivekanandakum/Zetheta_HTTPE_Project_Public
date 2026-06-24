import redis
import json
import time

# Mock Redis connection
cache = redis.Redis(host='localhost', port=6379, db=0)

IDEMPOTENCY_TTL_SECONDS = 86400  # 24 Hours

def process_idempotent_request(idempotency_key, func, *args, **kwargs):
    """
    Handles idempotency for incoming API requests.
    """
    cache_key = f"idempotency:{idempotency_key}"

    # 1. Atomic Check-and-Set (SETNX)
    # Tries to set the key to 'PROCESSING'. If it already exists, setnx returns False.
    is_new_request = cache.setnx(cache_key, json.dumps({"status": "PROCESSING"}))

    if not is_new_request:
        # 2. Key exists, handle duplicate request
        cached_data = json.loads(cache.get(cache_key))
        
        if cached_data["status"] == "PROCESSING":
            # Another thread is actively processing this exact request.
            # Return a 409 Conflict or 429 Too Many Requests to prevent client hammering.
            return {"http_code": 409, "message": "Request is currently processing. Please wait."}
            
        elif cached_data["status"] == "COMPLETED":
            # Return the exact cached response from the previous successful run.
            return {"http_code": 200, "message": "Duplicate request", "data": cached_data.get("response")}
            
        elif cached_data["status"] == "FAILED":
            # The previous attempt failed. Depending on business logic, we might allow a retry.
            # For strict financial systems, we might force the client to generate a new key.
            return {"http_code": 400, "message": "Previous attempt failed. Please generate a new idempotency key."}

    # 3. Process the actual request
    try:
        # Ensure the key expires even if the process dies right here
        cache.expire(cache_key, IDEMPOTENCY_TTL_SECONDS)
        
        # Execute the core business logic
        response_data = func(*args, **kwargs)
        
        # 4. Save Success Result
        success_payload = {
            "status": "COMPLETED",
            "response": response_data,
            "completed_at": time.time()
        }
        cache.setex(cache_key, IDEMPOTENCY_TTL_SECONDS, json.dumps(success_payload))
        return {"http_code": 200, "data": response_data}

    except Exception as e:
        # 5. Save Failure Result
        failure_payload = {
            "status": "FAILED",
            "error": str(e)
        }
        # We might choose NOT to cache failures depending on the error type (e.g., transient network error vs validation error)
        # If it's a transient error, we could `cache.delete(cache_key)` to allow the client to safely retry.
        cache.setex(cache_key, IDEMPOTENCY_TTL_SECONDS, json.dumps(failure_payload))
        raise e

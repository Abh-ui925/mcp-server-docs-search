# Rate limits

Every API key gets 600 requests per minute. When you go over, the API returns HTTP 429 with a `Retry-After` header.

## Retrying

Back off exponentially and respect `Retry-After`. Batch endpoints count as one request.

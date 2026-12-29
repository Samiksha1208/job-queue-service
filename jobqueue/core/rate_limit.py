from jobqueue.core.redis_client import redis_client

TOKEN_BUCKET_LUA = """
local capacity = tonumber(ARGV[1])
local rate = tonumber(ARGV[2])

-- use the Redis server's clock, so all API processes agree
local t = redis.call('TIME')
local now = tonumber(t[1]) + tonumber(t[2]) / 1000000

-- a missing bucket starts full
local state = redis.call('HMGET', KEYS[1], 'tokens', 'updated')
local tokens = tonumber(state[1]) or capacity
local updated = tonumber(state[2]) or now

-- refill for the time that has passed
tokens = math.min(capacity, tokens + math.max(0, now - updated) * rate)

local allowed = 0
local retry_after = 0
if tokens >= 1 then
    allowed = 1
    tokens = tokens - 1
else
    retry_after = math.ceil((1 - tokens) / rate)
end

redis.call('HSET', KEYS[1], 'tokens', tokens, 'updated', now)
-- after this long the bucket would be full anyway, so it can be deleted
redis.call('EXPIRE', KEYS[1], math.ceil(capacity / rate))
return {allowed, retry_after}
"""

_take_token = redis_client.register_script(TOKEN_BUCKET_LUA)


def take_token(key, capacity, refill_per_second):
    allowed, retry_after = _take_token(keys=[key], args=[capacity, refill_per_second])
    return allowed == 1, retry_after

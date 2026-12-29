import random

BASE_SECONDS = 10
MAX_SECONDS = 300


def retry_delay(attempts):
    longest = min(BASE_SECONDS * 2 ** (attempts - 1), MAX_SECONDS)
    return random.uniform(longest / 2, longest)

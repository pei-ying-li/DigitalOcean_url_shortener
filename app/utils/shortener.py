import random
import string

_BASE62 = string.ascii_letters + string.digits  # a-zA-Z0-9


def generate_alias(length: int = 7) -> str:
    """Random Base62 alias — 7 chars gives ~3.5 trillion combinations."""
    return "".join(random.choices(_BASE62, k=length))

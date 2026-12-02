from collections.abc import Callable
from datetime import datetime, UTC
from flask import Response

def utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)

type ReqHandler = Callable[..., Response]

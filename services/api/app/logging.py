import logging

from app.config import settings


class RequestContextFilter(logging.Filter):
    defaults = {
        "request_id": "-",
        "method": "-",
        "path": "-",
        "status_code": "-",
        "duration_ms": "-",
    }

    def filter(self, record):
        for key, value in self.defaults.items():
            if not hasattr(record, key):
                setattr(record, key, value)
        return True


def configure_logging() -> None:
    logger = logging.getLogger("app.requests")
    logger.handlers = []
    logger.setLevel(settings.log_level.upper())
    logger.propagate = False

    handler = logging.StreamHandler()
    handler.addFilter(RequestContextFilter())
    handler.setFormatter(
        logging.Formatter(
            '{"level":"%(levelname)s","logger":"%(name)s","message":"%(message)s",'
            '"request_id":"%(request_id)s","method":"%(method)s","path":"%(path)s",'
            '"status_code":"%(status_code)s","duration_ms":"%(duration_ms)s"}'
        )
    )
    logger.addHandler(handler)

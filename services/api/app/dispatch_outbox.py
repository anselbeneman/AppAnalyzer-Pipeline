"""Run the transactional outbox dispatcher as a standalone service."""
from app.outbox import run_dispatcher


if __name__ == "__main__":
    run_dispatcher()

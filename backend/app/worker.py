import logging
import signal
from threading import Event

from app.config import Settings
from app.observability import configure_logging


def main() -> None:
    stopped = Event()

    def stop(_signum, _frame):
        stopped.set()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    configure_logging(Settings.from_environment().log_level)
    logging.getLogger("app.worker").info("worker_started")
    stopped.wait()


if __name__ == "__main__":
    main()

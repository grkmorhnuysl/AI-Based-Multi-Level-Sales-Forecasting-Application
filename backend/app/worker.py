import logging
import signal
from threading import Event


def main() -> None:
    stopped = Event()

    def stop(_signum, _frame):
        stopped.set()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    logging.basicConfig(level=logging.INFO)
    logging.info("Worker started and waiting for shutdown")
    stopped.wait()


if __name__ == "__main__":
    main()

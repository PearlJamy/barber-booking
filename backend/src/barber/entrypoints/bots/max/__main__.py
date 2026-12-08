from barber.entrypoints.bots.max.app import serve
from barber.infrastructure.bots import run_bot


def main() -> None:
    run_bot("Max", lambda s: s.max_bot_token, serve)


if __name__ == "__main__":
    main()

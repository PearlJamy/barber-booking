from barber.entrypoints.bots.telegram.app import serve
from barber.infrastructure.bots import run_bot


def main() -> None:
    run_bot("Telegram", lambda s: s.telegram_bot_token, serve)


if __name__ == "__main__":
    main()

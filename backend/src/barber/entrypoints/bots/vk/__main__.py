from barber.entrypoints.bots.vk.app import serve
from barber.infrastructure.bots import run_bot


def main() -> None:
    run_bot("VK", lambda s: s.vk_bot_token, serve)


if __name__ == "__main__":
    main()

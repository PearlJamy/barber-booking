"""Maintenance commands: `python -m barber.entrypoints.cli seed [--reset]`."""

import argparse
import asyncio
import logging

from barber.infrastructure.container import build_container
from barber.infrastructure.db.engine import make_session_factory
from barber.infrastructure.seed import is_seeded, reset, seed
from barber.infrastructure.settings import get_settings

logger = logging.getLogger("barber.cli")


async def run_seed(*, force_reset: bool, demo_only: bool = False) -> None:
    container = build_container(get_settings())
    if demo_only and not container.settings.demo_mode:
        logger.info("demo mode is off, skipping seed")
        await container.close()
        return
    try:
        async with make_session_factory(container.engine)() as session:
            if await is_seeded(session):
                if not force_reset:
                    logger.info("database already has data, skipping seed")
                    return
                await reset(session)
            await seed(session, container.ctx.today(), container.ctx.tz)
            logger.info("demo data loaded")
    finally:
        await container.close()


def main(argv: list[str] | None = None) -> None:  # pragma: no cover - process entry point
    parser = argparse.ArgumentParser(prog="barber")
    commands = parser.add_subparsers(dest="command", required=True)
    seed_cmd = commands.add_parser("seed", help="load demo data")
    seed_cmd.add_argument("--reset", action="store_true", help="wipe existing data first")
    seed_cmd.add_argument("--demo-only", action="store_true", help="do nothing unless demo mode")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    if args.command == "seed":
        asyncio.run(run_seed(force_reset=args.reset, demo_only=args.demo_only))


if __name__ == "__main__":  # pragma: no cover
    main()

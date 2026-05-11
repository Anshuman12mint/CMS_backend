from __future__ import annotations

import argparse
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

from APP.Utils.Config.AppConfig import getSettings
from APP.Utils.Database.DatabaseConfig import getEngine, isDatabaseInitialized


PROJECT_ROOT = Path(__file__).resolve().parents[3]


def getAlembicConfig() -> Config:
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(PROJECT_ROOT / "alembic"))
    config.set_main_option("sqlalchemy.url", getSettings().databaseUrl)
    return config


def upgradeDatabase(revision: str = "head") -> None:
    command.upgrade(getAlembicConfig(), revision)


def downgradeDatabase(revision: str) -> None:
    command.downgrade(getAlembicConfig(), revision)


def createRevision(message: str, autogenerate: bool = False) -> None:
    command.revision(getAlembicConfig(), message=message, autogenerate=autogenerate)


def showCurrentRevision() -> None:
    command.current(getAlembicConfig())


def stampDatabase(revision: str = "head") -> None:
    command.stamp(getAlembicConfig(), revision)


def showDatabaseStatus() -> None:
    engine = getEngine()
    inspector = inspect(engine)
    schemaInitialized = isDatabaseInitialized()
    tableCount = len(inspector.get_table_names())

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        hasAlembicTable = inspector.has_table("alembic_version")
        currentRevision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none() if hasAlembicTable else None

    print(f"database_url={getSettings().databaseUrl}")
    print(f"schema_initialized={schemaInitialized}")
    print(f"table_count={tableCount}")
    print(f"alembic_version_table={'present' if hasAlembicTable else 'missing'}")
    print(f"current_revision={currentRevision or 'none'}")


def _buildParser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Database migration helper")
    subparsers = parser.add_subparsers(dest="command", required=True)

    upgradeParser = subparsers.add_parser("upgrade", help="Upgrade the database schema")
    upgradeParser.add_argument("revision", nargs="?", default="head")

    downgradeParser = subparsers.add_parser("downgrade", help="Downgrade the database schema")
    downgradeParser.add_argument("revision")

    revisionParser = subparsers.add_parser("revision", help="Create a new migration revision")
    revisionParser.add_argument("message")
    revisionParser.add_argument("--autogenerate", action="store_true")

    subparsers.add_parser("current", help="Show the current database revision")
    stampParser = subparsers.add_parser("stamp", help="Stamp the database with a revision without running migrations")
    stampParser.add_argument("revision", nargs="?", default="head")
    subparsers.add_parser("status", help="Show database connectivity and migration status")
    return parser


def main() -> None:
    parser = _buildParser()
    args = parser.parse_args()

    if args.command == "upgrade":
        upgradeDatabase(args.revision)
    elif args.command == "downgrade":
        downgradeDatabase(args.revision)
    elif args.command == "revision":
        createRevision(args.message, autogenerate=args.autogenerate)
    elif args.command == "current":
        showCurrentRevision()
    elif args.command == "stamp":
        stampDatabase(args.revision)
    elif args.command == "status":
        showDatabaseStatus()
    else:
        parser.error(f"Unsupported command: {args.command}")


if __name__ == "__main__":
    main()

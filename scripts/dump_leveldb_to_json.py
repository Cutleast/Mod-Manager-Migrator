"""
Copyright (c) Cutleast

Script to dump a Vortex database to a JSON file.
"""

import argparse
import json
import os
from pathlib import Path

from mod_manager_lib.core.mod_manager.vortex.leveldb import LevelDB


def run(args: argparse.Namespace) -> None:
    """
    Runs the script with the specified arguments.

    Args:
        args (argparse.Namespace): The parsed command line arguments.
    """

    db_path = Path(args.db_path or os.getenv("APPDATA") + "/Vortex/state.v2")  # type: ignore[operator]
    out_file = Path(args.out_file or "state.v2.json")
    prefix: str | None = args.prefix

    print(f"Dumping prefixed data '{prefix}' from '{db_path}' to '{out_file}'...")

    level_db = LevelDB(db_path, use_symlink=False)
    data = level_db.load(prefix=prefix)

    with out_file.open("w", encoding="utf-8") as file:
        file.write(json.dumps(data, indent=4))


def main() -> None:
    """
    Parses the command line arguments and runs the script.
    """

    parser = argparse.ArgumentParser(
        description="Dumps a Vortex database to a JSON file."
    )
    parser.add_argument(
        "--db-path",
        type=str,
        help="Path to the Vortex database. Defaults to %%APPDATA%%/Vortex/state.v2.",
    )
    parser.add_argument(
        "--out-file",
        type=str,
        help="Path to the output file. Defaults to state.v2.json.",
    )
    parser.add_argument(
        "--prefix",
        type=str,
        help="Prefix to filter the database. Defaults to empty.",
    )

    run(parser.parse_args())


if __name__ == "__main__":
    main()

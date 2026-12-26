import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess

from . import evidence as e, history, runner


def main():
    parser = argparse.ArgumentParser(description="AndarDB local campaigns")
    parser.add_argument("--root", type=Path, default=e.ROOT / "runs/lab")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("init").add_argument("definition", type=Path)
    review = commands.add_parser("confirm")
    review.add_argument("campaign")
    review.add_argument("--against", required=True)
    for action in ("run", "pause", "resume", "cancel", "status"):
        commands.add_parser(action).add_argument("campaign")
    for action in ("export", "serve"):
        cmd = commands.add_parser(action)
        cmd.add_argument("--include", type=Path, action="append", default=[])
        if action == "serve":
            cmd.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    try:
        with closing(history.connect(args.root)) as db:
            if args.action == "export":
                from .public import publish
                print(len(publish(args.root, args.include)), "bytes exported")
                return
            if args.action == "serve":
                from .server import serve
                serve(args.root, args.include, args.port)
                return
            if args.action == "init":
                config = json.loads(args.definition.read_bytes())
                history.create(db, config)
                name = config["campaign"]
            else:
                name = args.campaign
                if args.action == "confirm":
                    from .public import confirm
                    confirm(db, name, args.against)
                if args.action in ("pause", "resume", "cancel"):
                    history.control(db, name, args.action)
                if args.action in ("run", "resume", "cancel"):
                    try:
                        runner.run(db, args.root, name)
                    except sqlite3.OperationalError as exc:
                        if args.action == "run" or "locked" not in str(exc):
                            raise
            h = history.History(db, name)
            print(e.encode(dict(campaign=name, state=h.control, remaining=h.remaining(),
                                pending=len(list(h.pending())), trials=h.trials,
                                accepted=sum(r["state"] == "accepted" for r in h.latest.values()))))
    except (OSError, sqlite3.Error, ValueError, TypeError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

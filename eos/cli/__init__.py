"""EOS command-line interface (EOS-012). MVP: a deterministic vertical-slice demo (v2 §11.1)."""

from __future__ import annotations

from .demo import run_demo

__all__ = ["run_demo", "main"]


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="eos", description="Evolution Operating System (MVP) CLI")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("version", help="print the EOS version")
    demo_p = sub.add_parser("demo", help="run the deterministic vertical-slice demo (replay/fake mode)")
    demo_p.add_argument("--max-rounds", type=int, default=None)

    args = parser.parse_args(argv)

    if args.command == "version":
        from eos import __version__

        print(__version__)
        return 0
    if args.command == "demo":
        final, _ = run_demo(max_rounds=args.max_rounds)
        print(f"selected={final.selected_candidate_id} confidence={final.confidence}")
        print("final_answer:")
        print(final.final_answer)
        return 0

    parser.print_help()
    return 0

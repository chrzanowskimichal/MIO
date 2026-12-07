import argparse
import json
import sys
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(prog="spamclf")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "cv", "train", "evaluate"):
        commands.add_parser(name)
    single = commands.add_parser("predict", help="jedna wiadomość lub plik CSV")
    source = single.add_mutually_exclusive_group(required=True)
    source.add_argument("--text", help="wiadomość jako napis")
    source.add_argument("--file", help="plik tekstowy z jedną wiadomością ('-' = stdin)")
    source.add_argument("--csv", help="CSV z kolumnami message_id,text")
    single.add_argument("--out", help="plik wynikowy dla --csv")
    args = parser.parse_args(argv)

    if args.command != "predict":
        from importlib import import_module

        import_module(f"spamclf.{args.command}").run()
        return
    if args.csv and not args.out:
        parser.error("--csv wymaga --out")
    from . import predict

    try:
        bundle = predict.load()
        if args.csv:
            rejected = predict.predict_csv(args.csv, args.out, bundle)
            print(f"zapisano {args.out}")
            if rejected:
                sys.exit(f"błąd: {rejected} wierszy bez przewidywania, opis w kolumnie error")
            return
        if args.file:
            text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        else:
            text = args.text
        print(json.dumps(predict.predict(text, bundle), indent=2, ensure_ascii=False))
    except (ValueError, FileNotFoundError) as error:
        sys.exit(f"błąd: {error}")


if __name__ == "__main__":
    main()

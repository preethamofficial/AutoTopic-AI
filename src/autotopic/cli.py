import argparse
import json
import sys
from pathlib import Path

from .pipeline import inspect_dataset, train, predict


def main():
    parser = argparse.ArgumentParser(description="AutoTopic local image classifier")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("inspect", help="Inspect a labelled image directory")
    scan.add_argument("dataset", type=Path)
    fit = sub.add_parser("train", help="Train and evaluate a baseline")
    fit.add_argument("dataset", type=Path)
    fit.add_argument("output", type=Path)
    fit.add_argument("--seed", type=int, default=42)
    infer = sub.add_parser("predict", help="Predict an image with a locally trained model")
    infer.add_argument("model", type=Path)
    infer.add_argument("image", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            result = inspect_dataset(args.dataset)[1]
        elif args.command == "train":
            result = train(args.dataset, args.output, args.seed)
        else:
            result = predict(args.model, args.image)
        print(json.dumps(result, indent=2))
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

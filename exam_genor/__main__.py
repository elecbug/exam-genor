import argparse

from . import ExamError, generate_exam


def main():
    parser = argparse.ArgumentParser(description="Typeset a one- or two-column A4 exam paper.")
    parser.add_argument("metadata", help="UTF-8 exam metadata JSON")
    parser.add_argument("bank", help="UTF-8 question bank JSONL")
    parser.add_argument("--style", metavar="FILE", help="optional JSON stylesheet")
    parser.add_argument("--figures", metavar="DIR", help="folder containing question images")
    parser.add_argument("-o", "--output", required=True, help="PDF file or PNG page directory")
    parser.add_argument("--format", choices=("pdf", "png"), default="pdf", help="default: pdf")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--all", action="store_true", help="use the entire bank (default)")
    mode.add_argument("--range", dest="question_range", metavar="N-M,...",
                      help="one-based inclusive positions, e.g. 1-3,7")
    mode.add_argument("--random", type=int, dest="random_count", metavar="N",
                      help="draw N distinct questions in random order")
    parser.add_argument("--seed", type=int, help="reproduce a random selection")
    parser.add_argument("--dpi", type=int, default=180, help="PNG pixels per inch (default: 180)")
    args = parser.parse_args()
    try:
        paths = generate_exam(
            args.metadata, args.bank, args.output, format=args.format,
            question_range=args.question_range, random_count=args.random_count,
            seed=args.seed, dpi=args.dpi, style_path=args.style, figures_dir=args.figures,
        )
    except (ExamError, OSError, UnicodeError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()

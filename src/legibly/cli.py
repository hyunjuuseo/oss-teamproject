import argparse
import sys
from pathlib import Path


class CLIParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"Error: {message}\n")


def main(argv=None):
    """Run the handwritten note restoration CLI.

    Args:
        argv (list[str] | None): Command-line arguments.

    Returns:
        int: 0 on success or 1 on processing failure.

    Raises:
        SystemExit: 0 for help or 1 for invalid arguments.
    """
    parser = CLIParser(
        description="Restore handwritten note readability."
    )

    parser.add_argument(
        "image",
        help="Path to the input JPG or PNG image."
    )

    parser.add_argument(
        "--output",
        default="output",
        help="Directory to save the results."
    )

    parser.add_argument(
        "--threshold",
        type=float,
        default=0.6,
        help="OCR confidence threshold (0 to 1, default: 0.6)."
    )

    args = parser.parse_args(argv)

    try:
        if not 0 <= args.threshold <= 1:
            raise ValueError(
                "Threshold must be between 0 and 1."
            )

        source = Path(args.image)

        if not source.is_file():
            raise FileNotFoundError(
                f"Image not found: {args.image}"
            )

        if source.suffix.lower() not in (
            ".jpg", ".jpeg", ".png"
        ):
            raise ValueError(
                "Only JPG and PNG images are supported."
            )

        from .pipeline import restore

        result = restore(
            image_path=args.image,
            output_dir=args.output,
            threshold=args.threshold,
        )

    except (OSError, ValueError, RuntimeError) as error:
        message = " ".join(str(error).splitlines()).strip() or type(error).__name__
        print(f"Error: {message}", file=sys.stderr)
        return 1

    output = Path(args.output)

    print("Restoration completed.")
    line_count = sum(
        1 for line in result["text"].splitlines() if line.strip()
    )
    print(f"Recognized lines: {line_count}")
    print(f"Uncertain regions: {len(result['uncertain'])}")
    print(f"Processed image: {result['processed_image']}")
    print(f"TXT: {output / 'result.txt'}")
    print(f"JSON: {output / 'result.json'}")

    return 0


if __name__ == "__main__":
    sys.exit(main())

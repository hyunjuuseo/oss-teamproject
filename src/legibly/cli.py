import argparse


def main():
    parser = argparse.ArgumentParser(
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
        default=0.7,
        help="OCR confidence threshold (0 to 1)."
    )

    args = parser.parse_args()

    if not 0 <= args.threshold <= 1:
        parser.error("Threshold must be between 0 and 1.")

    from .pipeline import restore

    restore(
        image_path=args.image,
        output_dir=args.output,
        threshold=args.threshold
    )


if __name__ == "__main__":
    main()

import sys
from src import ingest


def main():
    if len(sys.argv) < 2:
        print("Usage: python ingest_jd.py <url-or-pdf-or-docx> [output_name.txt]")
        return
    source = sys.argv[1]
    filename = sys.argv[2] if len(sys.argv) > 2 else None

    print(f"Reading: {source}")
    text = ingest.normalize(source)
    path = ingest.save(text, filename=filename)
    print(f"Saved formatted JD to: {path}\n")
    print(text)


if __name__ == "__main__":
    main()

"""Load blog posts into PostgreSQL: uv run python -m app.ingestion path/to/_posts"""

import sys
from pathlib import Path

from app.ingestion.load import load_posts

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python -m app.ingestion path/to/_posts")
    load_posts(Path(sys.argv[1]))

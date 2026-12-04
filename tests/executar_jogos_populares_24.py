import os
import subprocess
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


def main():
    load_dotenv(ROOT / ".env")
    ambiente = os.environ.copy()
    ambiente["PGCLIENTENCODING"] = "UTF8"
    if ambiente.get("DB_PASSWORD"):
        ambiente["PGPASSWORD"] = ambiente["DB_PASSWORD"]
    else:
        ambiente.pop("PGPASSWORD", None)

    subprocess.run(
        [
            "psql",
            "-h", ambiente.get("DB_SERVER", "localhost"),
            "-p", ambiente.get("DB_PORT", "5432"),
            "-U", ambiente.get("DB_USER", "postgres"),
            "-d", ambiente.get("DB_DATABASE", "plataforma_jogos"),
            "-v", "ON_ERROR_STOP=1",
            "-f", str(ROOT / "database" / "08_jogos_populares_24.sql"),
        ],
        check=True,
        env=ambiente,
    )


if __name__ == "__main__":
    main()

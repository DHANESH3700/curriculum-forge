from app.config import Config
from app.database.db import init_db


def main():
    init_db(Config.DATABASE_PATH)
    print(f"Initialized SQLite database at: {Config.DATABASE_PATH}")


if __name__ == "__main__":
    main()

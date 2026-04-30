"""CLI entry point for seeding the SQLite database with sample CRM data."""
from app.db.seed import seed


def main() -> None:
    seed()
    print("Database seeded successfully.")


if __name__ == "__main__":
    main()

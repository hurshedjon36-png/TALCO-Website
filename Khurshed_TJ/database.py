import sqlite3

DB_NAME = "spekan.db"


def connect_db():
    return sqlite3.connect(DB_NAME)


def create_tables():
    con = connect_db()
    cursor = con.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS spekan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nk INTEGER,
            nv TEXT,
            si REAL DEFAULT 0,
            fe REAL DEFAULT 0,
            mk TEXT,
            sr REAL DEFAULT 0,
            data TEXT
        )
    """)

    con.commit()
    con.close()


if __name__ == "__main__":
    create_tables()
    print("Базаи маълумотҳои SPEKAN сохта шуд!")
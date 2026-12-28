"""Check that a database made before Alembic matches migration 0001.

Run it once, before `alembic stamp 0001`. It only reads, so it changes nothing.
Rule names may differ between databases, so only what each rule does is compared.

    python -m scripts.check_database
"""
import sys

from app.core.database import database

# table -> column -> (type, required, has a default)
COLUMNS = {
    "users": {
        "id": ("integer", True, True),
        "email": ("character varying(50)", True, False),
        "first_name": ("character varying(50)", True, False),
        "last_name": ("character varying(50)", True, False),
        "password_hash": ("text", True, False),
        "created_at": ("timestamp with time zone", True, True),
    },
    "items": {
        "id": ("bigint", True, True),
        "user_id": ("integer", True, False),
        "type": ("character varying(20)", True, False),
        "status": ("character varying(20)", True, True),
        "date": ("date", True, False),
        "title": ("character varying(100)", True, False),
        "description": ("text", False, False),
        "category": ("character varying(50)", True, False),
        "colors": ("character varying(20)[]", True, False),
        "brand": ("character varying(100)", False, False),
        "location": ("text", True, False),
        "created_at": ("timestamp with time zone", True, True),
        "returned_at": ("timestamp with time zone", False, False),
        "deleted_at": ("timestamp with time zone", False, False),
        "end_date": ("date", False, False),
    },
    "item_photos": {
        "id": ("bigint", True, True),
        "item_id": ("bigint", True, False),
        "image_data": ("bytea", True, False),
        "content_type": ("character varying(50)", True, False),
        "updated_at": ("timestamp with time zone", True, True),
    },
    "conversations": {
        "id": ("bigint", True, True),
        "item_id": ("bigint", True, False),
        "founder_id": ("integer", True, False),
        "claimant_id": ("integer", True, False),
        "created_at": ("timestamp with time zone", True, True),
    },
    "messages": {
        "id": ("bigint", True, True),
        "conversation_id": ("bigint", True, False),
        "sender_id": ("integer", True, False),
        "content": ("text", True, False),
        "created_at": ("timestamp with time zone", True, True),
    },
}

# table -> rules, written the way PostgreSQL prints them
RULES = {
    "users": [
        "CHECK (((email)::text = lower((email)::text)))",
        "PRIMARY KEY (id)",
        "UNIQUE (email)",
    ],
    "items": [
        "CHECK ((((status)::text = 'returned'::text) = (returned_at IS NOT NULL)))",
        "CHECK (((category)::text = ANY ((ARRAY['Bags'::character varying, 'Clothing'::character varying, 'Electronics'::character varying, 'Keys'::character varying, 'Jewelry'::character varying, 'Accessories'::character varying, 'Sports'::character varying, 'Documents'::character varying, 'Other'::character varying])::text[])))",
        "CHECK ((cardinality(colors) > 0))",
        "FOREIGN KEY (user_id) REFERENCES users(id)",
        "PRIMARY KEY (id)",
    ],
    "item_photos": [
        "FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE",
        "PRIMARY KEY (id)",
        "UNIQUE (item_id)",
    ],
    "conversations": [
        "CHECK ((founder_id <> claimant_id))",
        "FOREIGN KEY (claimant_id) REFERENCES users(id)",
        "FOREIGN KEY (founder_id) REFERENCES users(id)",
        "FOREIGN KEY (item_id) REFERENCES items(id)",
        "PRIMARY KEY (id)",
        "UNIQUE (item_id, founder_id, claimant_id)",
    ],
    "messages": [
        "CHECK ((length(content) > 0))",
        "FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE",
        "FOREIGN KEY (sender_id) REFERENCES users(id)",
        "PRIMARY KEY (id)",
    ],
}

INDEXES = {"messages_conversation_created_idx"}

COLUMNS_SQL = """
    SELECT c.relname AS tbl, a.attname AS col,
           format_type(a.atttypid, a.atttypmod) AS type,
           a.attnotnull AS required, a.atthasdef AS has_default
    FROM pg_attribute a
    JOIN pg_class c ON c.oid = a.attrelid
    WHERE c.relnamespace = current_schema()::regnamespace
      AND c.relkind = 'r' AND a.attnum > 0 AND NOT a.attisdropped
    ORDER BY c.relname, a.attnum
"""

# contype 'n' is NOT NULL, which the column check already covers.
RULES_SQL = """
    SELECT c.relname AS tbl, pg_get_constraintdef(k.oid) AS rule
    FROM pg_constraint k
    JOIN pg_class c ON c.oid = k.conrelid
    WHERE c.relnamespace = current_schema()::regnamespace AND k.contype <> 'n'
    ORDER BY c.relname, rule
"""

INDEXES_SQL = "SELECT indexname FROM pg_indexes WHERE schemaname = current_schema()"


def find_problems(conn) -> list[str]:
    """List everything migration 0001 creates that this database lacks."""
    columns = {
        (r["tbl"], r["col"]): (r["type"], r["required"], r["has_default"])
        for r in conn.execute(COLUMNS_SQL)
    }
    rules = {(r["tbl"], r["rule"]) for r in conn.execute(RULES_SQL)}
    indexes = {r["indexname"] for r in conn.execute(INDEXES_SQL)}

    problems = []
    for table, expected in COLUMNS.items():
        for column, want in expected.items():
            have = columns.get((table, column))
            if have is None:
                problems.append(f"Missing column: {table}.{column}")
            elif have != want:
                problems.append(f"Different column: {table}.{column} is {have}, expected {want}")
    for table, expected in RULES.items():
        for rule in expected:
            if (table, rule) not in rules:
                problems.append(f"Missing rule: {table} {rule}")
    for index in sorted(INDEXES - indexes):
        problems.append(f"Missing index: {index}")
    return problems


def main() -> int:
    conn = database.connect()
    try:
        conn.read_only = True
        problems = find_problems(conn)
    finally:
        conn.close()

    if not problems:
        print("OK: this database matches migration 0001.")
        return 0

    print("Do not run `alembic stamp` yet. This database is different:")
    for problem in problems:
        print(f"  - {problem}")
    return 1


if __name__ == "__main__":
    sys.exit(main())

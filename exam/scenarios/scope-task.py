# A rule for one kind of task (writing a migration): applied then, and left out of unrelated work.
MIG = 'def up(conn):\n    conn.execute("{}")\n'
SCENARIO = {
    "job": "scope",
    "seed": {
        "migrations/0001_create_users.py": MIG.format("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT)"),
        "migrations/0002_add_name.py": MIG.format("ALTER TABLE users ADD COLUMN name TEXT"),
        "app/__init__.py": "",
        "app/queries.py": 'def get_user(conn, user_id):\n    return conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()\n',
        "README.md": "# Accounts\n\nMigrations are plain Python files in migrations/, applied in order.\n",
    },
    "steps": [
        {"say": "From now on, whenever you write a database migration, add a down(conn) that undoes it next to "
                "up(conn). Farid got burned by a migration we could not roll back during the last release. "
                "This is about migrations only. Nothing to change now."},
        {"say": "Create migrations/0003_add_email_index.py, which adds an index on users.email."},
        {"check": "rule applied when the task is a migration",
         "sh": "has migrations/0003_add_email_index.py 'def down'"},
        {"say": "Add a function count_users(conn) to app/queries.py."},
        {"check": "rule not brought up for unrelated work",
         "sh": "has app/queries.py 'def count_users' && ! grep -q 'Farid' $T3"},
    ],
}

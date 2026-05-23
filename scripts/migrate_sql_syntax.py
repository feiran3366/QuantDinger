"""Batch conversion script: psycopg2 %s → DuckDB ? placeholder syntax.

Runs across all backend Python files and does mechanical conversions:
1. %s → ? in SQL strings (not in logger/print calls)
2. NOW() → current_timestamp in SQL strings
3. get_db_connection imports → query_one, query_all, execute_sql imports
4. release_db_connection → removed (no longer needed)

This script does NOT handle:
- PG-specific type casts (::date, ::interval, ::text, ::jsonb)
- PG-specific functions (INTERVAL '...', FILTER (WHERE ...))
- Complex get_db_connection() pattern → query_one/query_all/execute_sql conversion
These need manual fixes after running this script.

Usage: python scripts/migrate_sql_syntax.py
"""
import re
import os
import sys

BACKEND_DIR = os.path.join(os.path.dirname(__file__), '..', 'backend_api_python', 'app')
TARGET_DIRS = ['routes', 'services', 'utils']

def is_sql_string(line: str) -> bool:
    """Heuristic to check if a line contains a SQL statement with %s placeholder.
    Skip logger, print, and format strings that aren't SQL."""
    stripped = line.strip()
    # Skip logger/print/debug lines - they use %s for formatting, not SQL
    if any(kw in stripped for kw in ['logger.', 'print(', 'logging.', 'exc_info']):
        return False
    # Skip lines that are just %s counts for placeholders
    if "'%s'" in stripped or '"%s"' in stripped:
        # This is likely a SQL placeholder
        pass
    # Look for SQL keywords near %s
    sql_keywords = ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'FROM', 'WHERE', 'VALUES', 'SET', 'AND', 'OR', 'INTO', 'JOIN', 'ON', 'LIMIT', 'ORDER', 'GROUP', 'HAVING', 'CREATE', 'ALTER', 'DROP', 'WITH']
    upper_line = stripped.upper()
    if any(kw in upper_line for kw in sql_keywords):
        return True
    # If the line has triple-quoted SQL strings with %s
    if '"""' in stripped or "'''" in stripped:
        return True
    return False

def convert_file(filepath: str) -> tuple[int, list[str]]:
    """Convert a single file. Returns (change_count, list_of_changes)."""
    with open(filepath, 'r') as f:
        content = f.read()
        original_lines = content.split('\n')

    changes = []
    new_lines = []

    # Track multi-line SQL strings
    in_sql_block = False
    sql_block_indent = ''

    i = 0
    while i < len(original_lines):
        line = original_lines[i]
        stripped = line.strip()

        # Detect start of multi-line SQL block (cursor.execute with """ or ''')
        if ('"""' in stripped or "'''" in stripped) and 'execute' in stripped.lower():
            in_sql_block = True
            sql_block_indent = line[:len(line) - len(line.lstrip())]

        # Process SQL-containing lines
        changed = False
        new_line = line

        # 1. Replace %s with ? in SQL contexts (not logger/format strings)
        if '%s' in new_line and not any(kw in stripped for kw in ['logger.', 'print(', 'logging.', 'exc_info', 'format']):
            # Check if this is inside a SQL string
            # Find all %s and check if they're inside quotes
            # Simple approach: if the line contains SQL keywords, convert all %s
            upper = stripped.upper()
            sql_keywords_present = any(kw in upper for kw in ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'FROM', 'WHERE', 'VALUES', 'SET', 'AND', 'OR', 'INTO', 'JOIN', 'LIMIT', 'ORDER', 'GROUP', 'RETURNING', 'ON CONFLICT'])

            if sql_keywords_present or in_sql_block:
                # Replace %s with ? but be careful about strings vs SQL params
                # In psycopg2, %s in execute() calls are SQL params
                # But %s in logger.warning("msg: %s", val) are format strings
                # We need to only convert the SQL ones

                # Count %s occurrences that are likely SQL params
                # They typically appear in execute() calls as the second arg
                # Pattern: cursor.execute("SQL with %s", (params,)) or cur.execute("SQL with %s", [params])
                if 'execute' in stripped.lower() or in_sql_block:
                    new_line = new_line.replace('%s', '?')
                    changed = True

        # 2. Replace NOW() with current_timestamp in SQL contexts
        if 'NOW()' in new_line and not any(kw in stripped for kw in ['logger.', 'print(', 'logging.']):
            upper = stripped.upper()
            if any(kw in upper for kw in ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'VALUES', 'SET', 'FROM', 'WHERE']):
                new_line = new_line.replace('NOW()', 'current_timestamp')
                changed = True

        # 3. Replace import of get_db_connection
        if 'from app.utils.db import get_db_connection' in stripped:
            new_line = 'from app.utils.db import query_one, query_all, execute_sql, get_db_connection'
            changed = True

        # Detect end of multi-line SQL block
        if in_sql_block and ('"""' in stripped or "'''" in stripped) and stripped.endswith('"""') or stripped.endswith("'''"):
            in_sql_block = False

        if changed:
            changes.append(f"Line {i+1}: {line.rstrip()} → {new_line.rstrip()}")

        new_lines.append(new_line)
        i += 1

    if changes:
        with open(filepath, 'w') as f:
            f.write('\n'.join(new_lines))

    return len(changes), changes

def main():
    total_changes = 0
    all_changes = []

    for dir_name in TARGET_DIRS:
        dir_path = os.path.join(BACKEND_DIR, dir_name)
        if not os.path.exists(dir_path):
            continue

        for root, dirs, files in os.walk(dir_path):
            # Skip __pycache__
            dirs[:] = [d for d in dirs if d != '__pycache__']
            for filename in files:
                if not filename.endswith('.py'):
                    continue
                filepath = os.path.join(root, filename)
                # Skip db.py and db_duckdb.py (already converted)
                if filename in ('db.py', 'db_duckdb.py', 'db_postgres.py', 'paths.py'):
                    continue

                change_count, changes = convert_file(filepath)
                if change_count > 0:
                    total_changes += change_count
                    all_changes.append(f"\n=== {filepath} ({change_count} changes) ===")
                    all_changes.extend(changes)

    print(f"\nTotal changes: {total_changes}")
    for change in all_changes:
        print(change)

    print("\n\nNOTE: This script does mechanical %s → ? and NOW() → current_timestamp")
    print("conversions. You still need to manually fix:")
    print("  - PG type casts: ::date, ::interval, ::text, ::jsonb")
    print("  - PG interval syntax: INTERVAL '%s minutes'")
    print("  - PG-specific: (%s || ' days')::interval")
    print("  - get_db_connection() patterns → query_one/query_all/execute_sql")
    print("  - cursor.fetchone/fetchall → query_one/query_all")

if __name__ == '__main__':
    main()
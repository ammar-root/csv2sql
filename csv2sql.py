#!/usr/bin/env python3
"""csv2sql: turn a CSV file into a SQLite table or SQL INSERT statements (stdlib only)."""
import argparse
import csv
import re
import sqlite3
import sys


def ident(name):
    clean = re.sub(r"\W+", "_", name.strip()).strip("_").lower() or "col"
    if clean[0].isdigit():
        clean = "c_" + clean
    return clean


def unique_idents(names):
    seen, out = {}, []
    for n in names:
        base = ident(n)
        k = seen.get(base, 0)
        seen[base] = k + 1
        out.append(base if k == 0 else "%s_%d" % (base, k + 1))
    return out


def infer_type(values):
    vals = [v for v in values if v != ""]
    if not vals:
        return "TEXT"
    for typ, conv in (("INTEGER", int), ("REAL", float)):
        try:
            for v in vals:
                conv(v)
            return typ
        except ValueError:
            continue
    return "TEXT"


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise ValueError("empty CSV")
    header, data = rows[0], rows[1:]
    width = len(header)
    for i, r in enumerate(data, 2):
        if len(r) != width:
            raise ValueError("row %d has %d fields, expected %d" % (i, len(r), width))
    cols = unique_idents(header)
    types = [infer_type([r[i] for r in data]) for i in range(width)]
    return cols, types, data


def convert(v, typ):
    if v == "":
        return None
    return int(v) if typ == "INTEGER" else float(v) if typ == "REAL" else v


def create_sql(table, cols, types):
    body = ", ".join("%s %s" % (c, t) for c, t in zip(cols, types))
    return "CREATE TABLE %s (%s);" % (table, body)


def quote(v):
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + v.replace("'", "''") + "'"


def to_sql(table, cols, types, data):
    out = [create_sql(table, cols, types)]
    for r in data:
        vals = ", ".join(quote(convert(v, t)) for v, t in zip(r, types))
        out.append("INSERT INTO %s (%s) VALUES (%s);" % (table, ", ".join(cols), vals))
    return "\n".join(out)


def to_sqlite(db, table, cols, types, data):
    con = sqlite3.connect(db)
    with con:
        con.execute(create_sql(table, cols, types).replace("CREATE TABLE", "CREATE TABLE IF NOT EXISTS"))
        ph = ", ".join("?" * len(cols))
        con.executemany("INSERT INTO %s (%s) VALUES (%s)" % (table, ", ".join(cols), ph),
                        [[convert(v, t) for v, t in zip(r, types)] for r in data])
    con.close()
    return len(data)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csvfile")
    p.add_argument("--table", default="data")
    p.add_argument("--db", help="write into this SQLite file instead of printing SQL")
    a = p.parse_args(argv)
    try:
        cols, types, data = load(a.csvfile)
    except (OSError, ValueError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    table = ident(a.table)
    if a.db:
        print("inserted %d rows into %s" % (to_sqlite(a.db, table, cols, types, data), table))
    else:
        print(to_sql(table, cols, types, data))
    return 0


if __name__ == "__main__":
    sys.exit(main())

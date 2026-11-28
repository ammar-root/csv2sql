# csv2sql

Turn a CSV file into SQL INSERT statements or load it straight into a SQLite database, with column types inferred.

Python 3.8+, standard library only. No install step.

## Usage

```
python3 csv2sql.py people.csv --table people > people.sql
python3 csv2sql.py people.csv --table people --db people.db
```

Column names are cleaned to lowercase identifiers (duplicates get a numeric suffix). Types are INTEGER, REAL or TEXT, inferred from the whole column. Empty cells become NULL and quotes are escaped. Rows with the wrong number of fields are rejected.

## Tests

```
python3 -m unittest
```

## License

MIT

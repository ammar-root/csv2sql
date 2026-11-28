import contextlib, io, os, sqlite3, tempfile, unittest
import csv2sql as c


def tmp(text):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
    f.write(text)
    f.close()
    return f.name


CSV = "Name,Age,Score\nAli,20,3.5\nO'Neil,,4\n"


class T(unittest.TestCase):
    def test_ident(self):
        self.assertEqual(c.ident("First Name!"), "first_name")
        self.assertEqual(c.ident("1st"), "c_1st")
        self.assertEqual(c.ident("!!!"), "col")

    def test_unique(self):
        self.assertEqual(c.unique_idents(["a", "A", "a"]), ["a", "a_2", "a_3"])

    def test_infer(self):
        self.assertEqual(c.infer_type(["1", "2"]), "INTEGER")
        self.assertEqual(c.infer_type(["1", "2.5"]), "REAL")
        self.assertEqual(c.infer_type(["1", "x"]), "TEXT")
        self.assertEqual(c.infer_type(["", ""]), "TEXT")

    def test_load_types(self):
        cols, types, data = c.load(tmp(CSV))
        self.assertEqual(cols, ["name", "age", "score"])
        self.assertEqual(types, ["TEXT", "INTEGER", "REAL"])
        self.assertEqual(len(data), 2)

    def test_ragged_row(self):
        with self.assertRaises(ValueError):
            c.load(tmp("a,b\n1\n"))

    def test_empty(self):
        with self.assertRaises(ValueError):
            c.load(tmp(""))

    def test_quote_escape_and_null(self):
        self.assertEqual(c.quote("O'Neil"), "'O''Neil'")
        self.assertEqual(c.quote(None), "NULL")
        self.assertEqual(c.quote(3), "3")

    def test_sql_runs_in_sqlite(self):
        cols, types, data = c.load(tmp(CSV))
        con = sqlite3.connect(":memory:")
        con.executescript(c.to_sql("t", cols, types, data))
        rows = con.execute("SELECT name, age, score FROM t ORDER BY name").fetchall()
        self.assertEqual(rows, [("Ali", 20, 3.5), ("O'Neil", None, 4.0)])

    def test_to_sqlite_file(self):
        cols, types, data = c.load(tmp(CSV))
        db = tempfile.mktemp(suffix=".db")
        self.assertEqual(c.to_sqlite(db, "t", cols, types, data), 2)
        self.assertEqual(sqlite3.connect(db).execute("SELECT count(*) FROM t").fetchone()[0], 2)
        os.unlink(db)

    def test_bom_header(self):
        cols, _, _ = c.load(tmp("\ufeffid,x\n1,2\n"))
        self.assertEqual(cols[0], "id")

    def test_cli_error_code(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(c.main(["/nonexistent.csv"]), 2)


if __name__ == "__main__":
    unittest.main()

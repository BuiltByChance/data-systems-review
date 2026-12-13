import sys
import unittest
import sqlite3
from pathlib import Path
if sys.argv[1:] not in ([], ["--answer"]):
    raise SystemExit("Usage: python check.py [--answer]")
filename = "answer.sql" if "--answer" in sys.argv else "work.sql"
query = Path(__file__).with_name(filename).read_text(encoding="utf8")


class Report(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE product(sku TEXT PRIMARY KEY, price INTEGER NOT NULL);
            CREATE TABLE sale(
              id INTEGER PRIMARY KEY, sku TEXT, channel TEXT, qty INTEGER, paid INTEGER
            );
            INSERT INTO product VALUES ('C',500),('B',800),('A',1200);
            INSERT INTO sale VALUES
              (101,'A','web',2,1100), (102,'A','store',1,1200),
              (103,'B','store',1,800), (104,'A','web',1,1050);
        """)

    def table(self, channel):
        return self.db.execute(query, {"channel":channel}).fetchall()

    def test_web(self):
        self.assertEqual(self.table("web"), [
            ("A",2,3,3250), ("B",0,0,0), ("C",0,0,0)
        ])

    def test_store(self):
        self.assertEqual(self.table("store"), [
            ("A",1,1,1200), ("B",1,1,800), ("C",0,0,0)
        ])

    def test_new_channel(self):
        self.assertEqual(self.table("popup"), [(k,0,0,0) for k in "ABC"])

    def test_price_change(self):
        before = self.table("web")
        self.db.execute("UPDATE product SET price=1300 WHERE sku='A'")
        self.assertEqual(self.table("web"), before)

    def test_one_more_purchase(self):
        self.db.execute("INSERT INTO sale VALUES(105,'B','web',2,790)")
        self.assertEqual(self.table("web")[1], ("B",1,2,1580))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)

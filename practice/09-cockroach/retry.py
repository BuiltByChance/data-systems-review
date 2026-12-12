import os, time
from uuid import uuid4
import psycopg

def connect():
    return psycopg.connect(host="127.0.0.1", port=int(os.getenv("CR_PORT","26257")),
                           dbname="defaultdb", user="root", sslmode="disable",
                           autocommit=True, connect_timeout=5)

table = "demo_stock_" + uuid4().hex[:10]
read = f"SELECT stock FROM {table} WHERE id=1"

def borrow(conn, after_first_read=None):
    for attempt in range(1, 5):
        try:
            with conn.transaction():
                conn.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")
                n = conn.execute(read).fetchone()[0]
                if attempt == 1 and after_first_read:
                    after_first_read()  # 仅测试用，安排另一个连接先提交
                if n < 1:
                    return "empty", attempt
                result = conn.execute(
                    f"UPDATE {table} SET stock=%s WHERE id=1 AND stock=%s",
                    (n - 1, n)
                )
                if result.rowcount != 1:
                    raise RuntimeError("unexpected stock change")
            return "ok", attempt
        except psycopg.errors.SerializationFailure as error:
            print("retry", error.sqlstate, attempt)
            if attempt == 4:
                raise
            time.sleep(.02 * 2**(attempt-1))

with connect() as a, connect() as b:
    a.execute(f"CREATE TABLE {table} (id INT PRIMARY KEY, stock INT NOT NULL)")
    a.execute(f"INSERT INTO {table} VALUES (1,1)")
    def first():
        winner, _ = borrow(a)
        assert winner == "ok"
    outcome, attempts = borrow(b, first)
    assert outcome == "empty" and attempts >= 2
    assert a.execute(read).fetchone()[0] == 0
    print("winner=1, other=empty, remaining=0")

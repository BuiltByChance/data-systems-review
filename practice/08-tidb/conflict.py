import os
from contextlib import closing
from uuid import uuid4
import pymysql

def connect():
    return pymysql.connect(host="127.0.0.1", port=int(os.getenv("TIDB_PORT","4000")),
                           user=os.getenv("TIDB_USER","root"),
                           password=os.getenv("TIDB_PASSWORD",""),
                           database="test", autocommit=True, read_timeout=15)

def scalar(c, sql):
    c.execute(sql)
    return c.fetchone()[0]

table = "demo_stock_" + uuid4().hex[:10]
with closing(connect()) as a, closing(connect()) as b:
    ca, cb = a.cursor(), b.cursor()
    ca.execute(f"CREATE TABLE {table} (id INT PRIMARY KEY, stock INT NOT NULL)")
    ca.execute(f"INSERT INTO {table} VALUES (1,2)")
    read = f"SELECT stock FROM {table} WHERE id=1"
    change = f"UPDATE {table} SET stock=stock-1 WHERE id=1 AND stock>0"

    for cursor in (ca, cb):
        cursor.execute("BEGIN OPTIMISTIC")
        n = scalar(cursor, read)
        affected = cursor.execute(change)
        assert n == 2 and affected == 1

    a.commit()
    try:
        b.commit()
    except pymysql.MySQLError as error:
        b.rollback()
        if error.args[0] != 9007:
            raise
        print("conflict", error.args[0])
    else:
        raise AssertionError("expected an optimistic conflict; verify TiDB mode and retries")

    assert scalar(ca, read) == 1
    cb.execute("BEGIN OPTIMISTIC")
    assert scalar(cb, read) == 1
    updated = cb.execute(change)
    assert updated == 1
    b.commit()
    assert scalar(ca, read) == 0
    print(table, "2 -> 1 -> 0")

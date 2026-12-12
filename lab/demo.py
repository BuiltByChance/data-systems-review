"""内存实验。模拟价格快照重复投递、乱序到达和缓存失效。"""

from collections import deque, namedtuple
from contextlib import closing
import sqlite3


Event = namedtuple("Event", "event_id sku version price")


class InterruptedBeforeCommit(Exception):
    """故意在一次本地事务提交前中断。"""


def initialize(db):
    db.executescript("""
        CREATE TABLE prices (
            sku TEXT PRIMARY KEY, version INTEGER NOT NULL, price INTEGER NOT NULL,
            writes INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE seen (event_id TEXT PRIMARY KEY);
        INSERT INTO prices(sku, version, price) VALUES ('A', 1, 80);
    """)


def current(db, sku):
    return db.execute(
        "SELECT price, version FROM prices WHERE sku = ?", (sku,)
    ).fetchone()


def read_page(db, cache, sku):
    if sku in cache:
        return cache[sku], "hit"
    cache[sku] = current(db, sku)
    return cache[sku], "miss"


def store_snapshot(db, event, stop_before_commit):
    # 本实验只接收已知商品的完整价格快照。相同事件编号的载荷不变。
    with db:
        added = db.execute(
            "INSERT INTO seen(event_id) VALUES (?) ON CONFLICT(event_id) DO NOTHING",
            (event.event_id,),
        ).rowcount
        if not added:
            return "duplicate"
        if current(db, event.sku) is None:
            raise ValueError("unknown sku")
        changed = db.execute(
            """UPDATE prices SET price = ?, version = ?, writes = writes + 1
               WHERE sku = ? AND version < ?""",
            (event.price, event.version, event.sku, event.version),
        ).rowcount
        if stop_before_commit:
            raise InterruptedBeforeCommit()
        return "applied" if changed else "stale"


def simulate(db):
    cache = {}
    read_page(db, cache, "A")  # 让页面先缓存价格 80。
    queue = deque([Event("E3", "A", 3, 90), Event("E2", "A", 2, 85)])
    # 只有成功确认（ack）才从队首移除消息。
    for attempt in range(1, 5):
        event = queue[0]
        try:
            result = store_snapshot(db, event, stop_before_commit=(attempt == 1))
        except InterruptedBeforeCommit:
            result = "rollback"

        # 第二次尝试已提交数据库，但模拟进程在清缓存和确认前中断。
        ack = result != "rollback" and attempt != 2
        if ack:
            # 重投时即使已经见过该事件，也要完成上次可能漏掉的失效动作。
            cache.pop(event.sku, None)
            queue.popleft()

        page, lookup = read_page(db, cache, event.sku)
        stored = current(db, event.sku)
        seen = db.execute("SELECT COUNT(*) FROM seen").fetchone()[0]
        writes = db.execute("SELECT writes FROM prices WHERE sku = ?", (event.sku,)).fetchone()[0]
        print(f"{attempt} {event.event_id} {result:9} "
              f"db={stored[0]}@v{stored[1]} page={page[0]}@v{page[1]} "
              f"{lookup:4} seen={seen} writes={writes} ack={'yes' if ack else 'no'}")
        yield result, stored, page, lookup, seen, writes, ack
    if queue:
        raise AssertionError("queue not drained")


def main():
    if sqlite3.sqlite_version_info < (3, 24, 0):
        raise SystemExit("SQLite 3.24 or newer is required for UPSERT")
    with closing(sqlite3.connect(":memory:")) as db:
        initialize(db)
        expected = [
            ("rollback",  (80, 1), (80, 1), "hit",  0, 0, False),
            ("applied",   (90, 3), (80, 1), "hit",  1, 1, False),
            ("duplicate", (90, 3), (90, 3), "miss", 1, 1, True),
            ("stale",     (90, 3), (90, 3), "miss", 2, 1, True),
        ]
        if list(simulate(db)) != expected:
            raise AssertionError("observations differ from the expected trace")
    print("PASS")


if __name__ == "__main__":
    main()

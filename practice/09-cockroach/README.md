# 09　CockroachDB 让第二位借书人重读最后一份库存

[← 上一章](../08-tidb/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-09)

**验收目标**　能用 PostgreSQL 协议连接 CockroachDB，在应用层正确包裹重试边界，分清事务冲突与业务售罄。

**实测**　CockroachDB 25.4.1 单节点内存库、Psycopg 3。稳定制造 SERIALIZABLE 冲突，实际收到 SQLSTATE 40001 并整笔重试

<details>
<summary>本章文件 · 2 份</summary>

- [requirements.txt](requirements.txt)
- [retry.py](retry.py)

</details>

<a id="learn-d0304"></a>

**先读懂这一步**　[CockroachDB](../../learn/cockroachdb.md)

<details>
<summary>先修回顾与原始资料 · CockroachDB</summary>

**CockroachDB**　CockroachDB 在分布式键值存储上实现 SQL。使用可串行化隔离时，如果系统无法自行解决冲突，应用可能收到提示重试事务的 `SQLSTATE 40001`。

[cockroachlabs.com · 1](https://www.cockroachlabs.com/docs/stable/architecture/overview)　·　[cockroachlabs.com · 2](https://www.cockroachlabs.com/docs/stable/transaction-retry-error-reference)　·　[独立练习](#try-d0304)

</details>

本章解决一个看起来很小的错误。两个客户端都读到库存为 1，若各自执行「把库存设置为 0」并直接返回成功，最终数值看似正确，实际上可能卖出了两份。除了检查余额，还要核对谁拿到了成功结果。

## 从空库开始

下载 [CockroachDB](https://docs.cockroachlabs.com/docs/stable/install-cockroachdb-linux) 并核对版本。在独立、无外部访问、只含假数据的 Linux 练习环境运行。`--insecure` 和 `sslmode=disable` 仅用于这次隔离实验，不可照搬到共享或生产环境。内存存储会在退出时丢失。

```sh
cockroach start-single-node --insecure \
  --listen-addr=127.0.0.1:26257 --http-addr=127.0.0.1:8088 \
  --store=type=mem,size=1GiB --cache=128MiB --max-sql-memory=128MiB
```

另开终端切到本章目录。先用 SQL 客户端确认连的是本次节点，再用 Python 环境运行。

```sh
cockroach sql --insecure --host=127.0.0.1:26257 -e "SELECT version()"
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python retry.py
```

**[retry.py](retry.py)**

```python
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
```

## 依次跟踪两次调用

1. 最外层先执行 `borrow(b, first)`，B 开启显式事务，在可串行化隔离级别读到 1。
2. 测试钩子在 B 的读取和更新之间调入 A。A 独立读取 1，将其改为 0 并成功提交。这里的钩子只用于确定执行顺序，真实业务删去它。
3. B 试图按旧读数来写。在本实验交错下，数据库无法把结果安排成合法串行顺序，要求重试。此时能看到 `retry 40001 1`。
4. Python 退出事务上下文时处理回滚，稍作等待后开启新事务。B 读到 0，返回 empty。最后一行是 `winner=1, other=empty, remaining=0`。

**把 try 放在哪里**　事务可能在执行某一条 SQL 时出错，也可能在退出上下文、真正提交时出错。因此 try 必须覆盖整个 `with conn.transaction()`，成功响应要等到提交完成。只重发最后的 UPDATE 会沿用旧判断。客户端支持 PostgreSQL 协议也不意味着各种数据库的事务默认值、SQL 方言或扩展完全相同。

**如何在服务中使用**　把函数的输入固定为请求 ID、书号和数量。读取、校验、条件更新、写借阅记录都放进同一次尝试。用唯一请求 ID 防止因响应丢失出现第二张借阅单。把邮件交给提交后处理的事件。这里只捕获序列化失败，其他异常直接抛出。线上还需要随机退避和总超时预算。连接断开且不知提交结果时，先按请求 ID 查结果。

## 练习与排错

- 把初始库存改成 2。先预测第二次读数再运行。两次结果都应是 ok，最终为 0。修改末尾断言，让它检查这两件事。
- 如果完全没有重试，检查是否仍用两个连接，是否在 B 第一次读取后才触发 A，是否保留了显式隔离级别。某些语句能在服务器内部自行重试，应用层看到的次数并不等于内部尝试次数。
- 再将第一笔调用放到 B 开始之前，应得到空库存和一次尝试。完成后用 Ctrl+C 结束单节点。单节点只能验证 SQL 和重试逻辑，多副本选主、网络分区和故障恢复需要独立集群。

[启动参数](https://www.cockroachlabs.com/docs/stable/cockroach-start-single-node) · [可重试错误](https://www.cockroachlabs.com/docs/stable/transaction-retry-error-reference) · [冲突样例](https://www.cockroachlabs.com/docs/stable/transaction-retry-error-example) · [Psycopg 客户端](https://www.cockroachlabs.com/docs/stable/build-a-python-app-with-cockroachdb-psycopg3)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0304"></a>

### CockroachDB

在 CockroachDB 中争抢最后一本书。把可以重试的数据库错误与正常售罄分开记录。

<details>
<summary>核对做法与结果</summary>

对 SQLSTATE 40001 有界重跑完整事务，业务判断也重新执行。应有一个申请成功、另一个发现售罄、余量 0。外部通知移出会重试的回调，单节点只验证本地并发语义。

[回看讲解](#learn-d0304)

</details>

---

[← 上一章](../08-tidb/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-09)

# CockroachDB 从一次 40001 错误看懂为什么要重做整笔事务

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/09-cockroach/README.md)　·　[独立练习](../practice/09-cockroach/README.md#try-d0304)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[类、对象、虚拟环境和依赖安装](basics/python-env.md)　·　[表、行、键、查询和聚合](basics/sql.md)

**需要时回看**　[NewSQL 数据库与分布式 SQL](distributed-sql.md)　·　[乐观事务](optimistic.md)

图书馆只剩一本。甲和乙同时看到「可借 1 本」。最后系统显示 0，本身证明不了结果正确。还要核对两个人中究竟几人收到了「借书成功」。

CockroachDB 是分布式 SQL 数据库。它支持 PostgreSQL 的通信协议，所以配套用 Python 的 Psycopg 驱动连接。协议相同解决连接问题，事务行为还要看目标数据库。这个实验明确设为 SERIALIZABLE，可串行化，目标是让已提交事务的结果能用某个逐笔执行的顺序来解释。

## 先算出所有合法答案

只有两种先后。甲先借走，乙应读到 0。乙先借走，甲应读到 0。两人都成功的结果无法放进其中任何一个顺序。如果数据库无法在内部让某次尝试继续，有时会交给客户端一个要求重新执行事务的错误，SQLSTATE 代码 40001。

## 安装与最短入口

在个人隔离的练习环境按配套 09-cockroach 运行单节点。`start-single-node` 启动一台，`--listen-addr` 指 SQL 连接位置，`--http-addr` 另设本地管理入口，`--store=type=mem` 选择退出即消失的内存实验库。配套参数关闭了加密与身份验证，只能在不对外开放的本机隔离环境用。单机就能观察并发事务，不会展示多节点容灾。

另一窗口先用实作中的 `cockroach sql ... -e "SELECT version()"` 检查版本。`-e` 后是一条要执行的 SQL。进入配套目录按说明建立 Python 虚拟环境、安装 requirements.txt，运行 `python retry.py`。程序用两个连接主动安排出错的先后顺序，输出应包含 `retry 40001 1`，随后是 `winner=1, other=empty, remaining=0`。

## 把 retry.py 里的嵌套函数调用拆开

先读文件末尾。`with connect() as a, connect() as b:` 同时打开两个独立连接。代码先建一张随机名的表，插入 id 为 1、库存为 1 的行。接着定义小函数 first。定义函数并不会立即执行它。`borrow(b, first)` 把 first 本身交给 borrow，等读完库存才调用。写成 `first()` 就会在传参之前执行，交错顺序不一样。

| 时刻 | 运行到哪里 | 当时发生了什么 |
| --- | --- | --- |
| 1 | 外层 borrow(b, first) | 乙开启事务，先读到 1 |
| 2 | after_first_read() | 乙暂时停在这里，转去运行 first |
| 3 | first 内的 borrow(a) | 甲读 1、改 0、提交成功 |
| 4 | 回到乙的第一次尝试 | 想依据旧的 1 修改，发生序列化冲突 |
| 5 | 乙第二次进入事务 | 重新读到 0，返回 empty 和尝试次数 2 |

`def borrow(conn, after_first_read=None)` 的第二个参数可以省略，因此甲调用 borrow 时没有新的回调。判断 `attempt == 1 and after_first_read` 保证只有乙的第一次尝试才会插入甲。这样就能稳定重现问题，不用赌两个线程恰好在同一毫秒运行。

## 读懂最危险的几行

以下从配套程序摘取，结合上下文阅读。

```python
result = conn.execute(
    f"UPDATE {table} SET stock=%s WHERE id=1 AND stock=%s",
    (n - 1, n)
)
if result.rowcount != 1:
    raise RuntimeError("unexpected stock change")
```

`{table}` 由 Python 填入本地随机生成的受控表名。两个 `%s` 是数据库驱动的参数位置，由第二个参数的二元组分别提供。若 n 为 1，意思是「把库存写成 0，但只在编号为 1 且库存仍是 1 时操作」。`rowcount` 检查影响行数，`raise` 主动报告异常。序列化失败在实际交错中可能由语句执行或提交阶段抛出，不能只盯这个行数。

外层 `for attempt in range(1, 5)` 最多尝试四次。`with conn.transaction()` 管理一次完整事务，正常退出会尝试提交，异常时要回滚。try 包在整个 with 外面，因此也能接住提交失败。只捕获 SerializationFailure，记录 SQLSTATE。等待 `.02 * 2**(attempt-1)` 秒，双星号是乘方，前三次分别约 20、40、80 毫秒。第四次仍失败则再抛出异常。线上还应限制总时间，并引入随机等待避免大量请求一起重试。

## 为什么只补发 UPDATE 会错

旧请求读到 1 才决定借书。甲成功后，决定本身已失去依据。下一次需要重新读、重新判断、重新执行可能的写入，不能复用上次的「有库存」。文件里的 `return "empty", attempt` 带回两个值，调用者用 `outcome, attempts` 分别接收。由此可以区分「第一次因冲突未完成」与「第二次确定无书可借」。

<details>
<summary>动手题　把甲的动作提前到乙第一次读取之前，预测最后的尝试次数。</summary>

在外层准备好 first 后先单独写 `first()`，再让 `outcome, attempts = borrow(b)`。把次数断言改成 1。乙第一次就读到 0，不需要重试。再恢复原先的交错，确认回到有冲突的分支。真实应用里要保留稳定的业务请求编号，连接中断导致提交结果未知时应先查结果。

</details>

[事务的隔离与重试](https://www.cockroachlabs.com/docs/stable/transactions)　·　[事务重试错误](https://www.cockroachlabs.com/docs/stable/transaction-retry-error-reference)　·　[Python 与 Psycopg](https://www.cockroachlabs.com/docs/stable/build-a-python-app-with-cockroachdb-psycopg3)

## 换个情况，自己判断

CockroachDB 返回需要重试的 40001，事务原先先查库存，再扣货写单。重试时从哪里开始？

- **A**　只对原来失败的事务反复发送 COMMIT
- **B**　在新事务中重做读取、判断和写入，并限制重试次数
- **C**　忽略错误，把上次读到的库存直接显示成购买成功

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 原有读取可能已经过期。重新判断才能决定这一次是否仍应扣货，事务外的通知还要避免重复发送。

**如果你选了 A**　旧事务里的判断已不再可靠。需要按重试协议重新执行受影响的业务逻辑。

**如果你选了 C**　可重试错误并没有证明订单已提交成功。把未完成的结果当成成功会误导用户。

</details>

---

**继续动手**　[CockroachDB 让第二位借书人重读最后一份库存](../practice/09-cockroach/README.md)　·　[独立完成一道变式](../practice/09-cockroach/README.md#try-d0304)

**原始资料**　[cockroachlabs.com · 1](https://www.cockroachlabs.com/docs/stable/architecture/overview)　·　[cockroachlabs.com · 2](https://www.cockroachlabs.com/docs/stable/transaction-retry-error-reference)

[← 乐观事务](optimistic.md)　·　[专题目录](README.md)

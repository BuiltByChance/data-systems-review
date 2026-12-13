# TiDB 把一条减库存的 SQL 追到 TiDB Server、TiKV 和 PD

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/08-tidb/README.md)　·　[独立练习](../practice/08-tidb/README.md#try-d0302)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[类、对象、虚拟环境和依赖安装](basics/python-env.md)　·　[表、行、键、查询和聚合](basics/sql.md)

**需要时回看**　[NewSQL 数据库与分布式 SQL](distributed-sql.md)　·　[事务](transactions.md)

现在只有 A 商品 2 件。甲和乙各买 1 件。直觉上两个人应当都能买到。实际用两个连接同时操作，有时两人都看到更新了一行，第二个人提交时却失败。要看懂这个结果，先了解 SQL 经谁处理、数据放在哪里、两次操作怎样比较先后。

## 先认识三个程序

| 名字 | 主要工作 | 在这笔购买里做什么 |
| --- | --- | --- |
| TiDB Server | 接收客户端 SQL，解析、优化并执行 | 理解要查哪个 id、要做哪种更新 |
| TiKV | 分布式键值存储，保存数据与索引的多个版本 | 读写对应库存记录，参与事务处理 |
| PD | 管理集群信息与调度，提供时间戳等服务 | 帮助定位数据范围，提供比较操作先后所需的时间戳 |

表中的行和索引会编码为键和值。连续的一段键范围叫 Region。可以把不同范围安排到不同存储节点，范围有变化时还可以调整。上面三个程序承担三种角色。运行每个程序各一份，仍然只有一个 TiKV 存储节点。

## 先读一次连接与查询

有独立 Linux 练习环境时，跟配套 08-tidb 实作启动 PD、TiKV 和 TiDB Server。示例使用同版本 8.5.8 的三个进程和单副本配置，仅在一台隔离的电脑、回环地址上学习。练习环境以外不要采用示例的账户、端口与副本配置。按实作安装 requirements.txt 里的 PyMySQL，这是让 Python 能向 MySQL 兼容接口发 SQL 的驱动。

先在同一目录保存 `check_tidb.py`，用 `python check_tidb.py` 运行。下面假设配套的临时集群按默认设置监听 4000。没有本机集群时也可以先按下一段的时间表推理。

```python
from contextlib import closing
import pymysql

with closing(pymysql.connect(host="127.0.0.1", port=4000,
                             user="root", database="test",
                             autocommit=True, read_timeout=15)) as conn:
    cursor = conn.cursor()
    cursor.execute("SELECT VERSION(), 2 - 1")
    row = cursor.fetchone()
    print(row[0], row[1])
```

`connect` 建立连接，host 和 port 指向 SQL 入口，database 选择测试库，`read_timeout=15` 限制读响应的等待秒数。`closing` 保证退出缩进块时关闭连接。`cursor` 是通过这条连接发指令、取结果的对象。`execute` 执行 SQL，`fetchone` 拿一行。查询选出了版本和算式两个值，位置 0 是服务器版本，位置 1 是数字 1。看到含 TiDB 的版本信息才说明接到了正确实例。这个简单算式验证的是连接，还没有访问库存表。

## 把配套的 conflict.py 当两位收银员来读

执行 `python conflict.py`。源文件中 `connect()` 是我们包的一层函数，使用环境变量设定练习端口等参数。`os.getenv("TIDB_PORT","4000")` 先找指定名字，没有就用文字 4000。`int(...)` 把它转换为整数。`table = "demo_stock_" + uuid4().hex[:10]` 给练习表加随机后缀，避免每次重跑碰到上次的表。

脚本使用两个不同连接 a、b 和对应的游标 ca、cb。`f"SELECT stock FROM {table} WHERE id=1"` 是 Python 格式字符串，花括号换成本次自己生成的表名。业务用户输入的数值请用驱动参数绑定。按下面的顺序读文件中最短的一段循环。

```python
for cursor in (ca, cb):
    cursor.execute("BEGIN OPTIMISTIC")
    n = scalar(cursor, read)
    affected = cursor.execute(change)
    assert n == 2 and affected == 1
```

这是脚本中段，需要前面的连接、变量与函数。第一轮 cursor 指向甲，第二轮指向乙。`scalar` 执行 read 再取一行的第一个值。`change` 是 `UPDATE ... SET stock=stock-1 WHERE id=1 AND stock>0`。变量 affected 保存驱动报告的影响行数。`assert` 要求后面的条件为真，否则在这一行停止，便于发现观察结果不同。

两人都先开启自己的乐观事务，读到 2，暂存减 1，两个断言都通过。注意循环里没有 commit。甲先提交，库存成了 1。乙再提交时发现写入的记录从自己开始以来发生过改变，这个实验中收到写冲突 9007。

## 真正恢复的是「再买一次」这整段判断

配套脚本把 `b.commit()` 放在 try 中。捕获数据库异常时先回滚，检查 `error.args[0]` 是否是本次预期的错误号。其他异常直接抛出，不把端口错误、权限问题或语法错误误当重试机会。乙再开始新事务，读到 1，确认有货，减到 0，提交。最终看到 `conflict 9007` 和 `2 -> 1 -> 0`。

TiDB 还有悲观事务模式。本实验显式写 `BEGIN OPTIMISTIC`，因此不要根据一次实验推断所有事务都会等到提交才发生冲突。验证完按配套说明依次停止三个本机进程。

<details>
<summary>变式　只剩 1 件时，冲突之后乙应该收到什么？</summary>

甲乙初读 1，甲提交后剩 0。乙遇到冲突，重新读回 0，带 `stock>0` 的 UPDATE 影响 0 行，应返回售罄。练习脚本需一起修改初值、两处读数判断、末次影响行数与输出。若仍然把更新 0 行当成功，库存数字虽然是 0，成交人数却会错误地变成 2。

</details>

[TiDB 整体架构](https://docs.pingcap.com/tidb/stable/tidb-architecture/)　·　[乐观事务](https://docs.pingcap.com/tidb/stable/optimistic-transaction/)　·　[本地 Playground](https://docs.pingcap.com/tidb/stable/tiup-playground/)

## 换个情况，自己判断

TiDB 使用乐观事务，两个连接各自修改同一行。乙看见 UPDATE 影响 1 行，随后提交报告写冲突。怎样向顾客说明乙的结果？

- **A**　乙这次没有提交成功，需要按冲突处理规则重新判断库存
- **B**　乙一定已经扣货两次，因为有两个连接
- **C**　影响 1 行就能确认已经买到，提交只是显示日志

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** 语句执行阶段可先形成暂时结果。提交还要检查冲突，不能在那之前对外确认订单。

**如果你选了 B**　连接数只说明存在并发参与者。核算应以成功提交的交易为依据。

**如果你选了 C**　乐观模式下提交可能失败。语句影响行数无法替代事务最终结果。

</details>

---

**继续动手**　[TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功](../practice/08-tidb/README.md)　·　[独立完成一道变式](../practice/08-tidb/README.md#try-d0302)

**原始资料**　[docs.pingcap.com](https://docs.pingcap.com/tidb/stable/tidb-architecture/)

[← NewSQL 数据库与分布式 SQL](distributed-sql.md)　·　[专题目录](README.md)　·　[乐观事务 →](optimistic.md)

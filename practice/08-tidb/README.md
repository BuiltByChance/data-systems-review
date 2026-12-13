# 08　TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功

[← 上一章](../07-firestore/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-08)　·　[下一章 →](../09-cockroach/README.md)

**验收目标**　能启动三个组件，指定乐观事务，按时间线复现写冲突，并判断从哪一步开始重试。

**实测**　TiDB、PD、TiKV 8.5.8 各一个真实进程。两个独立连接触发写冲突 9007，整笔重做后验证库存守恒。未做跨机容灾测试

<details>
<summary>本章文件 · 2 份</summary>

- [conflict.py](conflict.py)
- [requirements.txt](requirements.txt)

</details>

## 先画出请求走过的三个地方

<a id="learn-d0301"></a><a id="learn-d0302"></a>

**先读懂这一步**　[NewSQL 数据库与分布式 SQL](../../learn/distributed-sql.md)　·　[TiDB](../../learn/tidb.md)

<details>
<summary>先修回顾与原始资料 · NewSQL 数据库与分布式 SQL / TiDB</summary>

**NewSQL 数据库与分布式 SQL（Distributed SQL）**　NewSQL 常指兼顾关系型事务与横向扩展的一类数据库。分布式 SQL 系统可以把数据分片到多台机器，通过 SQL 和事务层协调跨分片操作。

[Microsoft Learn](https://learn.microsoft.com/en-us/dotnet/architecture/cloud-native/relational-vs-nosql-data)　·　[cockroachlabs.com](https://www.cockroachlabs.com/docs/stable/architecture/transaction-layer)　·　[独立练习](#try-d0301)

**TiDB**　TiDB 采用计算与存储分离的架构。TiDB Server 解析并执行 SQL，TiKV 存储事务数据，PD 掌握分布信息并参与调度，TiFlash 可为分析查询提供列式副本。

[docs.pingcap.com](https://docs.pingcap.com/tidb/stable/tidb-architecture/)　·　[独立练习](#try-d0302)

</details>

一件商品有两份库存，A 和 B 各买一份。客户端发来 SQL，TiDB Server 解析、优化并执行，底层通过键区间访问存储。TiKV 把行和索引等数据分成 Region 存放。PD 管理调度、维护集群元信息，并提供事务时间戳等服务。三个名字分别对应计算、存储和协调，不能按「三份数据库副本」理解。

NewSQL 是一类设计取向。验收一套分布式 SQL 系统时，要具体问它支持哪些 SQL 和事务语义、如何切分、热点在哪、跨分片访问需要几次交互。这里同一行的并发冲突在单个 TiKV 上就能出现。即使给这张表加了很多机器，对同一商品键的写竞争仍然存在。[TiDB 架构](https://docs.pingcap.com/tidb/stable/tidb-architecture/)

## 起一个全新的本机实验集群

使用 Linux x86-64、Python 3.11+，给实验留出几个 GB 空闲内存。只在与外界隔离、没有业务数据的本地环境练习。示例用回环地址和无密码的临时测试库，禁止暴露到公网或共享机器。已有 TiUP 时可按 [Playground 指引](https://docs.pingcap.com/tidb/stable/tiup-playground/) 启动独立临时集群，确认连接地址为 127.0.0.1 和 4000。下面是本次实际使用的进程配置，两条启动路径选一条。

准备同版本官方发行包中的 `pd-server`、`tikv-server`、`tidb-server`，把它们的目录加入 PATH。用普通用户在同一个**新的空目录**开三个终端，每次等上一个进程就绪后再继续。第一个终端执行以下命令。

```sh
printf '[replication]\nmax-replicas = 1\n' >pd.toml
pd-server --name=pd --data-dir=pd-data \
  --client-urls=http://127.0.0.1:2379 --advertise-client-urls=http://127.0.0.1:2379 \
  --peer-urls=http://127.0.0.1:2380 --advertise-peer-urls=http://127.0.0.1:2380 \
  --initial-cluster=pd=http://127.0.0.1:2380 --config=pd.toml
```

第二个终端等待 PD 选出 leader，再让 TiKV 注册到 PD。下面把副本数和缓存大小压低，只用于本机小数据。

```sh
cat >tikv.toml <<'TOML'
memory-usage-limit = '1400MB'
[storage]
reserve-space = '500MB'
[storage.block-cache]
capacity = '128MB'
TOML
tikv-server --addr=127.0.0.1:20160 --status-addr=127.0.0.1:20180 \
  --pd=127.0.0.1:2379 --data-dir=tikv-data --config=tikv.toml
```

第三个终端启动 SQL 入口。本版本用大写 `-P` 指定客户端端口。等待日志显示可以接受连接。首次启动还需初始化系统表。

```sh
tidb-server --store=tikv --path=127.0.0.1:2379 --host=127.0.0.1 \
  -P=4000 --status-host=127.0.0.1 --status=10080 --socket="$PWD/tidb.sock"
```

在本章源码目录另开终端，使用新的 Python 虚拟环境。完成后按 TiDB、TiKV、PD 的顺序逐个 Ctrl+C，确认进程退出。保留目录便可查看实验数据。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python conflict.py
```

## 看清哪一步承诺了结果

<a id="learn-d0303"></a>

**先读懂这一步**　[乐观事务](../../learn/optimistic.md)

<details>
<summary>先修回顾与原始资料 · 乐观事务</summary>

**乐观事务（Optimistic Transaction）**　乐观事务允许先执行读写逻辑，再在提交阶段检查冲突。冲突较少时可以降低等待开销，冲突频繁时则可能浪费已经完成的计算。

[docs.pingcap.com](https://docs.pingcap.com/tidb/stable/optimistic-transaction/)　·　[独立练习](#try-d0303)

</details>

**[conflict.py](conflict.py)**

```python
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
```

| 时刻 | A | B | 其他连接看到的已提交库存 |
| --- | --- | --- | --- |
| t0 | 开始并读到 2 | | 2 |
| t1 | 暂存更新，影响 1 行 | 开始，读到 2，也更新 1 行 | 2 |
| t2 | 提交成功 | 保留自己的旧快照 | 1 |
| t3 | | 提交发生冲突，丢弃这笔事务 | 1 |
| t4 | | 新事务读到 1，减 1，提交 | 0 |

`BEGIN OPTIMISTIC` 明确只让这笔事务使用乐观模型。更新成功只说明在该事务视图下找到了行，提交阶段还要完成冲突检查。脚本刻意分开执行两个连接，消除线程调度偶然性。运行时应先看到 `conflict 9007`，再看到随机表名和 `2 -> 1 -> 0`。表名来自本次运行生成的固定格式标识，与外部输入无关。

**诊断**　如果 B 在 UPDATE 处等待，检查是否真正使用了显式乐观模式。若看到 9007 之外的错误，先保留错误码，检查初始化、表结构和连接状态。不能把所有失败都当作可重试冲突。真实系统还要限制重试次数、加入退避并确保订单号幂等。事务中不能随意执行扣款或发通知等不可重复动作。

## 独立改写

把初始库存改成 1，仍让 A、B 都先读再更新。提交失败后，B 能否直接复用上次的成交结果？

<details>
<summary>验收线索</summary>

把两处初读断言改成 1。A 提交后库存为 0，B 见到冲突后必须重新读，条件更新返回 0 行。让 B 返回「售罄」，断言只有 A 成交且最终库存是 0。再运行一个对照组，让 B 在 A 提交后才开始读，此时无需制造写冲突便能知道售罄。

</details>

[乐观事务](https://docs.pingcap.com/tidb/stable/optimistic-transaction/) · [PD 参数](https://docs.pingcap.com/tidb/stable/command-line-flags-for-pd-configuration/) · [TiKV 参数](https://docs.pingcap.com/tidb/stable/command-line-flags-for-tikv-configuration/) · [TiDB 参数](https://docs.pingcap.com/tidb/stable/command-line-flags-for-tidb-configuration/)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0301"></a>

### NewSQL 数据库与分布式 SQL（Distributed SQL）

把一个分布式 SQL 请求拆成协议入口、数据副本与事务协调。SQL 写法相似能否省略失败处理？

<details>
<summary>核对做法与结果</summary>

记录一次请求经历的组件与可能的冲突。协议兼容不等同于隔离、错误码和重试行为相同。为并发冲突、提交结果不明确、业务库存不足分别定义处理策略。

[回看讲解](#learn-d0301)

</details>

<a id="try-d0302"></a>

### TiDB

在单机 TiDB 练习里写出三个进程的分工，再从日志找出哪一次提交失败。

<details>
<summary>核对做法与结果</summary>

TiDB 解析执行 SQL，PD 提供集群元信息、调度和时间戳等服务，TiKV 保存数据。核对本例乐观模式下的 9007 冲突、重试后的库存和成功次数。单机三进程不能证明多节点容灾。

[回看讲解](#learn-d0302)

</details>

<a id="try-d0303"></a>

### 乐观事务（Optimistic Transaction）

让两个乐观事务从同一版本读到库存 2，各扣 1。失败者重试时从哪里重新开始？

<details>
<summary>核对做法与结果</summary>

都能在提交前完成本地计算。第一笔提交后为 1，另一笔写冲突后须新开事务重新读、重判、重写，最终为 0。不能把旧的计算结果重复覆盖到数据库。

[回看讲解](#learn-d0303)

</details>

---

[← 上一章](../07-firestore/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-08)　·　[下一章 →](../09-cockroach/README.md)

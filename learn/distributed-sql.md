# NewSQL 与分布式 SQL，为什么两张表能写在同一条查询里，却可能要经过多台机器

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/08-tidb/README.md)　·　[独立练习](../practice/08-tidb/README.md#try-d0301)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[类、对象、虚拟环境和依赖安装](basics/python-env.md)　·　[表、行、键、查询和聚合](basics/sql.md)

**需要时回看**　[关系型数据库](relational.md)　·　[事务](transactions.md)　·　[宽列存储](wide-column.md)

店铺有一亿张订单。希望不同机器能分别承担其中一部分工作，又希望程序仍能用 SQL 查询、用事务保护扣库存与建订单。NewSQL 是描述这类设计目标的一个常见说法，具体产品能力差异很大。分布式 SQL 更直接地描述了系统怎样把 SQL 工作分散到一组节点。看到这些词，先别假设它们完全兼容某个熟悉的数据库。

## 先在纸上分清切分与复制

假设把订单按编号分成两段。1 到 100 叫甲段，101 到 200 叫乙段。为了在一台机器故障后仍有其他副本，又让每段各有三份。先写一笔 35，再写一笔 105。

| 概念 | 直观问题 | 本例 |
| --- | --- | --- |
| 分片或键范围 | 哪部分记录放在一起 | 35 属于甲，105 属于乙 |
| 副本 | 同一部分数据另外保存在哪 | 甲有自己的三份，乙也有三份 |
| 路由 | 一条请求该交给哪部分处理 | 查 105 可以直接找乙 |
| 汇总 | 不同部分的结果怎样变成一个答案 | 算全店总额要合并甲乙两段的结果 |

如果把三份副本都当成三笔新订单求和，钱就被算了三次。复制是为了让相同的逻辑数据有多份表示。它和把不同记录分开存放解决不同问题。

## 用 10 行 Python 模拟一次分段求和

在 `parts.py` 写下并运行 `python parts.py`。代码只模拟数据落点与合并，没实现网络、复制或事务。

```python
parts = {"A": [], "B": []}
for order_id, cents in [(35, 2200), (105, 1200), (141, 800)]:
    label = "A" if order_id <= 100 else "B"
    parts[label].append(cents)
print(parts)
total = 0
for label, values in parts.items():
    subtotal = sum(values)
    print(label, subtotal)
    total += subtotal
print(total)
```

`"A" if 条件 else "B"` 是按条件选一个值。前两行数据依次落到 A、B。`items()` 让循环每次拿到字典的一个键与对应列表。先得 A 2200，再得 B 2000。`+=` 是取旧值加上新数再写回，最后 4200。若改为求平均订单金额，不能取两个小组平均数的简单平均，因为两组的行数不同。正确做法是分别返回总额和行数，再算 4200 除以 3。

## 做一次跨范围修改会遇到什么

假设扣库存要访问甲，生成订单要访问乙。甲暂时同意扣减时，乙却发现订单号重复。如果甲已经单方面把扣减当最终结果，系统就留下半笔交易。分布式事务要协调参与者，保证所有相关改动遵守统一的提交决定。还得处理节点故障、通信变慢以及同时修改的请求。具体的协调、复制和隔离规则取决于产品。

即使整店有一百台机器，若所有人都要改同一本限量商品的库存数字，竞争仍集中在一处。相反，一批互不相干的订单有机会分布到不同范围并行处理。选择方案前要写清读写范围、允许的等待、故障时预期行为和可重试的边界。

<details>
<summary>独立题　客户端没等到提交响应就断开。可以立即再建一张新编号的订单吗？</summary>

客户端只知道没收到结果，第一次提交仍可能成功。为这次业务请求固定一个可复用的唯一编号，先按编号查询结果，按数据库提供的错误类别决定是否重试。新的编号可能绕过唯一约束，让两次都成交。已知的事务冲突和结果未知要分开处理。

</details>

[TiDB 架构与键范围](https://docs.pingcap.com/tidb/stable/tidb-architecture/)　·　[CockroachDB 的事务层](https://www.cockroachlabs.com/docs/stable/architecture/transaction-layer)

## 换个情况，自己判断

订单与商品分布在不同机器上，程序仍能提交一条 JOIN 查询。可以据此推断什么？

- **A**　只要数据库是分布式的，就不再有事务
- **B**　写成一条 SQL 就保证只向一台机器读取数据
- **C**　一条 SQL 仍可能在多个节点执行

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 逻辑上的一张结果表可以由多台机器共同生成。还要看分布方式和执行计划才能评价代价。

**如果你选了 A**　分布式 SQL 的目标之一正是让跨节点操作也能获得相应的事务保证。

**如果你选了 B**　用户看到的语句数与实际参与计算的节点数没有一一对应关系。

</details>

---

**继续动手**　[TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功](../practice/08-tidb/README.md)　·　[独立完成一道变式](../practice/08-tidb/README.md#try-d0301)

**原始资料**　[Microsoft Learn](https://learn.microsoft.com/en-us/dotnet/architecture/cloud-native/relational-vs-nosql-data)　·　[cockroachlabs.com](https://www.cockroachlabs.com/docs/stable/architecture/transaction-layer)

[← Google Cloud Firestore](firestore.md)　·　[专题目录](README.md)　·　[TiDB →](tidb.md)

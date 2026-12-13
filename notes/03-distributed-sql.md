# 03　跨节点写入和事务重试

[← 上一章](02-nosql.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-03)　·　[下一章 →](04-cache.md)

> 下单涉及两个存储节点，客户端只发出一次提交，为什么仍可能需要重试？

<a id="term-01"></a>

## NewSQL 数据库与分布式 SQL（Distributed SQL）

**第一次学**　[NewSQL 与分布式 SQL，为什么两张表能写在同一条查询里，却可能要经过多台机器](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/distributed-sql.md)

**边做边看**　[12.08　TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/08-tidb/README.md#learn-d0301)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/08-tidb/README.md#try-d0301)

NewSQL 常指兼顾关系型事务与横向扩展的一类数据库。分布式 SQL 系统可以把数据分片到多台机器，通过 SQL 和事务层协调跨分片操作。

**例子**　订单头与明细分在不同节点时，应用仍可在同一事务内提交两组更改。底层负责协调提交与故障恢复。

**辨析**　横向扩展主要增加整体容量和并发能力。单笔事务访问的分片越分散，越要关注网络往返与协调成本。

**合上笔记想一想**　为什么增加节点后整体吞吐量可能提高，但单笔跨节点订单未必更快？

原始资料　[Microsoft Learn](https://learn.microsoft.com/en-us/dotnet/architecture/cloud-native/relational-vs-nosql-data) · [cockroachlabs.com](https://www.cockroachlabs.com/docs/stable/architecture/transaction-layer)

<a id="term-02"></a>

## TiDB

**第一次学**　[TiDB 把一条减库存的 SQL 追到 TiDB Server、TiKV 和 PD](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/tidb.md)

**边做边看**　[12.08　TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/08-tidb/README.md#learn-d0302)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/08-tidb/README.md#try-d0302)

TiDB 采用计算与存储分离的架构。TiDB Server 解析并执行 SQL，TiKV 存储事务数据，PD 掌握分布信息并参与调度，TiFlash 可为分析查询提供列式副本。

**例子**　执行订单查询时，SQL 节点先制订计划，再向持有相应数据的存储节点发出请求，最后汇总并返回结果。

**辨析**　若瓶颈是某处存储读写过热，仅增加 SQL 节点通常无法消除热点。应分别观察计算和存储负载。

**合上笔记想一想**　TiDB Server 已经扩容，哪些工作仍由 TiKV 和 PD 负责？

原始资料　[docs.pingcap.com](https://docs.pingcap.com/tidb/stable/tidb-architecture/)

<a id="term-03"></a>

## 乐观事务（Optimistic Transaction）

**第一次学**　[乐观事务，先试算，确认时发现别人改过就重新读](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/optimistic.md)

**边做边看**　[12.08　TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/08-tidb/README.md#learn-d0303)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/08-tidb/README.md#try-d0303)

乐观事务允许先执行读写逻辑，再在提交阶段检查冲突。冲突较少时可以降低等待开销，冲突频繁时则可能浪费已经完成的计算。

**例子**　两个会话在 TiDB 乐观模式下都改同一个库存值。即使各自的更新语句返回成功，仍有会话可能在提交时收到写冲突错误。

**辨析**　只有收到提交成功后才能按成功结果继续流程。高竞争条件下，应评估悲观锁和限次重试的成本。

**合上笔记想一想**　为什么更新语句成功后不能立即通知客户下单成功？

原始资料　[docs.pingcap.com](https://docs.pingcap.com/tidb/stable/optimistic-transaction/)

<a id="term-04"></a>

## CockroachDB

**第一次学**　[CockroachDB 从一次 40001 错误看懂为什么要重做整笔事务](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/cockroachdb.md)

**边做边看**　[12.09　CockroachDB 让第二位借书人重读最后一份库存](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/09-cockroach/README.md#learn-d0304)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/09-cockroach/README.md#try-d0304)

CockroachDB 在分布式键值存储上实现 SQL。使用可串行化隔离时，如果系统无法自行解决冲突，应用可能收到提示重试事务的 `SQLSTATE 40001`。

**例子**　两次预订竞争同一个位置。收到该错误的一方应从新事务开始，重读剩余位置并重新判断能否预订。

**辨析**　只重放最后一条写语句会沿用过时的读结果。发送邮件等外部操作宜放在重试逻辑之外，并防止重复执行。

**合上笔记想一想**　重试预订时，为什么要重新读余量，又不应反复发确认邮件？

原始资料　[cockroachlabs.com · 1](https://www.cockroachlabs.com/docs/stable/architecture/overview) · [cockroachlabs.com · 2](https://www.cockroachlabs.com/docs/stable/transaction-retry-error-reference)

## 串联练习

回到本章开头的问题，先画出或口述你的处理步骤。

<details>
<summary>对照一个具体场景</summary>

设库存仅剩 1，两笔事务同时读到 1 并尝试扣减。假设其中一笔收到可重试的序列化错误，重新执行整笔事务时必须重新读库存。预期第二笔发现库存为 0，停止下单，不会再发出成功通知。

</details>

[← 上一章](02-nosql.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-03)　·　[下一章 →](04-cache.md)

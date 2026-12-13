# 04　宽列存储先画出查询，再确定 Cassandra 的复合主键

[← 上一章](../03-mongo/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-04)　·　[下一章 →](../05-columnar/README.md)

**验收目标**　根据「某用户某天最近两单」确定分区键和聚簇列，认识查询方向带来的约束。

**实测**　Apache Cassandra 5 单节点，CQL 建表写入并验证分区内排序、范围读取和重复主键更新

<details>
<summary>本章文件 · 1 份</summary>

- [schema.cql](schema.cql)

</details>

<a id="learn-d0204"></a><a id="learn-d0205"></a>

**先读懂这一步**　[宽列存储](../../learn/wide-column.md)　·　[Apache Cassandra](../../learn/cassandra.md)

<details>
<summary>先修回顾与原始资料 · 宽列存储 / Apache Cassandra</summary>

**宽列存储（Wide-column Store）**　宽列模型以行键或分区键组织大量相关记录。Bigtable 一类系统还把列按列族组织，稀疏行只需保存实际有值的单元。

[docs.cloud.google.com](https://docs.cloud.google.com/bigtable/docs/overview)　·　[cassandra.apache.org](https://cassandra.apache.org/doc/latest/cassandra/architecture/overview.html)　·　[独立练习](#try-d0204)

**Apache Cassandra**　Cassandra 采用分布式宽列模型，按查询设计表。分区键决定数据的分布，聚簇列控制同一分区内的排序，便于按范围取连续记录。

[cassandra.apache.org · 1](https://cassandra.apache.org/doc/latest/cassandra/developing/data-modeling/intro.html)　·　[cassandra.apache.org · 2](https://cassandra.apache.org/doc/latest/cassandra/architecture/overview.html)　·　[独立练习](#try-d0205)

</details>

准备 [Apache Cassandra 5 二进制发行包](https://cassandra.apache.org/_/download.html)、兼容的 JDK 17 和 cqlsh 支持的 Python。使用全新的单节点练习目录与回环监听。按 [官方安装说明](https://cassandra.apache.org/doc/latest/cassandra/installing/installing.html) 在发行包目录用普通用户执行 `bin/cassandra -f`，另开终端查看 `bin/nodetool status`，等节点为 UN。把 bin 加入当前会话 PATH，然后进入本章目录连接服务。

```sh
cqlsh 127.0.0.1 9042 -f schema.cql
```

**[schema.cql](schema.cql)**

```sql
CREATE KEYSPACE IF NOT EXISTS shop12
WITH replication = {'class':'SimpleStrategy','replication_factor':1};

CREATE TABLE IF NOT EXISTS shop12.orders_by_buyer_day (
  buyer text,
  day date,
  placed timestamp,
  id text,
  cents int,
  PRIMARY KEY ((buyer,day),placed,id)
) WITH CLUSTERING ORDER BY (placed DESC, id ASC);

INSERT INTO shop12.orders_by_buyer_day (buyer,day,placed,id,cents)
  VALUES ('u7','2025-01-10','2025-01-10T08:00:00Z','o1',2200);
INSERT INTO shop12.orders_by_buyer_day (buyer,day,placed,id,cents)
  VALUES ('u7','2025-01-10','2025-01-10T15:00:00Z','o2',1200);
INSERT INTO shop12.orders_by_buyer_day (buyer,day,placed,id,cents)
  VALUES ('u8','2025-01-10','2025-01-10T10:00:00Z','o3',800);

SELECT id,cents FROM shop12.orders_by_buyer_day
WHERE buyer='u7' AND day='2025-01-10' LIMIT 2;

SELECT id,cents FROM shop12.orders_by_buyer_day
WHERE buyer='u7' AND day='2025-01-10'
AND placed >= '2025-01-10T12:00:00Z';
```

## 把一次查询分解为两步

第一步确定数据大致落在哪里。双括号里的 buyer 和 day 一起组成分区键。u7 与 u8 的订单不会因为日期相同就属于一个分区。同一个买家跨天也会换分区。按天分桶能约束分区增长，但热门用户一天内仍可能产生大分区。应结合实际数据量验证。

第二步在选中的分区里定位有序范围。placed 从新到旧，同一时刻按 id 升序，id 也防止同一时间两笔订单互相覆盖。第一条 SELECT 应按 o2、o1 返回，第二条中午后的范围只留下 o2。时间使用 UTC，day 与 placed 的分桶约定必须一致。

重复执行同一主键的 INSERT，普通写入会更新同一行。把 o2 的 cents 改为 1300 后用完全相同的键写一次，再查依然只有两行。若只根据 id 搜索，这张表没有提供直接的分区定位路径。不要把 ALLOW FILTERING 当成新的数据模型。

本地示例采用 SimpleStrategy 和副本数 1，仅用于单节点学习。生产环境应按数据中心使用合适的 NetworkTopologyStrategy、副本数和读写一致性配置。副本数 1 的实验无法展示节点故障下的可用性。

## 改写题

客服必须只按订单号取详情，用户列表又要求保留现在的读取方式。如何支持两条查询并处理部分写入失败？

<details>
<summary>并排建模</summary>

新增 `CREATE TABLE shop12.orders_by_id (id text PRIMARY KEY,buyer text,day date,placed timestamp,cents int);`，由相同订单事实维护两份投影。按 id 读取详情，按买家与日期读取列表。为重复写入保留同一业务主键，使用事件记录、重试和对账修复部分失败。并发更新时还需版本规则，避免旧消息覆盖新值。若时间精度不足，必须保留 id 作为原列表的最后一个聚簇列。

</details>

[按查询建模](https://cassandra.apache.org/doc/latest/cassandra/developing/data-modeling/intro.html) · [CQL 结构定义](https://cassandra.apache.org/doc/latest/cassandra/developing/cql/ddl.html) · [写入与查询](https://cassandra.apache.org/doc/latest/cassandra/developing/cql/dml.html)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0204"></a>

### 宽列存储（Wide-column Store）

把 u7 的订单按天存放，解释同一天的两笔如何定位和排序，跨两天读最近两笔要多做什么。

<details>
<summary>核对做法与结果</summary>

复合分区键决定落在哪个分区，聚簇列决定分区内顺序。跨天先分别取有限候选，再按时间和订单号合并。分区过宽会让单个客户的长期历史难以管理。

[回看讲解](#learn-d0204)

</details>

<a id="try-d0205"></a>

### Apache Cassandra

给 Cassandra 的 u7 在当天 15:00 再写一个不同编号的订单。原来的 o2 会被覆盖吗？

<details>
<summary>核对做法与结果</summary>

完整主键还含 id，相同时间不同编号是两行。按 placed 降序、id 升序预测 LIMIT 2。若希望仅按订单号读取，应设计独立访问路径，避免任意跨分区扫描。

[回看讲解](#learn-d0205)

</details>

---

[← 上一章](../03-mongo/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-04)　·　[下一章 →](../05-columnar/README.md)

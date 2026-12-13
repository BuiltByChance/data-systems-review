# Apache Cassandra 双层括号决定一次订单查询怎样进行

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/04-cassandra/README.md)　·　[独立练习](../practice/04-cassandra/README.md#try-d0205)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[打开终端、进入目录、读命令、停止服务](basics/terminal.md)　·　[表、行、键、查询和聚合](basics/sql.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[进程、日志、端口、磁盘与容器](basics/ops.md)

**需要时回看**　[宽列存储](wide-column.md)

Cassandra 是能把数据分布在多台服务器上的数据库。每台参与保存与处理数据的服务器叫节点，这些节点组成集群。CQL 是和它通信的查询语言，外形很像 SQL。学它最值得先动手的一步，是从一条具体的查询反推表的主键。

需求是「买家 u7 在 2025 年 1 月 10 日最近两笔订单是什么」。你知道用户与日期，还想让最新一笔先出现。先用三笔订单设计，最后再看如果只知道订单号会遇到什么问题。

## 如何运行或先在纸上练习

可以先照下面的表格自己排三笔，再核对输出。要实际执行，在支持的 Linux 环境按 [Cassandra 5 安装文档](https://cassandra.apache.org/doc/latest/cassandra/installing/installing.html) 下载二进制发行包，准备 JDK 17 和当前 cqlsh 支持的 Python。下面只用新的本机单节点练习目录，保持对本机的监听。终端一在解压目录执行 `bin/cassandra -f`，-f 表示在当前窗口运行。第二个终端在同一目录执行 `bin/nodetool status`，等到节点标为 UN，两个字母表示 Up 与 Normal。

在第二个终端运行 `bin/cqlsh 127.0.0.1 9042`。cqlsh 是交互客户端，后两个值是本机地址和服务端口。出现提示符后逐块输入下列 CQL。已有同名练习表时换一个全新键空间名并同步修改各句。想用现成文件一次跑完，可按配套实作使用 `-f schema.cql`，这种方式不要和手动建表混在同一次练习。

## 建表前问三个问题

```sql
CREATE KEYSPACE shop12
WITH replication = {'class':'SimpleStrategy','replication_factor':1};

CREATE TABLE shop12.orders_by_buyer_day (
  buyer text,
  day date,
  placed timestamp,
  id text,
  cents int,
  PRIMARY KEY ((buyer,day),placed,id)
) WITH CLUSTERING ORDER BY (placed DESC, id ASC);
```

`KEYSPACE` 是组织一批表的命名空间，类似先给这一组表起个总名。点号左边 shop12 标明空间，右边是具体表名。第一句用一组键值对说明怎样保留副本。这里副本因子 1 只用于单机演示。真实多节点部署通常按数据中心配置 NetworkTopologyStrategy，并根据可容忍的故障选择副本和读写一致性要求。

`text` 是文字，`date` 只记日期，`timestamp` 表达时间点，`int` 存整数分。读主键的括号时，把它拆成以下三个问题。

1. 哪些行放一起？内层 `(buyer,day)` 是分区键。系统对这个组合计算哈希值，也就是把键按固定算法映射成一个数，再按集群的分布规则找到负责的节点。不同分区可以在同一个节点上。
2. 分区内按什么排？后面的 placed 和 id 叫聚簇列。DESC 是从大到小，ASC 是从小到大。先按时间从新到旧，同一时间再按编号正序。
3. 哪些值完全一样就代表同一行？外层括号包含的 buyer、day、placed、id 四个值。金额不在主键里，可以在同一个位置更新。

## 放三张小票，再按主键走一遍

```sql
INSERT INTO shop12.orders_by_buyer_day (buyer,day,placed,id,cents)
VALUES ('u7','2025-01-10','2025-01-10T08:00:00Z','o1',2200);
INSERT INTO shop12.orders_by_buyer_day (buyer,day,placed,id,cents)
VALUES ('u7','2025-01-10','2025-01-10T15:00:00Z','o2',1200);
INSERT INTO shop12.orders_by_buyer_day (buyer,day,placed,id,cents)
VALUES ('u8','2025-01-10','2025-01-10T10:00:00Z','o3',800);
```

列名与 VALUES 从左到右一一对应。日期与时间之间的 T 是分隔符，Z 表示按 UTC 记录。这里也用 UTC 确定 day，避免一天的分桶和时间点的含义打架。

```sql
SELECT id,cents FROM shop12.orders_by_buyer_day
WHERE buyer='u7' AND day='2025-01-10' LIMIT 2;

SELECT id,cents FROM shop12.orders_by_buyer_day
WHERE buyer='u7' AND day='2025-01-10'
AND placed >= '2025-01-10T12:00:00Z';
```

| 步骤 | 剩下的候选 | 发生了什么 |
| --- | --- | --- |
| 圈定 u7 和 1 月 10 日 | o2、o1 | o3 属于另一个分区 |
| 第一条取前 2 | o2 1200、o1 2200 | 使用已有的排列顺序 |
| 第二条从同一分区加时间下限 | o2 1200 | 早上八点的 o1 不满足 |

现在把 o2 那一整句 INSERT 取出来，只把最后的 1200 改为 1300，再执行一次。用新写入时间写同一完整主键，查询仍然只有两行，o2 的金额变成 1300。若连 placed 也改成 16 点，主键就变了，会有一条新的记录。再查时暂时去掉 LIMIT，避免看不到第三条。

## 什么时候得另建一张表

如果客服只有 o2，现有表无法直接确定分区。让数据库临时在很多分区里找一条很贵，CQL 也会限制需要大量过滤的查询。可以给这项需求设计一张以 id 为主键的详情表，前提是订单号全局唯一。两份数据一起维护时还要处理一边写入失败、消息重发和旧版本覆盖。单机练习只能观察数据布局和查询行为，不能验证多机容错。完成后用 `exit` 离开客户端，在第一窗口停止自己启动的进程。

<details>
<summary>改写练习　只看 u7 上午的订单，用哪个条件？要新增一笔同一时刻的订单又要改哪一列？</summary>

从第二条 SELECT 开始，将 `>=` 改成 `<`，中午整点不属于上午，得到 o1。复制 o1 的写入，保留时间而把编号换成 o4，再查得到同一时间的 o1、o4。若你的业务按当地日历日分组，先把当地时间边界正确换算成 UTC，再决定 day 怎样计算。

</details>

[CQL 建表与主键](https://cassandra.apache.org/doc/latest/cassandra/developing/cql/ddl.html)　·　[写入、查询和过滤规则](https://cassandra.apache.org/doc/latest/cassandra/developing/cql/dml.html)

## 换个情况，自己判断

Cassandra 主键为 ((buyer,day),placed,id)。两张单的买家、日期和时间均相同，id 不同。它们会互相覆盖吗？

- **A**　不会，属于同一分区但完整主键不同
- **B**　不会，因为两个不同的 id 一定被分到不同节点
- **C**　会，只要属于同一分区就只能保留一张单

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** 内层二元组定位分区。placed 和 id 共同区分分区内的行，最后的 id 能区分同一时刻的两单。

**如果你选了 B**　id 是聚簇键的一部分。题中决定分区的 buyer 与 day 完全相同。

**如果你选了 C**　每个分区可以含多行，分区键并非完整行标识。

</details>

---

**继续动手**　[宽列存储先画出查询，再确定 Cassandra 的复合主键](../practice/04-cassandra/README.md)　·　[独立完成一道变式](../practice/04-cassandra/README.md#try-d0205)

**原始资料**　[cassandra.apache.org · 1](https://cassandra.apache.org/doc/latest/cassandra/developing/data-modeling/intro.html)　·　[cassandra.apache.org · 2](https://cassandra.apache.org/doc/latest/cassandra/architecture/overview.html)

[← 宽列存储](wide-column.md)　·　[专题目录](README.md)　·　[列式存储 →](columnar.md)

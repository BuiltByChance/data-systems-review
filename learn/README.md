# 关系型、文档型与分布式数据库 · 从头学

[专题首页](../README.md)　·　[从保存文件开始](basics/README.md)　·　[查语法](basics/symbols.md)　·　[逐步看](walk.md)　·　[按词找练习](../practice/index.md)　·　[闭卷自测](../practice/quiz.md)

先在纸上写两条订单。选择如何保存、如何查、哪些错误必须阻止，再去不同数据库里验证。

## 先完成一件小事　从一张表到一笔交易

[表、行、键、查询和聚合](basics/sql.md) → [数据库](database.md) → [关系型数据库](relational.md) → [结构化查询语言](sql.md) → [事务](transactions.md)

保存、查询、改动再撤销。核对一次失败会不会只留下半笔记录。

## 逐篇学习

第一次读代码，先按 [基础课目录](basics/README.md) 选择要补的写法。每篇开头给出本篇会用到的基础。遇到长程序先跟一组明确输入，看执行到哪一行时结果发生变化。每篇结尾有一道情境题，先选答案，再展开三种说法的理由，最后独立修改配套程序。

| 顺序 | 这篇解决什么问题 | 动手 |
| ---: | --- | --- |
| 01 | [数据库和数据库管理系统有什么区别，关掉程序以后数据去哪了](database.md) | [实作 01](../practice/01-postgres/README.md#learn-d0101) · [自己试](../practice/01-postgres/README.md#try-d0101) |
| 02 | [关系型数据库为什么要分商品表和订单表，一张大表哪里会出错](relational.md) | [实作 01](../practice/01-postgres/README.md#learn-d0102) · [自己试](../practice/01-postgres/README.md#try-d0102) |
| 03 | [SQL 从列出订单开始，一步一步算出没有销量的商品](sql.md) | [实作 01](../practice/01-postgres/README.md#learn-d0103) · [自己试](../practice/01-postgres/README.md#try-d0103) |
| 04 | [PostgreSQL 从连上本机到查出每个渠道卖了多少](postgresql.md) | [实作 01](../practice/01-postgres/README.md#learn-d0105) · [自己试](../practice/01-postgres/README.md#try-d0105) |
| 05 | [事务让扣库存和写订单一起成功，也能一起撤回](transactions.md) | [实作 01](../practice/01-postgres/README.md#learn-d0104) · [自己试](../practice/01-postgres/README.md#try-d0104) |
| 06 | [MySQL 与 InnoDB，做一笔能部分撤回的出库单](mysql-innodb.md) | [实作 02](../practice/02-innodb/README.md#learn-d0106) · [自己试](../practice/02-innodb/README.md#try-d0106) |
| 07 | [MariaDB 把三条销售记录合成两行，再识别重复上报](mariadb.md) | [实作 02](../practice/02-innodb/README.md#learn-d0107) · [自己试](../practice/02-innodb/README.md#try-d0107) |
| 08 | [非关系型数据库，先决定要用什么条件找回一笔订单](nosql.md) | [实作 03](../practice/03-mongo/README.md#learn-d0201) · [自己试](../practice/03-mongo/README.md#try-d0201) |
| 09 | [文档型数据库，一张订单里应该放哪些东西](document-model.md) | [实作 03](../practice/03-mongo/README.md#learn-d0202) · [自己试](../practice/03-mongo/README.md#try-d0202) |
| 10 | [MongoDB 写入两张订单，查最近一张，再给已付款订单算总额](mongodb.md) | [实作 03](../practice/03-mongo/README.md#learn-d0203) · [自己试](../practice/03-mongo/README.md#try-d0203) |
| 11 | [宽列存储，先找到买家当天的分区，再读最近两条](wide-column.md) | [实作 04](../practice/04-cassandra/README.md#learn-d0204) · [自己试](../practice/04-cassandra/README.md#try-d0204) |
| 12 | [Apache Cassandra 双层括号决定一次订单查询怎样进行](cassandra.md) | [实作 04](../practice/04-cassandra/README.md#learn-d0205) · [自己试](../practice/04-cassandra/README.md#try-d0205) |
| 13 | [列式存储，统计金额时能不能跳过几十万段商品描述](columnar.md) | [实作 05](../practice/05-columnar/README.md#learn-d0206) · [自己试](../practice/05-columnar/README.md#try-d0206) |
| 14 | [托管数据库与云原生数据库，谁负责让一笔订单第二天还能查到](managed-db.md) | [实作 06](../practice/06-dynamodb/README.md#learn-d0207) · [自己试](../practice/06-dynamodb/README.md#try-d0207) |
| 15 | [Amazon DynamoDB 从搭配两个键，到一页页取完某天订单](dynamodb.md) | [实作 06](../practice/06-dynamodb/README.md#learn-d0208) · [自己试](../practice/06-dynamodb/README.md#try-d0208) |
| 16 | [Firestore 读取一个文档，再用它的版本保护最后一件库存](firestore.md) | [实作 07](../practice/07-firestore/README.md#learn-d0209) · [自己试](../practice/07-firestore/README.md#try-d0209) |
| 17 | [NewSQL 与分布式 SQL，为什么两张表能写在同一条查询里，却可能要经过多台机器](distributed-sql.md) | [实作 08](../practice/08-tidb/README.md#learn-d0301) · [自己试](../practice/08-tidb/README.md#try-d0301) |
| 18 | [TiDB 把一条减库存的 SQL 追到 TiDB Server、TiKV 和 PD](tidb.md) | [实作 08](../practice/08-tidb/README.md#learn-d0302) · [自己试](../practice/08-tidb/README.md#try-d0302) |
| 19 | [乐观事务，先试算，确认时发现别人改过就重新读](optimistic.md) | [实作 08](../practice/08-tidb/README.md#learn-d0303) · [自己试](../practice/08-tidb/README.md#try-d0303) |
| 20 | [CockroachDB 从一次 40001 错误看懂为什么要重做整笔事务](cockroachdb.md) | [实作 09](../practice/09-cockroach/README.md#learn-d0304) · [自己试](../practice/09-cockroach/README.md#try-d0304) |

---

[专题首页](../README.md)　·　[从保存文件开始](basics/README.md)　·　[查语法](basics/symbols.md)　·　[逐步看](walk.md)　·　[按词找练习](../practice/index.md)　·　[闭卷自测](../practice/quiz.md)

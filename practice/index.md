# 关系型、文档型与分布式数据库 · 技术与任务对照

[回到专题首页](../README.md)　·　[闭卷自测](quiz.md)

按技术名搜索，点左栏进入对应操作。右栏直达规范、官方手册、维护方文档或原始论文。

[改错挑战 · 没有网站订单的书去哪儿了](challenge/README.md)

## [01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同](01-postgres/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [数据库（Database）与数据库管理系统（DBMS）](01-postgres/README.md#learn-d0101) | [做题](01-postgres/README.md#try-d0101) | [AWS](https://aws.amazon.com/what-is/database/)　·　[postgresql.org](https://www.postgresql.org/docs/current/tutorial-concepts.html) |
| [关系型数据库（Relational Database）](01-postgres/README.md#learn-d0102) | [做题](01-postgres/README.md#try-d0102) | [postgresql.org · 1](https://www.postgresql.org/docs/current/ddl-constraints.html)　·　[postgresql.org · 2](https://www.postgresql.org/docs/current/tutorial-join.html) |
| [结构化查询语言（SQL）](01-postgres/README.md#learn-d0103) | [做题](01-postgres/README.md#try-d0103) | [postgresql.org · 1](https://www.postgresql.org/docs/current/tutorial-agg.html)　·　[postgresql.org · 2](https://www.postgresql.org/docs/current/tutorial-join.html) |
| [PostgreSQL](01-postgres/README.md#learn-d0105) | [做题](01-postgres/README.md#try-d0105) | [postgresql.org](https://www.postgresql.org/docs/current/datatype-json.html) |
| [事务（Transaction）](01-postgres/README.md#learn-d0104) | [做题](01-postgres/README.md#try-d0104) | [postgresql.org · 1](https://www.postgresql.org/docs/current/tutorial-transactions.html)　·　[postgresql.org · 2](https://www.postgresql.org/docs/current/sql-update.html) |

## [02　MySQL 与 MariaDB 先对照事务，再对照写入方言](02-innodb/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [MySQL 与 InnoDB](02-innodb/README.md#learn-d0106) | [做题](02-innodb/README.md#try-d0106) | [docs.oracle.com](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-autocommit-commit-rollback.html) |
| [MariaDB](02-innodb/README.md#learn-d0107) | [做题](02-innodb/README.md#try-d0107) | [mariadb.com](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/inserting-loading-data/insert-on-duplicate-key-update) |

## [03　MongoDB 把订单明细嵌入文档，验证付款状态只转移一次](03-mongo/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [非关系型数据库（NoSQL）](03-mongo/README.md#learn-d0201) | [做题](03-mongo/README.md#try-d0201) | [AWS](https://aws.amazon.com/nosql/)　·　[mongodb.com](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/) |
| [文档型数据库（Document Database）](03-mongo/README.md#learn-d0202) | [做题](03-mongo/README.md#try-d0202) | [mongodb.com](https://www.mongodb.com/docs/manual/data-modeling/embedding/) |
| [MongoDB](03-mongo/README.md#learn-d0203) | [做题](03-mongo/README.md#try-d0203) | [mongodb.com](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/) |

## [04　宽列存储先画出查询，再确定 Cassandra 的复合主键](04-cassandra/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [宽列存储（Wide-column Store）](04-cassandra/README.md#learn-d0204) | [做题](04-cassandra/README.md#try-d0204) | [docs.cloud.google.com](https://docs.cloud.google.com/bigtable/docs/overview)　·　[cassandra.apache.org](https://cassandra.apache.org/doc/latest/cassandra/architecture/overview.html) |
| [Apache Cassandra](04-cassandra/README.md#learn-d0205) | [做题](04-cassandra/README.md#try-d0205) | [cassandra.apache.org · 1](https://cassandra.apache.org/doc/latest/cassandra/developing/data-modeling/intro.html)　·　[cassandra.apache.org · 2](https://cassandra.apache.org/doc/latest/cassandra/architecture/overview.html) |

## [05　用 DuckDB 读 Parquet，区分列式文件和宽列表](05-columnar/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [列式存储（Columnar Storage）](05-columnar/README.md#learn-d0206) | [做题](05-columnar/README.md#try-d0206) | [AWS 文档](https://docs.aws.amazon.com/redshift/latest/dg/c_columnar_storage_disk_mem_mgmnt.html) |

## [06　DynamoDB 用复合键取某人某日的订单，逐页读完](06-dynamodb/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [云原生与托管数据库（Cloud-native / Managed Database）](06-dynamodb/README.md#learn-d0207) | [做题](06-dynamodb/README.md#try-d0207) | [AWS 文档 · 1](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Introduction.html)　·　[AWS 文档 · 2](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html) |
| [Amazon DynamoDB](06-dynamodb/README.md#learn-d0208) | [做题](06-dynamodb/README.md#try-d0208) | [AWS 文档 · 1](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.KeyConditionExpressions.html)　·　[AWS 文档 · 2](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.CoreComponents.html) |

## [07　Firestore 在一次原子提交中拦住旧版本写入](07-firestore/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [Google Cloud Firestore](07-firestore/README.md#learn-d0209) | [做题](07-firestore/README.md#try-d0209) | [firebase.google.com](https://firebase.google.com/docs/firestore/data-model) |

## [08　TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功](08-tidb/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [NewSQL 数据库与分布式 SQL（Distributed SQL）](08-tidb/README.md#learn-d0301) | [做题](08-tidb/README.md#try-d0301) | [Microsoft Learn](https://learn.microsoft.com/en-us/dotnet/architecture/cloud-native/relational-vs-nosql-data)　·　[cockroachlabs.com](https://www.cockroachlabs.com/docs/stable/architecture/transaction-layer) |
| [TiDB](08-tidb/README.md#learn-d0302) | [做题](08-tidb/README.md#try-d0302) | [docs.pingcap.com](https://docs.pingcap.com/tidb/stable/tidb-architecture/) |
| [乐观事务（Optimistic Transaction）](08-tidb/README.md#learn-d0303) | [做题](08-tidb/README.md#try-d0303) | [docs.pingcap.com](https://docs.pingcap.com/tidb/stable/optimistic-transaction/) |

## [09　CockroachDB 让第二位借书人重读最后一份库存](09-cockroach/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [CockroachDB](09-cockroach/README.md#learn-d0304) | [做题](09-cockroach/README.md#try-d0304) | [cockroachlabs.com · 1](https://www.cockroachlabs.com/docs/stable/architecture/overview)　·　[cockroachlabs.com · 2](https://www.cockroachlabs.com/docs/stable/transaction-retry-error-reference) |

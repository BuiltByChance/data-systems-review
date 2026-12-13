# 数据库、消息与数据处理 · 速查与实战对照

[本仓库](README.md)　·　[复习自测](quiz.md)　·　[18 个实战专题](https://github.com/BuiltByChance/web-protocols-review/blob/main/WORKSHOPS.md)

点击词条查定义，点击中栏进入完整示例，右栏直接练习。

## [01　用表和事务保证订单正确](notes/01-sql.md)

| 词条 | 实战章节 | 验收 |
| --- | --- | --- |
| [数据库（Database）与数据库管理系统（DBMS）](notes/01-sql.md#term-01) | [12.01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#learn-d0101) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#try-d0101) |
| [关系型数据库（Relational Database）](notes/01-sql.md#term-02) | [12.01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#learn-d0102) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#try-d0102) |
| [结构化查询语言（SQL）](notes/01-sql.md#term-03) | [12.01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#learn-d0103) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#try-d0103) |
| [事务（Transaction）](notes/01-sql.md#term-04) | [12.01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#learn-d0104) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#try-d0104) |
| [PostgreSQL](notes/01-sql.md#term-05) | [12.01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#learn-d0105) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#try-d0105) |
| [MySQL 与 InnoDB](notes/01-sql.md#term-06) | [12.02　MySQL 与 MariaDB 先对照事务，再对照写入方言](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/02-innodb/README.md#learn-d0106) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/02-innodb/README.md#try-d0106) |
| [MariaDB](notes/01-sql.md#term-07) | [12.02　MySQL 与 MariaDB 先对照事务，再对照写入方言](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/02-innodb/README.md#learn-d0107) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/02-innodb/README.md#try-d0107) |

## [02　从访问方式设计非关系数据](notes/02-nosql.md)

| 词条 | 实战章节 | 验收 |
| --- | --- | --- |
| [非关系型数据库（NoSQL）](notes/02-nosql.md#term-01) | [12.03　MongoDB 把订单明细嵌入文档，验证付款状态只转移一次](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/03-mongo/README.md#learn-d0201) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/03-mongo/README.md#try-d0201) |
| [文档型数据库（Document Database）](notes/02-nosql.md#term-02) | [12.03　MongoDB 把订单明细嵌入文档，验证付款状态只转移一次](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/03-mongo/README.md#learn-d0202) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/03-mongo/README.md#try-d0202) |
| [MongoDB](notes/02-nosql.md#term-03) | [12.03　MongoDB 把订单明细嵌入文档，验证付款状态只转移一次](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/03-mongo/README.md#learn-d0203) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/03-mongo/README.md#try-d0203) |
| [宽列存储（Wide-column Store）](notes/02-nosql.md#term-04) | [12.04　宽列存储先画出查询，再确定 Cassandra 的复合主键](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/04-cassandra/README.md#learn-d0204) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/04-cassandra/README.md#try-d0204) |
| [Apache Cassandra](notes/02-nosql.md#term-05) | [12.04　宽列存储先画出查询，再确定 Cassandra 的复合主键](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/04-cassandra/README.md#learn-d0205) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/04-cassandra/README.md#try-d0205) |
| [列式存储（Columnar Storage）](notes/02-nosql.md#term-06) | [12.05　用 DuckDB 读 Parquet，区分列式文件和宽列表](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/05-columnar/README.md#learn-d0206) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/05-columnar/README.md#try-d0206) |
| [云原生与托管数据库（Cloud-native / Managed Database）](notes/02-nosql.md#term-07) | [12.06　DynamoDB 用复合键取某人某日的订单，逐页读完](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/06-dynamodb/README.md#learn-d0207) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/06-dynamodb/README.md#try-d0207) |
| [Amazon DynamoDB](notes/02-nosql.md#term-08) | [12.06　DynamoDB 用复合键取某人某日的订单，逐页读完](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/06-dynamodb/README.md#learn-d0208) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/06-dynamodb/README.md#try-d0208) |
| [Google Cloud Firestore](notes/02-nosql.md#term-09) | [12.07　Firestore 在一次原子提交中拦住旧版本写入](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/07-firestore/README.md#learn-d0209) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/07-firestore/README.md#try-d0209) |

## [03　跨节点写入和事务重试](notes/03-distributed-sql.md)

| 词条 | 实战章节 | 验收 |
| --- | --- | --- |
| [NewSQL 数据库与分布式 SQL（Distributed SQL）](notes/03-distributed-sql.md#term-01) | [12.08　TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/08-tidb/README.md#learn-d0301) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/08-tidb/README.md#try-d0301) |
| [TiDB](notes/03-distributed-sql.md#term-02) | [12.08　TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/08-tidb/README.md#learn-d0302) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/08-tidb/README.md#try-d0302) |
| [乐观事务（Optimistic Transaction）](notes/03-distributed-sql.md#term-03) | [12.08　TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/08-tidb/README.md#learn-d0303) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/08-tidb/README.md#try-d0303) |
| [CockroachDB](notes/03-distributed-sql.md#term-04) | [12.09　CockroachDB 让第二位借书人重读最后一份库存](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/09-cockroach/README.md#learn-d0304) | [独立练习](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/09-cockroach/README.md#try-d0304) |

## [04　让缓存承担可重建的工作](notes/04-cache.md)

| 词条 | 实战章节 | 验收 |
| --- | --- | --- |
| [键值型存储（Key-value Store）](notes/04-cache.md#term-01) | [13.01　在 Redis 与 Memcached 复现一次旧价格回填](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#learn-d0401) | [独立练习](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#try-d0401) |
| [缓存（Caching）](notes/04-cache.md#term-02) | [13.01　在 Redis 与 Memcached 复现一次旧价格回填](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#learn-d0402) | [独立练习](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#try-d0402) |
| [旁路缓存（Cache-Aside）](notes/04-cache.md#term-03) | [13.01　在 Redis 与 Memcached 复现一次旧价格回填](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#learn-d0403) | [独立练习](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#try-d0403) |
| [Redis](notes/04-cache.md#term-04) | [13.01　在 Redis 与 Memcached 复现一次旧价格回填](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#learn-d0404) | [独立练习](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#try-d0404) |
| [Memcached](notes/04-cache.md#term-05) | [13.01　在 Redis 与 Memcached 复现一次旧价格回填](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#learn-d0405) | [独立练习](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#try-d0405) |

## [05　分清任务分发、事件留存和顺序](notes/05-messaging.md)

| 词条 | 实战章节 | 验收 |
| --- | --- | --- |
| [消息队列（Message Queue）](notes/05-messaging.md#term-01) | [14.01　RabbitMQ 在记账之后、确认之前断开](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/01-rabbitmq/README.md#learn-d0501) | [独立练习](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/01-rabbitmq/README.md#try-d0501) |
| [事件流（Event Streaming）](notes/05-messaging.md#term-02) | [14.02　Kafka 按订单键分区，提交到哪里就从哪里接着读](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/02-kafka/README.md#learn-d0502) | [独立练习](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/02-kafka/README.md#try-d0502) |
| [RabbitMQ](notes/05-messaging.md#term-03) | [14.01　RabbitMQ 在记账之后、确认之前断开](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/01-rabbitmq/README.md#learn-d0503) | [独立练习](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/01-rabbitmq/README.md#try-d0503) |
| [Apache Kafka](notes/05-messaging.md#term-04) | [14.02　Kafka 按订单键分区，提交到哪里就从哪里接着读](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/02-kafka/README.md#learn-d0504) | [独立练习](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/02-kafka/README.md#try-d0504) |
| [Apache ActiveMQ（Classic）](notes/05-messaging.md#term-05) | [14.03　ActiveMQ Classic 让同一条 JMS 消息经历回滚与确认](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/03-activemq/README.md#learn-d0505) | [独立练习](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/03-activemq/README.md#try-d0505) |
| [Apache RocketMQ](notes/05-messaging.md#term-06) | [14.04　RocketMQ 让记账组只收到 Paid 标签](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/04-rocketmq/README.md#learn-d0506) | [独立练习](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/04-rocketmq/README.md#try-d0506) |

## [06　把全文检索与精确筛选分开](notes/06-search.md)

| 词条 | 实战章节 | 验收 |
| --- | --- | --- |
| [搜索引擎（Search Engine）](notes/06-search.md#term-01) | [13.02　从三条标题手算一次倒排索引](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/02-index/README.md#learn-d0601) | [独立练习](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/02-index/README.md#try-d0601) |
| [Elasticsearch](notes/06-search.md#term-02) | [13.03　Elasticsearch 把搜索框和筛选条件拆开](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/03-elastic/README.md#learn-d0602) | [独立练习](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/03-elastic/README.md#try-d0602) |
| [Apache Solr](notes/06-search.md#term-03) | [13.04　Solr 给搜索结果增加书架分类数](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/04-solr/README.md#learn-d0603) | [独立练习](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/04-solr/README.md#try-d0603) |
| [OpenSearch](notes/06-search.md#term-04) | [13.05　OpenSearch 给已有标题增加精确匹配，并演练回滚](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/05-opensearch/README.md#learn-d0604) | [独立练习](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/05-opensearch/README.md#try-d0604) |

## [07　从大文件到按键查询](notes/07-distributed-storage.md)

| 词条 | 实战章节 | 验收 |
| --- | --- | --- |
| [Google 文件系统（GFS，Google File System）](notes/07-distributed-storage.md#term-01) | [15.01　读日志文件和查某个人的历史，各需要什么索引](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/01-models/README.md#learn-d0701) | [独立练习](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/01-models/README.md#try-d0701) |
| [MapReduce](notes/07-distributed-storage.md#term-02) | [15.02　Hadoop 用 HDFS 存日志，让 MapReduce 按用户汇总](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/02-hadoop/README.md#learn-d0702) | [独立练习](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/02-hadoop/README.md#try-d0702) |
| [Google Bigtable](notes/07-distributed-storage.md#term-03) | [15.01　读日志文件和查某个人的历史，各需要什么索引](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/01-models/README.md#learn-d0703) | [独立练习](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/01-models/README.md#try-d0703) |
| [Apache Hadoop](notes/07-distributed-storage.md#term-04) | [15.02　Hadoop 用 HDFS 存日志，让 MapReduce 按用户汇总](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/02-hadoop/README.md#learn-d0704) | [独立练习](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/02-hadoop/README.md#try-d0704) |
| [Apache HBase](notes/07-distributed-storage.md#term-05) | [15.03　HBase 用行键查连续两天，用版本查修正前的数值](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/03-hbase/README.md#learn-d0705) | [独立练习](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/03-hbase/README.md#try-d0705) |

## [08　从批量计算到模型训练](notes/08-compute.md)

| 词条 | 实战章节 | 验收 |
| --- | --- | --- |
| [Apache Spark](notes/08-compute.md#term-01) | [15.04　Spark 用两份分区计算用户特征并复用中间结果](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/04-spark/README.md#learn-d0801) | [独立练习](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/04-spark/README.md#try-d0801) |
| [弹性分布式数据集（RDD）](notes/08-compute.md#term-02) | [15.04　Spark 用两份分区计算用户特征并复用中间结果](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/04-spark/README.md#learn-d0802) | [独立练习](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/04-spark/README.md#try-d0802) |
| [张量（Tensor）](notes/08-compute.md#term-03) | [15.05　TensorFlow 从三个用户的特征学回已知公式](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/05-tensorflow/README.md#learn-d0803) | [独立练习](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/05-tensorflow/README.md#try-d0803) |
| [TensorFlow](notes/08-compute.md#term-04) | [15.05　TensorFlow 从三个用户的特征学回已知公式](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/05-tensorflow/README.md#learn-d0804) | [独立练习](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/05-tensorflow/README.md#try-d0804) |

# 02　从访问方式设计非关系数据

[← 上一章](01-sql.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-02)　·　[下一章 →](03-distributed-sql.md)

> 读取一张完整订单、按客户查最近订单、汇总全站金额，三种请求会选同一个键吗？

<a id="term-01"></a>

## 非关系型数据库（NoSQL）

**第一次学**　[非关系型数据库，先决定要用什么条件找回一笔订单](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/nosql.md)

**边做边看**　[12.03　MongoDB 把订单明细嵌入文档，验证付款状态只转移一次](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/03-mongo/README.md#learn-d0201)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/03-mongo/README.md#try-d0201)

NoSQL 泛指采用键值、文档、宽列或图等模型的数据库。选型时先列出常用读写方式，再看数据如何定位、如何更新、哪些操作需要共同提交。

**例子**　订单详情按编号整份读取时可以使用文档，短期页面片段可按键缓存，设备读数可按设备和时间组织进宽列表。

**辨析**　“NoSQL”只给出粗分类。产品能否跨记录做事务、采用什么一致性级别、能按哪些字段查，都要分开核对。

**合上笔记想一想**　只知道数据库属于 NoSQL，能否判断它一定没有事务？

原始资料　[AWS](https://aws.amazon.com/nosql/) · [mongodb.com](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/)

<a id="term-02"></a>

## 文档型数据库（Document Database）

**第一次学**　[文档型数据库，一张订单里应该放哪些东西](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/document-model.md)

**边做边看**　[12.03　MongoDB 把订单明细嵌入文档，验证付款状态只转移一次](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/03-mongo/README.md#learn-d0202)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/03-mongo/README.md#try-d0202)

文档用命名字段组织一条记录，并允许嵌套对象和数组。经常一起读写、数量有上限的信息适合放在同一文档中。

**例子**　订单可以内嵌下单时的地址快照。用户后续编辑个人地址，也不会直接改动已经发出的订单。

**辨析**　被许多对象共享且频繁更新的资料，若复制到每份文档，纠错需要修改多处。可改存引用，并明确历史快照是否应跟着变。

**合上笔记想一想**　为什么下单地址适合内嵌，实时会员等级却常需要另查？

原始资料　[mongodb.com](https://www.mongodb.com/docs/manual/data-modeling/embedding/)

<a id="term-03"></a>

## MongoDB

**第一次学**　[MongoDB 写入两张订单，查最近一张，再给已付款订单算总额](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/mongodb.md)

**边做边看**　[12.03　MongoDB 把订单明细嵌入文档，验证付款状态只转移一次](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/03-mongo/README.md#learn-d0203)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/03-mongo/README.md#try-d0203)

MongoDB 将 BSON 文档组织在集合中。单次写入对单份文档具有原子性，更新条件也可以用来约束并发修改。

**例子**　库存仅剩 1 时，两个请求都执行 `updateOne({_id: 7, stock: {$gte: 1}}, {$inc: {stock: -1}})`。没有其他写入时，一个请求命中，另一个匹配零条。

**辨析**　若另有一份订单文档要同时写入，单文档原子性无法自动覆盖这两份文档，需要事务或调整数据边界。

**合上笔记想一想**　两个请求都想买最后一件，为什么把库存条件写进更新比先读后改更可靠？

原始资料　[mongodb.com](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/)

<a id="term-04"></a>

## 宽列存储（Wide-column Store）

**第一次学**　[宽列存储，先找到买家当天的分区，再读最近两条](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/wide-column.md)

**边做边看**　[12.04　宽列存储先画出查询，再确定 Cassandra 的复合主键](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/04-cassandra/README.md#learn-d0204)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/04-cassandra/README.md#try-d0204)

宽列模型以行键或分区键组织大量相关记录。Bigtable 一类系统还把列按列族组织，稀疏行只需保存实际有值的单元。

**例子**　监测站每天上报温度，部分站点才有湿度传感器。以站点和日期定位一行，允许湿度单元缺失。

**辨析**　“宽列”说明如何组织和访问数据。要判断能否高效扫描全表少数列，还需看产品的物理存储与执行方式。

**合上笔记想一想**　没有湿度值的站点为什么可以和其他站点共用一张稀疏宽列表？

原始资料　[docs.cloud.google.com](https://docs.cloud.google.com/bigtable/docs/overview) · [cassandra.apache.org](https://cassandra.apache.org/doc/latest/cassandra/architecture/overview.html)

<a id="term-05"></a>

## Apache Cassandra

**第一次学**　[Apache Cassandra 双层括号决定一次订单查询怎样进行](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/cassandra.md)

**边做边看**　[12.04　宽列存储先画出查询，再确定 Cassandra 的复合主键](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/04-cassandra/README.md#learn-d0205)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/04-cassandra/README.md#try-d0205)

Cassandra 采用分布式宽列模型，按查询设计表。分区键决定数据的分布，聚簇列控制同一分区内的排序，便于按范围取连续记录。

**例子**　用 `PRIMARY KEY ((device, day), ts, seq)` 存传感器记录。给定设备和日期就能按时间段查询，序号区分同一时刻的多次采样。

**辨析**　只按设备分区可能让长寿命设备积累超大分区。加入日期能限制增长，但查询整月时就要读取多天的分区。

**合上笔记想一想**　在分区键中加入日期，对查一天和查整月分别有什么影响？

原始资料　[cassandra.apache.org · 1](https://cassandra.apache.org/doc/latest/cassandra/developing/data-modeling/intro.html) · [cassandra.apache.org · 2](https://cassandra.apache.org/doc/latest/cassandra/architecture/overview.html)

<a id="term-06"></a>

## 列式存储（Columnar Storage）

**第一次学**　[列式存储，统计金额时能不能跳过几十万段商品描述](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/columnar.md)

**边做边看**　[12.05　用 DuckDB 读 Parquet，区分列式文件和宽列表](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/05-columnar/README.md#learn-d0206)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/05-columnar/README.md#try-d0206)

分析型列式存储把同一列的多个值放在一起。聚合只涉及少数列时，执行器能跳过大量无关字段，减少从磁盘读取的数据。

**例子**　在有 30 个字段的订单表上执行 `SELECT SUM(amount) FROM orders`，按列组织的数据通常只需读取金额列及必要的元数据。

**辨析**　查询要还原整行并频繁点查时，少读列带来的优势会缩小。Cassandra 的宽列模型和这里的物理布局是两个不同维度。

**合上笔记想一想**　同一份数据，为什么查总金额和导出全部字段的收益不同？

原始资料　[AWS 文档](https://docs.aws.amazon.com/redshift/latest/dg/c_columnar_storage_disk_mem_mgmnt.html)

<a id="term-07"></a>

## 云原生与托管数据库（Cloud-native / Managed Database）

**第一次学**　[托管数据库与云原生数据库，谁负责让一笔订单第二天还能查到](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/managed-db.md)

**边做边看**　[12.06　DynamoDB 用复合键取某人某日的订单，逐页读完](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/06-dynamodb/README.md#learn-d0207)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/06-dynamodb/README.md#try-d0207)

云原生描述系统怎样利用云基础设施扩缩和容错，托管描述服务商承担哪些运维职责。两者可以同时成立，也可独立讨论。

**例子**　使用托管的 DynamoDB 时，服务商管理底层服务器并复制数据，开发者仍要决定按什么键分布访问以及如何查询。

**辨析**　服务能扩容也可能遇到热点。若绝大多数写入都集中在同一个键上，应先检查流量分布和分区设计。

**合上笔记想一想**　数据库已由云厂商托管，为什么团队还要检查最热的几个键？

原始资料　[AWS 文档 · 1](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Introduction.html) · [AWS 文档 · 2](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html)

<a id="term-08"></a>

## Amazon DynamoDB

**第一次学**　[Amazon DynamoDB 从搭配两个键，到一页页取完某天订单](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/dynamodb.md)

**边做边看**　[12.06　DynamoDB 用复合键取某人某日的订单，逐页读完](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/06-dynamodb/README.md#learn-d0208)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/06-dynamodb/README.md#try-d0208)

DynamoDB 支持简单主键或由分区键和排序键组成的复合主键。对复合主键表发起 `Query` 时，要指定分区键的等值条件，还可限制排序键范围。

**例子**　令分区键为客户编号，排序键为固定格式的日期和订单号。指定客户 A，再用 `begins_with` 匹配日期前缀，就能取该客户当日订单。

**辨析**　若要只按订单日期查所有客户，原来的键顺序无法直接满足该查询。可结合访问量评估额外索引。

**合上笔记想一想**　只有日期、没有客户编号，能直接用当前表的 `Query` 获取当天所有订单吗？

原始资料　[AWS 文档 · 1](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.KeyConditionExpressions.html) · [AWS 文档 · 2](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.CoreComponents.html)

<a id="term-09"></a>

## Google Cloud Firestore

**第一次学**　[Firestore 读取一个文档，再用它的版本保护最后一件库存](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/firestore.md)

**边做边看**　[12.07　Firestore 在一次原子提交中拦住旧版本写入](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/07-firestore/README.md#learn-d0209)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/07-firestore/README.md#try-d0209)

Firestore 用集合组织文档，文档可包含字段和子集合。子集合中的每条记录有独立路径，适合持续增长的消息等内容。

**例子**　在 `rooms/A/messages/m1` 存一条消息。通过常规文档删除操作移除 `rooms/A` 后，仍可能直接按路径读取这条消息。

**辨析**　删除父文档不会级联删除子集合。清理房间时要单独安排消息的删除，并检查子集合是否清空。

**合上笔记想一想**　怎样解释房间已经删除，消息却依然存在？

原始资料　[firebase.google.com](https://firebase.google.com/docs/firestore/data-model)

## 串联练习

回到本章开头的问题，先画出或口述你的处理步骤。

<details>
<summary>对照一个具体场景</summary>

画出客户 A 的两张订单和客户 B 的一张订单。把客户编号作为分区键、时间加订单号作为排序键，查 A 的两笔只涉及一个分区键值。改成查全站当日订单后，需要跨客户汇总，适合另外准备查询结构。

</details>

[← 上一章](01-sql.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-02)　·　[下一章 →](03-distributed-sql.md)

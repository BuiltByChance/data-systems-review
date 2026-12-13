# 关系型、文档型与分布式数据库 · 自测

[回到专题首页](../README.md)　·　[按词找练习](index.md)

先回答，再展开核对。能解释原理后，回到对应小节，改动一个输入或条件，预测并检查结果。

[改错挑战 · 没有网站订单的书去哪儿了](challenge/README.md)

<a id="quiz-01"></a>

## [01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同](01-postgres/README.md)

**1**　同一台机器上两处同名的表为什么能有不同内容？

<details>
<summary>展开核对</summary>

**[数据库（Database）与数据库管理系统（DBMS）](01-postgres/README.md#learn-d0101)**　数据库是一组有组织的数据。数据库管理系统是提供读写、并发控制与恢复等能力的软件，一个实例可以管理多个数据库。

同一个 PostgreSQL 实例中，开发库和测试库各有一张 `orders` 表。连接开发库插入一行，独立的测试库看不到这行。

遇到“写入成功却查不到”，先核对连接的实例、库和模式，再查事务是否提交。

[用具体任务验证](01-postgres/README.md#try-d0101)

</details>

**2**　外键能同时阻止孤立明细和重复行号吗？

<details>
<summary>展开核对</summary>

**[关系型数据库（Relational Database）](01-postgres/README.md#learn-d0102)**　关系模型用表表达同一类事实。主键区分记录，外键约束表间的引用，查询时可通过连接把相关记录组合起来。

把 `items.order_id` 声明为非空外键，指向 `orders.id`。如果 99 号订单不存在，直接写入其明细会违反约束。

列名相同不会自动建立外键。若要限制同一订单内的行号重复，还要为订单号与行号加组合唯一约束。

[用具体任务验证](01-postgres/README.md#try-d0102)

</details>

**3**　为什么这条查询不能直接把 `COUNT(*) >= 2` 放进 `WHERE`？

<details>
<summary>展开核对</summary>

**[结构化查询语言（SQL）](01-postgres/README.md#learn-d0103)**　SQL 用声明式语句定义、查询和修改数据。聚合查询先用 `WHERE` 筛原始行，再按 `GROUP BY` 分组，最后用 `HAVING` 筛组。

要找下过至少两次已支付订单的客户，可以写 `SELECT uid FROM orders WHERE paid = TRUE GROUP BY uid HAVING COUNT(*) >= 2`。

若先连接多条明细再数行，同一订单可能被计数多次。此时可改数不同订单编号。

[用具体任务验证](01-postgres/README.md#try-d0103)

</details>

**4**　审计要求逐字还原输入 JSON，为什么只保存 `jsonb` 有风险？

<details>
<summary>展开核对</summary>

**[PostgreSQL](01-postgres/README.md#learn-d0105)**　PostgreSQL 在关系表中支持结构化列和 JSON 类型。`jsonb` 保存解析后的结构，既能按路径读取字段，也能为合适的查询建立索引。

商品编号放在主键列，变化较多的附加属性放入 `attrs`。条件 `attrs @> '{"color":"red"}'::jsonb` 可筛出包含该键值的商品。

需要保留原始空格、键顺序或重复键时，先评估 `json` 或原文存储。`jsonb` 会把重复键合并，只保留最后一个值。

[用具体任务验证](01-postgres/README.md#try-d0105)

</details>

**5**　第二次更新没有报错却没有扣到库存，第一件会自动恢复吗？

<details>
<summary>展开核对</summary>

**[事务（Transaction）](01-postgres/README.md#learn-d0104)**　事务把相关操作划定为一次提交或回滚的工作单元。原子性保证这些更改共同生效或全部放弃，隔离级别决定并发事务之间能看到哪些变化。

在同一事务中扣两件商品的库存。如果第二件库存不足，应用识别到更新行数为零后执行 `ROLLBACK`，第一件的扣减也会撤销。

更新零行通常是合法结果。业务失败条件需要应用显式检查，不能指望数据库自动推断。

[用具体任务验证](01-postgres/README.md#try-d0104)

</details>

<a id="quiz-02"></a>

## [02　MySQL 与 MariaDB 先对照事务，再对照写入方言](02-innodb/README.md)

**6**　为什么一段连续执行的应用代码可能产生两次提交？

<details>
<summary>展开核对</summary>

**[MySQL 与 InnoDB](02-innodb/README.md#learn-d0106)**　MySQL 的 InnoDB 引擎支持事务。新连接默认开启自动提交，未显式开启事务时，每条成功的语句各自提交。

同一连接先写订单再写明细。若订单已自动提交，第二条语句失败后再回滚，首条订单仍然存在。

要让两次写入一起生效，在同一连接用 `START TRANSACTION` 开始，检查结果后执行 `COMMIT` 或 `ROLLBACK`。

[用具体任务验证](02-innodb/README.md#try-d0106)

</details>

**7**　为什么表里只有一行也可能重复计数？

<details>
<summary>展开核对</summary>

**[MariaDB](02-innodb/README.md#learn-d0107)**　MariaDB 是源自 MySQL 的关系型数据库。它支持在插入触发主键或唯一键冲突时改为更新已存在的行，这种写法常用于维护汇总表。

若 `sku` 唯一，使用 `INSERT INTO hits(sku,n) VALUES ('A',1) ON DUPLICATE KEY UPDATE n=n+1` 两次，原本空表只会有一行，计数为 2。

行的唯一性无法使加一操作幂等。网络超时后重发同一事件可能多计一次，需要单独判断事件是否处理过。

[用具体任务验证](02-innodb/README.md#try-d0107)

</details>

<a id="quiz-03"></a>

## [03　MongoDB 把订单明细嵌入文档，验证付款状态只转移一次](03-mongo/README.md)

**8**　只知道数据库属于 NoSQL，能否判断它一定没有事务？

<details>
<summary>展开核对</summary>

**[非关系型数据库（NoSQL）](03-mongo/README.md#learn-d0201)**　NoSQL 泛指采用键值、文档、宽列或图等模型的数据库。选型时先列出常用读写方式，再看数据如何定位、如何更新、哪些操作需要共同提交。

订单详情按编号整份读取时可以使用文档，短期页面片段可按键缓存，设备读数可按设备和时间组织进宽列表。

“NoSQL”只给出粗分类。产品能否跨记录做事务、采用什么一致性级别、能按哪些字段查，都要分开核对。

[用具体任务验证](03-mongo/README.md#try-d0201)

</details>

**9**　为什么下单地址适合内嵌，实时会员等级却常需要另查？

<details>
<summary>展开核对</summary>

**[文档型数据库（Document Database）](03-mongo/README.md#learn-d0202)**　文档用命名字段组织一条记录，并允许嵌套对象和数组。经常一起读写、数量有上限的信息适合放在同一文档中。

订单可以内嵌下单时的地址快照。用户后续编辑个人地址，也不会直接改动已经发出的订单。

被许多对象共享且频繁更新的资料，若复制到每份文档，纠错需要修改多处。可改存引用，并明确历史快照是否应跟着变。

[用具体任务验证](03-mongo/README.md#try-d0202)

</details>

**10**　两个请求都想买最后一件，为什么把库存条件写进更新比先读后改更可靠？

<details>
<summary>展开核对</summary>

**[MongoDB](03-mongo/README.md#learn-d0203)**　MongoDB 将 BSON 文档组织在集合中。单次写入对单份文档具有原子性，更新条件也可以用来约束并发修改。

库存仅剩 1 时，两个请求都执行 `updateOne({_id: 7, stock: {$gte: 1}}, {$inc: {stock: -1}})`。没有其他写入时，一个请求命中，另一个匹配零条。

若另有一份订单文档要同时写入，单文档原子性无法自动覆盖这两份文档，需要事务或调整数据边界。

[用具体任务验证](03-mongo/README.md#try-d0203)

</details>

<a id="quiz-04"></a>

## [04　宽列存储先画出查询，再确定 Cassandra 的复合主键](04-cassandra/README.md)

**11**　没有湿度值的站点为什么可以和其他站点共用一张稀疏宽列表？

<details>
<summary>展开核对</summary>

**[宽列存储（Wide-column Store）](04-cassandra/README.md#learn-d0204)**　宽列模型以行键或分区键组织大量相关记录。Bigtable 一类系统还把列按列族组织，稀疏行只需保存实际有值的单元。

监测站每天上报温度，部分站点才有湿度传感器。以站点和日期定位一行，允许湿度单元缺失。

“宽列”说明如何组织和访问数据。要判断能否高效扫描全表少数列，还需看产品的物理存储与执行方式。

[用具体任务验证](04-cassandra/README.md#try-d0204)

</details>

**12**　在分区键中加入日期，对查一天和查整月分别有什么影响？

<details>
<summary>展开核对</summary>

**[Apache Cassandra](04-cassandra/README.md#learn-d0205)**　Cassandra 采用分布式宽列模型，按查询设计表。分区键决定数据的分布，聚簇列控制同一分区内的排序，便于按范围取连续记录。

用 `PRIMARY KEY ((device, day), ts, seq)` 存传感器记录。给定设备和日期就能按时间段查询，序号区分同一时刻的多次采样。

只按设备分区可能让长寿命设备积累超大分区。加入日期能限制增长，但查询整月时就要读取多天的分区。

[用具体任务验证](04-cassandra/README.md#try-d0205)

</details>

<a id="quiz-05"></a>

## [05　用 DuckDB 读 Parquet，区分列式文件和宽列表](05-columnar/README.md)

**13**　同一份数据，为什么查总金额和导出全部字段的收益不同？

<details>
<summary>展开核对</summary>

**[列式存储（Columnar Storage）](05-columnar/README.md#learn-d0206)**　分析型列式存储把同一列的多个值放在一起。聚合只涉及少数列时，执行器能跳过大量无关字段，减少从磁盘读取的数据。

在有 30 个字段的订单表上执行 `SELECT SUM(amount) FROM orders`，按列组织的数据通常只需读取金额列及必要的元数据。

查询要还原整行并频繁点查时，少读列带来的优势会缩小。Cassandra 的宽列模型和这里的物理布局是两个不同维度。

[用具体任务验证](05-columnar/README.md#try-d0206)

</details>

<a id="quiz-06"></a>

## [06　DynamoDB 用复合键取某人某日的订单，逐页读完](06-dynamodb/README.md)

**14**　数据库已由云厂商托管，为什么团队还要检查最热的几个键？

<details>
<summary>展开核对</summary>

**[云原生与托管数据库（Cloud-native / Managed Database）](06-dynamodb/README.md#learn-d0207)**　云原生描述系统怎样利用云基础设施扩缩和容错，托管描述服务商承担哪些运维职责。两者可以同时成立，也可独立讨论。

使用托管的 DynamoDB 时，服务商管理底层服务器并复制数据，开发者仍要决定按什么键分布访问以及如何查询。

服务能扩容也可能遇到热点。若绝大多数写入都集中在同一个键上，应先检查流量分布和分区设计。

[用具体任务验证](06-dynamodb/README.md#try-d0207)

</details>

**15**　只有日期、没有客户编号，能直接用当前表的 `Query` 获取当天所有订单吗？

<details>
<summary>展开核对</summary>

**[Amazon DynamoDB](06-dynamodb/README.md#learn-d0208)**　DynamoDB 支持简单主键或由分区键和排序键组成的复合主键。对复合主键表发起 `Query` 时，要指定分区键的等值条件，还可限制排序键范围。

令分区键为客户编号，排序键为固定格式的日期和订单号。指定客户 A，再用 `begins_with` 匹配日期前缀，就能取该客户当日订单。

若要只按订单日期查所有客户，原来的键顺序无法直接满足该查询。可结合访问量评估额外索引。

[用具体任务验证](06-dynamodb/README.md#try-d0208)

</details>

<a id="quiz-07"></a>

## [07　Firestore 在一次原子提交中拦住旧版本写入](07-firestore/README.md)

**16**　怎样解释房间已经删除，消息却依然存在？

<details>
<summary>展开核对</summary>

**[Google Cloud Firestore](07-firestore/README.md#learn-d0209)**　Firestore 用集合组织文档，文档可包含字段和子集合。子集合中的每条记录有独立路径，适合持续增长的消息等内容。

在 `rooms/A/messages/m1` 存一条消息。通过常规文档删除操作移除 `rooms/A` 后，仍可能直接按路径读取这条消息。

删除父文档不会级联删除子集合。清理房间时要单独安排消息的删除，并检查子集合是否清空。

[用具体任务验证](07-firestore/README.md#try-d0209)

</details>

<a id="quiz-08"></a>

## [08　TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功](08-tidb/README.md)

**17**　为什么增加节点后整体吞吐量可能提高，但单笔跨节点订单未必更快？

<details>
<summary>展开核对</summary>

**[NewSQL 数据库与分布式 SQL（Distributed SQL）](08-tidb/README.md#learn-d0301)**　NewSQL 常指兼顾关系型事务与横向扩展的一类数据库。分布式 SQL 系统可以把数据分片到多台机器，通过 SQL 和事务层协调跨分片操作。

订单头与明细分在不同节点时，应用仍可在同一事务内提交两组更改。底层负责协调提交与故障恢复。

横向扩展主要增加整体容量和并发能力。单笔事务访问的分片越分散，越要关注网络往返与协调成本。

[用具体任务验证](08-tidb/README.md#try-d0301)

</details>

**18**　TiDB Server 已经扩容，哪些工作仍由 TiKV 和 PD 负责？

<details>
<summary>展开核对</summary>

**[TiDB](08-tidb/README.md#learn-d0302)**　TiDB 采用计算与存储分离的架构。TiDB Server 解析并执行 SQL，TiKV 存储事务数据，PD 掌握分布信息并参与调度，TiFlash 可为分析查询提供列式副本。

执行订单查询时，SQL 节点先制订计划，再向持有相应数据的存储节点发出请求，最后汇总并返回结果。

若瓶颈是某处存储读写过热，仅增加 SQL 节点通常无法消除热点。应分别观察计算和存储负载。

[用具体任务验证](08-tidb/README.md#try-d0302)

</details>

**19**　为什么更新语句成功后不能立即通知客户下单成功？

<details>
<summary>展开核对</summary>

**[乐观事务（Optimistic Transaction）](08-tidb/README.md#learn-d0303)**　乐观事务允许先执行读写逻辑，再在提交阶段检查冲突。冲突较少时可以降低等待开销，冲突频繁时则可能浪费已经完成的计算。

两个会话在 TiDB 乐观模式下都改同一个库存值。即使各自的更新语句返回成功，仍有会话可能在提交时收到写冲突错误。

只有收到提交成功后才能按成功结果继续流程。高竞争条件下，应评估悲观锁和限次重试的成本。

[用具体任务验证](08-tidb/README.md#try-d0303)

</details>

<a id="quiz-09"></a>

## [09　CockroachDB 让第二位借书人重读最后一份库存](09-cockroach/README.md)

**20**　重试预订时，为什么要重新读余量，又不应反复发确认邮件？

<details>
<summary>展开核对</summary>

**[CockroachDB](09-cockroach/README.md#learn-d0304)**　CockroachDB 在分布式键值存储上实现 SQL。使用可串行化隔离时，如果系统无法自行解决冲突，应用可能收到提示重试事务的 `SQLSTATE 40001`。

两次预订竞争同一个位置。收到该错误的一方应从新事务开始，重读剩余位置并重新判断能否预订。

只重放最后一条写语句会沿用过时的读结果。发送邮件等外部操作宜放在重试逻辑之外，并防止重复执行。

[用具体任务验证](09-cockroach/README.md#try-d0304)

</details>

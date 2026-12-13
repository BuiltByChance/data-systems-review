# 关系型、文档型与分布式数据库实战笔记

先在纸上写两条订单。选择如何保存、如何查、哪些错误必须阻止，再去不同数据库里验证。

**第一次学**　[从保存文件、运行命令开始](learn/basics/README.md)　·　[看懂术语和符号](learn/basics/symbols.md)　·　[逐步看](learn/walk.md)　·　[第 1 篇　数据库和数据库管理系统有什么区别，关掉程序以后数据去哪了](learn/database.md)　·　[全部 20 篇讲解](learn/README.md)

**短路线**　[从一张表到一笔交易](learn/README.md)　保存、查询、改动再撤销。核对一次失败会不会只留下半笔记录。

以库存和订单为主线。先用关系库保证一笔交易正确，再把读取问题分别交给文档、宽列、列式文件与托管数据模型。最后用两套分布式 SQL 产品复现并发冲突。每章可独立运行，无需同时安装九套环境。

- 初学 SQL 从 01 和 02 开始。准备本地空库和对应命令行，练习建表、查询和回滚。
- 经常遇到「要不要换数据库」时，从 03 到 07。先写一条具体查询，再确定文档边界、键或文件布局。06、07 使用官方本地实现，无需云账户。
- 处理跨请求并发时，将 02、07、08、09 并排运行，记录冲突在哪一步暴露。涉及 Python 的实验建议每章单独建虚拟环境。启动数据库前确认端口空闲，只在隔离本机使用练习配置。

[下载源码与笔记 ZIP](https://github.com/BuiltByChance/data-systems-review/archive/refs/heads/main.zip)　·　[首次运行指南](https://github.com/BuiltByChance/web-protocols-review/blob/main/GETTING_STARTED.md)　·　[按词查找](practice/index.md)　·　[闭卷自测](practice/quiz.md)　·　[离线阅读](https://github.com/BuiltByChance/data-systems-review/raw/refs/heads/main/workshop.html)　·　[18 个专题总目录](https://github.com/BuiltByChance/web-protocols-review/blob/main/WORKSHOPS.md)

**9 章 · 20 个条目 · 20 道分项练习与对应解法 · 1 道改错挑战 · 1 项综合验收**

## 按技术从头看

先看讲解中的例子，做篇末情境题，对照三种说法的理由。再合上答案自己改一个条件，到配套实作对照源码。

**01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同**

[数据库](learn/database.md)　·　[关系型数据库](learn/relational.md)　·　[结构化查询语言](learn/sql.md)　·　[PostgreSQL](learn/postgresql.md)　·　[事务](learn/transactions.md)

**02　MySQL 与 MariaDB 先对照事务，再对照写入方言**

[MySQL 与 InnoDB](learn/mysql-innodb.md)　·　[MariaDB](learn/mariadb.md)

**03　MongoDB 把订单明细嵌入文档，验证付款状态只转移一次**

[非关系型数据库](learn/nosql.md)　·　[文档型数据库](learn/document-model.md)　·　[MongoDB](learn/mongodb.md)

**04　宽列存储先画出查询，再确定 Cassandra 的复合主键**

[宽列存储](learn/wide-column.md)　·　[Apache Cassandra](learn/cassandra.md)

**05　用 DuckDB 读 Parquet，区分列式文件和宽列表**

[列式存储](learn/columnar.md)

**06　DynamoDB 用复合键取某人某日的订单，逐页读完**

[云原生与托管数据库](learn/managed-db.md)　·　[Amazon DynamoDB](learn/dynamodb.md)

**07　Firestore 在一次原子提交中拦住旧版本写入**

[Google Cloud Firestore](learn/firestore.md)

**08　TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功**

[NewSQL 数据库与分布式 SQL](learn/distributed-sql.md)　·　[TiDB](learn/tidb.md)　·　[乐观事务](learn/optimistic.md)

**09　CockroachDB 让第二位借书人重读最后一份库存**

[CockroachDB](learn/cockroachdb.md)

## 第一次动手

从仓库下载 ZIP 并解压。准备 PostgreSQL 与 psql，进入 [practice/01-postgres](practice/01-postgres/README.md)。

准备空白练习库。将连接参数换成自己的本机配置，用本章命令执行 orders.sql。

**通过条件**　商品 C 仍出现在结果中，最终 A 库存为 3，对应 3 笔销售。

## 改错挑战

**[没有网站订单的书去哪儿了](practice/challenge/README.md)**　写一条能保留零销量商品的渠道收入报表，对比手算、测试和数据库结果。

在 `practice/challenge` 中先运行检查，观察失败再改代码。初始版本故意保留问题。Python 3.13 与 SQLite。已验证初始实现触发失败，参考实现通过同一套 5 项检查。

## 用一组订单验证约束、查询、事务重试和数据建模

各章以对应的章节文件夹为工作目录。先预测结果，再运行示例。完成章末的改写任务后，用下方综合练习检验自己能否脱离原代码。

| 章节 | 完成时能验证什么 | 验证范围 |
| --- | --- | --- |
| [01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同](practice/01-postgres/README.md) | 能建两张约束清晰的表，写保留零销量的聚合查询，使用事务完成带条件的扣减。 | 实测 |
| [02　MySQL 与 MariaDB 先对照事务，再对照写入方言](practice/02-innodb/README.md) | 扣 2 件、撤销后续 1 件、拒绝超过余量的操作，学会看影响行数并识别两种更新语法。 | 实测 |
| [03　MongoDB 把订单明细嵌入文档，验证付款状态只转移一次](practice/03-mongo/README.md) | 按读取方式划分文档边界，写出条件更新和按明细汇总的四阶段管道。 | 实测 |
| [04　宽列存储先画出查询，再确定 Cassandra 的复合主键](practice/04-cassandra/README.md) | 根据「某用户某天最近两单」确定分区键和聚簇列，认识查询方向带来的约束。 | 实测 |
| [05　用 DuckDB 读 Parquet，区分列式文件和宽列表](practice/05-columnar/README.md) | 用查询计划解释分析型扫描可以省去哪些数据，区分按列组织与按分区键查询。 | 实测 |
| [06　DynamoDB 用复合键取某人某日的订单，逐页读完](practice/06-dynamodb/README.md) | 从两条读取需求设计分区键和排序键，防止重复单覆盖，正确消费分页游标。 | 部分实测 |
| [07　Firestore 在一次原子提交中拦住旧版本写入](practice/07-firestore/README.md) | 会构造文档路径、读取 updateTime，并验证一组有前置条件的提交是否部分生效。 | 部分实测 |
| [08　TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功](practice/08-tidb/README.md) | 能启动三个组件，指定乐观事务，按时间线复现写冲突，并判断从哪一步开始重试。 | 实测 |
| [09　CockroachDB 让第二位借书人重读最后一份库存](practice/09-cockroach/README.md) | 能用 PostgreSQL 协议连接 CockroachDB，在应用层正确包裹重试边界，分清事务冲突与业务售罄。 | 实测 |

## 独立验收

新建一个「限量借阅」小项目，给书 A 两本、书 B 零本。提交三个不同请求竞争 A，再用第一个请求号重试一次。交一份建模图、一条查询语句和一份测试输出。

1. 写侧需保证库存非负，只有两笔成功。相同请求号重发得到同一结果，不多扣库存。列出冲突、业务失败、提交结果未知三种情况各自怎么处理。
2. 读侧给出含书 B 的销量表、某用户最近两单的读取方案和一项按渠道汇总的指标。分别说明约束、分区或列投影起的作用。
3. 保持数据不变，换一种技术实现其中一项。验收时对齐的是相同的业务结果。报告哪些由数据库强制，哪些由应用负责，哪些仍依赖真实分布式环境复测。

## 怎样核对

每章开头注明实际验证的环境和边界。章内可展开概念回顾和原始资料。示例使用练习数据，真实系统还需根据版本、权限、容量与部署环境核对。

**离线复习**　解压后打开 `workshop.html`，点「入门 → 动手改代码」试运行简单的网页。可以在代码旁查语法、选择情境题答案并查看理由、在本机记录进度。首次装依赖和查阅外部资料可能需要网络。

## 接着练

[13　缓存与全文检索](https://github.com/BuiltByChance/cache-search-practice)　·　[14　消息队列与事件流](https://github.com/BuiltByChance/messaging-streams-practice)

[跨专题总目录](https://github.com/BuiltByChance/web-protocols-review/blob/main/WORKSHOPS.md)　·　[双窗口综合项目](https://github.com/BuiltByChance/web-protocols-review/blob/main/practice/project/README.md)

## 补充速查 · 数据库、消息与数据处理

这里保留跨专题的 44 条知识速查。每个词条都能跳转到配套的完整练习。

[词条索引](index.md)　·　[概念自测](quiz.md)　·　[离线速查](https://github.com/BuiltByChance/data-systems-review/raw/refs/heads/main/review.html)　·　[小实验 · 价格快照、缓存与消息重放](lab/README.md)

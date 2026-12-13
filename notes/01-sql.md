# 01　用表和事务保证订单正确

[目录](../README.md)　·　[本章自测](../quiz.md#test-01)　·　[下一章 →](02-nosql.md)

> 一笔订单有两件商品。怎样避免订单孤立、明细重复和库存只减一半？

<a id="term-01"></a>

## 数据库（Database）与数据库管理系统（DBMS）

**第一次学**　[数据库和数据库管理系统有什么区别，关掉程序以后数据去哪了](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/database.md)

**边做边看**　[12.01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#learn-d0101)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#try-d0101)

数据库是一组有组织的数据。数据库管理系统是提供读写、并发控制与恢复等能力的软件，一个实例可以管理多个数据库。

**例子**　同一个 PostgreSQL 实例中，开发库和测试库各有一张 `orders` 表。连接开发库插入一行，独立的测试库看不到这行。

**辨析**　遇到“写入成功却查不到”，先核对连接的实例、库和模式，再查事务是否提交。

**合上笔记想一想**　同一台机器上两处同名的表为什么能有不同内容？

原始资料　[AWS](https://aws.amazon.com/what-is/database/) · [postgresql.org](https://www.postgresql.org/docs/current/tutorial-concepts.html)

<a id="term-02"></a>

## 关系型数据库（Relational Database）

**第一次学**　[关系型数据库为什么要分商品表和订单表，一张大表哪里会出错](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/relational.md)

**边做边看**　[12.01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#learn-d0102)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#try-d0102)

关系模型用表表达同一类事实。主键区分记录，外键约束表间的引用，查询时可通过连接把相关记录组合起来。

**例子**　把 `items.order_id` 声明为非空外键，指向 `orders.id`。如果 99 号订单不存在，直接写入其明细会违反约束。

**辨析**　列名相同不会自动建立外键。若要限制同一订单内的行号重复，还要为订单号与行号加组合唯一约束。

**合上笔记想一想**　外键能同时阻止孤立明细和重复行号吗？

原始资料　[postgresql.org · 1](https://www.postgresql.org/docs/current/ddl-constraints.html) · [postgresql.org · 2](https://www.postgresql.org/docs/current/tutorial-join.html)

<a id="term-03"></a>

## 结构化查询语言（SQL）

**第一次学**　[SQL 从列出订单开始，一步一步算出没有销量的商品](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/sql.md)

**边做边看**　[12.01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#learn-d0103)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#try-d0103)

SQL 用声明式语句定义、查询和修改数据。聚合查询先用 `WHERE` 筛原始行，再按 `GROUP BY` 分组，最后用 `HAVING` 筛组。

**例子**　要找下过至少两次已支付订单的客户，可以写 `SELECT uid FROM orders WHERE paid = TRUE GROUP BY uid HAVING COUNT(*) >= 2`。

**辨析**　若先连接多条明细再数行，同一订单可能被计数多次。此时可改数不同订单编号。

**合上笔记想一想**　为什么这条查询不能直接把 `COUNT(*) >= 2` 放进 `WHERE`？

原始资料　[postgresql.org · 1](https://www.postgresql.org/docs/current/tutorial-agg.html) · [postgresql.org · 2](https://www.postgresql.org/docs/current/tutorial-join.html)

<a id="term-04"></a>

## 事务（Transaction）

**第一次学**　[事务让扣库存和写订单一起成功，也能一起撤回](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/transactions.md)

**边做边看**　[12.01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#learn-d0104)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#try-d0104)

事务把相关操作划定为一次提交或回滚的工作单元。原子性保证这些更改共同生效或全部放弃，隔离级别决定并发事务之间能看到哪些变化。

**例子**　在同一事务中扣两件商品的库存。如果第二件库存不足，应用识别到更新行数为零后执行 `ROLLBACK`，第一件的扣减也会撤销。

**辨析**　更新零行通常是合法结果。业务失败条件需要应用显式检查，不能指望数据库自动推断。

**合上笔记想一想**　第二次更新没有报错却没有扣到库存，第一件会自动恢复吗？

原始资料　[postgresql.org · 1](https://www.postgresql.org/docs/current/tutorial-transactions.html) · [postgresql.org · 2](https://www.postgresql.org/docs/current/sql-update.html)

<a id="term-05"></a>

## PostgreSQL

**第一次学**　[PostgreSQL 从连上本机到查出每个渠道卖了多少](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/postgresql.md)

**边做边看**　[12.01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#learn-d0105)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/01-postgres/README.md#try-d0105)

PostgreSQL 在关系表中支持结构化列和 JSON 类型。`jsonb` 保存解析后的结构，既能按路径读取字段，也能为合适的查询建立索引。

**例子**　商品编号放在主键列，变化较多的附加属性放入 `attrs`。条件 `attrs @> '{"color":"red"}'::jsonb` 可筛出包含该键值的商品。

**辨析**　需要保留原始空格、键顺序或重复键时，先评估 `json` 或原文存储。`jsonb` 会把重复键合并，只保留最后一个值。

**合上笔记想一想**　审计要求逐字还原输入 JSON，为什么只保存 `jsonb` 有风险？

原始资料　[postgresql.org](https://www.postgresql.org/docs/current/datatype-json.html)

<a id="term-06"></a>

## MySQL 与 InnoDB

**第一次学**　[MySQL 与 InnoDB，做一笔能部分撤回的出库单](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/mysql-innodb.md)

**边做边看**　[12.02　MySQL 与 MariaDB 先对照事务，再对照写入方言](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/02-innodb/README.md#learn-d0106)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/02-innodb/README.md#try-d0106)

MySQL 的 InnoDB 引擎支持事务。新连接默认开启自动提交，未显式开启事务时，每条成功的语句各自提交。

**例子**　同一连接先写订单再写明细。若订单已自动提交，第二条语句失败后再回滚，首条订单仍然存在。

**辨析**　要让两次写入一起生效，在同一连接用 `START TRANSACTION` 开始，检查结果后执行 `COMMIT` 或 `ROLLBACK`。

**合上笔记想一想**　为什么一段连续执行的应用代码可能产生两次提交？

原始资料　[docs.oracle.com](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-autocommit-commit-rollback.html)

<a id="term-07"></a>

## MariaDB

**第一次学**　[MariaDB 把三条销售记录合成两行，再识别重复上报](https://github.com/BuiltByChance/data-systems-review/blob/main/learn/mariadb.md)

**边做边看**　[12.02　MySQL 与 MariaDB 先对照事务，再对照写入方言](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/02-innodb/README.md#learn-d0107)　·　[独立练习与参考解法](https://github.com/BuiltByChance/data-systems-review/blob/main/practice/02-innodb/README.md#try-d0107)

MariaDB 是源自 MySQL 的关系型数据库。它支持在插入触发主键或唯一键冲突时改为更新已存在的行，这种写法常用于维护汇总表。

**例子**　若 `sku` 唯一，使用 `INSERT INTO hits(sku,n) VALUES ('A',1) ON DUPLICATE KEY UPDATE n=n+1` 两次，原本空表只会有一行，计数为 2。

**辨析**　行的唯一性无法使加一操作幂等。网络超时后重发同一事件可能多计一次，需要单独判断事件是否处理过。

**合上笔记想一想**　为什么表里只有一行也可能重复计数？

原始资料　[mariadb.com](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/inserting-loading-data/insert-on-duplicate-key-update)

## 串联练习

回到本章开头的问题，先画出或口述你的处理步骤。

<details>
<summary>对照一个具体场景</summary>

给订单表放入编号 7 和 8，只给 7 插入两条明细。按订单号做左连接后分组，分别比较 `COUNT(*)` 和 `COUNT(item.id)`。前者得到 2 和 1，后者得到 2 和 0，因为 8 对应的补空行没有明细编号。

</details>

[目录](../README.md)　·　[本章自测](../quiz.md#test-01)　·　[下一章 →](02-nosql.md)

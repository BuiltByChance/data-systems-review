# 01　PostgreSQL 建一份账，解释销量、收入与库存为什么不同

[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-01)　·　[下一章 →](../02-innodb/README.md)

**验收目标**　能建两张约束清晰的表，写保留零销量的聚合查询，使用事务完成带条件的扣减。

**实测**　PostgreSQL 18、psql。核对外键、无销量商品、JSONB 渠道筛选、回滚和提交后的库存

<details>
<summary>本章文件 · 1 份</summary>

- [orders.sql](orders.sql)

</details>

<a id="learn-d0101"></a><a id="learn-d0102"></a><a id="learn-d0103"></a>

**先读懂这一步**　[数据库](../../learn/database.md)　·　[关系型数据库](../../learn/relational.md)　·　[结构化查询语言](../../learn/sql.md)

<details>
<summary>先修回顾与原始资料 · 数据库 / 关系型数据库 / 结构化查询语言</summary>

**数据库（Database）与数据库管理系统（DBMS）**　数据库是一组有组织的数据。数据库管理系统是提供读写、并发控制与恢复等能力的软件，一个实例可以管理多个数据库。

[AWS](https://aws.amazon.com/what-is/database/)　·　[postgresql.org](https://www.postgresql.org/docs/current/tutorial-concepts.html)　·　[独立练习](#try-d0101)

**关系型数据库（Relational Database）**　关系模型用表表达同一类事实。主键区分记录，外键约束表间的引用，查询时可通过连接把相关记录组合起来。

[postgresql.org · 1](https://www.postgresql.org/docs/current/ddl-constraints.html)　·　[postgresql.org · 2](https://www.postgresql.org/docs/current/tutorial-join.html)　·　[独立练习](#try-d0102)

**结构化查询语言（SQL）**　SQL 用声明式语句定义、查询和修改数据。聚合查询先用 `WHERE` 筛原始行，再按 `GROUP BY` 分组，最后用 `HAVING` 筛组。

[postgresql.org · 1](https://www.postgresql.org/docs/current/tutorial-agg.html)　·　[postgresql.org · 2](https://www.postgresql.org/docs/current/tutorial-join.html)　·　[独立练习](#try-d0103)

</details>

准备本机 PostgreSQL 与可创建临时表的空白练习数据库。进入本章运行下列命令，用自己的本机连接参数替换用户名、数据库和端口。临时表只在本次会话可见。脚本结束后想分段试验，可以重新打开交互式 psql，分块粘贴 SQL。

```sh
psql -X -h 127.0.0.1 -p 5432 -U learner -d practice -v ON_ERROR_STOP=1 -f orders.sql
```

商品表一行对应一个 SKU，存的是**当前**单价和本次操作前的库存快照。sale 是单品订单，一行一单，保存成交时的数量和单价。已列出的三笔历史交易不应再从当前快照扣一次。主键防止同一订单号重复，外键要求商品存在，NOT NULL 与 CHECK 共同约束范围。本章以分为单位，避免把二进制浮点误差引入金额计算。

**[orders.sql](orders.sql)**

```sql
CREATE TEMP TABLE product(
  sku text PRIMARY KEY,
  unit_cents integer NOT NULL CHECK(unit_cents>=0),
  stock integer NOT NULL CHECK(stock>=0)
);
CREATE TEMP TABLE sale(
  id integer PRIMARY KEY,
  sku text NOT NULL REFERENCES product(sku),
  qty integer NOT NULL CHECK(qty>0),
  unit_cents integer NOT NULL CHECK(unit_cents>=0),
  meta jsonb NOT NULL DEFAULT '{}'::jsonb
);
INSERT INTO product VALUES ('A',1200,5),('B',800,4),('C',300,2);
INSERT INTO sale VALUES
  (101,'A',2,1100,'{"channel":"web"}'),
  (102,'A',1,1200,'{"channel":"store"}'),
  (103,'B',1,800,'{"channel":"web"}');

SELECT p.sku,count(s.id) AS orders,
       coalesce(sum(s.qty),0) AS units,
       coalesce(sum(s.qty::bigint*s.unit_cents),0) AS revenue_cents
FROM product p LEFT JOIN sale s ON p.sku=s.sku
GROUP BY p.sku ORDER BY p.sku;

SELECT p.sku,count(s.id) AS web_orders
FROM product p LEFT JOIN sale s
 ON p.sku=s.sku AND s.meta->>'channel'='web'
GROUP BY p.sku ORDER BY p.sku;

BEGIN;
UPDATE product SET stock=stock-2 WHERE sku='A' AND stock>=2 RETURNING stock;
INSERT INTO sale VALUES (104,'A',2,1200,'{"channel":"web"}');
SELECT stock FROM product WHERE sku='A';
ROLLBACK;
SELECT stock FROM product WHERE sku='A';

BEGIN;
WITH changed AS (
  UPDATE product SET stock=stock-2
  WHERE sku='A' AND stock>=2
  RETURNING sku,unit_cents
)
INSERT INTO sale(id,sku,qty,unit_cents)
 SELECT 104,sku,2,unit_cents FROM changed
RETURNING id,sku,qty;
COMMIT;

CREATE INDEX sale_sku_idx ON sale(sku);
ANALYZE sale;
EXPLAIN (ANALYZE, BUFFERS) SELECT id FROM sale WHERE sku='A';
SELECT stock,(SELECT count(*) FROM sale WHERE sku='A') AS total
FROM product WHERE sku='A';
```

## 先手算第一张结果

| SKU | 订单数 | 售出件数 | 收入（分） |
| --- | ---: | ---: | ---: |
| A | 2 | 3 | 3400 |
| B | 1 | 1 | 800 |
| C | 0 | 0 | 0 |

A 的两件按 1100 成交，一件按 1200 成交。若拿现价 1200 乘 3，会把历史收入算成 3600。LEFT JOIN 从商品全集出发。C 对应的右侧列为空，因此 count(s.id) 为 0，count(*) 却会数到保留下来的商品行。sum 对无匹配情况产生空值，coalesce 把报表中这个特定含义转成零。

## 可选信息、过滤位置和查询计划

<a id="learn-d0105"></a>

**先读懂这一步**　[PostgreSQL](../../learn/postgresql.md)

<details>
<summary>先修回顾与原始资料 · PostgreSQL</summary>

**PostgreSQL**　PostgreSQL 在关系表中支持结构化列和 JSON 类型。`jsonb` 保存解析后的结构，既能按路径读取字段，也能为合适的查询建立索引。

[postgresql.org](https://www.postgresql.org/docs/current/datatype-json.html)　·　[独立练习](#try-d0105)

</details>

meta 为 jsonb，提取 channel 时使用 `->>` 获得文本。第二次查询把 channel 条件放到 ON 中，让无匹配订单的商品也能留下。预期 A、B、C 的网站订单数为 1、1、0。把同样条件挪到 WHERE 再执行，观察 C 为什么被过滤。经常用于金额校验、关联或唯一约束的字段仍应有明确的类型与约束。

最后对 sku 建索引并分析统计信息。EXPLAIN ANALYZE 会实际执行语句。本例只用它分析 SELECT。读计划时先看实际行数与估算差异，再看扫描方式和缓冲区。四条订单即使建了索引也可能顺序扫描，不能据此判断索引损坏。

## 两次扣减只有一次持久生效

<a id="learn-d0104"></a>

**先读懂这一步**　[事务](../../learn/transactions.md)

<details>
<summary>先修回顾与原始资料 · 事务</summary>

**事务（Transaction）**　事务把相关操作划定为一次提交或回滚的工作单元。原子性保证这些更改共同生效或全部放弃，隔离级别决定并发事务之间能看到哪些变化。

[postgresql.org · 1](https://www.postgresql.org/docs/current/tutorial-transactions.html)　·　[postgresql.org · 2](https://www.postgresql.org/docs/current/sql-update.html)　·　[独立练习](#try-d0104)

</details>

第一次事务中 A 从 5 减为 3，ROLLBACK 后变回 5，订单 104 也消失。第二次使用带 RETURNING 的数据修改 CTE，只有成功扣减的商品行才会产生订单插入。COMMIT 后本会话再次查询得到 3 和 3，前者是库存，后者是 A 的历史订单总数。若请求数量不足以完成更新，INSERT 会插入 0 行，调用者必须检查结果。这里使用临时表，关闭会话仍会清除表本身。

## 独立练习

在交互式会话中把第二次扣减改为 6 件。再单独尝试插入未知 SKU 或重复主键，在失败后如何继续？

<details>
<summary>验收</summary>

6 大于 5。更新条件不匹配，应是 0 条新订单、库存 5。单独 BEGIN 后尝试违反外键或唯一约束，观察报错。处于错误状态的事务需 ROLLBACK，或事先设置 SAVEPOINT 后回滚到它。最后把第一条查询改为筛选累计收入至少 1000 分的商品，对聚合值应使用 HAVING，原始三笔只留下 A。

</details>

[约束](https://www.postgresql.org/docs/18/ddl-constraints.html) · [聚合](https://www.postgresql.org/docs/18/tutorial-agg.html) · [事务](https://www.postgresql.org/docs/18/tutorial-transactions.html) · [JSONB](https://www.postgresql.org/docs/18/datatype-json.html) · [EXPLAIN](https://www.postgresql.org/docs/18/sql-explain.html)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0101"></a>

### 数据库（Database）与数据库管理系统（DBMS）

把商品现价、订单成交价和可用库存放进两张表。下次涨价后能否重算上个月收入？

<details>
<summary>核对做法与结果</summary>

商品表保存当前价格和库存，订单行保存成交单价与数量。修改现价后再算历史收入，应使用成交价快照。为金额标明分，避免浮点舍入和元分混算。

[回看讲解](#learn-d0101)

</details>

<a id="try-d0102"></a>

### 关系型数据库（Relational Database）

在独立事务中各尝试一条不存在的商品引用、重复订单编号和负数量。

<details>
<summary>核对做法与结果</summary>

外键、主键和 CHECK 各拒绝一种错误。记录失败后回滚再进行下一次测试。约束负责合法性，LEFT JOIN 负责让没有订单的产品也出现在报表中。

[回看讲解](#learn-d0102)

</details>

<a id="try-d0103"></a>

### 结构化查询语言（SQL）

对初始三笔销售手算每个商品的订单数、件数和收入，再只统计 Web 订单。

<details>
<summary>核对做法与结果</summary>

A 为 2 单、3 件、3400 分，B 为 1 单、1 件、800 分，C 全零。Web 订单数依次 1、1、0。把渠道条件放在 LEFT JOIN 的 ON 内，用 count(s.id) 避免空行计数。

[回看讲解](#learn-d0103)

</details>

<a id="try-d0105"></a>

### PostgreSQL

对 PostgreSQL 临时表建索引并 ANALYZE，查询商品 A。小表仍使用顺序扫描是否有错？

<details>
<summary>核对做法与结果</summary>

在同一连接中用 EXPLAIN (ANALYZE, BUFFERS) 看估计与实际行数、过滤行数和页访问。少量数据顺序扫描可能更便宜。增加可控样本并改变选择率后再比较计划。

[回看讲解](#learn-d0105)

</details>

<a id="try-d0104"></a>

### 事务（Transaction）

库存从 5 开始，第一轮扣 2 并插单后回滚，第二轮用带条件的 CTE 重做再提交。

<details>
<summary>核对做法与结果</summary>

第一轮事务内看到 3，回滚后恢复 5 且无新订单。第二轮 RETURNING 将成功更新的行传给 INSERT，最终为 3，A 共三单。没有更新的行不应生成订单。

[回看讲解](#learn-d0104)

</details>

---

[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-01)　·　[下一章 →](../02-innodb/README.md)

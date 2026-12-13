# 事务让扣库存和写订单一起成功，也能一起撤回

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/01-postgres/README.md)　·　[独立练习](../practice/01-postgres/README.md#try-d0104)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[打开终端、进入目录、读命令、停止服务](basics/terminal.md)　·　[表、行、键、查询和聚合](basics/sql.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[进程、日志、端口、磁盘与容器](basics/ops.md)

**需要时回看**　[PostgreSQL](postgresql.md)　·　[结构化查询语言](sql.md)

买了 2 件商品，仓库少 2 件，订单里应多一条记录。假如扣完库存，订单号却已被占用，店员就得面对「少了货却查不到这笔订单」。把这两步放进**事务**，就能决定将这一组结果一起确认或一起撤销。

## 给自己一份只在本窗口可见的库存

按 PostgreSQL 那篇用普通用户连入练习库，下面在同一条新连接中逐块执行。只用两张临时表。

```sql
CREATE TEMP TABLE item (
  sku text PRIMARY KEY,
  stock integer NOT NULL CHECK (stock >= 0)
);
CREATE TEMP TABLE purchase (
  id integer PRIMARY KEY,
  sku text NOT NULL REFERENCES item(sku),
  qty integer NOT NULL CHECK (qty > 0)
);
INSERT INTO item VALUES ('A',5);
SELECT * FROM item;
```

SKU 是商品的识别码。这里 A 对应一种商品。`REFERENCES item(sku)` 要求订单上写的商品码能在 item 表里找到。`CHECK` 拒绝负库存或非正的购买量。初始状态是 5 件、0 张订单。通常 psql 的自动提交已打开，以上每条成功的语句各自提交一次。

## 第一次，亲眼看见未提交的修改

```sql
BEGIN;
UPDATE item SET stock = stock - 2
WHERE sku = 'A' AND stock >= 2
RETURNING stock;
INSERT INTO purchase VALUES (104,'A',2);
SELECT stock, (SELECT COUNT(*) FROM purchase) AS orders
FROM item WHERE sku = 'A';
ROLLBACK;
SELECT stock, (SELECT COUNT(*) FROM purchase) AS orders
FROM item WHERE sku = 'A';
```

- `BEGIN` 开始把后面的改动记在同一笔事务里。
- `SET` 左边是要改的列，右边按旧值计算。先判断 A 的库存够不够，再从 5 减到 3。两件事写在同一条 UPDATE。`RETURNING` 给你看新的 3。
- 插入后，第一次查询中的小括号把数订单的查询放进了取库存的查询。内层只返回一个数，这次是 1。你能读到本次事务自己的修改。
- `ROLLBACK` 放弃本次事务。第二次查询回到 5 和 0。若第一句没有 BEGIN，默认情况下两项修改已经各自提交，最后再要求回滚就来不及了。

## 第二次，制造一个不会报错的错误

只复制上面的 BEGIN 和 UPDATE，把两处 2 都改为 6。看 psql 输出 `UPDATE 0`。0 表示没有一行满足条件，SQL 依然成功执行。假如此时无条件插入一张买了 6 件的订单，外键和数量检查都会通过。可以在此临时实验里输入 `INSERT INTO purchase VALUES (104,'A',6);`，检查会看到 **5 和 1**。执行 `ROLLBACK;` 回到起点。

事务能保证一起提交，但不会替你判断「库存不够时不该下单」。应用程序可以检查更新行数，仅在 1 时继续。下面直接让第二步只能使用第一步实际改到的行。

## 第三次，把两步连成一条有条件的写入

```sql
BEGIN;
WITH changed AS (
  UPDATE item SET stock = stock - 2
  WHERE sku = 'A' AND stock >= 2
  RETURNING sku
)
INSERT INTO purchase(id,sku,qty)
SELECT 104,sku,2 FROM changed
RETURNING id,sku,qty;
COMMIT;
SELECT stock, (SELECT COUNT(*) FROM purchase) AS orders
FROM item WHERE sku = 'A';
```

`WITH 名字 AS (...)` 给括号内返回的行起一个仅供这条语句使用的名字，常叫公共表表达式，缩写 CTE。括号后没有分号，直到 INSERT 末尾才结束。按下面的顺序在纸上推演。

| 购买量 | changed 交出的行 | SELECT 送给 INSERT 的内容 | 新订单数 |
| ---: | --- | --- | ---: |
| 2 | 有一行 A | 104、A、2 | 1 |
| 6，三处一起修改 | 空 | 一行都不送 | 0 |

`COMMIT` 确认这次改动。按原样执行会读到库存 3、订单数 1。现在原样再运行一次到 RETURNING 为止，库存够，再次写入 104 却因主键重复而失败。在 psql 里单独执行 `ROLLBACK;` 解除失败状态，再读仍是 3 和 1。这里不能把订单号重复直接当作成功，应核对原订单是否正是同一笔请求。

## 若有两个收银员同时操作呢

真正共享的业务表中，两人都可能先读到库存 3，都算出买 2 后应写回 1。两次都直接写死 1，会卖掉 4 件只扣 2。PostgreSQL 默认的 Read Committed 隔离级别下，若甲已锁住那一行，乙带条件的 UPDATE 会等甲结束。甲提交后，乙重新在新版本 1 上判断 `stock >= 2`，已经不成立，影响 0 行。若甲回滚，乙有机会从 3 成功扣到 1。临时表不能给两个会话共享，这一节是推演，下一篇的普通练习表给出双窗口操作。

把这些现象和常见的 ACID 缩写对应起来。原子性说的是整笔成败。一致性要求从满足业务规则的状态到另一个满足规则的状态，既靠约束也靠正确的程序。隔离性说明同时运行时能看见什么，允许哪些交错。持久性说的是在正常持久化配置下，已确认的持久数据应经得住故障恢复。临时表断开就清除，不能拿它演示持久性。数据库回滚同样撤不回已经发出去的邮件。

<details>
<summary>自己写一次　从剩余 3 件开始，订单号改为 105。先想买 4 件，再想恰好买 3 件。每次应收到什么信号？</summary>

把第三段的减数、条件下限、SELECT 内的件数统一改为 4 并换成 105。RETURNING 没有行，核对 3 和 1。再把三处 4 都改成 3。返回 105、A、3，核对 0 和 2。若只改了减数，没有改记录数量，表里的两笔件数之和可能和实际扣减不一致。真实程序应把三处绑定到同一个经过验证的正整数参数。

</details>

[事务与保存点](https://www.postgresql.org/docs/18/tutorial-transactions.html)　·　[带写入操作的 WITH](https://www.postgresql.org/docs/18/queries-with.html)　·　[并发与隔离级别](https://www.postgresql.org/docs/18/transaction-iso.html)

## 换个情况，自己判断

同一事务中库存从 5 扣到 3，插入订单时因重复编号失败。明确回滚整个事务后，库存应是多少？

- **A**　3
- **B**　7
- **C**　5

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 两个写操作属于同一未提交事务。整体回滚撤销了之前成功执行的扣减。

**如果你选了 A**　单条更新执行成功还没有独立提交。出错时对整个事务回滚会撤销它。

**如果你选了 B**　回滚恢复先前状态，没有在原库存 5 上再额外入库 2 件。

</details>

---

**继续动手**　[PostgreSQL 建一份账，解释销量、收入与库存为什么不同](../practice/01-postgres/README.md)　·　[独立完成一道变式](../practice/01-postgres/README.md#try-d0104)

**原始资料**　[postgresql.org · 1](https://www.postgresql.org/docs/current/tutorial-transactions.html)　·　[postgresql.org · 2](https://www.postgresql.org/docs/current/sql-update.html)

[← PostgreSQL](postgresql.md)　·　[专题目录](README.md)　·　[MySQL 与 InnoDB →](mysql-innodb.md)

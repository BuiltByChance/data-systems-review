# SQL 从列出订单开始，一步一步算出没有销量的商品

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/01-postgres/README.md)　·　[独立练习](../practice/01-postgres/README.md#try-d0103)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[表、行、键、查询和聚合](basics/sql.md)　·　[打开终端、进入目录、读命令、停止服务](basics/terminal.md)

[先猜结果，再一步步核对](walk.md#walk-count)

**需要时回看**　[关系型数据库](relational.md)

SQL 是向数据库说明想查什么、怎样约束和改变数据的语言。先从一份具体的报表学起。你要给店员一张表，每种商品一行，列出成交单数、售出件数和收入。还没卖出的 C 也必须出现在表里。

## 用同一份样本运行下面所有查询

复制上一节 keys.py 为 `query.py`，保留从 import 到第一个 db.commit() 为止的代码，后面的内容暂时去掉。文件末尾加入下面的代码，每次把本篇的一段 SQL 放在三引号中间，运行 `python query.py`。每次从头创建内存表，因此可以反复修改。

```python
query = """
SELECT * FROM sale ORDER BY id;
"""
for row in db.execute(query):
    print(row)
db.close()
```

`SELECT *` 中星号表示取所有列，FROM 指定表，ORDER BY 明确顺序，分号结束一条 SQL。原始三笔应为 101、102、103。这里看到的是数据库中的原始事实。配套 PostgreSQL 程序把 cents 列取名 unit_cents，其他场景遇到不同列名时应先核对建表语句。

## 第一步，只看 A，算出每笔实际收入

```sql
SELECT id, qty, cents, qty * cents AS amount
FROM sale
WHERE sku = 'A'
ORDER BY id;
```

先找 sale，WHERE 把 sku 与文字 'A' 比较。SQL 条件中的单等号是比较。单引号包住文字值。最后选出三列和一项计算结果。这里星号在两个数值之间表示乘法。AS 给计算结果起名 amount。得到 101 的 2 × 1100 = 2200，102 的 1 × 1200 = 1200。

试着改成 `WHERE sku = 'A' AND qty > 1`，只会留下 101。AND 表示两项都成立，OR 则是至少一项成立。混合多个条件时可用圆括号明确哪几项先组合。

## 第二步，从多行合成每种商品一行

```sql
SELECT sku, COUNT(*) AS orders, SUM(qty) AS units,
       SUM(qty * cents) AS revenue
FROM sale
GROUP BY sku
ORDER BY sku;
```

GROUP BY 将 sku 值相同的行分到一组。COUNT(*) 数一组里多少行，SUM 把表达式的结果加起来。A 两单共 3 件，收入 2200 + 1200 = 3400。B 一单 1 件，800。C 为什么没出现？这次的出发点只有 sale，里面压根没有 C。把结果中的空值改成 0 也不会创造一组从未出现过的数据。

## 第三步，从全部商品开始再连接订单

```sql
SELECT p.sku, COUNT(s.id) AS orders,
       COALESCE(SUM(s.qty), 0) AS units,
       COALESCE(SUM(s.qty * s.cents), 0) AS revenue
FROM product AS p
LEFT JOIN sale AS s ON p.sku = s.sku
GROUP BY p.sku
ORDER BY p.sku;
```

先把连接后的四行画出来。A 有两行，B 一行，C 也保留一行，但订单部分是 NULL。COUNT(s.id) 只数非空订单号。SUM 遇到一组全是空值时得到 NULL，COALESCE 从左往右选第一个非空值，报表因此给出 0。此时输出才完整。

| 商品 | orders | units | revenue |
| --- | ---: | ---: | ---: |
| A | 2 | 3 | 3400 |
| B | 1 | 1 | 800 |
| C | 0 | 0 | 0 |

把 COUNT(s.id) 改成 COUNT(*)，C 会显示 1。再把成交价 s.cents 换成 p.cents，A 会显示 3600。两个查询都能运行，错误藏在「到底数谁、用哪一时刻的价格」这两个问题中。对照纸上的手算是很有效的验收方式。

## 第四步，分组后再判断整组

```sql
SELECT sku, SUM(qty * cents) AS revenue
FROM sale
GROUP BY sku
HAVING SUM(qty * cents) >= 1000
ORDER BY revenue DESC, sku;
```

WHERE 在形成分组前判断一条条记录。HAVING 在分组后对整组结果应用条件，当前只剩 A。DESC 表示降序，收入相同再按 sku 排。你可以从 FROM、连接、WHERE、GROUP BY、HAVING、SELECT、ORDER BY 的意义顺序解释查询。数据库执行器可能选择不同物理步骤来得到同一结果。

## 补上写入与修改

CREATE TABLE 定义结构，INSERT INTO 加行，UPDATE 修改，DELETE 删除匹配行。本篇只在每次重建的内存样本里做修改。试着在 query 前加入 `db.execute("UPDATE sale SET qty = ? WHERE id = ?", (3, 101))`。再执行第三步的报表。A 订单数仍为 2，件数增加到 4，收入变成 4500。在操作任何持久数据前，先用相同 WHERE 条件 SELECT 确认范围。

<details>
<summary>独立题　统计单笔至少 2 件的订单数，同时保留 B 和 C。应该把条件放在哪里？</summary>

从第三步查询开始，将连接条件改成 `ON p.sku = s.sku AND s.qty >= 2`。使用 COUNT(s.id) 得到 A 为 1、B 为 0、C 为 0。若放在外层 WHERE，B 的一笔 1 件和 C 的空匹配都会被排掉。把两种写法分别运行一次，看看行数而不只是合计。

</details>

[SQL 的表连接](https://www.postgresql.org/docs/current/tutorial-join.html)　·　[聚合与 HAVING](https://www.postgresql.org/docs/current/tutorial-agg.html)　·　[SQLite SELECT](https://sqlite.org/lang_select.html)

## 换个情况，自己判断

商品表左连接订单表。商品 B 没有订单，其他条件没有排除 B。按商品分组后，COUNT(&#42;) 与 COUNT(订单.id) 在 B 组分别是多少？

- **A**　1 和 0
- **B**　0 和 0
- **C**　1 和 1

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** 左连接保留一行 B，右侧订单字段为空。前者数结果行，后者只数非空的订单编号。

**如果你选了 B**　没有匹配订单仍然会保留左表的 B，因此这一组里有一行。

**如果你选了 C**　用于保留 B 的那一行没有订单编号，指定列的计数会跳过这个空值。

</details>

---

**继续动手**　[PostgreSQL 建一份账，解释销量、收入与库存为什么不同](../practice/01-postgres/README.md)　·　[独立完成一道变式](../practice/01-postgres/README.md#try-d0103)

**原始资料**　[postgresql.org · 1](https://www.postgresql.org/docs/current/tutorial-agg.html)　·　[postgresql.org · 2](https://www.postgresql.org/docs/current/tutorial-join.html)

[← 关系型数据库](relational.md)　·　[专题目录](README.md)　·　[PostgreSQL →](postgresql.md)

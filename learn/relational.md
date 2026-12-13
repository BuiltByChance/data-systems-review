# 关系型数据库为什么要分商品表和订单表，一张大表哪里会出错

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/01-postgres/README.md)　·　[独立练习](../practice/01-postgres/README.md#try-d0102)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[表、行、键、查询和聚合](basics/sql.md)　·　[打开终端、进入目录、读命令、停止服务](basics/terminal.md)

**需要时回看**　[数据库](database.md)

今天，商品 A 的标价变成 1200 分。昨天两件 A 按每件 1100 分卖出。商店希望修改今天的标价，却不能把昨天收了多少钱也改掉。决定如何建表的第一步，就是问每一行代表的到底是什么事实。

## 先列出两种不同的事实

本例简化成一张订单只含一种商品。SKU 是商品规格的唯一编码。product 的一行表示一个商品，sale 的一行表示一笔成交。

**当前商品**

| sku | 当前单价 | 当前库存 |
| --- | ---: | ---: |
| A | 1200 | 5 |
| B | 800 | 4 |
| C | 300 | 2 |

**历史成交**

| id | sku | qty | 成交单价 |
| ---: | --- | ---: | ---: |
| 101 | A | 2 | 1100 |
| 102 | A | 1 | 1200 |
| 103 | B | 1 | 800 |

A 在 product 只有一行，在 sale 可以出现多次。这种关联叫一对多。关系模型用一组具名属性和记录组织事实，关系型数据库通常将它们表达为表、列、行。表之间可以按共同值组合。这里同样叫单价的两列含义不同，分别保留当前价格和成交时的价格。把过去成交价抹掉，只查现价，会把 A 的历史收入从 3400 错算为 3600。

## 在内存里建立真实约束

新建 `keys.py`，运行 `python keys.py`。这里用 SQLite，初次学习只要处理这组样本。后面会在 PostgreSQL 上扩展同一结构。

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("PRAGMA foreign_keys = ON")
db.executescript("""
CREATE TABLE product (
    sku TEXT PRIMARY KEY NOT NULL,
    cents INTEGER NOT NULL CHECK(cents >= 0)
);
CREATE TABLE sale (
    id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL REFERENCES product(sku),
    qty INTEGER NOT NULL CHECK(qty > 0),
    cents INTEGER NOT NULL CHECK(cents >= 0)
);
INSERT INTO product VALUES ('A',1200), ('B',800), ('C',300);
INSERT INTO sale VALUES (101,'A',2,1100), (102,'A',1,1200), (103,'B',1,800);
""")
db.commit()

for row in db.execute("""
    SELECT p.sku, p.cents, s.id, s.qty, s.cents
    FROM product AS p LEFT JOIN sale AS s ON p.sku = s.sku
    ORDER BY p.sku, s.id
"""):
    print(row)

for values in [(101, "B", 1, 800), (104, "X", 1, 400), (105, "A", 0, 1200)]:
    try:
        db.execute("INSERT INTO sale VALUES (?, ?, ?, ?)", values)
        db.commit()
    except sqlite3.IntegrityError as problem:
        db.rollback()
        print(problem)
db.close()
```

第一条 PRAGMA 让这次 SQLite 连接真正检查外键。`executescript` 执行字符串里多条由分号分隔的语句。CREATE TABLE 规定每张表的列，INSERT 里的每组数值按列声明次序放进去。本例为简短省略了库存列。正式写入时可列明要写的字段，避免表结构变更时误用位置。

## 把连接结果用手配一次

FROM 开始选择商品行。AS 赋予临时短名字，所以 p.cents 是当前单价，s.cents 是成交单价。ON 指明两侧的 sku 必须相等才能配成一行。LEFT JOIN 还要求保留左侧没有订单的商品。最后按商品号、订单号排序，得到四行。

```text
('A', 1200, 101, 2, 1100)
('A', 1200, 102, 1, 1200)
('B', 800, 103, 1, 800)
('C', 300, None, None, None)
```

C 后面的 None 在 SQL 中对应 NULL，表示没有匹配到订单字段。它从未成交，不能凭空生成一笔成交量为 0 的订单。将 LEFT JOIN 改成普通 JOIN 再运行，C 会从结果中消失，商品表里的 C 没有被删除。

## 后三条错误分别在保护什么

第一条复用了订单号 101，违反主键唯一性。第二条的 X 不在商品表中，违反外键 REFERENCES。第三条订单数量为 0，违反 CHECK。NOT NULL 则禁止缺少指定值。每次失败后 rollback 撤销本轮未完成的事务，已经 commit 的样本仍然保留。

<details>
<summary>改变需求　一张订单可以买 A 和 B 两种商品，原来的 id 主键够用吗？</summary>

可以拆成订单头与订单明细。订单头每单一行保存订单号、买家、时间。订单明细一行代表其中一项，保存订单号、行号、SKU、数量和成交价，用「订单号加行号」作为联合主键。订单号引用订单头，SKU 引用商品。统计订单数时要先决定一单多行究竟应算几次。

</details>

[PostgreSQL 关于主键、外键和检查约束](https://www.postgresql.org/docs/current/ddl-constraints.html)　·　[SQLite 的外键开关与检查](https://www.sqlite.org/foreignkeys.html)

## 换个情况，自己判断

两件 A 昨天以每件 1100 分卖出，今天标价改为 1200 分。怎样让历史订单一直能算出正确的 2200 分？

- **A**　只保留商品名并规定以后不能改价
- **B**　在订单明细中保留实际成交价和数量
- **C**　每次打开旧订单都把数量乘以今天的商品标价

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 成交价是当时发生的事实。商品表里的当前标价可以继续独立变化。

**如果你选了 A**　这会牺牲新的业务需求，而且同名商品也难可靠区分。

**如果你选了 C**　这样会算出 2400 分，改动商品资料就改变了旧账。

</details>

---

**继续动手**　[PostgreSQL 建一份账，解释销量、收入与库存为什么不同](../practice/01-postgres/README.md)　·　[独立完成一道变式](../practice/01-postgres/README.md#try-d0102)

**原始资料**　[postgresql.org · 1](https://www.postgresql.org/docs/current/ddl-constraints.html)　·　[postgresql.org · 2](https://www.postgresql.org/docs/current/tutorial-join.html)

[← 数据库](database.md)　·　[专题目录](README.md)　·　[结构化查询语言 →](sql.md)

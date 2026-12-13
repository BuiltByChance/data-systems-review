# 数据库和数据库管理系统有什么区别，关掉程序以后数据去哪了

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/01-postgres/README.md)　·　[独立练习](../practice/01-postgres/README.md#try-d0101)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[表、行、键、查询和聚合](basics/sql.md)　·　[打开终端、进入目录、读命令、停止服务](basics/terminal.md)

商店刚卖出两件商品 A。现在收到的订单号是 101，数量是 2，成交单价为 1100 分。程序需要过一会儿还能查到这笔交易，并阻止同一个订单号被登记两次。先做一个只用 Python 就能运行的小实验，在磁盘上留下一份可以反复打开的账。

## 从记在变量里到保存在文件中

新建一个空练习目录，打开终端，确认 `python --version` 是 Python 3。以下使用标准库 sqlite3，无需安装额外服务。新建 `save_order.py`，保存后运行 `python save_order.py`。

```python
import sqlite3

db = sqlite3.connect("shop.db")
try:
    db.execute("""
        CREATE TABLE IF NOT EXISTS sale (
            id INTEGER PRIMARY KEY,
            sku TEXT NOT NULL,
            qty INTEGER NOT NULL CHECK (qty > 0),
            cents INTEGER NOT NULL CHECK (cents >= 0)
        )
    """)
    db.execute(
        "INSERT INTO sale (id, sku, qty, cents) VALUES (?, ?, ?, ?)",
        (101, "A", 2, 1100)
    )
    db.commit()
    print("记下订单 101")
except sqlite3.IntegrityError as problem:
    db.rollback()
    print("没有写入", problem)
finally:
    db.close()
```

第一次看到「记下订单 101」。关闭终端再回到同一目录，会多出 shop.db。再运行一次，看到没有写入以及 UNIQUE constraint failed 字样。数据库仍然知道第一次用过 101 这个编号。**不要用文本编辑器直接改这个二进制文件**，让管理它的程序去读写。

- `import sqlite3` 让 Python 能调用 SQLite。`connect("shop.db")` 打开当前工作目录下的数据库，文件不存在时会新建。db 这个变量握住本次连接。
- `db.execute(…)` 每次执行一条 SQL。三个双引号只是 Python 的多行字符串边界，里面的 CREATE TABLE 由数据库来理解。
- sale 是表名。IF NOT EXISTS 表示表已存在就跳过本次创建。每个圆括号中的字段声明给出列名和限制。id 是主键，不能重复。sku 是用于区分具体款式的商品编码。qty 要求正整数数量，cents 用于单价。这里给的示例值均为整数，SQLite 普通表的类型约束比有些服务型数据库更灵活。
- 四个问号与下一行元组里的四个值按位置对应。数据库驱动负责把值作为参数交给语句。`commit()` 提交当前修改，`rollback()` 撤销未提交的事务修改，`finally` 让成功或出错都能关掉连接。

## 让第二份程序读这笔记录

旁边新建 `read_order.py`，运行 `python read_order.py`。

```python
import sqlite3

db = sqlite3.connect("shop.db")
try:
    row = db.execute(
        "SELECT sku, qty, cents, qty * cents FROM sale WHERE id = ?",
        (101,)
    ).fetchone()
    print(row)
finally:
    db.close()
```

输出为 `('A', 2, 1100, 2200)`。前面三项来自已有列，最后一项由数量乘单价得到。fetchone 只取一条结果，若没有匹配就得到 None。`(101,)` 是只有一个元素的 Python 元组，逗号让它区别于用括号括起的普通数字。把读取的编号改成 999 试一次。若报 no such table，先核对是不是在另一个目录打开了新建的空 shop.db。

## 给三个角色分别命名

| 你刚刚接触的东西 | 名字 | 具体职责 |
| --- | --- | --- |
| 两个 .py 文件 | 应用程序 | 决定本次要保存或读取哪一笔业务数据 |
| 有组织的表、定义和记录，存在 shop.db 中 | 数据库 | 保存这份商店数据和结构 |
| SQLite 引擎 | 数据库管理系统，常缩写 DBMS | 执行语句、维护结构与约束、完成存取和事务处理 |

SQLite 在本例中作为库运行在 Python 进程中。PostgreSQL 和 MySQL 通常有单独的服务器进程，应用通过客户端和连接来请求操作。一个 DBMS 可以管理多份数据库。SQL 则是表达操作的语言。把这几个名字区分开之后，看到「连不上数据库」可以再问，是程序没找到文件、服务器没启动、数据库名字不对，还是当前角色不被允许访问。

<details>
<summary>动手验证　把写入那行换成订单 102、数量为 0，能写进去吗？如果改成 3 呢？</summary>

将元组改为 `(102, "A", 0, 1200)`，违反 CHECK 条件，被拒绝。再改为 `(102, "A", 3, 1200)`，应能写入。读取 102 会得到 3600 分。把 shop.db 改为 `":memory:"` 时数据库只在对应连接存活，另一个进程再连同样的内存名字不会看见上一次建的表。

</details>

[Python 的 SQLite 入门](https://docs.python.org/3/library/sqlite3.html#tutorial)　·　[SQLite 适用场景](https://www.sqlite.org/whentouse.html)　·　[SQLite 的类型](https://www.sqlite.org/datatype3.html)

## 换个情况，自己判断

两个 Python 程序先后打开同一路径下的 SQLite 数据库。第一个已经提交订单并正常退出，第二个还能查到。订单存在哪里？

- **A**　保存在编写查询语句的源代码中
- **B**　存放在这份数据库的持久化文件中
- **C**　只保存在第一个程序的局部变量里

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 提交的变更能在进程结束后保留。后一个程序通过数据库管理软件读取同一组数据。

**如果你选了 A**　查询语句描述怎样寻找数据，执行一次插入并不会把记录追加进程序源文件。

**如果你选了 C**　进程退出后原来的局部变量已经不存在，不能解释重新打开后还能查到。

</details>

---

**继续动手**　[PostgreSQL 建一份账，解释销量、收入与库存为什么不同](../practice/01-postgres/README.md)　·　[独立完成一道变式](../practice/01-postgres/README.md#try-d0101)

**原始资料**　[AWS](https://aws.amazon.com/what-is/database/)　·　[postgresql.org](https://www.postgresql.org/docs/current/tutorial-concepts.html)

[专题目录](README.md)　·　[关系型数据库 →](relational.md)

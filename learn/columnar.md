# 列式存储，统计金额时能不能跳过几十万段商品描述

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/05-columnar/README.md)　·　[独立练习](../practice/05-columnar/README.md#try-d0206)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[类、对象、虚拟环境和依赖安装](basics/python-env.md)　·　[表、行、键、查询和聚合](basics/sql.md)

**需要时回看**　[结构化查询语言](sql.md)　·　[宽列存储](wide-column.md)

收银页面按编号读取一整张订单。财务报表想要的是某个区域的订单数和金额总和，商品描述完全没用。假如每张订单都带一篇很长的描述，做报表时能少读这些内容会很有价值。

## 把三行数据写成两种形状

| id | region | cents | details |
| --- | ---: | ---: | --- |
| 1 | 2 | 100 | 长描述甲 |
| 2 | 3 | 200 | 长描述乙 |
| 3 | 2 | 150 | 长描述丙 |

按行组织时，一行里面相关的值靠近。按列组织时，一段里先放同一列的值。例如 region 一段是 2、3、2，cents 一段是 100、200、150。先找区域为 2 的位置，第一和第三个。再取金额相同位置，得出两单共 250。商品描述这一列完全没有参与计算。

Parquet 是一种列式文件格式。一个文件先划分为一批批的**行组**，每个组内再分别存放各列的数据。DuckDB 是能在应用程序中运行 SQL 并读取这些文件的数据库。前者规定文件怎么放，后者负责实际查询。

## 用三行亲手验证

进入配套 05-columnar 文件夹，在 Python 练习环境执行 `python -m pip install -r requirements.txt`。新建 `three.py`，运行 `python three.py`。程序创建的临时目录用完自动清理。

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import duckdb

with TemporaryDirectory() as folder, duckdb.connect() as db:
    file = str(Path(folder) / "small.parquet")
    db.execute("""
        CREATE TABLE sale(id INTEGER, region INTEGER, cents INTEGER, details VARCHAR);
        INSERT INTO sale VALUES (1,2,100,'alpha'), (2,3,200,'beta'), (3,2,150,'gamma');
    """)
    db.table("sale").to_parquet(file)
    q = "SELECT COUNT(*), SUM(cents) FROM read_parquet(?) WHERE region = ?"
    print(db.execute(q, [file, 2]).fetchone())
    print(db.execute("EXPLAIN " + q, [file, 2]).fetchone()[1])
```

1. `with` 同时管理临时目录和一条 DuckDB 连接。缩进结束时会收好资源。`Path(folder) / "small.parquet"` 用路径对象拼文件名，`str` 将它转成文字。
2. 三引号允许多行 SQL。先在内存里建表、插入三行，再从表对象调用 `to_parquet` 真正写出一份文件。
3. `read_parquet(?)` 让 SQL 从文件读，两个问号按顺序用文件路径和数字 2 来填。`fetchone()` 从查询结果中取一行，得到 `(2, 250)`。
4. EXPLAIN 给出执行计划。`[1]` 取返回行的第二个值，里面有计划文字。找扫描部分的 Filters 和 Projections，前者是过滤条件，后者提示需要输出的列。计划里不需要 details。

把过滤值从 2 换成 3，结果为 `(1, 200)`。换成 9，结果是 `(0, None)`，因为没有可求和的记录。要让报表显示 0，可将 SQL 改为 `COALESCE(SUM(cents),0)`。

## 为什么配套例子还先排序

打开配套 columnar.py。`range(120000)` 生成从 0 到 119999 的编号。`i % 10` 取除以 10 的余数，所以每个区域 12000 行。`100 + i % 3` 在 100、101、102 之间循环。区域 2 的编号是 2、12、22……，相邻相差 10，除以 3 的余数每三项循环一次，所以三个金额各 4000 项，总额是 1212000。

行组的元数据可以记录每列最小值和最大值。某组区域只在 0 到 1 之间，查区域 2 时有机会整个跳过。如果组内散落 0 到 9，最小最大值包住了 2，单靠这两个数还不能断定里面有没有 2。按 region 排序能让相同值靠近，配套脚本里 `order("region,id")` 就在做这件事。跳过无关**列**与跳过无关**行组**是两种不同的节省。

实测对照可以拿来核对自己的结果。DuckDB 2.0.1、本章的 12 万行数据、每行组指定 4096 行，计划里能看到 `Row Groups Scanned`。保持其他条件相同，只修改排序列。

| 写入前的排序 | 实际扫描行组 | 筛选后行数 | 金额合计 |
| --- | ---: | ---: | ---: |
| region、id | 4 / 30 | 12000 | 1212000 |
| 只有 id | 30 / 30 | 12000 | 1212000 |

第一种只需要查看 4 组，另一种查看 30 组。**两次答案应一致**。软件版本、文件分组方式变化都可能改变扫描的组数。若计划未展示这个字段，可以看文件前几组的最小值和最大值。按 id 排时前六组范围都是 0 到 9。

<details>
<summary>迁移实验　把三行查询改成按区域统计描述文字总长度。哪些列仍要读？</summary>

把 `SUM(cents)` 改为 `SUM(length(details))`。区域 2 包含 alpha 和 gamma，各 5 个字符，得到 `(2, 10)`。过滤仍需要 region，计算现在需要 details，可以不再投影 cents。用 EXPLAIN 核对。仅凭一次查询耗时无法证明某种布局在所有工作中都更快。

</details>

[Parquet 文件结构](https://parquet.apache.org/docs/file-format/)　·　[DuckDB 的 Parquet 查询与下推](https://duckdb.org/docs/stable/data/parquet/overview.html)

## 换个情况，自己判断

报表只按地区统计金额，商品描述很长且不参加过滤。列式布局有机会省掉哪部分开销？

- **A**　以后按订单号取完整订单也必定只读一列
- **B**　不读取任何金额就总能算出正确的总收入
- **C**　跳过未参与计算的商品描述列，只读地区和金额等必要列

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 按列存放允许读取器只选取查询需要的部分。实际节省多少还取决于文件格式和执行方式。

**如果你选了 A**　要还原整张订单需要多个字段。按列存放对不同访问方式的收益不相同。

**如果你选了 B**　没有预计算结果等额外信息时，需要取得相应金额才能求和。

</details>

---

**继续动手**　[用 DuckDB 读 Parquet，区分列式文件和宽列表](../practice/05-columnar/README.md)　·　[独立完成一道变式](../practice/05-columnar/README.md#try-d0206)

**原始资料**　[AWS 文档](https://docs.aws.amazon.com/redshift/latest/dg/c_columnar_storage_disk_mem_mgmnt.html)

[← Apache Cassandra](cassandra.md)　·　[专题目录](README.md)　·　[云原生与托管数据库 →](managed-db.md)

# 05　用 DuckDB 读 Parquet，区分列式文件和宽列表

[← 上一章](../04-cassandra/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-05)　·　[下一章 →](../06-dynamodb/README.md)

**验收目标**　用查询计划解释分析型扫描可以省去哪些数据，区分按列组织与按分区键查询。

**实测**　DuckDB Python、Parquet。写入 12 万行，检查聚合结果、列投影、筛选和行组统计

<details>
<summary>本章文件 · 2 份</summary>

- [columnar.py](columnar.py)
- [requirements.txt](requirements.txt)

</details>

<a id="learn-d0206"></a>

**先读懂这一步**　[列式存储](../../learn/columnar.md)

<details>
<summary>先修回顾与原始资料 · 列式存储</summary>

**列式存储（Columnar Storage）**　分析型列式存储把同一列的多个值放在一起。聚合只涉及少数列时，执行器能跳过大量无关字段，减少从磁盘读取的数据。

[AWS 文档](https://docs.aws.amazon.com/redshift/latest/dg/c_columnar_storage_disk_mem_mgmnt.html)　·　[独立练习](#try-d0206)

</details>

执行 `python -m pip install -r requirements.txt` 和 `python columnar.py`。示例在临时目录生成并读取 Parquet，结束后清理，只需要本机 Python。先预测 120000 行均分成 10 个区域，编号 2 有几行，金额列每三次循环应如何累计。

**[columnar.py](columnar.py)**

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import duckdb

with TemporaryDirectory() as folder, duckdb.connect() as db:
    path = str(Path(folder) / "sales.parquet")
    db.execute("""
        CREATE TABLE lines AS
        SELECT i AS id, i % 10 AS region, 100+i%3 AS cents,
               'description-' || i AS details
        FROM range(120000) t(i)
    """)
    db.table("lines").order("region,id").to_parquet(
        path, compression="zstd", row_group_size=4096
    )
    query = """
        SELECT count(*), sum(cents)
        FROM read_parquet(?)
        WHERE region=2
    """
    amount = db.execute(query, [path]).fetchone()
    assert amount == (12000, 1212000)
    print(amount)
    plan = db.execute("EXPLAIN ANALYZE " + query, [path]).fetchone()
    print(plan[1])
    groups = db.execute("""
        SELECT row_group_id, stats_min_value, stats_max_value
        FROM parquet_metadata(?) WHERE path_in_schema='region'
        ORDER BY row_group_id LIMIT 6
    """, [path]).fetchall()
    print(groups)
```

## 一次分析读取做了哪些事

1. range 生成 0 到 119999。region 是除以 10 的余数。cents 在 100、101、102 间循环。符合条件的 12000 行中每种金额恰好 4000 次，合计 1212000。
2. 写文件前先按 region、id 排序。Parquet 将数据组织为行组，行组内按列组织数据块。这里指定行组大小和压缩方式，便于观察同一区域的相邻值。实际边界以文件元数据为准。
3. 查询只要 count 和 sum(cents)，还要根据 region 过滤。详情文字和订单号与结果无关。到计划中找 READ_PARQUET 或相应扫描算子，观察 Projections 与 Filters。筛选列可能显示在 Filters 中，未必同时列在输出投影。
4. parquet_metadata 给出前几个行组的区域范围。若某组最大值小于 2，或最小值大于 2，在统计可用且读者支持下可以跳过。范围覆盖 2 不保证一定有 2，仍需核实实际数据。不要把一次短运行的墙钟时间当作稳定性能结论。

## 与上一章的联系

Cassandra 为买家和日期的访问路径布置分区与聚簇键。这里的重点是分析任务读取哪些列、哪些文件和行组。两者都可能在名称中出现“列”，解决的问题不同。只用这个 Parquet 文件也没有演示事务型系统对大量并发订单的写入控制。

## 做一次对照实验

把排序改成只按 id，保留相同数据、压缩、行组大小和过滤条件。记录结果与前六组最小值、最大值。

<details>
<summary>验收</summary>

结果仍为 12000、1212000。按 id 排序时，区域重复交错，完整行组的最小值、最大值通常跨越 0 至 9，依靠该列范围跳过的机会更少。再把聚合改为要求读取 details 的字符长度合计，检查计划发生了哪些变化。排序和压缩的收益取决于实际查询，不能靠文件后缀预测所有负载。

</details>

[Parquet 文件结构](https://parquet.apache.org/docs/file-format/) · [DuckDB 与 Parquet](https://duckdb.org/docs/stable/data/parquet/overview.html) · [元数据](https://duckdb.org/docs/stable/data/parquet/metadata.html)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0206"></a>

### 列式存储（Columnar Storage）

把 Parquet 输入按 region 排序和打散各写一份，比较只读 region=2 时的计划与行组范围。

<details>
<summary>核对做法与结果</summary>

结果都应是 12000 条、1212000 分。只投影需要的列，比较行组 min、max 是否能排除不相关部分。不要只看一次耗时就断言物理读取量。

[回看讲解](#learn-d0206)

</details>

---

[← 上一章](../04-cassandra/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-05)　·　[下一章 →](../06-dynamodb/README.md)

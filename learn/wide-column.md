# 宽列存储，先找到买家当天的分区，再读最近两条

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/04-cassandra/README.md)　·　[独立练习](../practice/04-cassandra/README.md#try-d0204)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[保存、修改和重新打开第一个网页](basics/files.md)

**需要时回看**　[非关系型数据库](nosql.md)

有一亿张订单，订单页首次打开只需要某个用户今天最新的两单。若每次都拿一亿张出来筛选和排序，工作量和页面只显示两条的需求相差太远。一种思路是写入时就把总要一起找的记录安排在一起，组内再按需要的方向排好。

宽列存储是一类数据模型，各产品的具体规则不同。Bigtable 可以在行键下按列族组织稀疏的单元格，不同行的列限定符可以不同。Cassandra 使用 CQL 表和明确的列定义，同一个分区键下可以有很多按聚簇列排列的记录。下面先按 Cassandra 的方式学会设计一个读取路径。

## 用四条数据模拟分区

**分区**在这里指按照同一个键归在一起的一组数据。`("u7","01-10")` 是一个组合键，必须两项都相同才落在同一组。在 Python 中把下面保存成 `groups.py`，运行 `python groups.py`。

```python
rows = [
    ("u7", "01-10", 8, "o1"),
    ("u7", "01-10", 15, "o2"),
    ("u8", "01-10", 10, "o3"),
    ("u7", "01-11", 9, "o4")
]
groups = {}
for buyer, day, hour, order_id in rows:
    key = (buyer, day)
    if key not in groups:
        groups[key] = []
    groups[key].append((hour, order_id))

chosen = groups[("u7", "01-10")]
ordered = sorted(chosen, key=lambda pair: (-pair[0], pair[1]))
print(len(groups))
print(ordered[:2])
```

- 每个小括号组成一个元组。循环每次从元组中依次取四个值赋给四个名字。头两笔归到同一个键，第三笔换了人，第四笔换了日子，所以得到 3 组。
- `append((hour, order_id))` 往这一组里添加一对值。外面的括号是调用方法，里面的是把二者组装成元组。
- `sorted` 产生排序后的新列表。`lambda pair: ...` 临时定义一个接收一对值的小函数，冒号右边说明排序时怎样比较。按小时取相反数后，15 对应 -15，排在 -8 之前。若第一项相同，再按编号从小到大排列。
- `[:2]` 取前两项，输出 `[(15, 'o2'), (8, 'o1')]`。这里 Python 为说明顺序而临时排序。Cassandra 会按建表时指定的聚簇顺序组织分区内的行。

## 判断一个键好不好

- 只按日期分组，所有人的当天订单会争用同一个热门分区。
- 只按用户分组，重度用户十年的记录可能累积成很大的分区。
- 按用户和日期分组，读某日很直接，读最近七天需要定位七个分区，再合并结果。这里为演示省去年份，真正的日期需要包括年并统一约定时区。

这一模型优先解决「给定入口，取连续范围」。另一类叫**列式存储**，着眼于大报表能否只读金额、区域两列。两者都有列字，设计时回答的是两个问题。

<details>
<summary>换一个条件　同一买家在 15 点又有一笔 o5。能否只用小时做唯一标识？</summary>

试加 `("u7","01-10",15,"o5")`。排序后前两笔为 o2、o5。若同一分区只按小时区分一行，15 点的两条可能写到同一个位置。把订单号也放入键才能保留两笔。换成更精确的时间戳仍可能有相同时间，唯一性要由数据规则保证。

</details>

[Bigtable 的行、列族和单元格](https://docs.cloud.google.com/bigtable/docs/overview)　·　[Cassandra 数据建模](https://cassandra.apache.org/doc/latest/cassandra/developing/data-modeling/intro.html)

## 换个情况，自己判断

宽列表按买家和日期分区，分区内按下单时间从新到旧排列。查 u7 最近两天中最新三单，昨天和今天都可能有单。要考虑哪几步？

- **A**　按两个日期访问对应分区，再根据时间取总共三条
- **B**　每个分区各返回三条，直接展示全部就是最新三条
- **C**　永远只访问今天一个分区就足够

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** 日期参与分区。只要今天不足三条，就可能需要从昨天补足，最终限制要作用在合并结果上。

**如果你选了 B**　两个分区可能合计有六条。分区内限制并没有限制最后的总条数。

**如果你选了 C**　今天可能只有一条，另外两条在昨天的分区里。

</details>

---

**继续动手**　[宽列存储先画出查询，再确定 Cassandra 的复合主键](../practice/04-cassandra/README.md)　·　[独立完成一道变式](../practice/04-cassandra/README.md#try-d0204)

**原始资料**　[docs.cloud.google.com](https://docs.cloud.google.com/bigtable/docs/overview)　·　[cassandra.apache.org](https://cassandra.apache.org/doc/latest/cassandra/architecture/overview.html)

[← MongoDB](mongodb.md)　·　[专题目录](README.md)　·　[Apache Cassandra →](cassandra.md)

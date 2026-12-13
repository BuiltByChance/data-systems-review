# 03　MongoDB 把订单明细嵌入文档，验证付款状态只转移一次

[← 上一章](../02-innodb/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-03)　·　[下一章 →](../04-cassandra/README.md)

**验收目标**　按读取方式划分文档边界，写出条件更新和按明细汇总的四阶段管道。

**实测**　MongoDB 8.0、PyMongo 4，检查复合索引、列表投影、条件状态变更和聚合金额

<details>
<summary>本章文件 · 2 份</summary>

- [orders.py](orders.py)
- [requirements.txt](requirements.txt)

</details>

<a id="learn-d0201"></a><a id="learn-d0202"></a><a id="learn-d0203"></a>

**先读懂这一步**　[非关系型数据库](../../learn/nosql.md)　·　[文档型数据库](../../learn/document-model.md)　·　[MongoDB](../../learn/mongodb.md)

<details>
<summary>先修回顾与原始资料 · 非关系型数据库 / 文档型数据库 / MongoDB</summary>

**非关系型数据库（NoSQL）**　NoSQL 泛指采用键值、文档、宽列或图等模型的数据库。选型时先列出常用读写方式，再看数据如何定位、如何更新、哪些操作需要共同提交。

[AWS](https://aws.amazon.com/nosql/)　·　[mongodb.com](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/)　·　[独立练习](#try-d0201)

**文档型数据库（Document Database）**　文档用命名字段组织一条记录，并允许嵌套对象和数组。经常一起读写、数量有上限的信息适合放在同一文档中。

[mongodb.com](https://www.mongodb.com/docs/manual/data-modeling/embedding/)　·　[独立练习](#try-d0202)

**MongoDB**　MongoDB 将 BSON 文档组织在集合中。单次写入对单份文档具有原子性，更新条件也可以用来约束并发修改。

[mongodb.com](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/)　·　[独立练习](#try-d0203)

</details>

准备 MongoDB 的 mongod 命令与 Python 3。以下为一次性的隔离本机环境，只使用无敏感内容的样例数据。使用一个新的空目录作为数据路径，不连接已有实例。Bash 使用 `mkdir -p local-db`，PowerShell 可用 `New-Item -ItemType Directory -Path local-db`。在第一个终端启动本机数据库。

```sh
mongod --dbpath local-db --bind_ip 127.0.0.1 --port 8423
```

在第二终端进入本章并执行 `python -m pip install -r requirements.txt`、`python orders.py`。程序为每次执行生成独立集合名，第一段输出就是该名字。数据保存在本机练习库 order_lab 中。Ctrl+C 结束自己的服务器。真实环境要另配认证、访问控制和备份，不能公开这个开发实例。

**[orders.py](orders.py)**

```python
from uuid import uuid4
from pymongo import MongoClient, DESCENDING

def main():
    name = "orders_" + uuid4().hex[:12]
    with MongoClient("mongodb://127.0.0.1:8423/?directConnection=true",
                     serverSelectionTimeoutMS=3500) as client:
        orders = client.order_lab[name]
        orders.create_index([("buyer", 1), ("seq", DESCENDING)])
        orders.insert_many([
            {"_id":"o1","buyer":"u7","seq":1,"state":"pending",
             "lines":[{"sku":"A","qty":2,"cents":1100},{"sku":"B","qty":1,"cents":800}]},
            {"_id":"o2","buyer":"u7","seq":2,"state":"pending",
             "lines":[{"sku":"A","qty":1,"cents":1200}]}
        ])
        latest = list(orders.find({"buyer":"u7"},{"state":1,"seq":1})
                            .sort("seq", DESCENDING).limit(2))
        assert [d["_id"] for d in latest] == ["o2","o1"]
        for expected in [1, 0]:
            result = orders.update_one({"_id":"o1","state":"pending"},
                                        {"$set":{"state":"paid"}})
            assert result.matched_count == expected
        report = list(orders.aggregate([
            {"$match":{"state":"paid"}},
            {"$unwind":"$lines"},
            {"$group":{"_id":"$lines.sku",
                       "total":{"$sum":{"$multiply":["$lines.qty","$lines.cents"]}}}},
            {"$sort":{"_id":1}}
        ]))
        assert report == [{"_id":"A","total":2200},{"_id":"B","total":800}]
        print(name, latest, report)

if __name__ == "__main__":
    main()
```

## 为什么嵌入明细

一张订单通常一起读取明细，且每笔成交价要保留。把有上限的 lines 放入同一文档，能一次取回订单快照。独立变化且被许多订单共享的商品详情则适合按 sku 引用。不受控增长的数组会造成体积和更新成本问题。非关系型数据库仍然需要设计字段类型、索引与一致性边界。

## 从一次读取到一次付款

- 按用户过滤、按 seq 从大到小读取最近订单，所以索引先 buyer 再 seq。投影只含 state 与 seq 时，默认还会带 _id。这个查询不传整份 lines。预期先 o2 再 o1。若 seq 可能相同，要补稳定的次排序键。
- 更新条件同时要求订单号和旧状态。第一轮从 pending 改为 paid，matched_count 为 1。第二轮匹配不到，结果为 0。它只说明当前条件不成立，不能单凭这一项断定是已付款还是订单不存在。一个文档的原子更新也不能自动涵盖另一个库存文档。
- 聚合先过滤已付，再用 unwind 把一行订单展开为多条明细。按 sku 分组，将数量乘成交价后累计。排序后应看到 A 2200 和 B 800，合计 3000 分。未支付的 o2 不参与。

## 独立练习

把 o2 也从待支付推进为已支付，要求 A 变成 3400，B 不变。再给报表加一个指标「订单数」。若同一订单里有两条 A，直接计行有什么问题？

<details>
<summary>核对</summary>

先在订单 2 上执行相同条件更新。合计应变为 4200 分。unwind 后每行对应明细，直接计数会多算。可先按 sku 与订单号联合分组累计每单金额，再按 sku 二次分组，计数这个中间结果的行数。大集合上按过滤条件和排序检查执行计划，不能由两条数据的耗时推断索引效果。

</details>

[嵌入建模](https://www.mongodb.com/docs/manual/data-modeling/embedding/) · [单文档原子性](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/) · [PyMongo 索引](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/indexes/) · [更新](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/crud/update/)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0201"></a>

### 非关系型数据库（NoSQL）

分别为订单详情、按客户日期取最近两单、扫描某区域总收入选择数据组织。

<details>
<summary>核对做法与结果</summary>

详情可把有界行项目嵌进文档，最近两单用客户和日期定位分区后按时间读，分析扫描可按列裁剪。为每项同时写一个不适合这种组织的查询。

[回看讲解](#learn-d0201)

</details>

<a id="try-d0202"></a>

### 文档型数据库（Document Database）

客户改了收货地址。哪些信息应在已提交的订单文档里保留，哪些可继续引用？

<details>
<summary>核对做法与结果</summary>

保留购买时的必要配送快照、成交价和有限明细。可独立变化且不需历史快照的资料按标识引用。说明嵌入能让同一文档更新更直接，也要限制数组增长和敏感数据留存。

[回看讲解](#learn-d0202)

</details>

<a id="try-d0203"></a>

### MongoDB

让 MongoDB 对待支付订单 o1 连续执行两次付款，再只汇总已付款明细。

<details>
<summary>核对做法与结果</summary>

条件同时含订单号与 pending，matched_count 依次为 1、0。先 match 状态，再 unwind、group、sort，得到 A 为 2200 分、B 为 800 分。未付款 o2 不能进入总额。

[回看讲解](#learn-d0203)

</details>

---

[← 上一章](../02-innodb/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-03)　·　[下一章 →](../04-cassandra/README.md)

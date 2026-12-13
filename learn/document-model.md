# 文档型数据库，一张订单里应该放哪些东西

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/03-mongo/README.md)　·　[独立练习](../practice/03-mongo/README.md#try-d0202)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[保存、修改和重新打开第一个网页](basics/files.md)

**需要时回看**　[非关系型数据库](nosql.md)

一张小票有抬头，也有数目不固定的明细行。**文档**是一条带有名字和值的记录，值本身可以是更小的记录，也可以是一个列表。把明细直接放到订单内叫嵌入。只保存另一个对象的编号，需要时再查它叫引用。

## 读懂一张有两层括号的小票

在空目录建立 `receipt.py`，运行 `python receipt.py`。

```python
order = {
    "_id": "o1",
    "buyer": "u7",
    "lines": [
        {"sku": "A", "qty": 2, "cents": 1100},
        {"sku": "B", "qty": 1, "cents": 800}
    ]
}
print(order["buyer"])
print(order["lines"][0]["sku"])

total = 0
for line in order["lines"]:
    subtotal = line["qty"] * line["cents"]
    total = total + subtotal
    print(line["sku"], subtotal, total)
```

`order` 是 Python 字典。每个冒号把字段名与值配在一起，逗号分隔不同字段。`_id` 开头的下划线只是名字的一部分，接下来 MongoDB 会把这个名字用作文档的唯一标识。`buyer` 按编号引用一个买家。`lines` 放入一整个列表，列表中的每个花括号包一条明细。

从左到右拆开 `order["lines"][0]["sku"]`。第一次下标找到明细列表，第二次用从 0 开始的位置取第一行，第三次在那一行按名字找到 A。若想要第二行的单价，就改成 `order["lines"][1]["cents"]`，得到 800。

循环第一轮，2 乘 1100 得到 2200，总额从 0 到 2200。第二轮，1 乘 800 得到 800，总额到 3000。这里每一条 cents 都是**成交时的单价**。商品以后改价，旧票仍要对得上。

## 哪些字段留在订单里

在文件末尾加下面的几行，看看「现在的商品」与「购买时的商品」怎样同时出现。

```python
products = {"A": {"name": "杯子", "cents": 1200}}
first = order["lines"][0]
product = products[first["sku"]]
print(product["name"], product["cents"], first["cents"])
products["A"]["cents"] = 1500
print(product["cents"], first["cents"])
```

第一次得到杯子、1200、1100。`product` 指向商品字典里的那份资料，所以修改后看到 1500。订单中独立保存的数值仍然是 1100。如果开发时误写成在报表里拿当前价乘 2，历史收入就会从 2200 变成 3000。

有明确大小上限、通常共同读写、共同确定历史事实的明细，适合嵌入。商品当前库存由许多订单共同影响，必须有能协调这些修改的权威记录。如果每个订单都嵌入一份「当前库存」，每卖一单都可能出现许多相互矛盾的值。

## 灵活也需要规则

`order["lines"]` 缺失会引出 KeyError，数量写成字符串 `"2"` 时乘以整数可能得到重复字符串，计算会偏离原意。实际写入前应校验字段存在、类型、数量范围和数组长度。数据库也可以配置文档校验。MongoDB 的单文档写入具有原子性，但把扣库存和订单存成两个文档时仍要设计跨文档的一致性方案。Python 例子只演示数据形状，没有实现数据库的写入保证。

<details>
<summary>设计练习　该把一个买家历年全部订单放在买家文档里吗？试着论证一次。</summary>

订单数会持续增长，买家首页却可能只展示最近十单。把整个历史反复取出会浪费空间与传输，文档也有大小限制。可以每单一份文档，保留 buyer 和排序字段，用索引找这个买家的最近十单。每份订单内有界的明细依然可以嵌入。若还需保存当时的收货地址，按业务与隐私要求独立保存当时需要的快照。

</details>

[嵌入与引用](https://www.mongodb.com/docs/manual/data-modeling/embedding/)　·　[文档校验](https://www.mongodb.com/docs/manual/core/schema-validation/)

## 换个情况，自己判断

一张订单的明细数量有限，经常整单读取，成交后要保留当时的商品名。哪种设计更贴合这次读取？

- **A**　把明细和成交时名称嵌入订单文档，另存商品编号
- **B**　把这个用户此后所有订单都装进同一个无限增长的数组
- **C**　只存商品编号，总用商品目录的最新名称展示旧订单

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** 经常一起读取、数量有界的数据可以放在一起。保留当时的名字还能反映历史。

**如果你选了 B**　需求是整张订单一起读。让单个文档按用户终身增长会引入体积与更新问题。

**如果你选了 C**　商品一改名，旧订单的展示也会变化，无法保留题目要求的快照。

</details>

---

**继续动手**　[MongoDB 把订单明细嵌入文档，验证付款状态只转移一次](../practice/03-mongo/README.md)　·　[独立完成一道变式](../practice/03-mongo/README.md#try-d0202)

**原始资料**　[mongodb.com](https://www.mongodb.com/docs/manual/data-modeling/embedding/)

[← 非关系型数据库](nosql.md)　·　[专题目录](README.md)　·　[MongoDB →](mongodb.md)

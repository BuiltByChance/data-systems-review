# 非关系型数据库，先决定要用什么条件找回一笔订单

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/03-mongo/README.md)　·　[独立练习](../practice/03-mongo/README.md#try-d0201)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[保存、修改和重新打开第一个网页](basics/files.md)

**需要时回看**　[关系型数据库](relational.md)

顾客看「我的订单」需要一整张小票，仓库关心某件商品还能卖几件，会计关心某一天所有门店的收入。三个人用的是同一批业务事实，读取时需要的数据形状差别很大。

NoSQL 是一类数据库的统称。遇到这个词先问它怎样组织数据、靠什么找到记录、能一次确认哪些修改。常见的组织方式有按键找值、按文档保存一组字段、按分区组织大量有序记录，以及用节点和边表示关系。有没有查询语言、是否能使用事务、是否能扩展到多台机器，都要看具体产品。

## 在纸上和 Python 里做两种布局

先不装数据库。把下面保存为 `views.py`，在同目录运行 `python views.py`。这只是内存里两种查法的模型，方便亲自数访问步骤。

```python
orders = [
    {"id": "o1", "buyer": "u7", "cents": 2200},
    {"id": "o2", "buyer": "u7", "cents": 1200},
    {"id": "o3", "buyer": "u8", "cents": 800}
]
by_id = {}
by_buyer = {}
for order in orders:
    key = order["id"]
    buyer = order["buyer"]
    by_id[key] = order
    if buyer not in by_buyer:
        by_buyer[buyer] = []
    by_buyer[buyer].append(key)

print(by_id["o2"])
print(by_buyer.get("u7", []))
for key in by_buyer.get("u7", []):
    print(key, by_id[key]["cents"])
```

方括号在最外面表示列表，花括号里的每项是「键和值」。第一个循环一次取一张订单。`by_id[key] = order` 是给字典增加一项，左边用订单号定位，右边放入整张订单。`not in` 检查之前是否没有这个买家，第一次见他就先为他准备一个空列表。`append` 往列表末尾追加一个订单号。

| 处理到哪张 | by_id 里可以用什么键 | by_buyer 里的 u7 | u8 |
| --- | --- | --- | --- |
| o1 | o1 | [o1] | 尚无 |
| o2 | o1、o2 | [o1, o2] | 尚无 |
| o3 | o1、o2、o3 | [o1, o2] | [o3] |

第一条打印语句可以按编号直接拿到 o2。第二条只得到编号列表。`get("u7", [])` 表示找不到这个人就给一个空列表。最后两行先拿 o1、o2，再依次用编号找到金额 2200、1200。这里按买家保存的目录就是一条额外的查找路径，数据库里常见的实现之一是二级索引。

## 更快的读取要付什么代价

在程序末尾加 `by_id["o4"] = {"id":"o4","buyer":"u7","cents":500}`。再分别打印两份字典。用 o4 能查到，用买家目录却少一单。因为只有第一份数据更新了。真实数据库维护的索引可以由引擎负责更新，自行维护两份视图就要考虑一份成功另一份失败、怎样重试和对账。

如果最常见的问题是「u7 最近买了什么」，可以研究以买家做分区、按时间排序的表。如果一张订单最多几行并且总一起显示，可以把这些行放入文档。如果商品、顾客、供应商之间经常要临时组合查询，可以从有外键与连接的关系表开始。它们也可以组合使用，但要先决定哪一处记录是最终依据。

<details>
<summary>改题　现在只知道金额 1200，能否直接从这两个目录找到订单？</summary>

两个目录的入口分别是订单号和买家。少量数据可以试 `print([o["id"] for o in orders if o["cents"] == 1200])`，结果是 `['o2']`。这行列表推导式逐个取 o，保留金额相等的，再收集编号。若常常按金额精确查，可考虑维护金额到一组订单号的索引。问的是金额区间时还要考虑有序索引和结果规模。

</details>

## 换个情况，自己判断

现在只按订单号读取整张小票，明天要按买家和日期找出最近二十笔。选择非关系型存储时首先要补充什么信息？

- **A**　只要每条都能存成 JSON，新查询就一定同样快
- **B**　把所有编号换成更长的随机字符就能按日期读出
- **C**　两种查询已知哪些条件，需要什么顺序，数据量有多大

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 不同数据模型擅长的访问方式不一样。先列出访问方式才能判断需要什么键、索引或额外视图。

**如果你选了 A**　文档能表达小票的结构，却没有决定怎样迅速找到某人的小票。

**如果你选了 B**　提高编号区分度与提供时间顺序是两件事。随机编号本身不表达成交先后。

</details>

---

**继续动手**　[MongoDB 把订单明细嵌入文档，验证付款状态只转移一次](../practice/03-mongo/README.md)　·　[独立完成一道变式](../practice/03-mongo/README.md#try-d0201)

**原始资料**　[AWS](https://aws.amazon.com/nosql/)　·　[mongodb.com](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/)

[← MariaDB](mariadb.md)　·　[专题目录](README.md)　·　[文档型数据库 →](document-model.md)

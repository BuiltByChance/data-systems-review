# MongoDB 写入两张订单，查最近一张，再给已付款订单算总额

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/03-mongo/README.md)　·　[独立练习](../practice/03-mongo/README.md#try-d0203)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[类、对象、虚拟环境和依赖安装](basics/python-env.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)

**需要时回看**　[文档型数据库](document-model.md)　·　[非关系型数据库](nosql.md)

上篇的小票在关掉 Python 后就消失了。我们用 MongoDB 保存它。MongoDB 把相似的文档放在**集合**里，一座数据库能包含多个集合。Python 用 PyMongo 这个库和数据库通信。它会把 Python 字典编码成 MongoDB 使用的 BSON，一种能表示嵌套文档和多种数据类型的二进制格式。

## 准备两个窗口，先验证连接

本例只在个人隔离的本机环境运行，用虚构数据。按 [社区版安装说明](https://www.mongodb.com/docs/manual/administration/install-community/) 准备 MongoDB 8 的 mongod 程序。进配套实作 03-mongo 文件夹，在终端一新建一个空的 local-db 目录，运行下面一条命令并保持窗口打开。

```sh
mongod --dbpath local-db --bind_ip 127.0.0.1 --port 8423
```

`--dbpath` 指定这份练习数据放在哪里，`--bind_ip` 只让本机访问，`--port` 给这次练习指定端口。若提示目录不存在，检查终端所在路径。端口被占用时停止自己先前的练习实例或另选空闲端口并同步修改代码。这个简化实例未配置访问控制，不要对外开放。

终端二进入同一文件夹，按 Python 环境课启用个人练习环境，执行 `python -m pip install -r requirements.txt`。新建 `first.py`。本篇几个 Python 片段依次加在同一文件末尾，每次保存后可以运行 `python first.py`。

```python
from uuid import uuid4
from pymongo import MongoClient

client = MongoClient("mongodb://127.0.0.1:8423/?directConnection=true",
                     serverSelectionTimeoutMS=3500)
print(client.admin.command("ping")["ok"])
name = "test_" + uuid4().hex[:10]
orders = client["order_lab"][name]
print(name)
```

- `MongoClient(...)` 建立客户端对象。地址中的 directConnection 告诉驱动直接访问这个节点。第二个参数给选服务器的等待设置 3500 毫秒，即 3.5 秒。
- 仅构造对象还不足以证明连通。`command("ping")` 主动发请求，取回结果里的 ok 应为 1 或 1.0。超时时先检查窗口一是否还在运行。
- `uuid4()` 生成随机标识，`.hex` 取十六进制文字，`[:10]` 截取开头十个字符。每次从头运行使用独立集合，可以反复用 o1 和 o2。`client["order_lab"]` 选练习库，再用 `[name]` 选集合。

## 先写两笔，再查一笔

```python
orders.insert_many([
    {"_id": "o1", "buyer": "u7", "seq": 1, "state": "pending",
     "lines": [{"sku": "A", "qty": 2, "cents": 1100},
               {"sku": "B", "qty": 1, "cents": 800}]},
    {"_id": "o2", "buyer": "u7", "seq": 2, "state": "pending",
     "lines": [{"sku": "A", "qty": 1, "cents": 1200}]}
])
print(orders.find_one({"_id": "o1"})["lines"][0]["qty"])
orders.create_index([("buyer", 1), ("seq", -1)])
recent = orders.find({"buyer": "u7"}, {"state": 1, "seq": 1})
print(list(recent.sort("seq", -1).limit(1)))
```

`insert_many` 接收一个列表，每对最外层花括号是一张订单。`find_one` 的条件是文档编号等于 o1，找到后依次取明细、第一条、数量，看到 2。若编号不存在会返回 None，真实代码要先判断再取字段。

`create_index` 创建一份依次按买家和序号组织的辅助查找结构。列表中每个小括号是一个二元组，第一项是字段名，第二项是方向，1 升序，-1 降序。最终是否采用索引由数据库决定。

`find` 的第一个字典说要哪些订单，第二个说返回哪些字段，第二个字典里的 1 表示包含该字段。默认还带 _id。结果先是一个可以向数据库分批获取记录的游标。`sort("seq", -1)` 要求序号大的在前，`limit(1)` 只取一条，`list(...)` 真正读出这一条。看到的是 o2、pending、2，不含 lines。这里 seq 恰好唯一，真实业务中相同序号还应约定第二排序条件。

## 将一张订单从待付款改成已付款

```python
for attempt in [1, 2]:
    result = orders.update_one(
        {"_id": "o1", "state": "pending"},
        {"$set": {"state": "paid"}}
    )
    print(attempt, result.matched_count, result.modified_count)
```

`update_one` 先接收匹配条件，再接收要做的修改。第一个字典的两个条件必须都成立。第二个字典里的 `"$set"` 是数据库认识的更新操作符，表示设置指定字段，其他字段都保留。两轮输入完全相同。

| 第几轮 | 原状态 | 能否匹配 | 修改后 | 打印 |
| --- | --- | --- | --- | --- |
| 1 | pending | 能 | paid | 1 1 1 |
| 2 | paid | 不能 | paid | 2 0 0 |

把旧状态也放在同一次写入的条件里，才能避免两次都把同一笔从 pending 推进到 paid。匹配 0 行也可能是编号不存在，必要时按编号再查。这只是一份订单状态演示，真正的支付还要校验支付结果、去重事件和对账。

## 从两张订单得到两种商品的已付金额

```python
steps = [
    {"$match": {"state": "paid"}},
    {"$unwind": "$lines"},
    {"$group": {"_id": "$lines.sku",
                "total": {"$sum": {"$multiply": ["$lines.qty", "$lines.cents"]}}}},
    {"$sort": {"_id": 1}}
]
for end in range(1, len(steps) + 1):
    print(end, list(orders.aggregate(steps[:end])))
client.close()
```

先只运行一段，再运行前两段，直到四段都运行，直接看到中间结果。`len` 求列表长度，`range(1, 5)` 依次给出 1 到 4，`[:end]` 从开头截到 end 前一项。每次 aggregate 都从原集合重新开始。

1. `$match` 按条件筛选，只留下已付的 o1。
2. `$unwind` 将明细数组展开。现在有两条输入，一条带 A、一条带 B，订单号同为 o1。这里作为值出现的 `"$lines"` 表示取当前文档的 lines 字段。
3. `$group` 把商品码相同的放在一起。这里的 _id 指分组依据。点号表示沿着 lines 再进到 sku。先乘数量和单价，再将每组的乘积相加。得到 A 2200、B 800，暂时不保证顺序。
4. `$sort` 按商品码排序，合计 3000 分。处理完成关闭客户端。结束整个练习时回到第一窗口按 Ctrl+C，数据仍在自己的 local-db 目录中。

<details>
<summary>自己改一次　让 o2 也支付，报表应当怎样变？如何证明没把明细数错当成订单数？</summary>

在 steps 之前补 `orders.update_one({"_id":"o2","state":"pending"}, {"$set":{"state":"paid"}})`。再运行，第一阶段有两张订单，第二阶段展开后有三条明细。最终 A 为 2200 加 1200 等于 3400，B 仍为 800。两笔共 4200。若要数每种商品来自几张不同订单，先按商品和订单号的组合去重，因为同一张订单可能出现两行相同商品。

</details>

[PyMongo 查询](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/crud/query/find/)　·　[更新文档](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/crud/update/)　·　[展开数组](https://www.mongodb.com/docs/manual/reference/operator/aggregation/unwind/)

## 换个情况，自己判断

MongoDB 有三张订单，状态依次为已付、待付、已付，金额是 100、200、300。只算已付收入，应怎样使用聚合？

- **A**　只把已付文档数出来，得到 2 就是收入
- **B**　先匹配已付款订单，再把两张订单金额相加得到 400
- **C**　先不分状态把金额求和，得到 600 后再找已付

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 筛选后只剩第一和第三张。求和处理这两张的金额，100 加 300 等于 400。

**如果你选了 A**　计数回答有几张小票。金额需要读取并加总对应字段。

**如果你选了 C**　一旦把所有状态合成一个总数，已经丢掉哪些金额属于已付的信息。

</details>

---

**继续动手**　[MongoDB 把订单明细嵌入文档，验证付款状态只转移一次](../practice/03-mongo/README.md)　·　[独立完成一道变式](../practice/03-mongo/README.md#try-d0203)

**原始资料**　[mongodb.com](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/)

[← 文档型数据库](document-model.md)　·　[专题目录](README.md)　·　[宽列存储 →](wide-column.md)

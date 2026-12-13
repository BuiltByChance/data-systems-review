# Amazon DynamoDB 从搭配两个键，到一页页取完某天订单

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/06-dynamodb/README.md)　·　[独立练习](../practice/06-dynamodb/README.md#try-d0208)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[类、对象、虚拟环境和依赖安装](basics/python-env.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)

**需要时回看**　[云原生与托管数据库](managed-db.md)　·　[宽列存储](wide-column.md)

店员输入「u7，1 月 10 日」，要返回两张小票，金额 2200 和 1200。程序拿到第一张就给店员报了 2200，数据库也没有报错。错在哪里？先学会看请求怎样找到一批记录，然后看一次响应怎样告诉你还有没有下一页。

## 两个键一起定位一张票

DynamoDB 是 AWS 提供的托管数据库。表里的一条记录叫项目，也常写作 item。项目由带名字的属性组成。主键可以只是一个分区键，也可以再加一个排序键。这里选后者。

| 分区键 buyer | 排序键 day_order | 普通属性 cents |
| --- | --- | ---: |
| u7 | 2025-01-10#01 | 2200 |
| u7 | 2025-01-10#02 | 1200 |
| u7 | 2025-01-11#01 | 800 |
| u8 | 2025-01-10#01 | 300 |

找一单时要给出 buyer 和完整的 day_order。列某人一天的单时，先用等号固定 buyer，再限制 day_order 的开头。这里的井号是我们主动加的分隔符。统一宽度可以让文字比较下 02 在 10 之前。若写成 2 和 10，先比较第一个字符，1 会跑到 2 前面。

## 先不装服务，自己做出两页响应

把下面保存为 `pages.py`，执行 `python pages.py`。这是一个只复现分页规则的 Python 小模型，输入正是前两张票。真实的表和查询在下一步。

```python
first_key = {"buyer":"u7", "day_order":"2025-01-10#01"}
pages = [
    {"Items":[{"cents":2200}], "LastEvaluatedKey":first_key},
    {"Items":[{"cents":1200}]}
]
amounts = []
for page in pages:
    for item in page["Items"]:
        amounts.append(item["cents"])
    cursor = page.get("LastEvaluatedKey")
    print(amounts, cursor)
    if not cursor:
        break
print(sum(amounts))
```

外面的循环每次取一页，里面的循环每次取该页的一条。`get` 没找到字段时给 None。`if not cursor` 在这里表示游标不存在或为空。游标是服务交回的继续读取位置。`break` 结束当前循环。第一次输出列表 [2200] 和包含两个键的字典，第二次列表 [2200, 1200] 和 None，总计 3400。

把第一页的 Items 变成空列表 `[]`，保留游标。运行后第二张仍然要读到，得到 1200。真实查询中，服务可以先评估一批数据再应用过滤表达式，这时可能出现当前页没有符合条件的记录却仍有下一页的情况。

## 用 DynamoDB Local 跑真正的查询

在配套实作 06-dynamodb 中，按其中安装步骤准备 Java 17 或以上和 DynamoDB Local 2.x，在个人隔离的练习环境启动本地服务。启动命令中的 `-jar` 运行 Java 程序，`-inMemory` 只把这次数据放在内存，`-sharedDb` 让这次本地请求用同一数据库，`-port 8426` 指定端口。不对外发布端口。另开终端在该章目录运行 `python -m pip install -r requirements.txt`，再运行 `python local.py`。

打开 local.py 对照。`boto3` 是 AWS 提供的 Python 库。`endpoint_url` 固定为本机地址，演示标识没有云上权限。保留本机地址和假标识。这里不会创建实际云表，也不验证云服务的计费或配额。

1. `db.create_table(...)` 请求建表。`KeySchema` 里 HASH 是分区键，RANGE 是排序键。`AttributeDefinitions` 的 S 表示这两个键是字符串。普通金额属性无需在这个键定义里预先声明。`wait_until_exists()` 等表可用。
2. `create(...)` 封装了 `put_item`。若直接 put 同一个完整键可能覆盖旧项目。这里要求 `attribute_not_exists(buyer)`，检查的是**目标完整主键对应的那条记录**。u7 的第二单排序键不同，因此能写。重发第一单应得到 ConditionalCheckFailedException。程序检查具体错误码，连接不上不能算去重成功。
3. 阅读下方从脚本抽出来的查询条件。这里单独看写法，运行时使用文件中已经定义好的 table 和 Key。

```python
options = dict(KeyConditionExpression=Key("buyer").eq("u7") &
               Key("day_order").begins_with("2025-01-10#"),
               Limit=1, ConsistentRead=True)
```

`Key("buyer")` 指定要比较的键名。`eq` 表示相等，`begins_with` 表示以给定文本开头。这里两个条件对象之间的 `&` 由库定义成组合条件，要求同时成立。`Limit=1` 让每次最多评估一项，便于观察分页。`ConsistentRead=True` 在这张基表上要求强一致读取，几次分页请求仍不保证构成同一个事务快照。

## 从游标走到下一次调用

```python
amounts = []
while True:
    page = table.query(**options)
    amounts.extend(int(x["cents"]) for x in page["Items"])
    cursor = page.get("LastEvaluatedKey")
    if not cursor:
        break
    options["ExclusiveStartKey"] = cursor
```

`while True` 一直循环到 break。两个星号把字典中的名字和值展开成函数的命名参数。`int` 把这次以整分存储的数字转换为整数，`extend` 把本页各金额逐个添到总列表。若有游标，把它原样放进下一次请求的 ExclusiveStartKey，从上次评估结束点之后继续。最后可能还要请求一张空页才能确定读完。若漏了最后一行，会重复取第一页，应先停止程序再改。

<details>
<summary>动手改写　让 u7 次日的 800 也参与，并避免混入 u8 的 300。</summary>

保留 buyer 等值条件，把排序键前缀改为 `"2025-01-"`，现有样本覆盖这个月。将脚本末尾的断言同步调整为 `[2200, 1200, 800]`。结果应为 4200。再把 Limit 调到 2，最终结果应相同。只看第一页仍会漏掉数据。

</details>

[表、项目与主键](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.CoreComponents.html)　·　[分页结束条件](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.Pagination.html)　·　[本地版](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.DownloadingAndRunning.html)

## 换个情况，自己判断

DynamoDB 查询第一批得到金额 2200，响应里还有非空 LastEvaluatedKey。要算当天总额，应怎样处理？

- **A**　保留查询条件，使用返回的续页键继续查到末页再合计
- **B**　第一批正常返回就说明当天只有 2200
- **C**　从最初的条件反复发同一个请求，直到两次金额相同

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** 一页只表示这次读到的一部分。把键作为下一次查询起点，即使遇到过滤后的空页也要检查续页标记。

**如果你选了 B**　成功状态只说明这次请求完成，后续键提示查询还可能有更多结果。

**如果你选了 C**　没有推进起点，很可能只是一再读取首页，甚至把第一批重复相加。

</details>

---

**继续动手**　[DynamoDB 用复合键取某人某日的订单，逐页读完](../practice/06-dynamodb/README.md)　·　[独立完成一道变式](../practice/06-dynamodb/README.md#try-d0208)

**原始资料**　[AWS 文档 · 1](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.KeyConditionExpressions.html)　·　[AWS 文档 · 2](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.CoreComponents.html)

[← 云原生与托管数据库](managed-db.md)　·　[专题目录](README.md)　·　[Google Cloud Firestore →](firestore.md)

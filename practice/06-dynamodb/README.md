# 06　DynamoDB 用复合键取某人某日的订单，逐页读完

[← 上一章](../05-columnar/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-06)　·　[下一章 →](../07-firestore/README.md)

**验收目标**　从两条读取需求设计分区键和排序键，防止重复单覆盖，正确消费分页游标。

**部分实测**　DynamoDB Local 与 boto3，验证条件写入和分页 Query。未访问 AWS 账户，托管容量与费用不在本地验证范围

<details>
<summary>本章文件 · 2 份</summary>

- [local.py](local.py)
- [requirements.txt](requirements.txt)

</details>

<a id="learn-d0207"></a><a id="learn-d0208"></a>

**先读懂这一步**　[云原生与托管数据库](../../learn/managed-db.md)　·　[Amazon DynamoDB](../../learn/dynamodb.md)

<details>
<summary>先修回顾与原始资料 · 云原生与托管数据库 / Amazon DynamoDB</summary>

**云原生与托管数据库（Cloud-native / Managed Database）**　云原生描述系统怎样利用云基础设施扩缩和容错，托管描述服务商承担哪些运维职责。两者可以同时成立，也可独立讨论。

[AWS 文档 · 1](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Introduction.html)　·　[AWS 文档 · 2](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html)　·　[独立练习](#try-d0207)

**Amazon DynamoDB**　DynamoDB 支持简单主键或由分区键和排序键组成的复合主键。对复合主键表发起 `Query` 时，要指定分区键的等值条件，还可限制排序键范围。

[AWS 文档 · 1](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.KeyConditionExpressions.html)　·　[AWS 文档 · 2](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.CoreComponents.html)　·　[独立练习](#try-d0208)

</details>

先列出两个操作。用买家和完整订单键查一单。按同一个买家与日期前缀列出当天订单。托管服务可以负责底层部署与扩缩容等工作，应用仍要决定数据布局、访问边界、热点、读一致性、备份恢复和费用预算。先在本机验证数据契约。

## 启动隔离练习

在自己的隔离测试环境准备 Java 17 以上，按 [AWS 的 DynamoDB Local 文档](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.DownloadingAndRunning.html) 下载并解压 JAR 与本地库。以下使用支持这些参数的 2.x 包。只放在本机隔离网络，不向外发布模拟端口。第一终端在解压目录运行，PowerShell 中保留属性参数周围的引号。

```sh
java "-Djava.library.path=./DynamoDBLocal_lib" -jar DynamoDBLocal.jar -inMemory -sharedDb -port 8426 -disableTelemetry
```

第二终端进入本章执行 `python -m pip install -r requirements.txt` 和 `python local.py`。示例显式指定环回地址和无效的本地演示标识，不需要真实凭据。不要删掉 endpoint_url 后直接运行。停止本地服务即清除这次内存数据。

**[local.py](local.py)**

```python
from uuid import uuid4
import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

# 只使用本地模拟服务，标识值不对应任何云账号。
target = "http://127.0.0.1:8426"
db = boto3.resource("dynamodb", region_name="us-east-1", endpoint_url=target,
                    aws_access_key_id="localdemo", aws_secret_access_key="localdemo")
table = db.create_table(
    TableName="practice_"+uuid4().hex[:12],
    KeySchema=[{"AttributeName":"buyer","KeyType":"HASH"},
               {"AttributeName":"day_order","KeyType":"RANGE"}],
    AttributeDefinitions=[
        {"AttributeName":"buyer","AttributeType":"S"},
        {"AttributeName":"day_order","AttributeType":"S"}
    ],
    BillingMode="PAY_PER_REQUEST"
)
table.wait_until_exists()

def create(buyer, order, cents):
    table.put_item(Item={"buyer":buyer,"day_order":order,"cents":cents},
                   ConditionExpression="attribute_not_exists(buyer)")

create("u7","2025-01-10#01",2200)
create("u7","2025-01-10#02",1200)
create("u7","2025-01-11#01",800)
create("u8","2025-01-10#01",300)
try:
    create("u7","2025-01-10#01",1)
    raise AssertionError("duplicate accepted")
except ClientError as e:
    assert e.response["Error"]["Code"] == "ConditionalCheckFailedException"

options = dict(KeyConditionExpression=Key("buyer").eq("u7") &
               Key("day_order").begins_with("2025-01-10#"),
               Limit=1, ConsistentRead=True)
amounts = []
while True:
    page = table.query(**options)
    amounts.extend(int(x["cents"]) for x in page["Items"])
    cursor = page.get("LastEvaluatedKey")
    if not cursor:
        break
    options["ExclusiveStartKey"] = cursor
assert amounts == [2200,1200]
print(table.name, amounts, sum(amounts))
```

## 按键推算结果

- 表的分区键 buyer 和排序键 day_order 共同唯一标识一条订单。排序键采用统一日期格式、分隔符和补零序号。字符串按字典顺序排序，若要保证 2 在 10 前，不能混用任意位数。
- put_item 若无条件写入同一完整主键，可能覆盖原条目。条件在目标键对应的条目上检查，不会因为分区里已有其他订单就拒绝同一买家的新单。只接受指定的条件失败异常，连接失败不算去重成功。
- Query 指定分区键等值，再用排序键前缀限制日期。这里 Limit=1 是为了强制走分页，直到 LastEvaluatedKey 缺失或为空。不要用返回条数小于预期判断结束，尤其是查询还带后置过滤时。
- 预期得到 [2200, 1200]，共 3400 分。次日的 800 与另一用户的 300 都不能混入。若只拿第一页，会少算 1200。这里对基表使用强一致读，分页之间若有并发改动也不等于获得一张跨页事务快照。

## 独立题

客服现在要按全局订单号找订单，却不知道 buyer。这张表能靠原 Query 直接做到吗？怎样改？

<details>
<summary>设计检查</summary>

缺少分区键就不满足这条 Query 的条件。可以保存全局唯一的订单号，按新的访问方式设计二级索引，或再维护一份订单号到主键的映射。说明新增索引要付出的写入、存储和一致性代价。全局二级索引只提供最终一致读取，若付款后立即核对必须考虑读取路径的要求。

</details>

[条件表达式](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html) · [查询分页](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.Pagination.html) · [boto3 Query](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/dynamodb/table/query.html)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0207"></a>

### 云原生与托管数据库（Cloud-native / Managed Database）

把本地托管数据库模拟实验迁到设计评审，列出哪些证据可复用，哪些要重新测。

<details>
<summary>核对做法与结果</summary>

复用键结构、条件写、分页和重复提交断言。真实账户的身份权限、区域、延迟、容量、限流、备份恢复和费用必须在目标环境另验。模拟器的本地吞吐不能用于生产估算。

[回看讲解](#learn-d0207)

</details>

<a id="try-d0208"></a>

### Amazon DynamoDB

DynamoDB 每页只取一条，列出 u7 在 2025-01-10 的金额，并证明同键重试未覆盖第一单。

<details>
<summary>核对做法与结果</summary>

buyer 等值加排序键前缀，循环把 LastEvaluatedKey 传回 ExclusiveStartKey，直到没有游标。获得 2200 与 1200，共 3400。重复 put 的条件校验失败，原值不变。

[回看讲解](#learn-d0208)

</details>

---

[← 上一章](../05-columnar/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-06)　·　[下一章 →](../07-firestore/README.md)

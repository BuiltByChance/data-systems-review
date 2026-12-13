# Firestore 读取一个文档，再用它的版本保护最后一件库存

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/07-firestore/README.md)　·　[独立练习](../practice/07-firestore/README.md#try-d0209)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[类、对象、虚拟环境和依赖安装](basics/python-env.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)

**需要时回看**　[文档型数据库](document-model.md)　·　[事务](transactions.md)

一件货，甲和乙都看到了「还有 1 件」。两人分别把库存写成 0，并各自添加一张订单。最终库存看上去是对的，却生成了两张订单。我们用 Cloud Firestore 的文档路径和写入条件拦住第二次使用旧数据的操作。

## 认清集合与文档交替出现的路径

Firestore 把数据组织成文档和集合。文档里有带类型的字段，集合里有许多按 ID 区分的文档。看路径 `examples/run7/stock/A`，从左到右两两配对。

| 集合名 | 其中的文档 ID | 这层回答什么 |
| --- | --- | --- |
| examples | run7 | 本次练习用哪个范围 |
| stock | A | 查本次的哪件商品 |

`examples/run7/orders/o1` 指另一份文档，和库存共享前缀。子集合有数据不要求父文档先有字段。删除父文档也不会自动清空子集合。

## 在模拟器创建并读回库存

在配套 07-firestore 文件夹准备 Java 21 和 Firebase CLI。第一窗口执行 `firebase emulators:start --only firestore --project demo-orders-12`。`--only` 限制只开 Firestore，`demo-` 开头的项目名用来本地练习。firebase.json 把服务地址设置为 127.0.0.1 的 8427 端口。以下只向这个地址发送虚构数据，无需实际项目。出现连接错误时先核对端口和模拟器日志。

第二窗口新建 `version.py`，逐段追加，运行 `python version.py`。第一段用 Python 标准库向文档接口发送请求。

```python
import json
from uuid import uuid4
from urllib.request import Request, urlopen
from urllib.error import HTTPError

base = "http://127.0.0.1:8427/v1/"
root = "projects/demo-orders-12/databases/(default)/documents"
prefix = root + "/examples/" + uuid4().hex
book = prefix + "/stock/A"

def request(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = Request(base + path, data=data,
                  headers={"Content-Type":"application/json"})
    with urlopen(req, timeout=8) as result:
        return json.load(result)
```

`base` 指向本机模拟器，`root` 包含项目名、默认数据库名和文档入口。`uuid4().hex` 为每轮生成不同的练习前缀。`body=None` 表示省略第二个参数时请求不带正文。若给字典，dumps 把它转换成 JSON 文本，encode 把文本转换成要发送的字节。这个 Request 没有另写方法，带 data 时默认发 POST，无内容时发 GET。`json.load` 把响应读回为 Python 数据。

```python
def stock(n):
    return {"name":book, "fields":{"left":{"integerValue":str(n)}}}

def commit(writes):
    return request(root + ":commit", {"writes":writes})

commit([{"update":stock(1), "currentDocument":{"exists":False}}])
old = request(book)
print(old["fields"]["left"]["integerValue"])
version = old["updateTime"]
print(version)
```

从里面向外读。`str(1)` 产生文字 `"1"`，Firestore 的 REST 表示用十进制字符串承载这个整数字段。`left` 是字段名，`fields` 装文档所有字段，`name` 指明完整路径。`currentDocument` 是前置条件，`exists: False` 要求目标原本不存在。写入后立刻按完整路径读取，应看到 1 和一串本次生成的更新时间。把这串 updateTime 原样留作版本条件。

## 将两个写入放在一次提交里

```python
def buy(order_id, expected):
    order = {"name":prefix + "/orders/" + order_id,
             "fields":{"sku":{"stringValue":"A"}}}
    commit([
        {"update":stock(0), "currentDocument":{"updateTime":expected}},
        {"update":order, "currentDocument":{"exists":False}}
    ])

buy("o1", version)
try:
    buy("o2", version)
except HTTPError as error:
    print(json.load(error)["error"]["status"])
print(request(book)["fields"]["left"]["integerValue"])
print(request(prefix + "/orders/o1")["fields"])
try:
    request(prefix + "/orders/o2")
except HTTPError as error:
    print(error.code)
```

`buy` 只模拟最后 1 件的情形。它交给 commit 一个包含两项的列表。第一项要求库存版本恰好等于读到的时间，第二项要求这张订单还不存在。commit 保证本批要么都应用，要么都不应用。

- 甲用旧版本成功写入 0 和 o1，库存随之拥有新版本。
- 乙沿用旧版本，条件失败。在模拟器中能看到 FAILED_PRECONDITION 等冲突信息。`except` 让程序接住 HTTP 错误，读取错误内容后继续检查。请核对错误类型，连不上服务和版本冲突的处理不同。
- 最后得到 0、含 A 的字段、404。404 表示 o2 路径没有文档。只核对库存不足以证明第二个写入没有发生。

用 `python commit.py` 跑配套的自动断言。上面每份库存文档仅有一个字段，直接 update 会替换未保留的字段。若文档还含其他信息，应研究字段掩码 updateMask。真实项目还要配置访问权限与规则。本地模拟结果不能替代真实云端的权限、配额和计费验证。

<details>
<summary>变式　初始库存 2，能否只改 stock(1) 这一处就支持两个人各买一件？</summary>

不行。`buy` 把新值写死为 0。应读取库存 n，若 n 大于零，按同一次读取取得的版本提交 `stock(n - 1)` 和订单。第二人收到版本冲突后重新读取、重算，得到 2 到 1 到 0。还要区分请求已成功但响应丢失的情形，用稳定订单号查回结果。SDK 的读写事务可能重跑回调，回调里避免重复触发外部动作。

</details>

[文档数据模型](https://firebase.google.com/docs/firestore/data-model)　·　[提交接口](https://docs.cloud.google.com/firestore/docs/reference/rest/v1/projects.databases.documents/commit)　·　[前置条件](https://docs.cloud.google.com/firestore/docs/reference/rest/v1/Precondition)　·　[事务](https://firebase.google.com/docs/firestore/manage-data/transactions)

## 换个情况，自己判断

Firestore 一次原子提交包含按旧版本扣最后一件库存和新建 o2。别人刚把库存改过，版本条件失败。应当看到什么？

- **A**　系统会无条件绕过旧版本，用 o2 覆盖之前的订单
- **B**　只跳过库存修改，o2 一定照常创建
- **C**　本次扣减与 o2 的创建都不生效

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 两项操作放在同一次原子提交里。前置条件未通过时整批都不能生效。

**如果你选了 A**　条件失败需要重新读状态并重新判断。版本检查不会替程序决定可以超卖。

**如果你选了 B**　这会留下没有成功扣货的订单，恰好违反本例用同一批提交实现的约束。

</details>

---

**继续动手**　[Firestore 在一次原子提交中拦住旧版本写入](../practice/07-firestore/README.md)　·　[独立完成一道变式](../practice/07-firestore/README.md#try-d0209)

**原始资料**　[firebase.google.com](https://firebase.google.com/docs/firestore/data-model)

[← Amazon DynamoDB](dynamodb.md)　·　[专题目录](README.md)　·　[NewSQL 数据库与分布式 SQL →](distributed-sql.md)

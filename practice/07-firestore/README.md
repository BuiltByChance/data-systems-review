# 07　Firestore 在一次原子提交中拦住旧版本写入

[← 上一章](../06-dynamodb/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-07)　·　[下一章 →](../08-tidb/README.md)

**验收目标**　会构造文档路径、读取 updateTime，并验证一组有前置条件的提交是否部分生效。

**部分实测**　Google Cloud Firestore 本地模拟器和 REST。验证前置条件失败、第二笔订单不存在及库存结果。未连接真实云项目

<details>
<summary>本章文件 · 2 份</summary>

- [commit.py](commit.py)
- [firebase.json](firebase.json)

</details>

<a id="learn-d0209"></a>

**先读懂这一步**　[Google Cloud Firestore](../../learn/firestore.md)

<details>
<summary>先修回顾与原始资料 · Google Cloud Firestore</summary>

**Google Cloud Firestore**　Firestore 用集合组织文档，文档可包含字段和子集合。子集合中的每条记录有独立路径，适合持续增长的消息等内容。

[firebase.google.com](https://firebase.google.com/docs/firestore/data-model)　·　[独立练习](#try-d0209)

</details>

使用装有 Firebase CLI 与 Java 21 的隔离环境。进入本目录，查看 [firebase.json](firebase.json) 的回环地址和端口。执行下列命令，仅启动本地 Firestore。demo- 开头的练习 ID 不依赖真实项目。初次启动需要取得模拟器。测试时使用同一模拟器的 Java 发行包直接启动，未登录或创建云账户。

```sh
firebase emulators:start --only firestore --project demo-orders-12
```

另开终端执行 `python commit.py`，只需要 Python 标准库。请求地址固定为本机。每次运行使用新的文档前缀，避免覆盖其他练习。脚本验证的是数据写入规则，本地运行不证明生产权限、配额、索引、费用和并发行为。

**[commit.py](commit.py)**

```python
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from uuid import uuid4

root = "projects/demo-orders-12/databases/(default)/documents"
endpoint = "http://127.0.0.1:8427/v1/"
prefix = root + "/examples/" + uuid4().hex
book = prefix + "/stock/A"
first, second = prefix + "/orders/o1", prefix + "/orders/o2"

def request(path, body=None):
    raw = None if body is None else json.dumps(body).encode()
    req = Request(endpoint + path, data=raw, headers={"Content-Type":"application/json"})
    with urlopen(req, timeout=8) as resp:
        return json.load(resp)

def stock(n):
    return {"name":book, "fields":{"left":{"integerValue":str(n)}}}

def commit(writes):
    return request(root + ":commit", {"writes":writes})

def make_order(path, version):
    return [
        {"update":stock(0),"currentDocument":{"updateTime":version}},
        {"update":{"name":path,"fields":{"sku":{"stringValue":"A"}}},
         "currentDocument":{"exists":False}}
    ]

commit([{"update":stock(1),"currentDocument":{"exists":False}}])
old = request(book)["updateTime"]
commit(make_order(first, old))
try:
    commit(make_order(second, old))
    raise AssertionError("stale version unexpectedly accepted")
except HTTPError as error:
    info = json.load(error)
    assert info["error"]["status"] in ("FAILED_PRECONDITION","ABORTED"), info
    print("conflict", info["error"]["status"])
assert request(book)["fields"]["left"]["integerValue"] == "0"
assert request(first)["fields"]["sku"]["stringValue"] == "A"
try:
    request(second)
    raise AssertionError("partial write")
except HTTPError as error:
    assert error.code == 404
print("stock=0, first order present, second order missing")
```

## 路径先按层拆

每个集合名后面跟一个文档 ID。例如 `examples/<本次编号>/stock/A` 和 `examples/<本次编号>/orders/o1`。Firestore 不要求为每一层父文档先写入占位值。对存在的子集合也不能推断父文档本身一定有数据。删除父文档不会自动清理所有子集合。REST 接口中的字段有类型，integerValue 以十进制字符串表示。

## 两次提交用同一版本会怎样

1. 首次创建库存文档时要求它尚不存在。读一次文档，保存 updateTime。把它看作两个客户端恰好拿到的同一份版本信息。
2. 第一个客户端提交两项写入。库存从 1 改为 0，条件是当前版本仍等于旧版本。订单 o1 要求尚未存在。这两个写入以一次 commit 发送。
3. 第二个客户端仍使用同一旧版本尝试写 o2。即使它也打算把数量写成 0，版本已经变了，提交应失败。检查错误类别，再 GET 确认 o2 为 404。这一步才证明没有留下第二张订单。

示例刻意让库存文档只有一个字段。无更新掩码的 update 可能替换其他字段。扩展到多字段时需用合适的 updateMask。这里是手写前置条件的原子提交。SDK 的读写事务还可能因并发变化而重新执行回调，回调内避免向外部重复发送不可撤销的动作。

## 改写题

初始库存改成 2，让两个用户都尝试借一本。第二次发生冲突时，能否仅把版本换成最新值就直接重发？

<details>
<summary>参考过程</summary>

重读文档，检查当前剩余量，再按新值计算减法。第一次提交 2 → 1。第二次旧版本被拒绝，重新读取 1 后才能提交 1 → 0。每笔使用稳定的订单编号，处理已提交但没收到确认的情况。设置有限次重试，到达上限后返回可解释的冲突，最终核对两张订单与库存守恒。

</details>

[连接模拟器](https://firebase.google.com/docs/emulator-suite/connect_firestore) · [文档模型](https://firebase.google.com/docs/firestore/data-model) · [commit](https://docs.cloud.google.com/firestore/docs/reference/rest/v1/projects.databases.documents/commit) · [前置条件](https://docs.cloud.google.com/firestore/docs/reference/rest/v1/Precondition) · [SDK 事务](https://firebase.google.com/docs/firestore/manage-data/transactions)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0209"></a>

### Google Cloud Firestore

用 Firestore 的旧 updateTime 再提交一次包含库存与第二张订单的写入。分别读回两处。

<details>
<summary>核对做法与结果</summary>

路径交替经过集合与文档。首轮用版本前置条件成功后，复用旧版本的整组原子提交应失败。核实库存未再次减少且第二张订单不存在。不能只看第一份文档。

[回看讲解](#learn-d0209)

</details>

---

[← 上一章](../06-dynamodb/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-07)　·　[下一章 →](../08-tidb/README.md)

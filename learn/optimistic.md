# 乐观事务，先试算，确认时发现别人改过就重新读

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/08-tidb/README.md)　·　[独立练习](../practice/08-tidb/README.md#try-d0303)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[表、行、键、查询和聚合](basics/sql.md)　·　[打开终端、进入目录、读命令、停止服务](basics/terminal.md)

**需要时回看**　[TiDB](tidb.md)　·　[事务](transactions.md)

商品还剩 2 件。甲和乙各自看过一眼，以为都可以写回 1。两人都返回成功，最终却还显示 1 件。两次购买只记录了一次扣减，这叫丢失更新。能不能在写入前知道自己看到的那个 2 是否仍然有效？

## 用版本号手工做一遍

把下列代码存为 `version_stock.py`，执行 `python version_stock.py`。这是单线程、单记录的教学模型，用一个数字表示版本。真实数据库要处理多行、多个节点和失败恢复，具体实现比模型复杂。

```python
row = {"stock": 2, "version": 0}

def read():
    return row["stock"], row["version"]

def submit(snapshot):
    count, seen_version = snapshot
    if row["version"] != seen_version:
        return "conflict"
    if count <= 0:
        return "empty"
    row["stock"] = count - 1
    row["version"] += 1
    return "ok"

a = read()
b = read()
print(a, b)
print(submit(a), row)
print(submit(b), row)
print(submit(read()), row)
```

`read()` 用逗号返回两个数，Python 把它们放进元组。这份取数当时的记录叫快照。`count, seen_version = snapshot` 再按顺序拆开。`!=` 表示不相等。函数里一旦执行 return 就结束，后面不再执行。`+= 1` 表示把当前值加一并写回。

| 调用 | 拿来的库存、版本 | 当前版本 | 结果 | 操作后库存、版本 |
| --- | --- | ---: | --- | --- |
| submit(a) | 2、0 | 0 | ok | 1、1 |
| submit(b) | 2、0 | 1 | conflict | 1、1 |
| submit(read()) | 1、1 | 1 | ok | 0、2 |

最后一行先运行里面的 read，再把新读到的一对值交给 submit。只循环调用 `submit(b)` 永远拿着版本 0，不会凭空变新。再把初始库存从 2 改为 1，最后一次重读后输出 empty。这是业务结果，立即重试不能创造库存。

## 为什么不能在程序中分开比较和写入

上面只有一条执行路线。如果两个真正并行的程序都完成了版本判断，之后才分别改值，仍可能错。需要由数据库保证「检查符合条件并写入」是不可被另一个写入插进来的操作。用关系表模拟时，可将版本和库存条件写进同一个 UPDATE，再检查更新行数。

```sql
CREATE TEMP TABLE current_stock (
  id integer PRIMARY KEY, stock integer, version integer
);
INSERT INTO current_stock VALUES (1,2,0);
UPDATE current_stock SET stock=stock-1, version=version+1
WHERE id=1 AND version=0 AND stock>0 RETURNING stock,version;
UPDATE current_stock SET stock=stock-1, version=version+1
WHERE id=1 AND version=0 AND stock>0 RETURNING stock,version;
```

在上一组的 PostgreSQL 练习连接中运行。第一条返回 1、1。第二条仍要求版本为 0，故没有返回行。读回当前值后，第二次使用版本 1 可以完成扣减。这里是应用自己维护版本列的条件更新。TiDB 配套实作使用数据库提供的乐观事务，检测冲突的责任和报告方式不同。

<details>
<summary>为什么比较库存这个数还不一定够？设它先从 2 降为 1，又被补回 2。</summary>

只拿原数 2 比较，看不出中间改过两次。若每次修改都推进版本，原来的版本 0 就不能通过。是否必须识别这两次变化取决于业务规则。需要重试时限定次数、重新读取全部决策依据，避免在可能被重复执行的逻辑里发第二次邮件或扣第二次款。

</details>

## 换个情况，自己判断

两人都读到库存 2、版本 9。甲先写成库存 1、版本 10。乙仍按版本 9 条件更新，影响 0 行。乙想继续买一件，怎么办？

- **A**　不断重用版本 9 的同一条更新，不再读库存
- **B**　去掉版本条件，把最早算出的 1 强行写回
- **C**　重新读最新库存与版本，重算后再按条件尝试

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 版本冲突说明早先的假设已过期。若确实还剩 1，可按版本 10 试着写成 0。

**如果你选了 A**　版本已经推进到 10。重复旧假设通常仍无法匹配。

**如果你选了 B**　这会抹掉一次应有的扣减。两笔销售成功后库存应从 2 变成 0。

</details>

---

**继续动手**　[TiDB 的两个 UPDATE 都成功，为什么只有一个 COMMIT 成功](../practice/08-tidb/README.md)　·　[独立完成一道变式](../practice/08-tidb/README.md#try-d0303)

**原始资料**　[docs.pingcap.com](https://docs.pingcap.com/tidb/stable/optimistic-transaction/)

[← TiDB](tidb.md)　·　[专题目录](README.md)　·　[CockroachDB →](cockroachdb.md)

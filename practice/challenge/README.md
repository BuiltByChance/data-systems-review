# 改错挑战 · 没有网站订单的书去哪儿了

[专题首页](../../README.md)　·　[技术索引](../index.md)　·　[闭卷自测](../quiz.md)

**目标**　写一条能保留零销量商品的渠道收入报表，对比手算、测试和数据库结果。

**实测**　Python 3.13 与 SQLite。已验证初始实现触发失败，参考实现通过同一套 5 项检查。

## 先复现失败

工作目录 `practice/challenge`。运行环境为 Python 3.10+ 内置的 SQLite。初始文件特意保留了问题，第一次出现失败属于预期。只改 [work.sql](work.sql)，保留 [检查程序](check.py) 作为对照。

图书 A 同时在线上和线下售出，B 只有线下订单，C 没有任何订单。运营要一张完整的网站报表，结果只剩 A，历史收入还跟着今天的售价变化。检查程序会为不同输入重新建库。

```sh
python check.py
```

脚本会自动在内存建表、插入数据并执行你的 SQL。使用 `python check.py --answer` 对照。也可将 `check.py` 中的建表和插入操作复制到本地 SQLite 终端，逐段调试。

## 写下预测后再改

1. `product(sku,price)` 保存当前价，`sale(id,sku,channel,qty,paid)` 保存单笔成交。paid 是成交时每本的单价，单位为分。每笔只有一个 SKU。
2. `work.sql` 只写一条 SELECT，绑定名为 `:channel` 的参数。结果列按 SKU、订单数、件数、收入排列，每个商品一行，升序输出。对无成交的书，后三列都要为 0。
3. 分别预测把渠道条件放在 ON 和 WHERE 对 B、C 有什么影响。再比较 `COUNT(*)` 和 `COUNT(s.id)` 遇到补空行时的值。

**[work.sql](work.sql)**

```sql
SELECT p.sku, COUNT(*), SUM(s.qty), SUM(s.qty * p.price)
FROM product AS p
LEFT JOIN sale AS s ON s.sku = p.sku
WHERE s.channel = :channel
GROUP BY p.sku
ORDER BY p.sku;
```

## 对照答案

<details>
<summary>先尝试自己修好，再展开看原因和参考代码</summary>

从商品表出发，在联接条件里限定交易渠道。左联接对没有匹配项的商品仍提供一行。右表主键只在真正匹配时有值，COUNT 对它计数才对应订单数。SUM 在全空时得到空值，本题的报表语义允许用 0 替代。收入逐单按成交单价相乘再求和。

**[answer.sql](answer.sql)**

```sql
SELECT p.sku,
       COUNT(s.id) AS orders,
       COALESCE(SUM(s.qty), 0) AS units,
       COALESCE(SUM(s.qty * s.paid), 0) AS revenue
FROM product AS p
LEFT JOIN sale AS s
       ON s.sku = p.sku AND s.channel = :channel
GROUP BY p.sku
ORDER BY p.sku;
```

</details>

## 再加一条测试

新增两笔价格和数量都相同、订单号不同的订单。验证 `SUM(DISTINCT ...)` 会错误地合并两笔真实交易。再将相同数据放进 PostgreSQL，调整参数语法后核对结果。

[SQLite 联接、过滤与分组](https://www.sqlite.org/lang_select.html)　·　[聚合函数](https://www.sqlite.org/lang_aggfunc.html)

**回到对应章节**　[01-postgres](../01-postgres/README.md)　·　[02-innodb](../02-innodb/README.md)

---

**全部文件**　[answer.sql](answer.sql)　·　[check.py](check.py)　·　[work.sql](work.sql)

[专题首页](../../README.md)　·　[技术索引](../index.md)　·　[闭卷自测](../quiz.md)

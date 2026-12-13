# 04　让缓存承担可重建的工作

[← 上一章](03-distributed-sql.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-04)　·　[下一章 →](05-messaging.md)

> 详情页从 200 毫秒降到 10 毫秒后，为什么用户仍可能看到昨天的价格？

<a id="term-01"></a>

## 键值型存储（Key-value Store）

**第一次学**　[键值型存储，给一份价格取个能找回来的名字](https://github.com/BuiltByChance/cache-search-practice/blob/main/learn/key-value.md)

**边做边看**　[13.01　在 Redis 与 Memcached 复现一次旧价格回填](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#learn-d0401)　·　[独立练习与参考解法](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#try-d0401)

系统通过唯一键直接定位一个值。值可以是序列化的内容，也可以是引擎支持的数据结构。常用读取条件决定键中应该放哪些信息。

**例子**　同一商品有中英文两份介绍，用 `product:42:zh` 和 `product:42:en` 分别定位，避免两个版本互相覆盖。

**辨析**　若需求变成“搜索所有标题含咖啡的商品”，只知道商品编号与语言的键很难直接回答，需要另建检索结构。

**合上笔记想一想**　为什么按编号读取的键不能顺便解决按标题搜索？

原始资料　[redis.io](https://redis.io/docs/latest/develop/using-commands/keyspace/) · [docs.memcached.org](https://docs.memcached.org/)

<a id="term-02"></a>

## 缓存（Caching）

**第一次学**　[缓存能少查几次数据库，为什么命中时反而可能拿错价格](https://github.com/BuiltByChance/cache-search-practice/blob/main/learn/caching.md)

**边做边看**　[13.01　在 Redis 与 Memcached 复现一次旧价格回填](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#learn-d0402)　·　[独立练习与参考解法](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#try-d0402)

缓存把重复访问且可重建的结果保存在读取成本更低的位置。命中率表示从缓存直接得到结果的请求占比，过期和淘汰会引发重新加载。

**例子**　1000 次详情请求有 950 次命中，在每次未命中都回源一次的简化条件下，命中率为 95%，数据源承担 50 次查询。

**辨析**　命中率无法说明结果是否新鲜。还需测量过期时间、允许的陈旧程度和未命中时的响应延迟。

**合上笔记想一想**　命中率升到 99% 后，为何仍要跟踪数据更新多久才能被用户看到？

原始资料　[AWS](https://aws.amazon.com/caching/) · [Microsoft Learn](https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside)

<a id="term-03"></a>

## 旁路缓存（Cache-Aside）

**第一次学**　[旁路缓存，为什么数据库改完、缓存也删了，还是能看到旧价格](https://github.com/BuiltByChance/cache-search-practice/blob/main/learn/cache-aside.md)

**边做边看**　[13.01　在 Redis 与 Memcached 复现一次旧价格回填](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#learn-d0403)　·　[独立练习与参考解法](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#try-d0403)

由应用先查缓存，未命中时从数据源读取并回填。写入时常先提交数据库更新，再删除对应缓存，让后续请求按需加载。

**例子**　若先删除缓存，再更新数据库，并发读可能赶在更新前读到旧价并写回。反过来先更新再删除，可缩短这一类旧值驻留的时间。

**辨析**　即使先更新再删除，之前开始的慢查询也可能最后回填旧数据。过期策略与一致性要求仍需单独设计。

**合上笔记想一想**　采用先更新后删除，为什么仍然可能短暂读到旧价格？

原始资料　[Microsoft Learn](https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside)

<a id="term-04"></a>

## Redis

**第一次学**　[Redis 从四条命令到只允许第一位领取，再做一张排行榜](https://github.com/BuiltByChance/cache-search-practice/blob/main/learn/redis.md)

**边做边看**　[13.01　在 Redis 与 Memcached 复现一次旧价格回填](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#learn-d0404)　·　[独立练习与参考解法](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#try-d0404)

Redis 是以内存为主的数据结构存储，可以缓存结果，也可以通过有序集合等结构直接维护业务数据。有序集合里的成员唯一，按分值排序。

**例子**　先执行 `ZADD rank 10 alice`，再执行 `ZADD rank 12 alice`，集合仍只有一个成员，分值变为 12。

**辨析**　若排行榜能从比赛记录重建，可以按缓存运营。若这里保存唯一记录，就要评估 RDB 快照、AOF 日志和故障后可接受的数据损失。

**合上笔记想一想**　把分数改为 12 后成员数会增加吗？如果该记录不可重建，还需考虑什么？

原始资料　[redis.io · 1](https://redis.io/docs/latest/develop/data-types/sorted-sets/) · [redis.io · 2](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/)

<a id="term-05"></a>

## Memcached

**第一次学**　[Memcached 用一张版本标记拒绝过期的加价](https://github.com/BuiltByChance/cache-search-practice/blob/main/learn/memcached.md)

**边做边看**　[13.01　在 Redis 与 Memcached 复现一次旧价格回填](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#learn-d0405)　·　[独立练习与参考解法](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/01-cache/README.md#try-d0405)

Memcached 在内存中按键保存小块数据，适合缓存查询结果和渲染片段。应用负责把对象编码为值，并在未命中时重新生成。

**例子**　缓存个人简介时设置 600 秒有效期。用户更新简介后主动删除对应键，下次读取就会重新从数据库加载。

**辨析**　基础文本协议中，超过 30 天的过期参数按 Unix 时间戳解释。直接传入 31 天的秒数可能让条目立刻过期。

**合上笔记想一想**　为条目设置 31 天寿命时，为什么单纯把天数乘以 86400 可能出错？

原始资料　[docs.memcached.org · 1](https://docs.memcached.org/userguide/) · [docs.memcached.org · 2](https://docs.memcached.org/protocols/basic/)

## 串联练习

回到本章开头的问题，先画出或口述你的处理步骤。

<details>
<summary>对照一个具体场景</summary>

假设数据库价格已从 80 更新为 90，缓存中的 80 还剩 30 秒才过期。先预测命中时的页面价格，再使该键失效并重新请求。无并发写入时应依次看到 80 和 90，第二次请求还会把 90 写回缓存。

</details>

[← 上一章](03-distributed-sql.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-04)　·　[下一章 →](05-messaging.md)

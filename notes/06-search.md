# 06　把全文检索与精确筛选分开

[← 上一章](05-messaging.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-06)　·　[下一章 →](07-distributed-storage.md)

> 顾客输入一串词，为什么商品能搜到，整段标题的精确查询却可能没有结果？

<a id="term-01"></a>

## 搜索引擎（Search Engine）

**第一次学**　[搜索引擎怎样从三个书名里找出一句完整短语](https://github.com/BuiltByChance/cache-search-practice/blob/main/learn/search-engine.md)

**边做边看**　[13.02　从三条标题手算一次倒排索引](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/02-index/README.md#learn-d0601)　·　[独立练习与参考解法](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/02-index/README.md#try-d0601)

全文检索通常先用分析器切分并规范化文本，再建立从词项到文档的倒排索引。查询时用适配的分析器得到词项，查找候选文档并计算相关性。

**例子**　若两件商品标题都含 `Blue`，分析器将其转为小写，则词项 `blue` 会指向两个文档编号。检索时可直接利用这份对应关系。

**辨析**　分词与大小写规则会改变入索引的词项。核查漏搜时，先对照文档和查询各自产生的词项。

**合上笔记想一想**　原文中能看见某个词，为什么搜索时仍可能找不到？

原始资料　[docs.opensearch.org](https://docs.opensearch.org/latest/analyzers/) · [elastic.co](https://www.elastic.co/docs/solutions/search/full-text/how-full-text-works)

<a id="term-02"></a>

## Elasticsearch

**第一次学**　[Elasticsearch 搜标题、查编号、卡价格上限，三件事为什么用三种写法](https://github.com/BuiltByChance/cache-search-practice/blob/main/learn/elasticsearch.md)

**边做边看**　[13.03　Elasticsearch 把搜索框和筛选条件拆开](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/03-elastic/README.md#learn-d0602)　·　[独立练习与参考解法](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/03-elastic/README.md#try-d0602)

Elasticsearch 的 `match` 会分析输入文本再查询，`term` 面向已经写入索引的精确词项。字段映射决定了原始内容会怎样进入索引。

**例子**　标题 `Blue Mug` 按标准分析器存入 `text` 字段后形成 `blue` 和 `mug`。用整个 `Blue Mug` 做 `term` 查询通常找不到这条记录。

**辨析**　对商品编号或需完整匹配的字符串，可准备 `keyword` 字段并核对规范化配置。标题关键词检索通常选 `match`。

**合上笔记想一想**　精确查编号和全文查标题，为何应当选不同的字段映射？

原始资料　[elastic.co](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-term-query)

<a id="term-03"></a>

## Apache Solr

**第一次学**　[Apache Solr 列表只显示一本，为什么旁边两个分类各有一本](https://github.com/BuiltByChance/cache-search-practice/blob/main/learn/solr.md)

**边做边看**　[13.04　Solr 给搜索结果增加书架分类数](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/04-solr/README.md#learn-d0603)　·　[独立练习与参考解法](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/04-solr/README.md#try-d0603)

Solr 的分面检索（Faceting）在查询匹配的文档范围内，按字段值等条件分类并统计各组数量，常用于结果页的筛选栏。

**例子**　搜到 10 个杯子，按品牌字段分面，得到 A 品牌 6 个、B 品牌 4 个。再筛选现货后，分面计数会随结果范围改变。

**辨析**　若一个商品有多个标签，它可以同时进入多个分面桶。直接把各桶计数相加可能超过匹配文档总数。

**合上笔记想一想**　只有 10 个商品，为什么标签分面的计数之和可以达到 15？

原始资料　[solr.apache.org](https://solr.apache.org/guide/solr/latest/query-guide/faceting.html)

<a id="term-04"></a>

## OpenSearch

**第一次学**　[OpenSearch 给旧书库增加书名精确查找，切换后还可以切回来](https://github.com/BuiltByChance/cache-search-practice/blob/main/learn/opensearch.md)

**边做边看**　[13.05　OpenSearch 给已有标题增加精确匹配，并演练回滚](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/05-opensearch/README.md#learn-d0604)　·　[独立练习与参考解法](https://github.com/BuiltByChance/cache-search-practice/blob/main/practice/05-opensearch/README.md#try-d0604)

OpenSearch 的 `bool` 查询组合多个条件。`must` 要求匹配并参与评分，`filter` 限制范围且不计分，`should` 可表达偏好或按设置要求满足一定项数。

**例子**　检索蓝色杯子，用 `must` 查标题，用 `filter` 排除无库存项，用 `should` 给偏好品牌加分。其他在售品牌仍可能入选。

**辨析**　已有 `must` 或 `filter` 时，默认可以不满足任何 `should`。若至少要匹配一个偏好条件，应显式设置 `minimum_should_match` 为 1。

**合上笔记想一想**　只加了品牌偏好，为什么仍会看到别的品牌？

原始资料　[docs.opensearch.org](https://docs.opensearch.org/latest/query-dsl/compound/bool/)

## 串联练习

回到本章开头的问题，先画出或口述你的处理步骤。

<details>
<summary>对照一个具体场景</summary>

用标准分析器索引两条标题 `Blue Mug` 和 `Blue Pen`，库存分别为 0 和 2。查询词 `blue` 应命中两条，再加库存大于零的过滤后仅剩笔。比较过滤前后的分类计数，解释计数变化来自哪里。

</details>

[← 上一章](05-messaging.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-06)　·　[下一章 →](07-distributed-storage.md)

# 07　从大文件到按键查询

[← 上一章](06-search.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-07)　·　[下一章 →](08-compute.md)

> 每天有几十亿条访问日志，如何分别解决原始文件存放、全量汇总和在线点查？

<a id="term-01"></a>

## Google 文件系统（GFS，Google File System）

**第一次学**　[Google 文件系统 GFS，读 7 个字节为什么可能访问两个块](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/learn/gfs.md)

**边做边看**　[15.01　读日志文件和查某个人的历史，各需要什么索引](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/01-models/README.md#learn-d0701)　·　[独立练习与参考解法](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/01-models/README.md#try-d0701)

Google 的 GFS 论文描述了面向大文件的分布式存储。主节点管理元数据，文件切为大块，块服务器在多台机器保存副本来应对故障。

**例子**　读取一段日志时，客户端先向主节点获取块标识和副本位置，再直接从相应块服务器传输文件内容。

**辨析**　把全部文件内容经由主节点转发会造成瓶颈。论文里的设计将数据传输与元数据管理分开，侧重批量吞吐。

**合上笔记想一想**　读取 1 GB 文件的实际内容时，主节点和块服务器各做什么？

原始资料　[Google Research](https://research.google/pubs/the-google-file-system/)

<a id="term-02"></a>

## MapReduce

**第一次学**　[MapReduce 用七行访问日志亲手走过映射、归组与汇总](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/learn/mapreduce.md)

**边做边看**　[15.02　Hadoop 用 HDFS 存日志，让 MapReduce 按用户汇总](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/02-hadoop/README.md#learn-d0702)　·　[独立练习与参考解法](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/02-hadoop/README.md#try-d0702)

MapReduce 是批处理编程模型。Map 将输入转换为中间键值对，框架在 Shuffle 阶段把相同键的数据归组，Reduce 处理每组并生成结果。

**例子**　统计访问量时，每次访问输出 `(页面, 1)`。不同机器输出的 A 页面记录会被送给负责 A 的归约任务，得到总次数。

**辨析**　一个大热页面可能使某个归约任务独自承担大量数据。如果运算允许局部合并，可在传输前先做局部计数。

**合上笔记想一想**　为什么只增加归约任务数量未必能消除单个热门键造成的拖慢？

原始资料　[Google Research](https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/) · [hadoop.apache.org](https://hadoop.apache.org/docs/stable/hadoop-mapreduce-client/hadoop-mapreduce-client-core/MapReduceTutorial.html)

<a id="term-03"></a>

## Google Bigtable

**第一次学**　[Google Bigtable，想查的是哪一天，还是那一天的哪次修正](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/learn/bigtable.md)

**边做边看**　[15.01　读日志文件和查某个人的历史，各需要什么索引](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/01-models/README.md#learn-d0703)　·　[独立练习与参考解法](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/01-models/README.md#try-d0703)

原始 Bigtable 论文把数据表示为稀疏、有序的多维映射。行键、列标识和时间戳共同定位单元版本，相邻行键有利于连续范围读取。

**例子**　以页面编号为行键，在同一内容列下写入两个采集时间的快照。保留两个版本时，查询可以区分上周和本周的页面内容。

**辨析**　时间戳区分版本，行键决定数据邻近关系。若把单调递增时间放在行键最前面，集中写入容易形成热点。

**合上笔记想一想**　要保存网页历史版本，同时让相邻页面便于扫描，应分别考虑哪两个维度？

原始资料　[Google Research](https://research.google/pubs/bigtable-a-distributed-storage-system-for-structured-data/) · [docs.cloud.google.com](https://docs.cloud.google.com/bigtable/docs/schema-design)

<a id="term-04"></a>

## Apache Hadoop

**第一次学**　[Apache Hadoop 一份访问日志怎样进入 HDFS，再变成三行统计](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/learn/hadoop.md)

**边做边看**　[15.02　Hadoop 用 HDFS 存日志，让 MapReduce 按用户汇总](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/02-hadoop/README.md#learn-d0704)　·　[独立练习与参考解法](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/02-hadoop/README.md#try-d0704)

Hadoop 提供一组分布式基础组件。HDFS 负责存储文件，YARN 管理集群资源并调度作业，Hadoop MapReduce 负责并行批处理。

**例子**　网站按天把日志写到 HDFS。夜间作业向 YARN 申请资源，由 MapReduce 任务读取日志、聚合访问量并把结果写回 HDFS。

**辨析**　作业排队时先看资源调度，文件缺块时先看存储，单组数据处理很慢时再检查键分布。三类问题对应不同组件。

**合上笔记想一想**　日志可读、计算代码也未启动，但作业一直等待资源，应先看哪个组件？

原始资料　[hadoop.apache.org · 1](https://hadoop.apache.org/) · [hadoop.apache.org · 2](https://hadoop.apache.org/docs/stable/hadoop-mapreduce-client/hadoop-mapreduce-client-core/MapReduceTutorial.html)

<a id="term-05"></a>

## Apache HBase

**第一次学**　[Apache HBase，明明写了五次为什么有时只看到一行](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/learn/hbase.md)

**边做边看**　[15.03　HBase 用行键查连续两天，用版本查修正前的数值](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/03-hbase/README.md#learn-d0705)　·　[独立练习与参考解法](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/03-hbase/README.md#try-d0705)

HBase 是受 Bigtable 启发的分布式宽列数据库，常用 HDFS 存储底层文件。行按行键字典序组织，连续的行键范围由不同 Region 管理。

**例子**　若行键形如 `site42#2026-06-01`，指定网站前缀后可以连续扫描该站点的数据，并按固定格式日期排列。

**辨析**　只把递增时间放在行键开头，写入可能集中在末尾的 Region。增加散列前缀有助于分散流量，但范围查询可能要合并多个扫描结果。

**合上笔记想一想**　给行键加散列前缀为什么可能让写入更均衡、读取却更复杂？

原始资料　[hbase.apache.org](https://hbase.apache.org/book.html)

## 串联练习

回到本章开头的问题，先画出或口述你的处理步骤。

<details>
<summary>对照一个具体场景</summary>

在纸上用两块日志模拟计算，第一块有 A、B，第二块有 A、A。存储层保留两块，Map 阶段输出四个键值对，按键归组并求和得到 A 为 3、B 为 1。把汇总值按页面和日期写入宽列表，线上查询 A 时就不用重扫日志。

</details>

[← 上一章](06-search.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-07)　·　[下一章 →](08-compute.md)

# 08　从批量计算到模型训练

[← 上一章](07-distributed-storage.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-08)　·　[动手实验 →](../lab/README.md)

> 清洗访问日志与训练预测模型分别用到哪些计算能力？

<a id="term-01"></a>

## Apache Spark

**第一次学**　[Apache Spark 先用四个数字启动计算，再做七行日志的用户报告](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/learn/spark.md)

**边做边看**　[15.04　Spark 用两份分区计算用户特征并复用中间结果](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/04-spark/README.md#learn-d0801)　·　[独立练习与参考解法](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/04-spark/README.md#try-d0801)

Spark 是分布式计算引擎。应用可把数据分区交给多个执行进程处理，并用转换和行动操作组织计算，在重复使用同一批结果时选择持久化。

**例子**　对同一批清洗后的访问记录，先统计总量，再按页面聚合。若两次计算都要用到清洗结果，可持久化这份中间数据来减少重算。

**辨析**　持久化会消耗内存或磁盘。仅使用一次且计算很便宜的中间结果，缓存开销可能超过收益。

**合上笔记想一想**　同一段日志清洗流程，为什么在两次下游统计时更值得考虑缓存？

原始资料　[spark.apache.org](https://spark.apache.org/docs/latest/rdd-programming-guide.html)

<a id="term-02"></a>

## 弹性分布式数据集（RDD）

**第一次学**　[RDD 到底保存了什么，为什么写了 map 还看不到结果](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/learn/rdd.md)

**边做边看**　[15.04　Spark 用两份分区计算用户特征并复用中间结果](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/04-spark/README.md#learn-d0802)　·　[独立练习与参考解法](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/04-spark/README.md#try-d0802)

RDD 是 Spark 中按分区组织、可并行处理的容错数据集合。转换操作惰性记录计算关系，行动操作才触发所需计算，丢失的分区可通过依赖关系重新计算。

**例子**　给包含 1、2、3 的 RDD 执行 `rdd.filter(lambda x: x > 1)` 得到新的 RDD。对新对象调用 `count()` 才触发过滤并返回 2。

**辨析**　把巨大结果用 `collect()` 一次带回驱动进程可能耗尽内存。只求总数可直接调用 `count()`。

**合上笔记想一想**　过滤代码已经写好，为什么还看不到任务执行，也不必取回全部数据来计数？

原始资料　[spark.apache.org](https://spark.apache.org/docs/latest/rdd-programming-guide.html)

<a id="term-03"></a>

## 张量（Tensor）

**第一次学**　[张量从一个数开始，亲手画出 3 行 2 列，再查一次形状错误](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/learn/tensor.md)

**边做边看**　[15.05　TensorFlow 从三个用户的特征学回已知公式](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/05-tensorflow/README.md#learn-d0803)　·　[独立练习与参考解法](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/05-tensorflow/README.md#try-d0803)

稠密张量是同一种数据类型的多维数组。秩表示轴的数量，形状列出各轴的长度。输入约定明确了每个轴表达的业务含义。

**例子**　把两名用户的三个浮点特征排成两行三列，得到形状为 `[2, 3]` 的二阶张量。转置后形状为 `[3, 2]`，元素总数仍为 6。

**辨析**　只检查元素数量可能掩盖样本轴和特征轴被调换的问题。整理输入时要同时核对形状与轴的语义。

**合上笔记想一想**　同为 6 个数，为什么 `[2, 3]` 和 `[3, 2]` 可能代表不同的训练输入？

原始资料　[tensorflow.org](https://www.tensorflow.org/guide/tensor)

<a id="term-04"></a>

## TensorFlow

**第一次学**　[TensorFlow 从一次手算的纠错开始，让程序学回两个权重](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/learn/tensorflow.md)

**边做边看**　[15.05　TensorFlow 从三个用户的特征学回已知公式](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/05-tensorflow/README.md#learn-d0804)　·　[独立练习与参考解法](https://github.com/BuiltByChance/bigdata-compute-practice/blob/main/practice/05-tensorflow/README.md#try-d0804)

TensorFlow 支持张量计算与自动微分。训练时用 `tf.GradientTape` 记录涉及被跟踪变量的计算，随后求出损失对各变量的梯度，优化器再据此更新参数。

**例子**　令 `w = tf.Variable(3.0)`，在记录区间内计算 `loss = w * w`。调用 `tape.gradient(loss, w)` 得到 6，单纯求梯度后变量仍为 3。

**辨析**　若损失在记录区间外计算，或中途脱离受跟踪的运算，梯度可能为 `None`。这和导数恰好等于零含义不同。

**合上笔记想一想**　求得梯度后为什么权重还没有变化？返回 `None` 时应先查什么？

原始资料　[tensorflow.org](https://www.tensorflow.org/guide/autodiff)

## 串联练习

回到本章开头的问题，先画出或口述你的处理步骤。

<details>
<summary>对照一个具体场景</summary>

设两条样本各有访问数、停留秒数和点击数。先用 Spark 过滤缺失记录，若都保留，转成稠密浮点张量后形状为 `[2, 3]`。再单独验证标量损失 `L = w²`，在 `w = 3` 时自动求导应得到 6。前者检查数据组织，后者检查求导逻辑。

</details>

[← 上一章](07-distributed-storage.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-08)　·　[动手实验 →](../lab/README.md)

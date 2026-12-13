# 托管数据库与云原生数据库，谁负责让一笔订单第二天还能查到

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/06-dynamodb/README.md)　·　[独立练习](../practice/06-dynamodb/README.md#try-d0207)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[保存、修改和重新打开第一个网页](basics/files.md)

**需要时回看**　[数据库](database.md)　·　[非关系型数据库](nosql.md)

刚做完本地订单实验，店长带来两个问题。电脑周末要关机，顾客还能查到订单吗？今天程序误改了三千笔金额，能恢复到上午十点吗？第一个问题关心服务是否持续可用，第二个关心能否找回较早的正确内容。两者需要不同的准备。

## 用一张责任表分清两个词

**托管**描述职责划分。使用数据库服务时，服务商按产品约定承担服务器运行、软件维护等工作。你可以在云上租一台虚拟机自己安装数据库，此时数据库的补丁、备份和运行仍由你安排。也可以选择由服务商托管同一个数据库引擎。

**云原生**描述设计取向。服务可能从设计时就考虑按需增加容量、分布式存储、节点故障自动恢复、由接口创建资源等。具体能力逐项核对。仅凭这个标签无法知道它支持何种事务，或数据会保留多久。

| 问题 | 托管服务可能承担的工作 | 应用团队仍要明确的决定 |
| --- | --- | --- |
| 怎么放下更多订单 | 管理存储、调整部分容量 | 怎样设计键，哪里会受限，预算是多少 |
| 机器损坏怎么办 | 按配置保留多份数据、切换节点 | 选哪种服务级别，客户端何时重试，怎样防重复 |
| 误改数据怎么办 | 提供备份、时间点恢复等能力 | 是否启用、保留多久、恢复到哪里、怎样核对 |
| 谁能读取 | 验证连接并执行已配置的规则 | 给谁哪些权限，怎样隔离不同顾客 |

## 一个无须云账号的容量练习

假设 100 家店，每店每分钟写 30 张票。假设最忙的那家突然增加到每分钟 3000 张，其他店不变。先别急着把「总量」和「某一处的压力」混成一个数字。在 `load.py` 里写下这些行，运行 `python load.py`。

```python
counts = [30] * 100
for peak in [30, 3000]:
    counts[0] = peak
    all_per_minute = sum(counts)
    busiest = max(counts)
    print(all_per_minute, all_per_minute / 60,
          busiest / all_per_minute)
```

`[30] * 100` 把一个只装整数 30 的列表重复 100 次。`counts[0]` 是第一家，循环分别把它改成 30 和 3000。sum 求总数，max 找最大数，斜杠做除法。平时每分钟 3000，平均每秒 50，单店占百分之一。高峰时每分钟 5970，平均每秒 99.5，最忙的店独自超过一半。这是均值，没告诉我们最忙的一秒。

若所有订单都只按店号作为分区键，这家店的写入可能集中到同一条路径，形成热点。自动扩容也有生效速度、分区规则和配额。加时间段或分桶可以分散请求，但按店查询就要读取多个桶并合并。要靠真实访问模式与压测取舍。

## 把功能名换成验收条件

「有备份」不说明最近十分钟的订单能否找回。先写两句话。最多能丢失最近多久的数据，通常叫恢复点目标 RPO。服务中断后最多多久应恢复，叫恢复时间目标 RTO。假设每小时整点成功备份一次，10:47 误改，暂时没有更细的恢复日志。回到 10:00 会影响后面 47 分钟的交易。只在不同机器上不断复制当前数据，错误的更新也可能被复制。

<details>
<summary>设计题　能丢 5 分钟，须在 30 分钟内恢复。每小时备份能证明达标吗？</summary>

无法保证前者，最坏情况下接近一小时。后者需要计时演练，在隔离位置恢复副本，核对金额和订单数，验证应用能切换，也要计算重放缺失业务事件需要多久。查看目标产品是否支持需要的恢复粒度、保留窗口与费用。后两课的本地模拟器只测试写入与读回逻辑，不能证明这些托管承诺。

</details>

[DynamoDB 托管能力](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Introduction.html)　·　[分区键选择](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html)　·　[恢复目标](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/rel_planning_for_recovery_disaster_recovery.html)

## 换个情况，自己判断

托管数据库能在节点故障后切换副本。今天误把所有订单金额改成 0，这项能力是否足够恢复改动前的数据？

- **A**　只要切换副本，就总能得到误操作之前的状态
- **B**　只要是托管产品，任意日期的旧数据都会永久保留
- **C**　还要核对能恢复到哪些时间点，并验证恢复后的数据

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 副本也可能收到了那次合法执行的错误更新。恢复历史值需要仍有可用的历史记录或备份。

**如果你选了 A**　副本主要帮助继续提供服务，业务上写错的值也可能已复制过去。

**如果你选了 B**　恢复窗口、设置和费用都随具体服务而变。需要按使用的实例确认。

</details>

---

**继续动手**　[DynamoDB 用复合键取某人某日的订单，逐页读完](../practice/06-dynamodb/README.md)　·　[独立完成一道变式](../practice/06-dynamodb/README.md#try-d0207)

**原始资料**　[AWS 文档 · 1](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Introduction.html)　·　[AWS 文档 · 2](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html)

[← 列式存储](columnar.md)　·　[专题目录](README.md)　·　[Amazon DynamoDB →](dynamodb.md)

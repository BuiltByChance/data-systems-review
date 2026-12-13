# 05　分清任务分发、事件留存和顺序

[← 上一章](04-cache.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-05)　·　[下一章 →](06-search.md)

> 一笔订单要生成一张发票，库存系统和统计系统又都想看到订单事件。消息应该怎样交给它们？

<a id="term-01"></a>

## 消息队列（Message Queue）

**第一次学**　[消息队列，先让收银台把一件待办交给记账员](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/learn/message-queue.md)

**边做边看**　[14.01　RabbitMQ 在记账之后、确认之前断开](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/01-rabbitmq/README.md#learn-d0501)　·　[独立练习与参考解法](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/01-rabbitmq/README.md#try-d0501)

生产者把任务交给队列，消费者按处理能力领取任务。多个消费者竞争同一队列时，一次投递通常由其中一个处理，从而让任务并行执行。

**例子**　两台图片处理进程共享一条缩略图队列。处理者在写完文件后才确认消息，若写完就宕机，任务可能被另一台再次领取。

**辨析**　可靠投递仍可能重复执行。可用任务编号判断结果是否已存在，并保证重复执行不会增加额外副作用。

**合上笔记想一想**　为什么只有一个消费者领到一次投递，最终仍可能生成两次缩略图？

原始资料　[rabbitmq.com](https://www.rabbitmq.com/tutorials/tutorial-two-python)

<a id="term-02"></a>

## 事件流（Event Streaming）

**第一次学**　[事件流，计费已经读完了，审计为什么还能从头看](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/learn/event-stream.md)

**边做边看**　[14.02　Kafka 按订单键分区，提交到哪里就从哪里接着读](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/02-kafka/README.md#learn-d0502)　·　[独立练习与参考解法](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/02-kafka/README.md#try-d0502)

事件记录已经发生的事实。以 Kafka 为例，事件按主题分区追加保存，读者可以各自维护读取位置，并在保留范围内重读。

**例子**　库存服务实时读取订单事件，分析程序次日从更早的位置重算报表。前者完成读取后，后者仍能访问保留的记录。

**辨析**　重放受保留时长与清理策略限制。若希望按原样追溯完整历史，应提前确认记录会保留多久、哪些内容会被清理。

**合上笔记想一想**　新报表能否从三个月前的第一条事件重新计算，取决于什么？

原始资料　[kafka.apache.org · 1](https://kafka.apache.org/intro/) · [kafka.apache.org · 2](https://kafka.apache.org/42/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html)

<a id="term-03"></a>

## RabbitMQ

**第一次学**　[RabbitMQ 让同一条付款消息投递两次，账上仍只有 2300 分](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/learn/rabbitmq.md)

**边做边看**　[14.01　RabbitMQ 在记账之后、确认之前断开](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/01-rabbitmq/README.md#learn-d0503)　·　[独立练习与参考解法](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/01-rabbitmq/README.md#try-d0503)

RabbitMQ 将发布方确认与消费方确认分开。前者报告代理对发布的处理，后者告诉代理一条投递已由消费者处理，可以结束跟踪。

**例子**　订单服务收到发布确认时，开票进程可能还未启动。只有消费方成功写入发票后再发送手动确认，才把处理进度与该次投递对应起来。

**辨析**　发布确认无法证明发票已生成。若业务需要查询完成状态，可由开票服务记录结果或发出完成事件。

**合上笔记想一想**　用户收到“消息已发布”时，能否直接显示“开票成功”？

原始资料　[rabbitmq.com](https://www.rabbitmq.com/docs/confirms)

<a id="term-04"></a>

## Apache Kafka

**第一次学**　[Apache Kafka 读取过三条订单事件，重启后怎样恰好再读一条](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/learn/kafka.md)

**边做边看**　[14.02　Kafka 按订单键分区，提交到哪里就从哪里接着读](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/02-kafka/README.md#learn-d0504)　·　[独立练习与参考解法](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/02-kafka/README.md#try-d0504)

Kafka 将主题划成多个分区，分区内记录有顺序和偏移量。普通消费者组把分区分配给组内成员，各组可以单独提交读取进度。

**例子**　一个主题有 3 个分区，同一普通消费者组内有 4 个进程仅订阅该主题。在分配稳定后，至少 1 个进程分不到分区。

**辨析**　跨分区没有天然的全局顺序。若要让同一订单的事件进入同一分区，可采用稳定的订单键和分区策略，并关注分区数变更。

**合上笔记想一想**　为什么从 3 个消费者增加到 4 个未必能提高吞吐量？

原始资料　[kafka.apache.org · 1](https://kafka.apache.org/intro/) · [kafka.apache.org · 2](https://kafka.apache.org/42/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html)

<a id="term-05"></a>

## Apache ActiveMQ（Classic）

**第一次学**　[ActiveMQ Classic 把发送、撤回消费、确认消费分成三笔事务](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/learn/activemq-classic.md)

**边做边看**　[14.03　ActiveMQ Classic 让同一条 JMS 消息经历回滚与确认](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/03-activemq/README.md#learn-d0505)　·　[独立练习与参考解法](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/03-activemq/README.md#try-d0505)

ActiveMQ Classic 在 JMS 模型下提供队列和主题。队列把任务分配给竞争的消费者，主题让相互独立的订阅者各自收到感兴趣的消息。

**例子**　两台打印机共同处理一个队列，可分担面单任务。若审计和通知服务都要订单消息，可分别订阅同一主题。

**辨析**　普通非持久订阅在离线时可能错过消息。需要断线后补收时，应检查持久订阅和消息保留配置。

**合上笔记想一想**　为什么审计和通知服务竞争同一个队列可能导致审计缺项？

原始资料　[activemq.apache.org](https://activemq.apache.org/components/classic/documentation/how-does-a-queue-compare-to-a-topic)

<a id="term-06"></a>

## Apache RocketMQ

**第一次学**　[Apache RocketMQ 发两类订单消息，让记账程序只拿到已付款](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/learn/rocketmq.md)

**边做边看**　[14.04　RocketMQ 让记账组只收到 Paid 标签](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/04-rocketmq/README.md#learn-d0506)　·　[独立练习与参考解法](https://github.com/BuiltByChance/messaging-streams-practice/blob/main/practice/04-rocketmq/README.md#try-d0506)

RocketMQ 的顺序消息通过消息组划定先进先出的范围。生产端要保证同一生产者按顺序发送，消费端也要按序处理，才能保留业务顺序。

**例子**　以订单编号作为消息组，同一生产者依次发送创建、付款、发货。订单 A 和订单 B 可并行，各自保持处理顺序。

**辨析**　多个生产者并发发送同组消息时，系统无法替业务推断哪个操作应当在先。把全部订单塞进一个组还会限制并行度。

**合上笔记想一想**　消息组相同就能恢复两个独立生产者原本想表达的顺序吗？

原始资料　[rocketmq.apache.org](https://rocketmq.apache.org/docs/featureBehavior/03fifomessage/)

## 串联练习

回到本章开头的问题，先画出或口述你的处理步骤。

<details>
<summary>对照一个具体场景</summary>

画一条已支付事件，给库存与统计各建一个独立订阅，再让两台开票进程共同消费一个任务队列。预期两个订阅各看到一次事件，开票任务由一台进程处理。模拟处理完成但确认前宕机，检查重投时能否按订单号避免重复开票。

</details>

[← 上一章](04-cache.md)　·　[目录](../README.md)　·　[本章自测](../quiz.md#test-05)　·　[下一章 →](06-search.md)

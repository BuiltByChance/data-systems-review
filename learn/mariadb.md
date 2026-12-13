# MariaDB 把三条销售记录合成两行，再识别重复上报

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/02-innodb/README.md)　·　[独立练习](../practice/02-innodb/README.md#try-d0107)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[打开终端、进入目录、读命令、停止服务](basics/terminal.md)　·　[表、行、键、查询和聚合](basics/sql.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[进程、日志、端口、磁盘与容器](basics/ops.md)

**需要时回看**　[MySQL 与 InnoDB](mysql-innodb.md)　·　[事务](transactions.md)

同一家店可能有两台收银机。每卖出一笔，收银机只报「商品 A 又卖了 3 件」。你要把消息汇总成每种商品一行。MariaDB 是一个独立演进的关系型数据库系统，许多命令和 MySQL 相似。先用一条真实的累加请求理解兼容到哪里。

## 从客户端和服务器开始

按 [MariaDB 安装说明](https://mariadb.com/docs/server/server-management/install-and-upgrade-mariadb) 准备本机的服务器与命令行客户端。配套使用 MariaDB 10.11。在自己的空白练习库做实验。如果电脑已装 MySQL，请分别使用不同的端口与数据目录。以下假设 MariaDB 监听 3306、数据库为 practice、用户为 learner。登录前用本机的实际值替换。可由练习库管理员在独立的空实例中先执行 `CREATE DATABASE practice;` 并为学习者分配该库的临时表权限。

```sh
mariadb -h 127.0.0.1 -P 3306 -u learner -p practice
```

`-h` 后面是本机地址，`-P` 后面是端口，`-u` 后面是账号，`-p` 表示接着提示你输口令。进入客户端后分段运行以下 SQL。若你拿到的程序叫 mysql，也要先查服务器的版本，客户端能连上并不能证明两边语法完全一样。

```sql
SELECT VERSION(), DATABASE(), @@autocommit;
CREATE TEMPORARY TABLE totals (
  sku VARCHAR(16) PRIMARY KEY, qty INT NOT NULL
) ENGINE=InnoDB;
INSERT INTO totals VALUES ('A',2);
SELECT sku,qty FROM totals;
```

VERSION 返回的文字应含 MariaDB。DATABASE 是当前库。以下按自动提交值 1 演示。我们选择 InnoDB，让写入能参与事务。表是临时的，退出连接时消失。sku 是唯一的商品码，qty 是累计售出件数。先得到 A、2。

## 试着把又卖出的 3 件记进去

直接再插一行相同的 A 会触发重复主键错误。把这句单独试一遍，观察错误后再 SELECT，会发现原来的 2 没变。

```sql
INSERT INTO totals (sku,qty) VALUES ('A',3);
```

此时的业务规则是有 A 就加，没有就创建。给插入语句补上这个分支。

```sql
INSERT INTO totals (sku,qty) VALUES ('A',3)
  ON DUPLICATE KEY UPDATE qty=qty+VALUES(qty);
INSERT INTO totals (sku,qty) VALUES ('B',1)
  ON DUPLICATE KEY UPDATE qty=qty+VALUES(qty);
SELECT sku,qty FROM totals ORDER BY sku;
```

同一条语句里 VALUES 写了两次，分开理解。

- 第一个 `VALUES ('A',3)` 列出准备存入的整行，按括号里的列名一一对应。sku 对应 A，qty 对应 3。
- `ON DUPLICATE KEY UPDATE` 指碰到重复的主键或唯一键时改做更新。本表只有一个主键。
- `qty=qty+VALUES(qty)` 左边是要写回的列。等号右边，单独的 qty 从已有的行读取 2，`VALUES(qty)` 取本次试图插入的 3，相加后写回 5。MySQL 上一篇用 incoming 别名表达后一个数，换数据库时先按版本查语法。
- B 还不存在，直接新增 1。最终依次 A 5 和 B 1。

## 按一次重发，为什么账会错

在同一窗口模拟消息被重发一次。这次包在事务里，方便看完撤销。

```sql
START TRANSACTION;
INSERT INTO totals (sku,qty) VALUES ('A',3)
  ON DUPLICATE KEY UPDATE qty=qty+VALUES(qty);
SELECT qty FROM totals WHERE sku='A';
ROLLBACK;
SELECT qty FROM totals WHERE sku='A';
```

依次得到 8 和 5。主键能保证 A 只有一行，但无法分辨这两条消息是两笔新交易，还是同一笔交易重发。需要另一个能代表「发生过哪件事」的编号。

## 先存事件，再求和

```sql
CREATE TEMPORARY TABLE sales_event (
  event_id VARCHAR(20) PRIMARY KEY,
  sku VARCHAR(16) NOT NULL,
  qty INT NOT NULL CHECK (qty > 0)
) ENGINE=InnoDB;
INSERT INTO sales_event VALUES
  ('s1','A',2),('s2','A',3),('s3','B',1);
SELECT sku,SUM(qty) FROM sales_event GROUP BY sku ORDER BY sku;
```

这张表每行是一笔销售。同一商品可以出现多次，事件号只能出现一次。再运行 `INSERT INTO sales_event VALUES ('s2','A',3);` 会因 s2 重复失败。再次查询总数仍是 5 和 1。业务若要保留汇总表，可把「新事件入库、汇总增加」放到同一事务，事件写入失败就中止并回滚，再比对原事件内容。

<details>
<summary>换一道题　s2 又来了一次，数量却变成了 4。这算一次安全的重试吗？</summary>

不能直接忽略。先查 `SELECT sku,qty FROM sales_event WHERE event_id='s2';`，已有 A、3。编号相同而内容不同，应记录冲突并核对来源。若是另一笔确实发生的新销售，需要新的事件号。若是更正原销售，应采用可追溯的更正规则。重复消息、额外销售、更正销售代表三种含义。

</details>

[MariaDB 客户端](https://mariadb.com/docs/server/clients-and-utilities/mariadb-client/mariadb-command-line-client)　·　[INSERT ON DUPLICATE KEY UPDATE](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/inserting-loading-data/insert-on-duplicate-key-update)

## 换个情况，自己判断

收银机因网络波动把同一笔销售 s8 发了两次。表中只有商品编号唯一，遇到重复就把数量相加。怎样避免同一销售算两遍？

- **A**　按销售事件号判重，再汇总
- **B**　把所有数量相同的销售都视为重复
- **C**　继续只检查商品编号，存在就把数量再加一次

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** 一个商品能发生多笔销售。事件编号区分发生了几件事，重复编号还要核对上报内容是否一致。

**如果你选了 B**　两位顾客可能各买 3 件。同数量无法证明是同一笔销售。

**如果你选了 C**　这只能让商品保留一行。同一条消息再来仍会重复累计。

</details>

---

**继续动手**　[MySQL 与 MariaDB 先对照事务，再对照写入方言](../practice/02-innodb/README.md)　·　[独立完成一道变式](../practice/02-innodb/README.md#try-d0107)

**原始资料**　[mariadb.com](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/inserting-loading-data/insert-on-duplicate-key-update)

[← MySQL 与 InnoDB](mysql-innodb.md)　·　[专题目录](README.md)　·　[非关系型数据库 →](nosql.md)

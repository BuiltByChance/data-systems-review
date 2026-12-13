# MySQL 与 InnoDB，做一笔能部分撤回的出库单

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/02-innodb/README.md)　·　[独立练习](../practice/02-innodb/README.md#try-d0106)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[打开终端、进入目录、读命令、停止服务](basics/terminal.md)　·　[表、行、键、查询和聚合](basics/sql.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[进程、日志、端口、磁盘与容器](basics/ops.md)

**需要时回看**　[结构化查询语言](sql.md)　·　[事务](transactions.md)　·　[MySQL](https://github.com/BuiltByChance/backend-engineering-review/blob/main/learn/mysql.md)

收银员扫描了两件 A，顾客临时又拿一件，结账前说「多拿的那一件先不要」。此时需要保留第一次扣减，同时撤销第二次。你可以在 MySQL 的同一笔事务里给中间状态起个名字。

MySQL 负责接收连接、理解 SQL 和选择执行方式。表实际怎样存储、修改记录时怎样上锁、如何支持事务，是存储引擎要解决的问题。InnoDB 是 MySQL 8.4 的默认存储引擎。在建表末尾明确写出它，便于知道这次依赖了哪些能力。

## 先确认连到哪里

没有本地练习库时先看 [MySQL](https://github.com/BuiltByChance/backend-engineering-review/blob/main/learn/mysql.md) 的安装与建库。下面假设是本机 MySQL 8.4 的练习库 practice，用户 learner 有建临时表权限。若用上篇的 shelf_practice，请换掉最后一个单词。先在系统终端执行。

```sh
mysql -h 127.0.0.1 -P 3306 -u learner -p practice
```

大写 P 后是端口，小写 p 会提示输入口令，practice 是数据库名。在 `mysql>` 提示符后输入下面的 SQL。输入语句之后打分号、回车，输入 `exit` 可退出。以下各段连续用同一个窗口。

```sql
SELECT VERSION(), DATABASE(), @@autocommit;
CREATE TEMPORARY TABLE shelf (
  sku VARCHAR(16) PRIMARY KEY,
  stock INT NOT NULL,
  CHECK (stock >= 0)
) ENGINE=InnoDB;
INSERT INTO shelf VALUES ('A',5), ('B',0);
SHOW CREATE TABLE shelf;
```

`VERSION()` 问服务器版本，`DATABASE()` 问当前选择的库，`@@` 在这里表示读取系统变量。autocommit 通常为 1，表示事务外的单条语句成功后自动提交。下面按 1 讲解。临时表的第一列是最长 16 个字符的商品码。第二列是必填的整数库存，下方 CHECK 限制它不能为负。在最后一条结果中找到 ENGINE，看出这张表用了哪个引擎。

## 让每一步都看得见

```sql
START TRANSACTION;
SELECT stock FROM shelf WHERE sku='A' FOR UPDATE;
UPDATE shelf SET stock=stock-2 WHERE sku='A' AND stock>=2;
SELECT ROW_COUNT() AS changed;
SAVEPOINT after_two;
UPDATE shelf SET stock=stock-1 WHERE sku='A' AND stock>=1;
SELECT stock FROM shelf WHERE sku='A';
ROLLBACK TO SAVEPOINT after_two;
SELECT stock FROM shelf WHERE sku='A';
COMMIT;
```

1. `START TRANSACTION` 开始一笔事务。`FOR UPDATE` 告诉引擎接下来准备修改，按主键找到 A 并做锁定读取，看到 5。这里用临时表，只有自己在看，稍后再转到多人共享的普通表。
2. 第一次 UPDATE 只有在够扣 2 件时才减 2。`ROW_COUNT()` 查看上一条写入报告的影响行数。这里得到 1，含义是一行数据发生了改变。数字 1 与库存还剩几件无关。必须紧接着查，别在两句中间插入别的查询。
3. 现在库存 3。`SAVEPOINT after_two` 记下「扣过两件」这个位置。after_two 是自取的名字。第二次 UPDATE 使库存变成 2。
4. `ROLLBACK TO SAVEPOINT` 只撤回标记以后做的修改。结果又是 3。`COMMIT` 让剩下的改动成为这次事务确认的结果。不要指望回到保存点就释放本事务持有的所有行锁。

再试一次「借 4 件」。

```sql
START TRANSACTION;
UPDATE shelf SET stock=stock-4 WHERE sku='A' AND stock>=4;
SELECT ROW_COUNT() AS changed;
ROLLBACK;
SELECT sku,stock FROM shelf ORDER BY sku;
```

结果 0，然后依次 A 为 3、B 为 0。这里可以确定 0 表示没匹配，因为只要匹配，减 4 就一定会改变值。如果执行的是 `SET stock=3`，原本就为 3 的行也可能报告改变 0 行，必须弄清客户端对匹配行、改变行的计数约定。

## 为什么锁定读取会让另一个人等

把锁理解为数据库暂时保留了修改这条记录的权利。实际锁的范围还取决于索引、条件和隔离级别。这里用已有的唯一主键精确定位一条记录。要亲眼看到等待，跟着配套实作的「两个连接」建立一张普通练习表 order_lock_demo。把两个终端并排，两边都连同一个本机练习库。

| 顺序 | 甲 | 乙 |
| --- | --- | --- |
| 1 | 开事务，用 FOR UPDATE 读取 A，保持窗口 | 先不操作 |
| 2 | 暂停 | 更新同一个 A。语句正在等待 |
| 3 | 在乙等待上限前回滚 | 继续执行，从 5 减到 4 |
| 4 | 再次开启事务并锁 A | 再更新一次。这次让等待超时 |
| 5 | 回滚，释放锁 | 检查事务状态，需要时显式回滚再重试 |

普通 SELECT 在常见隔离级别下可以读取之前已经提交的版本，因此读到旧的 5 也不表示能立刻写入。事务里若等待顾客输入验证码才提交，其他人的修改就可能一直卡着。应缩短持锁时间，并准备好处理超时。锁定读取适合必须先读再做多项决定的场景。若只是扣固定数量，单条带库存条件的 UPDATE 再检查影响行数通常更简单。

## 用一个别名认清「原来有多少」「本次加多少」

另起一个临时表。下面写法用 MySQL 8.0.19 及以上版本。

```sql
CREATE TEMPORARY TABLE totals (
  sku VARCHAR(16) PRIMARY KEY, qty INT NOT NULL
) ENGINE=InnoDB;
INSERT INTO totals VALUES ('A',2);
INSERT INTO totals (sku,qty) VALUES ('A',3) AS incoming
  ON DUPLICATE KEY UPDATE qty=totals.qty+incoming.qty;
SELECT sku,qty FROM totals;
```

第一次存入 A 与 2。第二次尝试插入 A 与 3，碰到主键相同的已有行，于是执行冲突时的更新子句。点号左边说明从哪儿取值。`totals.qty` 是旧的 2，`incoming.qty` 是本次带来的 3，输出 A 与 5。若把第二个 A 改成 B 就会新增一行 B，不会执行加法。

<details>
<summary>独立操作　从新连接和原始 5 件重来，分别想得到 5、3、2，要改哪一行？</summary>

想保留 5，在第二次扣减后执行完整的 `ROLLBACK;` 并结束，不再回到保存点或提交。要 3，按原文执行。要 2，去掉回到保存点的那一句再提交。每次用相同的 SELECT 核对。建普通表、改表等语句可能引发隐式提交，建表准备工作放到业务事务外。

</details>

[InnoDB 锁定读取](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-locking-reads.html)　·　[保存点](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/savepoint.html)　·　[冲突更新与新行别名](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/insert-on-duplicate.html)

## 换个情况，自己判断

在 InnoDB 事务中从 10 扣 2，设保存点 s，再扣 3。执行 ROLLBACK TO SAVEPOINT s 后提交。剩多少？

- **A**　5
- **B**　8
- **C**　10

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 保存点处库存已经是 8。回到保存点只撤销它之后的扣减，提交保留第一次扣减。

**如果你选了 A**　这是第二次扣减刚完成的值，还没考虑回到保存点。

**如果你选了 C**　这是回滚整笔未提交事务时的结果，题中指定了中途的保存点。

</details>

---

**继续动手**　[MySQL 与 MariaDB 先对照事务，再对照写入方言](../practice/02-innodb/README.md)　·　[独立完成一道变式](../practice/02-innodb/README.md#try-d0106)

**原始资料**　[docs.oracle.com](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-autocommit-commit-rollback.html)

[← 事务](transactions.md)　·　[专题目录](README.md)　·　[MariaDB →](mariadb.md)

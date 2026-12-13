# 02　MySQL 与 MariaDB 先对照事务，再对照写入方言

[← 上一章](../01-postgres/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-02)　·　[下一章 →](../03-mongo/README.md)

**验收目标**　扣 2 件、撤销后续 1 件、拒绝超过余量的操作，学会看影响行数并识别两种更新语法。

**实测**　MySQL 8.0、MariaDB 10.11，各自在本机独立实例运行共同脚本和对应方言。两个连接实际验证释放锁后继续、持有到超时两条路径

<details>
<summary>本章文件 · 3 份</summary>

- [maria.sql](maria.sql)
- [mysql.sql](mysql.sql)
- [stock.sql](stock.sql)

</details>

<a id="learn-d0106"></a><a id="learn-d0107"></a>

**先读懂这一步**　[MySQL 与 InnoDB](../../learn/mysql-innodb.md)　·　[MariaDB](../../learn/mariadb.md)

<details>
<summary>先修回顾与原始资料 · MySQL 与 InnoDB / MariaDB</summary>

**MySQL 与 InnoDB**　MySQL 的 InnoDB 引擎支持事务。新连接默认开启自动提交，未显式开启事务时，每条成功的语句各自提交。

[docs.oracle.com](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-autocommit-commit-rollback.html)　·　[独立练习](#try-d0106)

**MariaDB**　MariaDB 是源自 MySQL 的关系型数据库。它支持在插入触发主键或唯一键冲突时改为更新已存在的行，这种写法常用于维护汇总表。

[mariadb.com](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/inserting-loading-data/insert-on-duplicate-key-update)　·　[独立练习](#try-d0107)

</details>

准备本机练习库与可创建临时表的用户。MySQL 例子需要 8.0.19 以上，MariaDB 例子按 10.11 验证。进入本章，用 `mysql -u learner -p practice` 或 `mariadb -u learner -p practice` 打开相应的客户端。先运行 `SELECT VERSION(),@@autocommit;` 核对实际连接，别凭客户端程序名判断服务器。

## 共同使用 InnoDB 事务

两边分别进入新会话运行 `SOURCE stock.sql;`。演示只用临时表，关闭连接即消失。若连接到同一实例，重复运行请另开新会话，避免重名。

**[stock.sql](stock.sql)**

```sql
CREATE TEMPORARY TABLE shelf (
  sku VARCHAR(16) PRIMARY KEY,
  stock INT NOT NULL,
  CHECK (stock >= 0)
) ENGINE=InnoDB;
INSERT INTO shelf VALUES ('A',5),('B',0);
START TRANSACTION;
SELECT stock FROM shelf WHERE sku='A' FOR UPDATE;
UPDATE shelf SET stock=stock-2 WHERE sku='A' AND stock>=2;
SELECT ROW_COUNT() AS changed;
SAVEPOINT first_change;
UPDATE shelf SET stock=stock-1 WHERE sku='A' AND stock>=1;
ROLLBACK TO SAVEPOINT first_change;
SELECT stock FROM shelf WHERE sku='A';
COMMIT;

START TRANSACTION;
UPDATE shelf SET stock=stock-4 WHERE sku='A' AND stock>=4;
SELECT ROW_COUNT() AS refused;
ROLLBACK;
SELECT sku,stock FROM shelf ORDER BY sku;
```

默认单条语句自动提交时，多条相关操作需要显式建立事务。SELECT FOR UPDATE 对匹配记录做锁定读取，示例直接按主键查找。第一条条件 UPDATE 应影响 1 行。ROW_COUNT() 必须紧接想观察的 DML。另一次查询可能改变它。第二次把 3 减到 2，然后只回滚到保存点，所以第一次扣减仍在，提交时余量为 3。

下一笔想借 4 件，条件不匹配，refused 为 0。SQL 已成功执行，业务代码必须处理没有行满足条件的情况。最后 A 3、B 0。不要依赖普通非锁定读取之后的旧数值做覆盖写入。也别把建普通表或修改结构等可能隐式提交的 DDL 混进业务事务。

## 同一个主键再写一次

MySQL 客户端运行 `SOURCE mysql.sql;`。行别名 incoming 代表待插入值，totals.qty 是已有数量。MariaDB 则运行 `SOURCE maria.sql;`，VALUES(qty) 在此更新子句中表示待插入的数量。都应得到 A 5。两边的兼容性按具体版本判断，不要假定某个语法会一直相同。

**[mysql.sql](mysql.sql)**

```sql
CREATE TEMPORARY TABLE totals (
  sku VARCHAR(16) PRIMARY KEY, qty INT NOT NULL
) ENGINE=InnoDB;
INSERT INTO totals VALUES ('A',2);
INSERT INTO totals (sku,qty) VALUES ('A',3) AS incoming
  ON DUPLICATE KEY UPDATE qty=totals.qty+incoming.qty;
SELECT sku,qty FROM totals;
```
**[maria.sql](maria.sql)**

```sql
CREATE TEMPORARY TABLE totals (
  sku VARCHAR(16) PRIMARY KEY, qty INT NOT NULL
) ENGINE=InnoDB;
INSERT INTO totals VALUES ('A',2);
INSERT INTO totals (sku,qty) VALUES ('A',3)
  ON DUPLICATE KEY UPDATE qty=qty+VALUES(qty);
SELECT sku,qty FROM totals;
```

相同数量再次到达会继续累加。按 SKU 能识别已有行，但不能判断两次写入是否属于同一业务事件。如果一条付款消息可能重复到达，为事件建立独立唯一编号，并在同一个事务里先去重再累计。

## 两个连接怎样观察锁

临时表仅当前会话可见，做这个扩展必须在自己的隔离练习库建立一张普通表。只执行一次以下准备语句。

```sql
CREATE TABLE order_lock_demo(
  sku VARCHAR(16) PRIMARY KEY, stock INT NOT NULL
) ENGINE=InnoDB;
INSERT INTO order_lock_demo VALUES ('A',5);
```

1. 窗口甲执行 `START TRANSACTION;` 和 `SELECT stock FROM order_lock_demo WHERE sku='A' FOR UPDATE;`，暂时不要提交。
2. 窗口乙将本会话等待限制为 `SET SESSION innodb_lock_wait_timeout=4;`，再执行 `UPDATE order_lock_demo SET stock=stock-1 WHERE sku='A' AND stock>0;`。
3. 先在 4 秒内让甲 ROLLBACK，乙应可继续。再重复一次，等到乙超时，最后一定结束甲的事务。乙若在显式事务中也要结束自己的事务，不能假定锁超时等于整笔自动回滚。

## 独立练习

让两次扣减都成功后再执行整个 ROLLBACK，和仅回到保存点相比，余额有何不同？

<details>
<summary>核对</summary>

从全新初始值 5 开始，先减 2 再减 1，事务内为 2。完整回滚回到 5。仅回到第一次变更后的保存点再提交则为 3。用不同的会话检查普通表的可见性，临时表不能据此比较另一个会话的读取。

</details>

[MySQL 锁定读取](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-locking-reads.html) · [保存点](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/savepoint.html) · [MySQL 冲突更新](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/insert-on-duplicate.html) · [MariaDB 冲突更新](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/inserting-loading-data/insert-on-duplicate-key-update)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0106"></a>

### MySQL 与 InnoDB

在 MySQL 的两个连接中演示锁等待，再在单连接里用保存点只撤销最后一次扣减。

<details>
<summary>核对做法与结果</summary>

双连接用共享的练习表，不能用连接私有的临时表。甲在事务内 FOR UPDATE，乙的同一行更新会等。单连接样本按 5 → 3 → 2 → 3 变化，最后扣 4 的影响行数为 0。

[回看讲解](#learn-d0106)

</details>

<a id="try-d0107"></a>

### MariaDB

把 MariaDB 和 MySQL 的同键累加脚本分别放在匹配的服务器版本运行，比较语法与结果。

<details>
<summary>核对做法与结果</summary>

两份临时表以 A=2 起步，传入 3 后都得到 5。MariaDB 示例用 VALUES(qty)，MySQL 示例使用新行别名。再重放一次会到 8，累加语义不保证重试去重。

[回看讲解](#learn-d0107)

</details>

---

[← 上一章](../01-postgres/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-02)　·　[下一章 →](../03-mongo/README.md)

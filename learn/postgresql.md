# PostgreSQL 从连上本机到查出每个渠道卖了多少

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/01-postgres/README.md)　·　[独立练习](../practice/01-postgres/README.md#try-d0105)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[打开终端、进入目录、读命令、停止服务](basics/terminal.md)　·　[表、行、键、查询和聚合](basics/sql.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)　·　[进程、日志、端口、磁盘与容器](basics/ops.md)

**需要时回看**　[数据库](database.md)　·　[关系型数据库](relational.md)　·　[结构化查询语言](sql.md)

上一课把 SQL 交给 Python 内置的 SQLite。现在换成单独运行的 PostgreSQL。你将扮演店员，先把三张小票录入，在一张小票上漏填渠道，再观察筛选结果。最后给表加索引，亲眼看看数据库怎样找行。

## 先分清键盘前后的三个东西

安装包里的 PostgreSQL **服务器**负责读写数据。它可以一直运行，等别的程序发来请求。**客户端**是发请求、收结果的程序，`psql` 是其中一个，网站也可以是另一个客户端。**会话**是某一次连接从建立到断开的这段时间。两个终端各连一次，就是两个会话。

从 [PostgreSQL 下载页](https://www.postgresql.org/download/) 选对应系统。第一次安装需要服务器和命令行工具，记下本机端口、安装时创建的管理角色名和自己设置的密码。已有本机练习实例可以直接用。终端里先试 `psql --version`，这只能证明本机有客户端。若找不到命令，在安装目录的 bin 里寻找 psql。Windows 的 PowerShell 也可以进入该目录，用 `.\psql.exe` 替换后文的 psql。

已有练习账号和库可以跳到第二步。**只在自己新装的本机练习实例**，在系统终端用安装时的管理角色连到初始化时建立的 postgres 库。下例端口 5432，管理角色叫 postgres，按自己安装时的实际值调整。

```sh
psql -X -h 127.0.0.1 -p 5432 -U postgres -d postgres
```

`-X` 忽略个人启动脚本，`-h` 指主机，`-p` 指端口，`-U` 后面是用户名，`-d` 后面是数据库名。角色和库可以同名，它们分别回答「谁来访问」「访问哪一份数据」。提示输入密码时不会回显。连上后提示符通常以 # 或 > 结尾，以下各行在这里逐行输入。

```text
CREATE ROLE learner LOGIN;
\password learner
CREATE DATABASE practice OWNER learner;
\q
```

第一行创建能登录的普通角色，第二行按提示给它设置独立密码，第三行新建空库并指定所有者，最后一行退出。以反斜线开头的是 psql 自己的命令，回车就执行。SQL 用分号结尾。若提示重名就停下，换全新名字并同步改后文，不去改已有账号的密码。日常练习只用普通角色。

## 第一步查询，在终端重新登录

```sh
psql -X -h 127.0.0.1 -p 5432 -U learner -d practice
```

```sql
SELECT current_user, current_database(), version();
```

你应看到 learner、practice 和服务器版本。拒绝连接时先核对服务和端口。认证失败说明已经联系到服务，先核对角色、密码和实际选中的实例。输了一半发现提示符从 `=>` 变成 `->`，常见原因是没输入结束的分号，按 Ctrl+C 可以清空这一轮输入。

## 从最小的表试一遍

下面的 SQL 都在刚才同一个 psql 窗口执行。先建一张只在这条连接中存在的表。

```sql
CREATE TEMP TABLE ticket (
  id integer PRIMARY KEY,
  cents integer NOT NULL CHECK (cents >= 0),
  meta jsonb NOT NULL DEFAULT '{}'::jsonb
);
INSERT INTO ticket (id,cents,meta) VALUES
  (101,2200,'{"channel":"web"}'),
  (102,1200,'{"channel":"store"}');
INSERT INTO ticket (id,cents) VALUES (103,800);
SELECT id,cents,meta FROM ticket ORDER BY id;
```

- `TEMP` 表示临时。括号里的每一段依次写列名、允许什么类型、必须满足什么规则。`integer` 存整数，`PRIMARY KEY` 确保 id 有值且不重复。这里 cents 已经是整张票的金额，以分为单位。
- `meta` 存可选信息。JSON 用一对花括号包一组「名字和值」，双引号围住字符串，冒号分隔名与值。这里整段 JSON 再用 SQL 的单引号包起来，交给 PostgreSQL 解析。`jsonb` 是它用来保存已解析 JSON 的一种类型。
- `DEFAULT` 指定省略这一列时用什么。`'{}'::jsonb` 从左向右读，把文字 `{}` 转成 jsonb 类型的空对象。第三次出票只给两个值，因此能找到 103 的票，却找不到它的 channel。
- 票号和金额每次都要用，直接给它们独立列，就能易于约束、排序和计算。偶尔出现的额外属性才放进 meta。

在 psql 输入 `\d ticket` 可以看列类型、约束和默认值。另开一个 psql 查这张表会报找不到。切回原窗口继续。

## 取出字段再分组

```sql
SELECT id, meta->'channel' AS raw,
       meta->>'channel' AS channel,
       (meta->>'channel') IS NULL AS missing
FROM ticket ORDER BY id;
```

第一行小票的 raw 为 `"web"`，保留 JSON 字符串的双引号。channel 为普通 SQL 文本 `web`。一个箭头 `->` 取 JSON 值，多一个大于号的 `->>` 取文本。103 的这两个结果都是 SQL 的 NULL，psql 默认把它显示为空白。最后一列用 `IS NULL` 问是否缺值，103 为 t，另外两行为 f。不要用 `= NULL` 来判断空值。

```sql
SELECT COALESCE(meta->>'channel','unknown') AS source,
       COUNT(*) AS tickets, SUM(cents) AS total
FROM ticket
GROUP BY source
ORDER BY source;
```

按输出别名 source 分组。store、unknown、web 各一张，分别为 1200、800、2200。把票 103 补成 web 后再查。

```sql
UPDATE ticket SET meta = '{"channel":"web"}'
WHERE id = 103 RETURNING id, meta;
```

`RETURNING` 让这条修改顺便交回改过的行。web 现在有两张，合计 3000。这里的赋值会替换整个 meta，票 103 原来为空才可以这么写。若还要保留其他键，可先学 [jsonb_set](https://www.postgresql.org/docs/18/functions-json.html)。

## 索引改变的是找行的方法

给经常用来查找的金额建一份辅助查找结构，再把问题交给数据库。

```sql
CREATE INDEX ticket_cents_idx ON ticket(cents);
ANALYZE ticket;
EXPLAIN (ANALYZE, BUFFERS)
SELECT id FROM ticket WHERE cents >= 1500;
```

第一行给索引取名，括号指定根据哪一列组织它。第二行收集统计信息。第三行要求在真正运行这条查询时记录执行计划和数据块访问情况。计划里靠前的 `rows=` 是估计值，带 actual 的部分本例实际返回 1 行。`Seq Scan` 表示按表扫描，`Index Scan` 表示借助索引。三行全部看一遍可能更省事，出现前者很正常。计划的毫秒数和缓冲区数字随环境变化。带 ANALYZE 的 EXPLAIN 真会运行后面的语句，这里只用 SELECT。

<details>
<summary>迁移练习　添加一张 500 分、无渠道的票。想分别知道每种渠道的总收入和恰好有渠道的票数，应该数什么？</summary>

执行 `INSERT INTO ticket(id,cents) VALUES (104,500);`。重新执行上面的分组查询，新增 unknown、1、500。再查 `SELECT COUNT(*),COUNT(meta->>'channel') FROM ticket;` 应为 4 和 3。前者数全部票，后者跳过缺失的文本。若先用 COALESCE 补成 unknown 再数，就无法分辨未填写的一张。试完输入 `\q`。

</details>

[psql 手册](https://www.postgresql.org/docs/18/app-psql.html)　·　[建立数据库](https://www.postgresql.org/docs/18/sql-createdatabase.html)　·　[看懂执行计划](https://www.postgresql.org/docs/18/using-explain.html)

## 换个情况，自己判断

在只有三行的 PostgreSQL 表上建立金额索引，执行计划仍写 Seq Scan。首先应怎样解释？

- **A**　规划器可能认为直接看完三行成本更低
- **B**　应该把查询条件删掉，才能让索引开始生效
- **C**　只要看到了 Seq Scan，就能断定建索引失败

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** 索引给了另一种找行的办法。小表、筛选比例和统计信息会影响选择，可结合估算与实际行数判断。

**如果你选了 B**　去掉条件会改变要查询的集合，也很可能需要读取更多行。

**如果你选了 C**　索引存在和本次计划选用它是两个问题，可以分别检查。

</details>

---

**继续动手**　[PostgreSQL 建一份账，解释销量、收入与库存为什么不同](../practice/01-postgres/README.md)　·　[独立完成一道变式](../practice/01-postgres/README.md#try-d0105)

**原始资料**　[postgresql.org](https://www.postgresql.org/docs/current/datatype-json.html)

[← 结构化查询语言](sql.md)　·　[专题目录](README.md)　·　[事务 →](transactions.md)

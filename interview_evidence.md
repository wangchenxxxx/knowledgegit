# 面试证据收集簿

> **当前阶段：收集期，不是汇总期。** 每周把能讲的数字和故事追加进来，等项目全部做完（W18）再统一整理成一份「面试速查卡」。现在只管记录，不追求排版。

## 收集规则

1. **每条证据三件套**：数字（可复现）＋ 出处（哪次运行 / 哪个文件）＋ 一句话版本（30 秒能讲完）。
2. **故事类**用「发现 → 定位 → 修复 → 预防」或 STAR 结构，重点写认知升级，不写流水账。
3. **数字必须能追溯**到源文件、程序输出或数据库查询，不编、不估算。
4. **每周追加，不在整理时改数字**——汇总时只做排版和排序。

## 收集索引

| 周次 | 证据主题 | 核心数字 / 故事 | 状态 | 位置 |
|---|---|---|---|---|
| W1 | 环境搭建与 add.py 踩坑 | 15 个问题（编译期 / 运行期 / 静默失败 / 环境） | ✅ 已记录 | 计划书板块 09 |
| W2 | 批量导入与脏数据治理 | 空值率 10%→0%、重复 5→0；STAR #1 抽函数 | ✅ 已记录 | 本文件下方 |
| W3 | pytest + 并发压测 | 待产 | ⬜ | — |
| W6 | 数据质量规则 | 待产 | ⬜ | — |
| W10 | 对账与数据质量 | 待产 | ⬜ | — |
| W11-18 | 检索 / 生成 / 评测 / 部署 | 待产 | ⬜ | — |

每完成一周，把对应行的状态改成 ✅ 并填好位置；新证据追加到本文件末尾，按 `## Wn 面试证据` 分节。

---

# W2 面试证据

面试时被追问"你的批量导入器做了什么、数据质量怎么保证"，用这份材料回答。所有数字都来自本项目真实运行结果，不是编的。

## 证据一：清洗前后的数字对比

### 一句话版本（30 秒）

"我用 50 行含四类脏数据的 CSV 测试导入器，清洗前空值率 10%、有 5 组重复；清洗后 35 行合法入库，空值率和重复数都降到 0，15 行脏数据全部带原因记进 errors.log。"

### 完整数据表

| 指标 | 清洗前（docs.csv） | 清洗后（documents 表） |
|---|---|---|
| 总行数 | 50 | 38（35 条导入 + 3 条 W1 手工录入） |
| 空标题行数 | 5 | 0 |
| 空值率 | 10.0% | 0.00% |
| `(title, source)` 重复组数 | 5 | 0 |
| 超长标题（>200 字） | 3 | 0 |
| 乱码标题 | 2 | 0 |

### 数字怎么来的（可复现）

**清洗前**——直接统计 CSV，不是估算：

```python
import csv
from collections import Counter
rows = list(csv.reader(open("docs.csv", encoding="utf-8", newline="")))[1:]
empty = sum(1 for r in rows if not r[0].strip())
print("空值率:", empty * 100.0 / len(rows), "%")   # 10.0%
keys = [(r[0], r[2]) for r in rows]
print("重复组:", sum(1 for c in Counter(keys).values() if c > 1))  # 5
```

**清洗后**——查数据库：

```sql
SELECT COUNT(*) AS 总行数,
       SUM(CASE WHEN title IS NULL OR TRIM(title)='' THEN 1 ELSE 0 END) AS 空标题数,
       ROUND(SUM(CASE WHEN title IS NULL OR TRIM(title)='' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS 空值率
FROM documents;
-- 结果：38 | 0 | 0.00

SELECT title, source, COUNT(*) c FROM documents GROUP BY title, source HAVING c > 1;
-- 结果：0 行
```

`clean.py` 程序自己的报告：

```
共 50 行，成功 35 , 跳过 15
跳过明细：空标题 5 / 重复 5 / 超长 3 / 乱码 2
已入库 35 条
```

三处数字互相印证：CSV 统计（15 脏 / 35 净）、程序输出（跳过 15 / 成功 35）、数据库查询（38 = 35 + 3）。

### 去重键为什么选 `(title, source)`

同一篇《建表语句》可能来自课件、也可能来自自己的笔记——这是两份不同来源的知识，不该互相覆盖。只用 `title` 去重会误杀第二份；用组合键允许"同名不同源"共存，只拦"同名又同源"。这个键与建表时的 `UNIQUE(title, source)` 一致，清洗层和数据库层用同一把尺子。

---

## 证据二：STAR #1 —— 抽取 validate 函数

按"发现 → 定位 → 修复 → 预防"讲，这是面试官最爱听的"你踩坑后怎么成长"的故事。

### S（情境）

W2 的 `clean.py` 已经能跑通：50 行脏数据、成功 35、跳过 15。但四个校验 `if` 内联在 `for` 循环里，计划书要求把它抽成独立函数——下一周要给这个函数写 pytest 测试，内联代码没法单独测。

### T（任务）

把校验逻辑抽成 `validate(row)`，返回 `(是否合法, 原因)`，且不能破坏已有的正确数字。

### A（行动）

**第一次抽取失败了。** 我把四段 `if` 搬进函数，但忘了三件事：函数里没解包 `row`（借用了主循环的全局变量）、每个 `if` 只 `append` 没 `return`、末尾无条件 `good.append`。运行结果：

```
共 50 行，成功 50 , 跳过 15     ← 50 + 15 = 65，超过总数 50
```

**发现**：数字自相矛盾，同一行既进了 `good` 又进了 `errors`。

**定位**：逐行追查，找到三个根因——① 没有 `return`，调用方拿不到结果；② 四个 `if` 没有提前退出，脏行继续往下走到 `good.append`；③ 函数依赖外部变量 `title/errors/seen/good`，是"包起来的代码"而不是函数，没法单独测试。

**修复**：按五步重构——

1. 圈定边界：入口是 `row`，出口是 `(bool, reason)`
2. 列出外部依赖：`title/category/source/errors/seen/good`
3. 断线：函数内自己解包 `row`，把 `errors/good/seen` 归还主循环
4. 副作用改 return：`errors.append(...)` → `return False, "原因"`
5. 调用方消费返回值：`ok, reason = validate(row)`

去重留在主循环——它是跨行状态（依赖 `seen`），不属于单行校验；塞进函数会让同一行两次调用结果不同，测试就没法写。

### R（结果）

清洗结果恢复正确：**成功 35、跳过 15，四类原因 5/5/3/2**。函数可脱离主循环单独调用，边界测试验证：标题 199/200 字放行、201 字拦截——`> 200` 的阈值精确。

### P（预防，面试加分项）

- **纯函数原则**：函数只靠参数活着，不碰全局可变状态——同样的输入必须给同样的输出，这是可测试的前提。
- **边界值测试**：W3 写 pytest 时专门测"恰好 200 字"这个边界，off-by-one 最容易藏在这里。
- **原因码归一化**：超长原因原本是 `f"标题超长{len(title)}"`，导致 `Counter` 把一类拆成三类。用 `startswith("标题超长")` 归类后统计恢复 4 类。更彻底的做法是源头就返回固定原因码——一处规范化胜过处处特判。
- **`__main__` 保护**（已完成）：`clean.py` 的执行代码全部放进 `if __name__ == "__main__":`，pytest 可以安全 `from clean import validate` 而不触发读文件和连数据库。实测 import 后 `good/errors/seen` 仍为空。

### 如果面试官追问

**"为什么不用一个函数把清洗和入库都包了？"**
清洗是纯逻辑（输入 CSV 行，输出合法/非法判断），入库有副作用（写数据库）。前者可测、可复用，后者不可。混在一起，测试时就得连真数据库——这是 W3 要把执行代码放进 `if __name__ == "__main__":` 的原因。

**"重跑脚本会不会产生重复数据？"**
不会。入库用 `ON DUPLICATE KEY UPDATE`，撞 `(title, source)` 唯一键时改为更新。实测连跑两次，`documents` 始终 38 行——这就是幂等。

## 证据三：W2 SQL 训练实测（2026-12-09）

### 一句话版本（30 秒）

"我在 50 行原始脏数据上手工写了三条 SQL：算出空标题率 10%、用 `(title, source)` 分组找出 5 组重复、验证 upsert 重跑不会增加行数；又在正式数据上用 LIKE 模糊检索命中 2 条标题含"虚拟环境"的文档。过程中踩了空字符串不是 NULL、ONLY_FULL_GROUP_BY、受影响行数含义三个坑。"

### 四条 SQL 与实测结果

练习数据在 `documents_raw`（`docs.csv` 原始 50 行），正式数据在 `documents`（38 行）。

**1. 空值率**：`COUNT(title)` 返回 50，但空标题实际有 5 行——因为 CSV 里的空标题是空字符串 `''`，不是 `NULL`。用 `NULLIF(TRIM(title), '')` 把空串转成 NULL 后再数：

```sql
select count(*),
       count(*) - count(nullif(trim(title), '')) as blank_title,
       round((count(*) - count(nullif(trim(title), ''))) / count(*) * 100, 1) as blank_rate
from documents_raw;
```

结果：`50 | 5 | 10.0`，与 `clean.py` 跳过明细里的"空标题 5"一致。

**2. 找重复**：只按 `title` 或只按 `source` 都不对，必须按两列的组合分组：

```sql
select left(title, 20) as title_head, source, count(*) as cnt
from documents_raw
group by title, source
having count(*) > 1;
```

结果：5 组，每组 2 行。用子查询加 JOIN 回原表可取到 10 行明细（含 id 和 category），每组内两行的 category 相同。

**3. upsert 的受影响行数**：同一条 `insert ... on duplicate key update` 连跑两次：

| 情况 | 受影响行数 | 含义 |
|---|---|---|
| 第一次插入新行 | 1 | 新插入一行 |
| 第二次，值完全相同 | 0 | 撞键成功，但没有任何列真正改变 |
| 第三次，把 category 改成别的值 | 2 | MySQL 对"触发 update 的 upsert"固定返回 2，实际只改 1 行 |

每次查 `documents` 都是 39 行（38 + 1 条练习行），删除练习行后回到 38——**受影响行数不等于新增行数**，幂等看的是最终状态。

**4. LIKE 模糊检索**：在正式数据 `documents` 上查标题里含"虚拟环境"的文档。

```sql
select * from documents where title like '%虚拟环境%';
```

结果：命中 2 行——id 2「虚拟环境激活、pymysql 安装、cursor 漏括号」和 id 25「Python 虚拟环境激活步骤」。两边都带 `%` 才能同时抓到"词在开头"和"词在中间"两种位置。

### 踩坑与预防

- **空字符串 ≠ NULL**：`COUNT(col)` 会数空串。统计"空值"前先确认数据里到底是 NULL 还是 `''`，统一口径用 `NULLIF(TRIM(col), '')`。
- **ONLY_FULL_GROUP_BY**：在 `GROUP BY title, source` 的查询里 `SELECT id, category` 会报 1055——一组有两行，MySQL 不知道该显示哪行的 id。要么只选分组列和聚合函数，要么用子查询回表取明细。
- **`HAVING` vs `WHERE`**：`WHERE` 在分组前筛行，`HAVING` 在分组后筛组；"重复组"是分组后的条件，只能用 `HAVING`。
- **`LIKE` 的 `%`**：`%` 代表任意长度的字符（含 0 个）。`'%虚拟环境%'` 是"包含"，`'虚拟环境%'` 是"开头是"，`'%虚拟环境'` 是"结尾是"。`LIKE` 做模糊匹配，`=` 要求完全相等——`title = '虚拟环境'` 返回 0 行。

### 补充：clean.py 的结构性异常处理（2026-12-09）

计划书 W2 的验收标准要求"程序不崩"。原 `validate(row)` 第一行 `title, category, source = row` 在遇到列数不对的行时会抛 `ValueError`，整批导入直接中断——这属于"解包"这个动作的结构性错误，不是内容问题。

修复方式是把解包单独放进 `try`：

```python
def validate(row):
    try:
        title, category, source = row
    except (ValueError, TypeError):
        return False, "列数异常"
    # 内容校验保持不变
```

**为什么只包解包这一行，不把整个函数包起来**：内容校验（空标题、乱码、超长）是业务判断，有明确的返回码；把它们包进 `try` 会用异常掩盖逻辑错误，出了问题更难定位。异常只该处理"无法按预期解包"这种结构性意外。

**捕获哪两个异常**：少列或多列 → `ValueError`（解包数量不匹配）；整行为 `None` → `TypeError`（不可迭代）。这两类正是实测中会让程序崩掉的输入。

**归类处理**：主循环统计时，新原因"列数异常"不落入旧的四类分支，会原样计入 `Counter`，`errors.log` 也会照常记录——扩展原因码不用改统计逻辑。

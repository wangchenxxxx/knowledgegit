import csv
from db import get_conn
from collections import Counter

good = []
errors = []
seen = set()

def validate(row):
    # 结构校验：这一行必须正好能拆成 title/category/source 三列
    try:
        title, category, source = row
    except (ValueError, TypeError):
        # 少列、多列、或 row 根本不可迭代 —— 当作脏数据记下来，不让整个程序崩掉
        return False, "列数异常"

    # 内容校验：以下逻辑与异常无关，保持原样
    if not title.strip():
        return False, "标题为空"
    if "\ufffd" in title or "锟斤拷" in title:
        return False, "标题乱码"
    if len(title) > 200:
        return False, f"标题超长{len(title)}"
    return True, ""


if __name__ == "__main__":
    with open("docs.csv", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        next(reader)

        for row in reader:
            ok, reason = validate(row)
            if not ok:
                errors.append((row, reason))
                continue
            key = (row[0], row[2])

            if key in seen:
                errors.append((row, "重复（标题+来源）"))
            else:
                seen.add(key)
                good.append(tuple(row))


    with open("errors.log", "w", encoding="utf-8") as f:
        for row, reason in errors:
            f.write(f"{reason} | {row}\n")

    print("共 50 行，成功", len(good), ", 跳过", len(errors))

    counts = Counter()
    for row, reason in errors:
        if reason.startswith('标题超长'):
            counts['标题超长'] += 1
        else:
            counts[reason] += 1

    print("跳过明细：空标题", counts["标题为空"],
          "/ 重复", counts["重复（标题+来源）"],
          "/ 超长", counts["标题超长"],
          "/ 乱码", counts["标题乱码"])

    sql = """
    INSERT INTO documents (title, category, source)
    VALUES (%s, %s, %s)
    ON DUPLICATE KEY UPDATE
        category = VALUES(category),
        updated_at = CURRENT_TIMESTAMP
    """

    conn = get_conn()
    cursor = conn.cursor()
    cursor.executemany(sql, good)
    conn.commit()
    print("已入库", len(good), "条")
    conn.close()

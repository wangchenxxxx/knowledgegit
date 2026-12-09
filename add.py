from db import get_conn

conn = get_conn()
cursor = conn.cursor()

sql = "INSERT INTO documents (title, category, source) VALUES (%s, %s, %s)"

while(True):
    title = input("标题：")
    if title == "q":
        break
    category = input("分类：")
    source = input("来源：")
    try:
        cursor.execute(sql, (title, category, source))
        conn.commit()
        print("已录入：", title)
    except Exception as e:
        print("已存在或出错，跳过：", e)
conn.close()
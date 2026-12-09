from db import get_conn

conn = get_conn()
cursor = conn.cursor()

sql = "SELECT id, title, category, source, created_at FROM documents"

cursor.execute(sql)
rows = cursor.fetchall()
for x in rows:
    print(f"{x[0]} | {x[1]} | {x[2]} | {x[3]}")

conn.close()
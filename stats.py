from db import get_conn

conn = get_conn()
cursor = conn.cursor()

sql = "SELECT category, COUNT(*) FROM documents GROUP BY category"

cursor.execute(sql)
rows = cursor.fetchall()
for x in rows:
    print(f"{x[0]} | {x[1]}")

conn.close()


from database import get_db_connection

connection = get_db_connection()
cursor = connection.cursor()

cursor.execute("""
UPDATE donations
SET longitude = 78.4867
WHERE id = 1
""")

connection.commit()

print("Restaurant longitude updated successfully!")

cursor.close()
connection.close()

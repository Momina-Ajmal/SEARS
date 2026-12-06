import getpass
from database import get_connection
from services.security import hash_password

username = input("Admin username: ")
email = input("Admin email: ")
password = getpass.getpass("Admin password: ")

conn = get_connection()
cursor = conn.cursor()
cursor.execute(
    """INSERT INTO users
       (first_name, last_name, email, phone_number, username,
        password_hash, role, approval_status)
       VALUES ('System', 'Admin', ?, '0000000', ?, ?, 'admin', 'approved')""",
    email, username, hash_password(password),
)
conn.commit()
conn.close()
print("Admin created.")
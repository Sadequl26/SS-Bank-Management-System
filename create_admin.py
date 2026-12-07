from db_connection import get_connection
from security import hash_password


print("SS Bank - Create Administrator")

username = input("Enter Admin Username: ").strip()
full_name = input("Enter Admin Full Name: ").strip()

password = input("Enter Admin Password: ")
confirm_password = input("Confirm Admin Password: ")

if not username or not full_name:
    print("Username and Full Name are required.")

elif len(password) < 8:
    print("Password must be at least 8 characters.")

elif password != confirm_password:
    print("Passwords do not match.")

else:
    connection = get_connection()

    if connection:
        try:
            cursor = connection.cursor()

            cursor.execute(
                "SELECT user_id FROM users WHERE username = %s",
                (username,)
            )

            if cursor.fetchone():
                print("This username already exists.")

            else:
                password_hash = hash_password(password)

                cursor.execute("""
                    INSERT INTO users
                    (username, password_hash, full_name, role, user_status)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    username,
                    password_hash,
                    full_name,
                    "Admin",
                    "Active"
                ))

                connection.commit()
                print("Admin account created successfully!")

            cursor.close()

        except Exception as error:
            connection.rollback()
            print("Error:", error)

        finally:
            connection.close()
import mysql.connector

def get_connection():
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="subscription_tracker"
    )

    return connection


if __name__ == "__main__":
    try:
        connection = get_connection()
        print("MySQL Connected Successfully!")
        connection.close()
    except Exception as e:
        print("Connection Failed:", e)
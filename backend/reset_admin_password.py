
from getpass import getpass

from app.database.connection import db
from app.auth import hash_password


def reset_admin_password():
    email = "admin@eduglow.com"

    admin = db.users.find_one({
        "email": email,
        "role": "admin"
    })

    if not admin:
        print("Admin account not found!")
        return

    print("EduGlow Admin Password Reset")

    password = getpass("Enter your new admin password: ")
    confirm_password = getpass("Confirm your new password: ")

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    if password != confirm_password:
        print("Passwords do not match!")
        return

    result = db.users.update_one(
        {"_id": admin["_id"], "role": "admin"},
        {
            "$set": {
                "password": hash_password(password)
            }
        }
    )

    if result.modified_count == 1:
        print("Admin password reset successfully!")
    else:
        print("Password was not changed. Please check the account.")


if __name__ == "__main__":
    reset_admin_password()

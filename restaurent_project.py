import mysql.connector
from tabulate import tabulate
from datetime import datetime

# --- Database connection ---
con = mysql.connector.connect(
    host='localhost',
    user='root',
    password='Ganesh@7',
    database='Restaurant'
)
cursor = con.cursor()

user_orders = {}

# ---------------------- Helper functions ----------------------

def inserting(num):
    # num -> [item_name, item_price, item_price_in, category]
    cursor.execute("select count(*) from Menu where LOWER(item_name) = LOWER(%s)", (num[0],))
    exists = cursor.fetchone()[0]

    if exists > 0:
        print(f" Item '{num[0]}' already exists in Menu")
        return

    cursor.execute("select coalesce(max(id), 0) from Menu")
    store = cursor.fetchone()[0] + 1
    cursor.execute(
        "insert into Menu (id, item_name, item_price, item_price_in, category) VALUES (%s, %s, %s, %s, %s)",
        (store, num[0], num[1], num[2], num[3])
    )
    con.commit()
    print(f" Successfully added new item '{num[0]}'")


def removing(itemname):
    cursor.execute("delete from menu where item_name = %s", (itemname,))
    if cursor.rowcount > 0:
        con.commit()
        print(" Successfully removed item")
    else:
        print(f" Item '{itemname}' not found in Menu")


def updating(itemname, field, new_value):
    valid_fields = ["item_name", "item_price", "item_price_in", "category"]
    if field not in valid_fields:
        print(" Invalid field!")
        return

    if field == "item_name":
        cursor.execute("select count(*) from Menu where LOWER(item_name) = LOWER(%s)", (new_value,))
        exists = cursor.fetchone()[0]
        if exists > 0:
            print(f" Item name '{new_value}' already exists. Choose another name.")
            return

    query = f"update Menu SET {field} = %s where item_name = %s"
    cursor.execute(query, (new_value, itemname))
    if cursor.rowcount > 0:
        con.commit()
        print(f" Successfully updated {field} of '{itemname}'")
    else:
        print(f" Item '{itemname}' not found")


def show_items():
    cursor.execute("select id, item_name, item_price, item_price_in, category FROM Menu ORDER BY id")
    rows = cursor.fetchall()
    print(tabulate(rows, headers=["ID", "Name", "Price", "Investment", "Category"], tablefmt="fancy_grid"))


def show_orders():
    cursor.execute("select * from Orders ORDER BY order_id")
    rows = cursor.fetchall()
    if rows:
        print(tabulate(rows, headers=["Order ID", "Item Name", "Quantity", "Total Price", "Date & Time", "Mobile"], tablefmt="fancy_grid"))
    else:
        print("\nNo orders yet.\n")


def day_wise_profit():
    cursor.execute("""
        SELECT 
            DATE(o.order_datetime) as day,
            SUM(o.quantity * (m.item_price - m.item_price_in)) as total_profit
        FROM Orders o
        JOIN Menu m ON o.item_name = m.item_name
        GROUP BY day
        ORDER BY day;
    """)
    result = cursor.fetchall()

    print("\n Day Wise Profit Report")
    if result:
        print(tabulate(result, headers=["Date", "Total Profit"], tablefmt="fancy_grid"))
    else:
        print(" No sales yet.")


def place_order(item_id, quantity, mobile):
    cursor.execute("SELECT item_name, item_price FROM Menu WHERE id = %s", (item_id,))
    result = cursor.fetchone()
    if result:
        itemname, price = result
        total = price * quantity
        cursor.execute(
            "INSERT INTO Orders (mobile, item_name, quantity, total_price, order_datetime) "
            "VALUES (%s, %s, %s, %s, NOW())",
            (mobile, itemname, quantity, total)
        )
        con.commit()
        cursor.execute("SELECT LAST_INSERT_ID()")
        oid = cursor.fetchone()[0]

        user_orders.setdefault(mobile, []).append(oid)

        print(f" Order Placed: {itemname} × {quantity} = ₹{total} (Order ID {oid})")
    else:
        print(" Item not found")

def total_bill(mobile):
    query = "SELECT order_id, item_name, quantity, total_price, order_datetime FROM Orders WHERE mobile = %s"
    cursor.execute(query, (mobile,))
    orders = cursor.fetchall()

    if not orders:
        print("\n No order has been placed yet.\n")
        return

    print("\n=====  Your Bill =====")

    # Convert orders to table format
    table = []
    grand_total = 0

    for order in orders:
        order_id, item_name, quantity, total_price, order_datetime = order
        table.append([order_id, item_name, quantity, f"₹{total_price}", order_datetime])
        grand_total += total_price

    # Print table
    print(tabulate(
        table,
        headers=["Order ID", "Item Name", "Quantity", "Total Price", "Date & Time"],
        tablefmt="fancy_grid"
    ))

    print(f"\n Grand Total: ₹{grand_total}")
    print("=======================\n")


def cancel_order(order_id, mobile):
    query = "SELECT * FROM Orders WHERE order_id = %s AND mobile = %s"
    cursor.execute(query, (order_id, mobile))
    result = cursor.fetchone()

    if result:
        delete_query = "DELETE FROM Orders WHERE order_id = %s AND mobile = %s"
        cursor.execute(delete_query, (order_id, mobile))
        con.commit()

        if mobile in user_orders and order_id in user_orders[mobile]:
            user_orders[mobile].remove(order_id)

        print(f" Order {order_id} cancelled successfully!")
    else:
        print(f" No such order found with Order ID {order_id} for your account.")


# ---------------------- Authentication ----------------------

def admin_login():
    # keep prompting until correct or user chooses to go back
    while True:
        password = input("Enter admin password (or 'q' to go back): ")
        if password.strip().lower() == 'q':
            return False
        if password == 'Ganesh@123':
            print(" Admin Login successful\n")
            return True
        else:
            print(" Wrong Password! Try again or enter 'q' to return.\n")


def user_login():
    # Prompt user for name and mobile, return (name, mobile) on success or (None, None) on cancel
    name = input("Enter your name (or 'q' to cancel): ").strip()
    if name.lower() == 'q':
        return None, None

    mobile = input("Enter your mobile number: ").strip()
    if mobile.lower() == 'q':
        return None, None

    errors = []

    # NAME VALIDATION
    if name == "":
        errors.append(" Name cannot be empty.")
    elif not name.replace(" ", "").isalpha():
        errors.append(" Invalid name! Name must contain only alphabets and spaces.")

    # MOBILE VALIDATION
    if not (len(mobile) == 10 and mobile.isdigit() and mobile[0] in ['6', '7', '8', '9']):
        errors.append(" Invalid mobile number. Must be 10 digits and start with 6/7/8/9.")

    if errors:
        for e in errors:
            print(e)
        return None, None

    print(f" Welcome {name}! Your mobile {mobile} is verified.")
    return name, mobile


# ---------------------- Main program loop ----------------------

try:
    while True:
        print("\n------- LOGIN -----------")
        print("1. Admin")
        print("2. User")
        print("3. Exit")
        login_choice = input("Choose one: ")

        if login_choice == '1':
            if not admin_login():
                continue

            # Admin menu loop
            while True:
                print("\n===== Admin Menu =====")
                print("1. Upload New Item")
                print("2. Remove Item")
                print("3. Update Item")
                print("4. View All Items")
                print("5. View All Orders")
                print("6. Day Wise Profit")
                print("7. Logout")
                admin = input("Choose option: ")

                if admin == '1':
                    itemname = input("Enter item name: ")
                    cursor.execute("select count(*) from menu where LOWER(item_name)=LOWER(%s)", (itemname,))
                    exists = cursor.fetchone()[0]
                    if exists > 0:
                        print(f" Item '{itemname}' already exists in Menu")
                    else:
                        try:
                            sale = int(input("Enter sale price: "))
                            buy = int(input("Enter investment price: "))
                        except ValueError:
                            print(" Price must be a number. Aborting upload.")
                            continue
                        category = input("Enter category: ")
                        inserting([itemname, sale, buy, category])

                elif admin == '2':
                    itemname = input("Enter item name to remove: ")
                    removing(itemname)

                elif admin == '3':
                    itemname = input("Enter item name to update: ")
                    print("1. Name\n2. Price\n3. Investment\n4. Category")
                    choice = input("Choose: ")

                    if choice == '1':
                        new_value = input("Enter new name: ")
                        updating(itemname, "item_name", new_value)
                    elif choice == '2':
                        try:
                            new_value = int(input("Enter new price: "))
                        except ValueError:
                            print(" Price must be a number.")
                            continue
                        updating(itemname, "item_price", new_value)
                    elif choice == '3':
                        try:
                            new_value = int(input("Enter new investment: "))
                        except ValueError:
                            print(" Investment must be a number.")
                            continue
                        updating(itemname, "item_price_in", new_value)
                    elif choice == '4':
                        new_value = input("Enter new category: ")
                        updating(itemname, "category", new_value)

                elif admin == '4':
                    show_items()
                elif admin == '5':
                    show_orders()
                elif admin == '6':
                    day_wise_profit()
                elif admin == '7':
                    break
                else:
                    print(" Invalid choice")

        elif login_choice == '2':
            # Keep prompting for credentials until valid or user cancels
            while True:
                name, mobile = user_login()
                if name and mobile:
                    break
                # If user canceled (entered 'q') or invalid inputs, loop again for re-entry

            # User menu loop
            while True:
                print("\n===== Restaurant System =====")
                print("1. View Menu")
                print("2. Place Order")
                print("3. View Total Bill")
                print("4. Cancel Order")
                print("5. Exit")
                choice = input("Enter your choice: ")

                if choice == '1':
                    show_items()

                elif choice == '2':
                    try:
                        item_id = int(input("Enter Item ID: "))
                        qty = int(input("Enter quantity: "))
                    except ValueError:
                        print(" Invalid input. Item ID and quantity must be numbers.")
                        continue

                    place_order(item_id, qty, mobile)
                    while True:
                        print("\nDo you want to order more?")
                        print("1. Yes")
                        print("2. No, go back to main menu")
                        next_action = input("Choose: ")
                        if next_action == '1':
                            try:
                                item_id = int(input("Enter Item ID: "))
                                qty = int(input("Enter quantity: "))
                            except ValueError:
                                print(" Invalid input. Item ID and quantity must be numbers.")
                                continue
                            place_order(item_id, qty, mobile)
                        elif next_action == '2':
                            break
                        else:
                            print(" Invalid choice")

                elif choice == '3':
                    total_bill(mobile)
                elif choice == '4':
                    try:
                        oid = int(input("Enter Order ID to cancel: "))
                    except ValueError:
                        print(" Order ID must be a number.")
                        continue
                    cancel_order(oid, mobile)
                elif choice == '5':
                    print("Exiting... Thank you!")
                    break
                else:
                    print("Invalid choice")

        elif login_choice == '3':
            print("Exiting... thank you!")
            break
        else:
            print(" Invalid choice")

finally:
    try:
        cursor.close()
        con.close()
    except Exception:
        pass
    print("\nConnection closed. Goodbye!")

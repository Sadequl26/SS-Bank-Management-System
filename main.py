import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal, InvalidOperation
from db_connection import get_connection
from security import verify_password, hash_password


def money(value):
    try:
        amount = Decimal(str(value).strip())
        if amount <= 0:
            raise InvalidOperation
        return amount
    except Exception:
        raise ValueError("Enter a valid amount greater than zero.")


def query_rows(sql, params=()):
    con = get_connection()
    if con is None:
        return []
    try:
        cur = con.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
        cur.close()
        return rows
    except Exception as e:
        messagebox.showerror("Database Error", str(e))
        return []
    finally:
        con.close()


class SSBANK:
    def __init__(self, full_name, role):
        self.root = tk.Tk()
        self.root.title("SS Bank Management System")
        self.root.geometry("1150x720")
        self.root.minsize(950, 600)
        self.root.configure(bg="#edf5f0")
        self.full_name, self.role = full_name, role

        header = tk.Frame(self.root, bg="#145a32", height=76)
        header.pack(fill="x")
        tk.Label(header, text="SS BANK MANAGEMENT SYSTEM",
                 font=("Arial", 20, "bold"), fg="white", bg="#145a32").pack(side="left", padx=22, pady=18)
        tk.Label(header, text=f"Welcome, {full_name}  |  Role: {role}",
                 font=("Arial", 10), fg="white", bg="#145a32").pack(side="right", padx=20)

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=12)

        self.customer_tab = self.make_tab("Customers")
        self.account_tab = self.make_tab("Accounts")
        self.transaction_tab = self.make_tab("Transactions")
        self.history_tab = self.make_tab("Transaction History")
        self.users_tab = self.make_tab("Users")
        self.report_tab = self.make_tab("Reports")

        self.build_customers()
        self.build_accounts()
        self.build_transactions()
        self.build_history()
        self.build_users()
        self.build_reports()

        footer = tk.Frame(self.root, bg="#edf5f0")
        footer.pack(fill="x", padx=12, pady=(0, 10))
        tk.Button(footer, text="Refresh All", command=self.refresh_all,
                  bg="#198754", fg="white", padx=15).pack(side="left")
        tk.Button(footer, text="Logout", command=self.logout,
                  bg="#922b21", fg="white", padx=20).pack(side="right")

        self.refresh_all()
        self.root.mainloop()

    def make_tab(self, title):
        frame = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(frame, text=title)
        return frame

    def make_tree(self, parent, columns, headings):
        box = ttk.Frame(parent)
        box.pack(fill="both", expand=True, pady=8)
        tree = ttk.Treeview(box, columns=columns, show="headings", height=12)
        for col, heading in zip(columns, headings):
            tree.heading(col, text=heading)
            tree.column(col, width=130, anchor="center")
        sy = ttk.Scrollbar(box, orient="vertical", command=tree.yview)
        sx = ttk.Scrollbar(box, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)
        return tree

    def fields(self, parent, labels):
        area = ttk.LabelFrame(parent, text="Enter Details", padding=10)
        area.pack(fill="x", pady=5)
        entries = {}
        for i, label in enumerate(labels):
            r, c = divmod(i, 3)
            ttk.Label(area, text=label).grid(row=r*2, column=c, sticky="w", padx=6, pady=(3,0))
            ent = ttk.Entry(area, width=27)
            ent.grid(row=r*2+1, column=c, sticky="ew", padx=6, pady=(0,7))
            entries[label] = ent
        for c in range(3):
            area.columnconfigure(c, weight=1)
        return entries

    def values(self, entries):
        return {k: v.get().strip() for k, v in entries.items()}

    def clear(self, entries):
        for ent in entries.values():
            ent.delete(0, "end")

    def execute(self, sql, params=(), commit=False):
        con = get_connection()
        if con is None:
            return False
        try:
            cur = con.cursor()
            cur.execute(sql, params)
            if commit:
                con.commit()
            else:
                return cur.fetchall()
            cur.close()
            return True
        except Exception as e:
            con.rollback()
            messagebox.showerror("Operation Failed", str(e))
            return False
        finally:
            con.close()

    def build_customers(self):
        self.cust = self.fields(self.customer_tab,
            ["Full Name", "Father Name", "Phone", "Email", "Address", "National ID", "Date of Birth (YYYY-MM-DD)"])
        row = ttk.Frame(self.customer_tab); row.pack(fill="x")
        ttk.Button(row, text="Add Customer", command=self.add_customer).pack(side="left", padx=4)
        ttk.Button(row, text="Refresh Customers", command=self.refresh_customers).pack(side="left", padx=4)
        self.customer_tree = self.make_tree(self.customer_tab,
            ("id","name","father","phone","email","nid","dob"),
            ("ID","Full Name","Father Name","Phone","Email","National ID","Date of Birth"))

    def add_customer(self):
        v = self.values(self.cust)
        if not v["Full Name"] or not v["Phone"]:
            messagebox.showwarning("Required", "Full Name and Phone are required."); return
        ok = self.execute("""INSERT INTO customers
            (full_name,father_name,phone,email,address,national_id,date_of_birth)
            VALUES (%s,%s,%s,%s,%s,%s,%s)""",
            (v["Full Name"],v["Father Name"] or None,v["Phone"],v["Email"] or None,
             v["Address"] or None,v["National ID"] or None,v["Date of Birth (YYYY-MM-DD)"] or None), True)
        if ok:
            self.clear(self.cust); self.refresh_customers()
            messagebox.showinfo("Success", "Customer added successfully.")

    def refresh_customers(self):
        if not hasattr(self, "customer_tree"): return
        self.customer_tree.delete(*self.customer_tree.get_children())
        rows = query_rows("""SELECT customer_id,full_name,COALESCE(father_name,''),phone,
            COALESCE(email,''),COALESCE(national_id,''),COALESCE(date_of_birth::text,'')
            FROM customers ORDER BY customer_id DESC""")
        for r in rows: self.customer_tree.insert("", "end", values=r)

    def build_accounts(self):
        self.acc = self.fields(self.account_tab,
            ["Customer ID", "Account Number", "Account Type (Savings/Current/DPS/FDR)", "Opening Balance"])
        row = ttk.Frame(self.account_tab); row.pack(fill="x")
        ttk.Button(row, text="Open New Account", command=self.open_account).pack(side="left", padx=4)
        ttk.Button(row, text="Refresh Accounts", command=self.refresh_accounts).pack(side="left", padx=4)
        self.account_tree = self.make_tree(self.account_tab,
            ("id","customer","number","type","opening","balance","status"),
            ("ID","Customer ID","Account Number","Type","Opening Balance","Current Balance","Status"))

    def open_account(self):
        v = self.values(self.acc)
        try:
            cid = int(v["Customer ID"]); bal = Decimal(v["Opening Balance"] or "0")
            if bal < 0: raise ValueError()
            typ = v["Account Type (Savings/Current/DPS/FDR)"].upper()
            if typ not in ("SAVINGS","CURRENT","DPS","FDR"): raise ValueError()
            if not v["Account Number"]: raise ValueError()
        except Exception:
            messagebox.showwarning("Check Details", "Enter a valid Customer ID, Account Number, account type and opening balance."); return
        ok = self.execute("""INSERT INTO accounts
            (customer_id,account_number,account_type,opening_balance,current_balance)
            VALUES (%s,%s,%s,%s,%s)""",
            (cid,v["Account Number"],typ,bal,bal), True)
        if ok:
            self.clear(self.acc); self.refresh_accounts()
            messagebox.showinfo("Success", "Bank account opened successfully.")

    def refresh_accounts(self):
        if not hasattr(self, "account_tree"): return
        self.account_tree.delete(*self.account_tree.get_children())
        rows = query_rows("""SELECT account_id,customer_id,account_number,account_type,
            opening_balance,current_balance,account_status FROM accounts ORDER BY account_id DESC""")
        for r in rows: self.account_tree.insert("", "end", values=r)

    def build_transactions(self):
        self.tx = self.fields(self.transaction_tab,
            ["Account Number", "Amount", "Description"])
        row = ttk.Frame(self.transaction_tab); row.pack(fill="x", pady=5)
        ttk.Button(row, text="Deposit", command=lambda: self.single_transaction("DEPOSIT")).pack(side="left", padx=5)
        ttk.Button(row, text="Withdraw", command=lambda: self.single_transaction("WITHDRAW")).pack(side="left", padx=5)
        ttk.Label(row, text="For transfer, enter both account numbers below:").pack(side="left", padx=12)
        self.transfer = self.fields(self.transaction_tab,
            ["From Account Number", "To Account Number", "Transfer Amount", "Transfer Description"])
        ttk.Button(self.transaction_tab, text="Transfer Funds", command=self.transfer_funds).pack(anchor="w", pady=5)
        self.balance_box = ttk.LabelFrame(self.transaction_tab, text="Account Balance", padding=10)
        self.balance_box.pack(fill="x", pady=8)
        self.balance_number = ttk.Entry(self.balance_box, width=30)
        self.balance_number.pack(side="left", padx=5)
        ttk.Button(self.balance_box, text="Check Balance", command=self.check_balance).pack(side="left", padx=5)
        self.balance_result = ttk.Label(self.balance_box, text="")
        self.balance_result.pack(side="left", padx=12)

    def single_transaction(self, kind):
        v = self.values(self.tx)
        try: amount = money(v["Amount"])
        except ValueError as e: messagebox.showwarning("Amount", str(e)); return
        con = get_connection()
        if con is None: return
        try:
            cur = con.cursor()
            cur.execute("SELECT account_id,current_balance,account_status FROM accounts WHERE account_number=%s FOR UPDATE", (v["Account Number"],))
            a = cur.fetchone()
            if not a or a[2] != "Active": raise ValueError("Active account not found.")
            new_balance = Decimal(a[1])
            if kind == "DEPOSIT": new_balance += amount
            else:
                if new_balance < amount: raise ValueError("Insufficient balance.")
                new_balance -= amount
            cur.execute("UPDATE accounts SET current_balance=%s WHERE account_id=%s", (new_balance,a[0]))
            cur.execute("INSERT INTO transactions (account_id,transaction_type,amount,description) VALUES (%s,%s,%s,%s)",
                        (a[0],kind,amount,v["Description"] or kind.title()))
            con.commit(); self.clear(self.tx); self.refresh_accounts(); self.refresh_history()
            messagebox.showinfo("Success", f"{kind.title()} completed. New balance: {new_balance}")
        except Exception as e:
            con.rollback(); messagebox.showerror("Transaction Failed", str(e))
        finally: con.close()

    def transfer_funds(self):
        v = self.values(self.transfer)
        try:
            amount = money(v["Transfer Amount"])
            if v["From Account Number"] == v["To Account Number"]: raise ValueError("Choose two different accounts.")
        except Exception as e: messagebox.showwarning("Transfer", str(e)); return
        con = get_connection()
        if con is None: return
        try:
            cur = con.cursor()
            nums = sorted([v["From Account Number"],v["To Account Number"]])
            cur.execute("SELECT account_id,account_number,current_balance,account_status FROM accounts WHERE account_number IN (%s,%s) ORDER BY account_number FOR UPDATE", tuple(nums))
            rows = cur.fetchall()
            if len(rows) != 2 or any(r[3] != "Active" for r in rows): raise ValueError("Both active accounts must exist.")
            by_num = {r[1]:r for r in rows}
            src, dst = by_num[v["From Account Number"]], by_num[v["To Account Number"]]
            if Decimal(src[2]) < amount: raise ValueError("Insufficient balance in source account.")
            cur.execute("UPDATE accounts SET current_balance=current_balance-%s WHERE account_id=%s", (amount,src[0]))
            cur.execute("UPDATE accounts SET current_balance=current_balance+%s WHERE account_id=%s", (amount,dst[0]))
            desc = v["Transfer Description"] or "Fund Transfer"
            cur.execute("INSERT INTO transactions (account_id,transaction_type,amount,description) VALUES (%s,'TRANSFER OUT',%s,%s)", (src[0],amount,desc+" - To "+dst[1]))
            cur.execute("INSERT INTO transactions (account_id,transaction_type,amount,description) VALUES (%s,'TRANSFER IN',%s,%s)", (dst[0],amount,desc+" - From "+src[1]))
            con.commit(); self.clear(self.transfer); self.refresh_accounts(); self.refresh_history()
            messagebox.showinfo("Success", "Fund transfer completed successfully.")
        except Exception as e:
            con.rollback(); messagebox.showerror("Transfer Failed", str(e))
        finally: con.close()

    def check_balance(self):
        number = self.balance_number.get().strip()
        rows = query_rows("SELECT current_balance FROM accounts WHERE account_number=%s", (number,))
        self.balance_result.config(text=f"Current Balance: {rows[0][0]}" if rows else "Account not found")

    def build_history(self):
        ttk.Button(self.history_tab, text="Refresh History", command=self.refresh_history).pack(anchor="w")
        self.history_tree = self.make_tree(self.history_tab,
            ("id","account","type","amount","description","date"),
            ("Transaction ID","Account ID","Type","Amount","Description","Date/Time"))

    def refresh_history(self):
        if not hasattr(self, "history_tree"): return
        self.history_tree.delete(*self.history_tree.get_children())
        rows = query_rows("""SELECT transaction_id,account_id,transaction_type,amount,
            COALESCE(description,''),transaction_date::text FROM transactions
            ORDER BY transaction_id DESC LIMIT 500""")
        for r in rows: self.history_tree.insert("", "end", values=r)

    def build_users(self):
        if self.role.lower() != "admin":
            ttk.Label(self.users_tab, text="Only administrators can manage users.").pack(anchor="w")
            return
        self.user_fields = self.fields(self.users_tab, ["Username","Full Name","Password","Role (Admin/Manager/Staff)"])
        self.user_fields["Password"].config(show="*")
        row = ttk.Frame(self.users_tab); row.pack(fill="x")
        ttk.Button(row, text="Create User", command=self.create_user).pack(side="left", padx=4)
        ttk.Button(row, text="Refresh Users", command=self.refresh_users).pack(side="left", padx=4)
        self.users_tree = self.make_tree(self.users_tab, ("id","username","name","role","status"),
            ("User ID","Username","Full Name","Role","Status"))

    def create_user(self):
        v = self.values(self.user_fields)
        role = v["Role (Admin/Manager/Staff)"].capitalize()
        if not v["Username"] or not v["Full Name"] or len(v["Password"]) < 8 or role not in ("Admin","Manager","Staff"):
            messagebox.showwarning("User Details", "Enter username, full name, password (at least 8 characters) and role Admin, Manager or Staff."); return
        ok = self.execute("""INSERT INTO users (username,password_hash,full_name,role,user_status)
            VALUES (%s,%s,%s,%s,'Active')""",
            (v["Username"],hash_password(v["Password"]),v["Full Name"],role), True)
        if ok:
            self.clear(self.user_fields); self.refresh_users()
            messagebox.showinfo("Success", "User created successfully.")

    def refresh_users(self):
        if not hasattr(self, "users_tree"): return
        self.users_tree.delete(*self.users_tree.get_children())
        rows = query_rows("SELECT user_id,username,full_name,role,user_status FROM users ORDER BY user_id")
        for r in rows: self.users_tree.insert("", "end", values=r)

    def build_reports(self):
        ttk.Button(self.report_tab, text="Generate Summary", command=self.refresh_reports).pack(anchor="w")
        self.report_text = tk.Text(self.report_tab, height=20, font=("Consolas", 11), wrap="word")
        self.report_text.pack(fill="both", expand=True, pady=10)

    def refresh_reports(self):
        customers = query_rows("SELECT COUNT(*) FROM customers")
        accounts = query_rows("SELECT COUNT(*),COALESCE(SUM(current_balance),0) FROM accounts")
        txs = query_rows("SELECT COUNT(*) FROM transactions")
        self.report_text.delete("1.0","end")
        self.report_text.insert("end", "SS BANK MANAGEMENT SYSTEM - SUMMARY REPORT\n")
        self.report_text.insert("end", "="*55+"\n\n")
        self.report_text.insert("end", f"Total Customers: {customers[0][0] if customers else 0}\n")
        self.report_text.insert("end", f"Total Accounts: {accounts[0][0] if accounts else 0}\n")
        self.report_text.insert("end", f"Total Current Balances: {accounts[0][1] if accounts else 0}\n")
        self.report_text.insert("end", f"Total Transactions: {txs[0][0] if txs else 0}\n")

    def refresh_all(self):
        self.refresh_customers(); self.refresh_accounts(); self.refresh_history()
        self.refresh_users(); self.refresh_reports()

    def logout(self):
        if messagebox.askyesno("Logout", "Are you sure you want to logout?"):
            self.root.destroy()
            show_login()


def show_login():
    win = tk.Tk()
    win.title("SS Bank - Login")
    win.geometry("430x340")
    win.resizable(False, False)
    win.configure(bg="#eaf5ef")
    tk.Label(win, text="SS BANK", font=("Arial", 24, "bold"),
             bg="#eaf5ef", fg="#145a32").pack(pady=(28,5))
    tk.Label(win, text="Secure User Login", font=("Arial", 13), bg="#eaf5ef").pack(pady=8)
    tk.Label(win, text="Username", bg="#eaf5ef").pack()
    username = tk.Entry(win, font=("Arial", 12), width=28)
    username.pack(pady=5)
    tk.Label(win, text="Password", bg="#eaf5ef").pack()
    password = tk.Entry(win, font=("Arial", 12), width=28, show="*")
    password.pack(pady=5)

    def do_login():
        u, p = username.get().strip(), password.get()
        if not u or not p:
            messagebox.showwarning("Login", "Enter username and password."); return
        con = get_connection()
        if con is None: return
        try:
            cur = con.cursor()
            cur.execute("SELECT full_name,password_hash,role FROM users WHERE username=%s AND user_status='Active'", (u,))
            user = cur.fetchone()
            cur.close()
            if user and verify_password(p, user[1]):
                win.destroy()
                SSBANK(user[0], user[2])
            else:
                messagebox.showerror("Login Failed", "Incorrect username or password.")
        except Exception as e:
            messagebox.showerror("Login Error", str(e))
        finally:
            con.close()

    tk.Button(win, text="LOGIN", font=("Arial", 12, "bold"),
              bg="#198754", fg="white", width=18, command=do_login).pack(pady=18)
    win.mainloop()


if __name__ == "__main__":
    show_login()

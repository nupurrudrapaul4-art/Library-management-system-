"""Library Management System - Tkinter frontend + SQLite offline backend."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import date, timedelta
from decimal import Decimal
import sqlite3
import os
import sys
from pathlib import Path
from config import FINE_PER_DAY, LOAN_PERIOD_DAYS

APP_TITLE = "Library Management System"

class LibraryApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1120x720")
        self.minsize(900, 600)
        self.configure(bg="#f3f5f9")
        self.conn = None
        self._style()
        self._connect()
        self._build_ui()
        if self.conn:
            self.refresh_all()

    def _style(self):
        style = ttk.Style(self)
        try: style.theme_use("clam")
        except tk.TclError: pass
        style.configure("TFrame", background="#f3f5f9")
        style.configure("TLabel", background="#f3f5f9", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"), foreground="#172554")
        style.configure("TButton", font=("Segoe UI", 10), padding=7)
        style.configure("Treeview", font=("Segoe UI", 10), rowheight=27)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=(15, 8))

    def _connect(self):
        try:
            # Keep the database beside the application; works without internet.
            base = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
            self.db_path = base / "library.db"
            self.conn = sqlite3.connect(str(self.db_path))
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys = ON")
            self._initialize_database()
        except Exception as exc:
            self.conn = None
            messagebox.showerror("Database error", "Could not open the local library database.\n\n" + str(exc))

    def _cursor(self):
        if not self.conn:
            raise RuntimeError("Local database is not available.")
        return self.conn.cursor()

    def _build_ui(self):
        header = ttk.Frame(self, padding=(18, 14))
        header.pack(fill="x")
        ttk.Label(header, text="📚 Library Management System", style="Title.TLabel").pack(side="left")
        ttk.Button(header, text="Settings", command=self.settings_form).pack(side="right", padx=5)
        ttk.Button(header, text="Refresh", command=self.refresh_all).pack(side="right")
        self.status = ttk.Label(self, text="Offline database: library.db" if self.conn else "Database unavailable")
        self.status.pack(anchor="w", padx=22, pady=(0, 8))

        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self.dashboard_tab = ttk.Frame(self.tabs, padding=14)
        self.books_tab = ttk.Frame(self.tabs, padding=14)
        self.members_tab = ttk.Frame(self.tabs, padding=14)
        self.loans_tab = ttk.Frame(self.tabs, padding=14)
        self.tabs.add(self.dashboard_tab, text="Dashboard")
        self.tabs.add(self.books_tab, text="Books")
        self.tabs.add(self.members_tab, text="Members")
        self.tabs.add(self.loans_tab, text="Issue / Return")
        self._build_dashboard()
        self._build_books()
        self._build_members()
        self._build_loans()

    def _tree(self, parent, columns, headings, widths=None):
        wrap = ttk.Frame(parent)
        wrap.pack(fill="both", expand=True, pady=(8, 0))
        tree = ttk.Treeview(wrap, columns=columns, show="headings", selectmode="browse")
        yscroll = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        xscroll = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        wrap.rowconfigure(0, weight=1); wrap.columnconfigure(0, weight=1)
        for i, (col, heading) in enumerate(zip(columns, headings)):
            tree.heading(col, text=heading)
            tree.column(col, width=(widths[i] if widths else 120), anchor="w")
        return tree

    def _build_dashboard(self):
        ttk.Label(self.dashboard_tab, text="Library overview", style="Title.TLabel").pack(anchor="w")
        self.stats = ttk.Frame(self.dashboard_tab)
        self.stats.pack(fill="x", pady=18)
        self.stat_labels = {}
        for key, title in [("books", "Total book titles"), ("copies", "Total copies"),
                           ("members", "Registered members"), ("issued", "Books currently issued"),
                           ("overdue", "Overdue loans")]:
            card = ttk.LabelFrame(self.stats, text=title, padding=15)
            card.pack(side="left", fill="both", expand=True, padx=5)
            value = ttk.Label(card, text="—", font=("Segoe UI", 22, "bold"), foreground="#1d4ed8")
            value.pack()
            self.stat_labels[key] = value
        self.policy_label = ttk.Label(self.dashboard_tab, text="")
        self.policy_label.pack(anchor="w", pady=10)
        self._update_policy_label()
        ttk.Label(self.dashboard_tab, text="Use the Books and Members tabs to maintain records. Issue or return books from the Issue / Return tab.", wraplength=900).pack(anchor="w", pady=5)

    def _build_books(self):
        bar = ttk.Frame(self.books_tab); bar.pack(fill="x")
        ttk.Label(bar, text="Search books:").pack(side="left")
        self.book_search = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.book_search, width=30); entry.pack(side="left", padx=7)
        entry.bind("<KeyRelease>", lambda e: self.load_books())
        ttk.Button(bar, text="Add book", command=self.add_book).pack(side="right", padx=3)
        ttk.Button(bar, text="Edit selected", command=self.edit_book).pack(side="right", padx=3)
        ttk.Button(bar, text="Delete selected", command=self.delete_book).pack(side="right", padx=3)
        cols=("id","title","author","category","isbn","total","available")
        self.books_tree=self._tree(self.books_tab,cols,("ID","Title","Author","Category","ISBN","Copies","Available"),(55,250,170,130,150,75,85))

    def _build_members(self):
        bar=ttk.Frame(self.members_tab); bar.pack(fill="x")
        ttk.Label(bar,text="Search members:").pack(side="left")
        self.member_search=tk.StringVar(); entry=ttk.Entry(bar,textvariable=self.member_search,width=30); entry.pack(side="left",padx=7)
        entry.bind("<KeyRelease>",lambda e:self.load_members())
        ttk.Button(bar,text="Add member",command=self.add_member).pack(side="right",padx=3)
        ttk.Button(bar,text="Edit selected",command=self.edit_member).pack(side="right",padx=3)
        ttk.Button(bar,text="Delete selected",command=self.delete_member).pack(side="right",padx=3)
        self.members_tree=self._tree(self.members_tab,("id","name","phone","email","joined"),("Member ID","Full name","Phone","Email","Joined"),(90,250,160,260,120))

    def _build_loans(self):
        bar=ttk.Frame(self.loans_tab); bar.pack(fill="x")
        ttk.Button(bar,text="Issue book",command=self.issue_book).pack(side="left",padx=3)
        ttk.Button(bar,text="Return selected book",command=self.return_book).pack(side="left",padx=3)
        ttk.Button(bar,text="Show all loans",command=lambda:self.load_loans(False)).pack(side="left",padx=3)
        ttk.Button(bar,text="Show active loans",command=lambda:self.load_loans(True)).pack(side="left",padx=3)
        self.loans_tree=self._tree(self.loans_tab,("loan","book","member","issued","due","returned","fine","status"),("Loan ID","Book","Member","Issue date","Due date","Return date","Fine","Status"),(70,210,180,110,110,110,85,100))

    def _initialize_database(self):
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS books (
          book_id INTEGER PRIMARY KEY AUTOINCREMENT,
          title TEXT NOT NULL, author TEXT NOT NULL, category TEXT DEFAULT '',
          isbn TEXT UNIQUE, total_copies INTEGER NOT NULL DEFAULT 1,
          available_copies INTEGER NOT NULL DEFAULT 1,
          CHECK(total_copies >= 0),
          CHECK(available_copies >= 0 AND available_copies <= total_copies)
        );
        CREATE TABLE IF NOT EXISTS members (
          member_id INTEGER PRIMARY KEY AUTOINCREMENT,
          full_name TEXT NOT NULL, phone TEXT DEFAULT '', email TEXT DEFAULT '',
          joined_on TEXT NOT NULL DEFAULT (date('now'))
        );
        CREATE TABLE IF NOT EXISTS loans (
          loan_id INTEGER PRIMARY KEY AUTOINCREMENT,
          book_id INTEGER NOT NULL REFERENCES books(book_id),
          member_id INTEGER NOT NULL REFERENCES members(member_id),
          issue_date TEXT NOT NULL, due_date TEXT NOT NULL,
          return_date TEXT, fine NUMERIC NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_loan_return_date ON loans(return_date);
        CREATE INDEX IF NOT EXISTS idx_loan_due_date ON loans(due_date);
        CREATE TABLE IF NOT EXISTS app_settings (
          setting_key TEXT PRIMARY KEY, setting_value TEXT NOT NULL
        );
        """)
        # Safe migration for databases created by earlier versions.
        loan_columns = {r["name"] for r in self.conn.execute("PRAGMA table_info(loans)").fetchall()}
        if "fine_per_day" not in loan_columns:
            self.conn.execute("ALTER TABLE loans ADD COLUMN fine_per_day NUMERIC NOT NULL DEFAULT 5")
        self.conn.execute("INSERT OR IGNORE INTO app_settings(setting_key,setting_value) VALUES('loan_period_days',?)",(str(LOAN_PERIOD_DAYS),))
        self.conn.execute("INSERT OR IGNORE INTO app_settings(setting_key,setting_value) VALUES('fine_per_day',?)",(str(FINE_PER_DAY),))
        self.conn.commit()

    def _get_setting(self, key, fallback):
        row = self.conn.execute("SELECT setting_value FROM app_settings WHERE setting_key=?", (key,)).fetchone()
        return row["setting_value"] if row else str(fallback)

    def _update_policy_label(self):
        if hasattr(self, "policy_label"):
            days = int(self._get_setting("loan_period_days", LOAN_PERIOD_DAYS))
            fine = float(self._get_setting("fine_per_day", FINE_PER_DAY))
            self.policy_label.configure(text=f"Default loan period: {days} days   |   Fine: ₹{fine:.2f} per overdue day")

    def settings_form(self):
        win = tk.Toplevel(self); win.title("Library settings"); win.transient(self); win.grab_set(); win.resizable(False, False)
        ttk.Label(win, text="Default loan period (days)").grid(row=0, column=0, padx=12, pady=9, sticky="w")
        days_var = tk.StringVar(value=self._get_setting("loan_period_days", LOAN_PERIOD_DAYS))
        ttk.Entry(win, textvariable=days_var, width=18).grid(row=0, column=1, padx=12, pady=9)
        ttk.Label(win, text="Fine per overdue day (₹)").grid(row=1, column=0, padx=12, pady=9, sticky="w")
        fine_var = tk.StringVar(value=self._get_setting("fine_per_day", FINE_PER_DAY))
        ttk.Entry(win, textvariable=fine_var, width=18).grid(row=1, column=1, padx=12, pady=9)
        ttk.Label(win, text="These are defaults for new book issues. Existing loans keep their saved terms.", wraplength=360).grid(row=2, column=0, columnspan=2, padx=12, pady=6)
        def save():
            try:
                days = int(days_var.get())
                fine = float(fine_var.get())
                if days < 1 or days > 365: raise ValueError("Loan period must be between 1 and 365 days.")
                if fine < 0 or fine > 100000: raise ValueError("Fine must be between ₹0 and ₹100000.")
            except ValueError as exc:
                messagebox.showwarning("Invalid settings", str(exc) or "Enter a valid whole number of days and fine amount.", parent=win); return
            self.conn.execute("INSERT OR REPLACE INTO app_settings(setting_key,setting_value) VALUES('loan_period_days',?)", (str(days),))
            self.conn.execute("INSERT OR REPLACE INTO app_settings(setting_key,setting_value) VALUES('fine_per_day',?)", (str(fine),))
            self.conn.commit()
            self._update_policy_label()
            win.destroy()
            messagebox.showinfo("Settings saved", "Default loan period and fine have been updated. Existing loans are unchanged.", parent=self)
        ttk.Button(win, text="Save settings", command=save).grid(row=3, column=0, columnspan=2, pady=12)

    def _query(self, sql, params=(), commit=False):
        cur=self._cursor()
        sql = sql.replace("%s", "?").replace("CURDATE()", "date('now')")
        try:
            cur.execute(sql,params)
            result=[dict(r) for r in cur.fetchall()] if cur.description else None
            if commit: self.conn.commit()
            return result
        except Exception:
            if commit: self.conn.rollback()
            raise
        finally: cur.close()

    def _safe(self, fn):
        try: fn()
        except Exception as exc: messagebox.showerror("Error",str(exc))

    def refresh_all(self):
        if not self.conn:
            return
        self._safe(self.load_dashboard); self._safe(self.load_books); self._safe(self.load_members); self._safe(lambda:self.load_loans(True))

    def load_dashboard(self):
        row=self._query("SELECT COUNT(*) books, COALESCE(SUM(total_copies),0) copies FROM books")[0]
        members=self._query("SELECT COUNT(*) n FROM members")[0]["n"]
        loans=self._query("SELECT COUNT(*) n FROM loans WHERE return_date IS NULL")[0]["n"]
        overdue=self._query("SELECT COUNT(*) n FROM loans WHERE return_date IS NULL AND due_date < CURDATE()")[0]["n"]
        for key,val in [("books",row["books"]),("copies",row["copies"]),("members",members),("issued",loans),("overdue",overdue)]: self.stat_labels[key].configure(text=str(val))

    def _fill_tree(self, tree, rows, keys):
        tree.delete(*tree.get_children())
        for row in rows: tree.insert("", "end", values=tuple(row.get(k," ") if row.get(k) is not None else "" for k in keys))

    def load_books(self):
        q="%"+self.book_search.get().strip()+"%"
        rows=self._query("SELECT book_id,title,author,category,isbn,total_copies,available_copies FROM books WHERE title LIKE %s OR author LIKE %s OR category LIKE %s OR isbn LIKE %s ORDER BY title",(q,q,q,q))
        self._fill_tree(self.books_tree,rows,("book_id","title","author","category","isbn","total_copies","available_copies"))

    def _selected(self, tree):
        sel=tree.selection()
        if not sel: messagebox.showwarning("Select record","Please select a record first."); return None
        return tree.item(sel[0],"values")

    def add_book(self): self._book_form()
    def edit_book(self):
        v=self._selected(self.books_tree)
        if v: self._book_form(tuple(v))
    def _book_form(self, data=None):
        win=tk.Toplevel(self); win.title("Book details"); win.transient(self); win.grab_set(); win.resizable(False,False)
        fields=[("Title", "title"),("Author","author"),("Category","category"),("ISBN","isbn"),("Total copies","total")]
        vals=[data[1],data[2],data[3],data[4],data[5]] if data else ["","","","","1"]
        entries={}
        for i,(label,key) in enumerate(fields):
            ttk.Label(win,text=label).grid(row=i,column=0,padx=12,pady=7,sticky="w")
            e=ttk.Entry(win,width=34); e.grid(row=i,column=1,padx=12,pady=7); e.insert(0,str(vals[i] or "")); entries[key]=e
        def save():
            title=entries["title"].get().strip(); author=entries["author"].get().strip()
            if not title or not author: messagebox.showwarning("Required","Title and author are required.",parent=win); return
            try: total=int(entries["total"].get());
            except ValueError: messagebox.showwarning("Invalid","Total copies must be a whole number.",parent=win); return
            if total<0: messagebox.showwarning("Invalid","Copies cannot be negative.",parent=win); return
            isbn=entries["isbn"].get().strip() or None
            if data:
                old_total=int(data[5]); old_available=int(data[6]); borrowed=old_total-old_available
                if total<borrowed: messagebox.showwarning("Invalid","Total copies cannot be less than currently issued copies.",parent=win); return
                self._query("UPDATE books SET title=%s,author=%s,category=%s,isbn=%s,total_copies=%s,available_copies=%s WHERE book_id=%s",(title,author,entries["category"].get().strip(),isbn,total,total-borrowed,int(data[0])),True)
            else:
                self._query("INSERT INTO books(title,author,category,isbn,total_copies,available_copies) VALUES(%s,%s,%s,%s,%s,%s)",(title,author,entries["category"].get().strip(),isbn,total,total),True)
            win.destroy(); self.refresh_all()
        ttk.Button(win,text="Save",command=lambda:self._safe(save)).grid(row=len(fields),column=0,columnspan=2,pady=12)

    def delete_book(self):
        v=self._selected(self.books_tree)
        if not v:return
        if messagebox.askyesno("Delete book",f"Delete '{v[1]}'? Books with loan history cannot be deleted."):
            self._safe(lambda:(self._query("DELETE FROM books WHERE book_id=%s",(int(v[0]),),True),self.refresh_all()))

    def load_members(self):
        q="%"+self.member_search.get().strip()+"%"
        rows=self._query("SELECT member_id,full_name,phone,email,joined_on FROM members WHERE full_name LIKE %s OR phone LIKE %s OR email LIKE %s ORDER BY full_name",(q,q,q))
        self._fill_tree(self.members_tree,rows,("member_id","full_name","phone","email","joined_on"))

    def add_member(self):self._member_form()
    def edit_member(self):
        v=self._selected(self.members_tree)
        if v:self._member_form(tuple(v))
    def _member_form(self,data=None):
        win=tk.Toplevel(self);win.title("Member details");win.transient(self);win.grab_set();win.resizable(False,False)
        fields=[("Full name","name"),("Phone","phone"),("Email","email")]
        vals=[data[1],data[2],data[3]] if data else ["","",""]; entries={}
        for i,(label,key) in enumerate(fields):
            ttk.Label(win,text=label).grid(row=i,column=0,padx=12,pady=7,sticky="w")
            e=ttk.Entry(win,width=34);e.grid(row=i,column=1,padx=12,pady=7);e.insert(0,str(vals[i] or ""));entries[key]=e
        def save():
            name=entries["name"].get().strip()
            if not name:messagebox.showwarning("Required","Member name is required.",parent=win);return
            args=(name,entries["phone"].get().strip(),entries["email"].get().strip())
            if data:self._query("UPDATE members SET full_name=%s,phone=%s,email=%s WHERE member_id=%s",args+(int(data[0]),),True)
            else:self._query("INSERT INTO members(full_name,phone,email) VALUES(%s,%s,%s)",args,True)
            win.destroy();self.refresh_all()
        ttk.Button(win,text="Save",command=lambda:self._safe(save)).grid(row=3,column=0,columnspan=2,pady=12)

    def delete_member(self):
        v=self._selected(self.members_tree)
        if not v:return
        if messagebox.askyesno("Delete member",f"Delete member '{v[1]}'? Members with loan history cannot be deleted."):
            self._safe(lambda:(self._query("DELETE FROM members WHERE member_id=%s",(int(v[0]),),True),self.refresh_all()))

    def load_loans(self, active_only=True):
        where="WHERE l.return_date IS NULL" if active_only else ""
        rows=self._query(f"SELECT l.loan_id,b.title book,m.full_name member,l.issue_date,l.due_date,l.return_date,l.fine,CASE WHEN l.return_date IS NOT NULL THEN 'Returned' WHEN l.due_date<CURDATE() THEN 'Overdue' ELSE 'Issued' END status FROM loans l JOIN books b ON b.book_id=l.book_id JOIN members m ON m.member_id=l.member_id {where} ORDER BY l.loan_id DESC")
        self._fill_tree(self.loans_tree,rows,("loan_id","book","member","issue_date","due_date","return_date","fine","status"))

    def issue_book(self):
        books=self._query("SELECT book_id,title,available_copies FROM books WHERE available_copies>0 ORDER BY title")
        members=self._query("SELECT member_id,full_name FROM members ORDER BY full_name")
        if not books:messagebox.showinfo("No books","There are no available books to issue.");return
        if not members:messagebox.showinfo("No members","Add a member before issuing a book.");return
        win=tk.Toplevel(self);win.title("Issue a book");win.transient(self);win.grab_set();win.resizable(False,False)
        ttk.Label(win,text="Book").grid(row=0,column=0,padx=12,pady=10,sticky="w")
        book_var=tk.StringVar(value=f"{books[0]['book_id']} - {books[0]['title']} ({books[0]['available_copies']} available)")
        ttk.Combobox(win,textvariable=book_var,state="readonly",width=48,values=[f"{b['book_id']} - {b['title']} ({b['available_copies']} available)" for b in books]).grid(row=0,column=1,padx=12,pady=10)
        ttk.Label(win,text="Member").grid(row=1,column=0,padx=12,pady=10,sticky="w")
        member_var=tk.StringVar(value=f"{members[0]['member_id']} - {members[0]['full_name']}")
        ttk.Combobox(win,textvariable=member_var,state="readonly",width=48,values=[f"{m['member_id']} - {m['full_name']}" for m in members]).grid(row=1,column=1,padx=12,pady=10)
        ttk.Label(win,text="Loan period (days)").grid(row=2,column=0,padx=12,pady=7,sticky="w")
        days_var=tk.StringVar(value=self._get_setting("loan_period_days", LOAN_PERIOD_DAYS))
        ttk.Entry(win,textvariable=days_var,width=12).grid(row=2,column=1,padx=12,pady=7,sticky="w")
        ttk.Label(win,text="Fine per overdue day (₹)").grid(row=3,column=0,padx=12,pady=7,sticky="w")
        fine_var=tk.StringVar(value=self._get_setting("fine_per_day", FINE_PER_DAY))
        ttk.Entry(win,textvariable=fine_var,width=12).grid(row=3,column=1,padx=12,pady=7,sticky="w")
        due_label=ttk.Label(win,text="")
        due_label.grid(row=4,column=0,columnspan=2,pady=8)
        def update_due(*_):
            try:
                n=int(days_var.get())
                due_label.configure(text=f"Issue date: {date.today()}   |   Due date: {date.today()+timedelta(days=n)}")
            except (ValueError, OverflowError):
                due_label.configure(text="Enter a valid loan period (1–365 days).")
        days_var.trace_add("write", update_due)
        update_due()
        def issue():
            try:
                loan_days=int(days_var.get()); fine_rate=float(fine_var.get())
                if loan_days < 1 or loan_days > 365: raise ValueError("Loan period must be between 1 and 365 days.")
                if fine_rate < 0 or fine_rate > 100000: raise ValueError("Fine must be between ₹0 and ₹100000.")
            except ValueError as exc:
                messagebox.showwarning("Invalid values",str(exc) or "Enter valid loan and fine values.",parent=win);return
            due=date.today()+timedelta(days=loan_days)
            bid=int(book_var.get().split(" - ")[0]);mid=int(member_var.get().split(" - ")[0])
            cur=self._cursor()
            try:
                self.conn.execute("BEGIN IMMEDIATE")
                cur.execute("SELECT available_copies FROM books WHERE book_id=%s",(bid,));r=cur.fetchone()
                if not r or r["available_copies"]<1:raise ValueError("This book is no longer available.")
                cur.execute("INSERT INTO loans(book_id,member_id,issue_date,due_date,fine_per_day) VALUES(%s,%s,%s,%s,%s)",(bid,mid,date.today(),due,fine_rate))
                cur.execute("UPDATE books SET available_copies=available_copies-1 WHERE book_id=%s",(bid,))
                self.conn.commit()
            except Exception:
                self.conn.rollback();raise
            finally:cur.close()
            win.destroy();self.refresh_all();messagebox.showinfo("Book issued",f"Book issued successfully. Due date: {due}")
        ttk.Button(win,text="Issue book",command=lambda:self._safe(issue)).grid(row=5,column=0,columnspan=2,pady=12)

    def return_book(self):
        v=self._selected(self.loans_tree)
        if not v:return
        if v[5]:messagebox.showinfo("Already returned","This loan has already been returned.");return
        loan_id=int(v[0])
        row=self._query("SELECT book_id,due_date,fine_per_day FROM loans WHERE loan_id=%s AND return_date IS NULL",(loan_id,))
        if not row:messagebox.showinfo("Not active","This loan is not active.");return
        due=row[0]["due_date"]
        if isinstance(due,str):due=date.fromisoformat(due)
        today=date.today();days=max(0,(today-due).days);fine=Decimal(str(row[0]["fine_per_day"]))*days
        if not messagebox.askyesno("Confirm return",f"Return this book today?\nOverdue days: {days}\nFine: {fine:.2f}"):return
        cur=self._cursor()
        try:
            self.conn.execute("BEGIN IMMEDIATE")
            cur.execute("UPDATE loans SET return_date=%s,fine=%s WHERE loan_id=%s AND return_date IS NULL",(today,str(fine),loan_id))
            if cur.rowcount:
                cur.execute("UPDATE books SET available_copies=available_copies+1 WHERE book_id=%s",(row[0]["book_id"],))
            self.conn.commit()
        except Exception:self.conn.rollback();raise
        finally:cur.close()
        self.refresh_all();messagebox.showinfo("Book returned",f"Book returned successfully. Fine: {fine:.2f}")

    def on_close(self):
        if self.conn:self.conn.close()
        self.destroy()

if __name__ == "__main__":
    app=LibraryApp();app.protocol("WM_DELETE_WINDOW",app.on_close);app.mainloop()

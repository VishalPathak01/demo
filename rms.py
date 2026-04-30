import tkinter as tk
from tkinter import ttk, messagebox
import datetime
import oracledb

# ── Oracle Credentials ────────────────────────────────────────────────────────
USER = "C##ujjawal"
PASS = "ujjawal123"
DSN  = "localhost:1539/ORCL"
# ─────────────────────────────────────────────────────────────────────────────

# ── Theme ─────────────────────────────────────────────────────────────────────
BG, CARD, ACCENT, GREEN, TEXT, MUTED = "#1a1a2e","#16213e","#e94560","#4ecca3","#eaeaea","#7a8899"

def get_conn():
    conn = oracledb.connect(user=USER, password=PASS, dsn=DSN)
    return conn
6
def setup_db(conn):
    cur = conn.cursor()
    for ddl in [
        """BEGIN EXECUTE IMMEDIATE 'CREATE TABLE menu_items (
            id    NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            name  VARCHAR2(30) NOT NULL,
            category VARCHAR2(30),
            price NUMBER(8,2) NOT NULL
        )'; EXCEPTION WHEN OTHERS THEN IF SQLCODE!=-955 THEN RAISE; END IF; END;""",

        """BEGIN EXECUTE IMMEDIATE 'CREATE TABLE orders (
            id         NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            item_name  VARCHAR2(30),
            qty        NUMBER,
            total      NUMBER(8,2),
            status     VARCHAR2(20) DEFAULT ''Pending'',
            order_time VARCHAR2(30)
        )'; EXCEPTION WHEN OTHERS THEN IF SQLCODE!=-955 THEN RAISE; END IF; END;""",
    ]:
        cur.execute(ddl)
    conn.commit()

    # Seed menu if empty
    cur.execute("SELECT COUNT(*) FROM menu_items")
    if cur.fetchone()[0] == 0:
        items = [
            ("Paneer Tikka","Starter",280), ("Malai Kofta","Main",320),
            ("Dal Makhani","Main",260),     ("Butter Chicken","Main",340),
            ("Chicken Biryani","Rice",360), ("Veg Biryani","Rice",280),
            ("Palak Paneer","Main",60),     ("Garlic Naan","Bread",70),
            ("Gulab Jamun","Dessert",120),  ("Masala Chai","Drink",60),
            ("Mango Lassi","Drink",120),    ("Fresh Lime Soda","Drink",80),
        ]
        cur.executemany(
            "INSERT INTO menu_items (name, category, price) VALUES (:1,:2,:3)", items)
        conn.commit()
    cur.close()

# ══════════════════════════════════════════════════════════════════════════════
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.conn = get_conn()
        setup_db(self.conn)
        self.title("Restaurant Management System")
        self.geometry("1000x620")
        self.configure(bg=BG)
        self.resizable(True, True)
        self.cart = []   # [{name, price, qty}]
        self._build()
        self.show("menu")

    def _build(self):
        # Sidebar
        sb = tk.Frame(self, bg=CARD, width=160)
        sb.pack(side="left", fill="y")
        sb.pack_propagate(False)
        tk.Label(sb, text="RMS", font=("Georgia",14,"bold"),
                 fg=ACCENT, bg=CARD).pack(pady=20)
        tk.Frame(sb, bg=ACCENT, height=1).pack(fill="x", padx=12)

        self._nav = {}
        for icon, label, key in [("🍴","Menu","menu"),("🛒","Cart","cart"),("📋","Orders","orders")]:
            b = tk.Button(sb, text=f" {icon}  {label}", font=("Helvetica",10,"bold"),
                          bg=CARD, fg=MUTED, relief="flat", anchor="w",
                          padx=16, pady=10, cursor="hand2",
                          command=lambda k=key: self.show(k))
            b.pack(fill="x", padx=8, pady=2)
            self._nav[key] = b
        
        # Badge
        self.badge = tk.Label(sb, text="", font=("Helvetica",8,"bold"), fg=BG, bg=ACCENT)
        self.badge.place(x=128, y=88)
        
        # Clock
        self.clock = tk.StringVar()
        tk.Label(sb, textvariable=self.clock, font=("Courier",8),
                 fg=MUTED, bg=CARD).pack(side="bottom", pady=10)
        self._tick()

        # Content
        self.content = tk.Frame(self, bg=BG)
        self.content.pack(side="left", fill="both", expand=True)

    def _tick(self):
        self.clock.set(datetime.datetime.now().strftime("%d %b %Y\n%H:%M:%S"))
        self.after(1000, self._tick)

    def show(self, key):
        for k, b in self._nav.items():
            b.config(bg="#0f3460" if k==key else CARD, fg=ACCENT if k==key else MUTED)
        for w in self.content.winfo_children(): w.destroy()
        {"menu": MenuPage, "cart": CartPage, "orders": OrdersPage}[key](self.content, self)

    def update_badge(self):
        n = sum(i["qty"] for i in self.cart)
        self.badge.config(text=f" {n} " if n else "")


# ══════════════════════════════════════════════════════════════════════════════
class MenuPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG); self.pack(fill="both", expand=True)
        self.app = app

        tk.Label(self, text="Our Menu", font=("Georgia",14,"bold"),
                 fg=TEXT, bg=BG).pack(anchor="w", padx=20, pady=(14,8))

        # Treeview
        style = ttk.Style(); style.theme_use("clam")
        style.configure("M.Treeview", background=CARD, foreground=TEXT,
                        fieldbackground=CARD, rowheight=30, font=("Helvetica",10))
        style.configure("M.Treeview.Heading", background="#0f3460",
                        foreground=ACCENT, font=("Helvetica",10,"bold"), relief="flat")
        style.map("M.Treeview", background=[("selected",ACCENT)], foreground=[("selected",BG)])

        cols = ("ID","Name","Category","Price")
        self.tree = ttk.Treeview(self, columns=cols, show="headings",
                                 style="M.Treeview", height=14)
        for c, w in zip(cols, [50,240,120,100]):
            self.tree.heading(c, text=c); self.tree.column(c, width=w, anchor="center")
        self.tree.pack(fill="x", padx=20)
        self._load()

        # Add to cart row
        bot = tk.Frame(self, bg=BG); bot.pack(fill="x", padx=20, pady=12)
        tk.Label(bot, text="Qty:", font=("Helvetica",10), fg=TEXT, bg=BG).pack(side="left")
        self.qty = tk.StringVar(value="1")
        tk.Entry(bot, textvariable=self.qty, width=5, bg="#0f3460", fg=TEXT,
                 font=("Helvetica",10), relief="flat", insertbackground=TEXT).pack(side="left", padx=8)
        tk.Button(bot, text="+ Add to Cart", font=("Helvetica",10,"bold"),
                  bg=ACCENT, fg=BG, relief="flat", padx=14, pady=6, cursor="hand2",
                  command=self._add).pack(side="left")
        tk.Button(bot, text="Go to Cart →", font=("Helvetica",10,"bold"),
                  bg=GREEN, fg=BG, relief="flat", padx=14, pady=6, cursor="hand2",
                  command=lambda: self.app.show("cart")).pack(side="right")

    def _load(self):
        for r in self.tree.get_children(): self.tree.delete(r)
        cur = self.app.conn.cursor()
        for row in cur.execute("SELECT id,name,category,price FROM menu_items ORDER BY category,name"):
            self.tree.insert("","end", values=(row[0],row[1],row[2],f"₹{row[3]:.0f}"))
        cur.close()

    def _add(self):
        sel = self.tree.selection()
        if not sel: messagebox.showwarning("Select","Select an item first."); return
        try: qty = int(self.qty.get()); assert qty > 0
        except: messagebox.showerror("Error","Enter a valid quantity."); return
        v = self.tree.item(sel[0],"values")
        name, price = v[1], float(v[3].replace("₹",""))
        existing = next((x for x in self.app.cart if x["name"]==name), None)
        if existing: existing["qty"] += qty
        else: self.app.cart.append({"name":name,"price":price,"qty":qty})
        self.app.update_badge()
        messagebox.showinfo("Added", f"{name} ×{qty} added to cart.")


# ══════════════════════════════════════════════════════════════════════════════
class CartPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG); self.pack(fill="both", expand=True)
        self.app = app
        self._build()

    def _build(self):
        tk.Label(self, text="Cart", font=("Georgia",14,"bold"),
                 fg=TEXT, bg=BG).pack(anchor="w", padx=20, pady=(14,8))

        if not self.app.cart:
            tk.Label(self, text="Cart is empty. Add items from the menu.",
                     font=("Helvetica",11), fg=MUTED, bg=BG).pack(pady=40)
            tk.Button(self, text="← Back to Menu", font=("Helvetica",10,"bold"),
                      bg="#0f3460", fg=TEXT, relief="flat", padx=14, pady=6, cursor="hand2",
                      command=lambda: self.app.show("menu")).pack()
            return

        # Table
        style = ttk.Style()
        # table body configuring
        style.configure("C.Treeview", background=CARD, foreground=TEXT,
                        fieldbackground=CARD, rowheight=30, font=("Helvetica",10))
        # body configuring 
        style.configure("C.Treeview.Heading", background="#0f3460",
                        foreground=ACCENT, font=("Helvetica",10,"bold"), relief="flat")
        style.map("C.Treeview", background=[("selected",ACCENT)], foreground=[("selected",BG)])

        cols = ("Item","Price","Qty","Subtotal")
        self.tree = ttk.Treeview(self, columns=cols, show="headings",
                                 style="C.Treeview", height=10)
        for c, w in zip(cols,[240,100,80,120]):
            self.tree.heading(c,text=c)
            self.tree.column(c,width=w,anchor="center")
        self.tree.pack(fill="x", padx=20)
        
        for item in self.app.cart:
            self.tree.insert("","end", values=(
                item["name"], f"₹{item['price']:.0f}",
                item["qty"], f"₹{item['price']*item['qty']:.0f}"))

        # Totals
        sub   = sum(i["price"]*i["qty"] for i in self.app.cart)
        gst   = round(sub*0.05, 2)
        total = round(sub+gst, 2)
        tf = tk.Frame(self, bg=BG); tf.pack(anchor="e", padx=30, pady=8)
        for lbl, val in [("Subtotal", f"₹{sub:.2f}"),
                         ("GST (5%)", f"₹{gst:.2f}"),
                         ("TOTAL",    f"₹{total:.2f}")]:
            r = tk.Frame(tf, bg=BG); r.pack(fill="x", pady=2)
            tk.Label(r, text=lbl, font=("Helvetica",10,"bold" if lbl=="TOTAL" else "normal"),
                     fg=GREEN if lbl=="TOTAL" else MUTED, bg=BG, width=12).pack(side="left")
            tk.Label(r, text=val, font=("Helvetica",10,"bold" if lbl=="TOTAL" else "normal"),
                     fg=GREEN if lbl=="TOTAL" else TEXT, bg=BG).pack(side="left")

        # Buttons
        br = tk.Frame(self, bg=BG); br.pack(fill="x", padx=20, pady=8)
        tk.Button(br, text="🗑 Remove Selected", font=("Helvetica",10,"bold"),
                  bg=ACCENT, fg=BG, relief="flat", padx=12, pady=6, cursor="hand2",
                  command=self._remove).pack(side="left", padx=4)
        tk.Button(br, text="✔ Place Order", font=("Helvetica",10,"bold"),
                  bg=GREEN, fg=BG, relief="flat", padx=14, pady=6, cursor="hand2",
                  command=self._place).pack(side="right")

    def _remove(self):
        sel = self.tree.selection()
        if not sel: return
        name = self.tree.item(sel[0],"values")[0]
        self.app.cart = [i for i in self.app.cart if i["name"] != name]
        self.app.update_badge()
        self._refresh()

    def _place(self):
        if not self.app.cart: return
        cur = self.app.conn.cursor()
        try:
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            for item in self.app.cart:
                total = round(item["price"] * item["qty"] * 1.05, 2)
                cur.execute(
                    "INSERT INTO orders (item_name,qty,total,status,order_time) "
                    "VALUES (:1,:2,:3,'Pending',:4)",
                    (item["name"], item["qty"], total, now))
            self.app.conn.commit()
            self.app.cart.clear()
            self.app.update_badge()
            messagebox.showinfo("Order Placed ","Order placed successfully!")
            self.app.show("orders")
        except Exception as e:
            self.app.conn.rollback()
            messagebox.showerror("Failed", str(e))
        finally:
            cur.close()

    def _refresh(self):
        for w in self.master.winfo_children(): w.destroy()
        CartPage(self.master, self.app)


# ══════════════════════════════════════════════════════════════════════════════
class OrdersPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG); self.pack(fill="both", expand=True)
        self.app = app

        hdr = tk.Frame(self, bg=BG); hdr.pack(fill="x", padx=20, pady=(14,8))
        tk.Label(hdr, text="Orders", font=("Georgia",14,"bold"),
                 fg=TEXT, bg=BG).pack(side="left")
        tk.Button(hdr, text="↻ Refresh", font=("Helvetica",9,"bold"),
                  bg="#0f3460", fg=TEXT, relief="flat", padx=10, pady=4, cursor="hand2",
                  command=self._load).pack(side="right")

        style = ttk.Style()
        style.configure("O.Treeview", background=CARD, foreground=TEXT,
                        fieldbackground=CARD, rowheight=30, font=("Helvetica",10))
        style.configure("O.Treeview.Heading", background="#0f3460",
                        foreground=ACCENT, font=("Helvetica",10,"bold"), relief="flat")
        style.map("O.Treeview", background=[("selected",ACCENT)], foreground=[("selected",BG)])

        cols = ("ID","Item","Qty","Total","Status","Time")
        self.tree = ttk.Treeview(self, columns=cols, show="headings",
                                 style="O.Treeview", height=16)
        for c, w in zip(cols,[50,200,60,100,100,160]):
            self.tree.heading(c,text=c); self.tree.column(c,width=w,anchor="center")
        self.tree.pack(fill="x", padx=20)
        self._load()
        

        # Status buttons
        br = tk.Frame(self, bg=BG); br.pack(fill="x", padx=20, pady=10)
        for label, status, color in [
            ("→ Cooking", "Cooking", "#5b9bd5"),
            ("→ Served",  "Served",  GREEN),
            ("✕ Cancel",  "Cancelled", ACCENT),
        ]:
            tk.Button(br, text=label, font=("Helvetica",10,"bold"),
                      bg=color, fg=BG, relief="flat", padx=12, pady=6, cursor="hand2",
                      command=lambda s=status: self._update(s)).pack(side="left", padx=4)

    def _load(self):
        for r in self.tree.get_children(): self.tree.delete(r)
        cur = self.app.conn.cursor()
        for row in cur.execute(
            "SELECT id,item_name,qty,total,status,order_time "
            "FROM orders ORDER BY id DESC"):
            self.tree.insert("","end", values=(
                row[0],row[1],row[2],f"₹{row[3]:.0f}",row[4],row[5]))
        self.tree.tag_configure("Pending",   foreground="#f6c90e")
        self.tree.tag_configure("Cooking",   foreground="#5b9bd5")
        self.tree.tag_configure("Served",    foreground=GREEN)
        self.tree.tag_configure("Cancelled", foreground=ACCENT)
        cur.close()

    def _update(self, new_status):
        sel = self.tree.selection()
        if not sel: messagebox.showwarning("Select","Select an order first."); return
        oid    = self.tree.item(sel[0],"values")[0]
        cur_st = self.tree.item(sel[0],"values")[4]

        valid = {"Pending":["Cooking","Cancelled"],
                 "Cooking":["Served","Cancelled"],
                 "Served":[], "Cancelled":[]}
        if new_status not in valid.get(cur_st, []):
            messagebox.showerror("Invalid",
                f"Cannot move '{cur_st}' → '{new_status}'.")
            return

        cur = self.app.conn.cursor()
        try:
            cur.execute("UPDATE orders SET status=:1 WHERE id=:2", (new_status, oid))
            self.app.conn.commit()
            self._load()
        except Exception as e:
            self.app.conn.rollback()
            messagebox.showerror("Error", str(e))
        finally:
            cur.close()


# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    App().mainloop()

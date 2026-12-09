"""
LIVE STOCK MARKET ANALYSIS - Data Structures & Algorithms Project
-----------------------------------------------------------------
Login system  : salted+hashed passwords stored in users.json (hash map / dict)
Phase 1       : Linked list (portfolio CRUD), Stack & Queue (on linked list),
                Stack for expression evaluation (price alerts)
Phase 2       : Binary tree, Binary Search Tree (in/pre/post-order), Graph (BFS/DFS)
Phase 3       : Linear & Binary search, Merge/Quick/Insertion sort, performance comparison
Phase 4       : GREEDY algorithm - maximum profit buy/sell signals
Live data     : uses yfinance if installed (pip install yfinance), otherwise a
                simulated live feed (random-walk ticks) so it always works offline.
Run           : python stock_dsa_project.py
"""
import getpass, hashlib, json, os, random, sys, time

# ====================================================================
# LOGIN / AUTHENTICATION
# ====================================================================
USER_FILE = "users.json"

def _hash(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 100_000).hex()

def load_users():
    if os.path.exists(USER_FILE):
        with open(USER_FILE) as f:
            return json.load(f)
    return {}

def register(users):
    name = input("Choose username: ").strip()
    if not name or name in users:
        print("Invalid or already taken."); return None
    pw = getpass.getpass("Choose password (min 6 chars): ")
    if len(pw) < 6:
        print("Password too short."); return None
    salt = os.urandom(16).hex()
    users[name] = {"salt": salt, "hash": _hash(pw, salt)}
    with open(USER_FILE, "w") as f:
        json.dump(users, f)
    print("Registered successfully."); return name

def login(users):
    for attempt in range(3):
        name = input("Username: ").strip()
        pw = getpass.getpass("Password: ")
        u = users.get(name)
        if u and _hash(pw, u["salt"]) == u["hash"]:
            print(f"Welcome, {name}!"); return name
        print(f"Wrong credentials ({2 - attempt} attempts left).")
    return None

def auth():
    users = load_users()
    while True:
        c = input("\n1) Login  2) Register  0) Exit : ").strip()
        if c == "1":
            u = login(users)
            if u: return u
        elif c == "2":
            register(users)
        elif c == "0":
            return None

# ====================================================================
# PHASE 1 : LINEAR DATA STRUCTURES
# ====================================================================
class Node:
    def __init__(self, data):
        self.data, self.next = data, None

class LinkedList:
    def __init__(self):
        self.head, self.size = None, 0
    def append(self, data):                      # Create
        n = Node(data)
        if not self.head: self.head = n
        else:
            cur = self.head
            while cur.next: cur = cur.next
            cur.next = n
        self.size += 1
    def prepend(self, data):
        n = Node(data); n.next = self.head; self.head = n; self.size += 1
    def __iter__(self):                          # Read
        cur = self.head
        while cur:
            yield cur.data; cur = cur.next
    def find(self, key, val):
        for d in self:
            if d[key] == val: return d
        return None
    def update(self, key, val, **changes):       # Update
        d = self.find(key, val)
        if d: d.update(changes)
        return d is not None
    def delete(self, key, val):                  # Delete
        cur, prev = self.head, None
        while cur:
            if cur.data[key] == val:
                if prev: prev.next = cur.next
                else: self.head = cur.next
                self.size -= 1; return True
            prev, cur = cur, cur.next
        return False
    def pop_front(self):
        if not self.head: return None
        d = self.head.data; self.head = self.head.next; self.size -= 1; return d

class Stack:                                     # LIFO using linked list
    def __init__(self): self.ll = LinkedList()
    def push(self, x): self.ll.prepend(x)
    def pop(self): return self.ll.pop_front()
    def peek(self): return self.ll.head.data if self.ll.head else None
    def empty(self): return self.ll.size == 0
    def __len__(self): return self.ll.size

class Queue:                                     # FIFO using linked list
    def __init__(self): self.ll = LinkedList()
    def enqueue(self, x): self.ll.append(x)
    def dequeue(self): return self.ll.pop_front()
    def empty(self): return self.ll.size == 0
    def __len__(self): return self.ll.size
    def __iter__(self): return iter(self.ll)

def evaluate(expr, variables):
    """Stack application: evaluate infix expression like '(AAPL + MSFT) / 2'
    using two stacks (shunting-yard). Variables are stock prices."""
    prec = {"+": 1, "-": 1, "*": 2, "/": 2}
    tokens, i = [], 0
    while i < len(expr):
        c = expr[i]
        if c.isspace(): i += 1
        elif c in "+-*/()": tokens.append(c); i += 1
        else:
            j = i
            while j < len(expr) and (expr[j].isalnum() or expr[j] in "._"): j += 1
            tokens.append(expr[i:j]); i = j
    ops, vals = Stack(), Stack()
    def apply():
        op, b, a = ops.pop(), vals.pop(), vals.pop()
        vals.push(a + b if op == "+" else a - b if op == "-" else a * b if op == "*" else a / b)
    for t in tokens:
        if t == "(": ops.push(t)
        elif t == ")":
            while ops.peek() != "(": apply()
            ops.pop()
        elif t in prec:
            while not ops.empty() and ops.peek() in prec and prec[ops.peek()] >= prec[t]: apply()
            ops.push(t)
        else:
            vals.push(float(variables[t.upper()]) if t.upper() in variables else float(t))
    while not ops.empty(): apply()
    return vals.pop()

# ====================================================================
# PHASE 2 : HIERARCHICAL AND GRAPH STRUCTURES
# ====================================================================
class TreeNode:
    def __init__(self, key, data):
        self.key, self.data, self.left, self.right = key, data, None, None

class BinaryTree:
    """Plain binary tree filled level by level (no ordering rule)."""
    def __init__(self): self.root = None
    def insert(self, key, data):
        n = TreeNode(key, data)
        if not self.root: self.root = n; return
        q = Queue(); q.enqueue(self.root)
        while not q.empty():
            cur = q.dequeue()
            if not cur.left: cur.left = n; return
            q.enqueue(cur.left)
            if not cur.right: cur.right = n; return
            q.enqueue(cur.right)

class BST:
    """Binary Search Tree keyed by stock symbol for efficient access."""
    def __init__(self): self.root = None
    def insert(self, key, data):
        def _ins(n):
            if not n: return TreeNode(key, data)
            if key < n.key: n.left = _ins(n.left)
            elif key > n.key: n.right = _ins(n.right)
            else: n.data = data
            return n
        self.root = _ins(self.root)
    def search(self, key):
        n = self.root
        while n:
            if key == n.key: return n.data
            n = n.left if key < n.key else n.right
        return None
    def inorder(self):   return self._walk(self.root, "in")
    def preorder(self):  return self._walk(self.root, "pre")
    def postorder(self): return self._walk(self.root, "post")
    def _walk(self, n, mode):
        if not n: return []
        l, r = self._walk(n.left, mode), self._walk(n.right, mode)
        return {"in": l + [n.key] + r, "pre": [n.key] + l + r, "post": l + r + [n.key]}[mode]

class Graph:
    """Undirected graph: stocks are vertices, edges link stocks in the same sector."""
    def __init__(self): self.adj = {}
    def add_edge(self, a, b):
        self.adj.setdefault(a, []).append(b); self.adj.setdefault(b, []).append(a)
    def bfs(self, start):
        seen, q, order = {start}, Queue(), []
        q.enqueue(start)
        while not q.empty():
            u = q.dequeue(); order.append(u)
            for v in self.adj.get(u, []):
                if v not in seen: seen.add(v); q.enqueue(v)
        return order
    def dfs(self, start):
        seen, st, order = set(), Stack(), []
        st.push(start)
        while not st.empty():
            u = st.pop()
            if u in seen: continue
            seen.add(u); order.append(u)
            for v in reversed(self.adj.get(u, [])): st.push(v)
        return order

# ====================================================================
# PHASE 3 : SEARCHING AND SORTING
# ====================================================================
def linear_search(arr, key, target):
    for i, x in enumerate(arr):
        if key(x) == target: return i
    return -1

def binary_search(arr, key, target):             # arr must be sorted by key
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        k = key(arr[mid])
        if k == target: return mid
        if k < target: lo = mid + 1
        else: hi = mid - 1
    return -1

def insertion_sort(arr, key=lambda x: x):
    a = arr[:]
    for i in range(1, len(a)):
        cur, j = a[i], i - 1
        while j >= 0 and key(a[j]) > key(cur):
            a[j + 1] = a[j]; j -= 1
        a[j + 1] = cur
    return a

def merge_sort(arr, key=lambda x: x):
    if len(arr) <= 1: return arr[:]
    m = len(arr) // 2
    L, R = merge_sort(arr[:m], key), merge_sort(arr[m:], key)
    out, i, j = [], 0, 0
    while i < len(L) and j < len(R):
        if key(L[i]) <= key(R[j]): out.append(L[i]); i += 1
        else: out.append(R[j]); j += 1
    return out + L[i:] + R[j:]

def quick_sort(arr, key=lambda x: x):
    if len(arr) <= 1: return arr[:]
    p = key(arr[len(arr) // 2])
    return (quick_sort([x for x in arr if key(x) < p], key)
            + [x for x in arr if key(x) == p]
            + quick_sort([x for x in arr if key(x) > p], key))

def compare_sorts(n=2000):
    data = [random.random() for _ in range(n)]
    print(f"\nSorting {n} random numbers:")
    print(f"{'Algorithm':<16}{'Time (ms)':>10}   Complexity (avg)")
    for name, fn, cx in [("Insertion Sort", insertion_sort, "O(n^2)"),
                         ("Merge Sort", merge_sort, "O(n log n)"),
                         ("Quick Sort", quick_sort, "O(n log n)")]:
        t = time.perf_counter(); fn(data)
        print(f"{name:<16}{(time.perf_counter() - t) * 1000:>10.2f}   {cx}")
    s = sorted(data); target = s[-1]
    t = time.perf_counter()
    for _ in range(200): linear_search(s, lambda x: x, target)
    lt = (time.perf_counter() - t) * 1000 / 200
    t = time.perf_counter()
    for _ in range(200): binary_search(s, lambda x: x, target)
    bt = (time.perf_counter() - t) * 1000 / 200
    print(f"\nSearch worst case: linear {lt:.4f} ms (O(n))  vs  binary {bt:.4f} ms (O(log n))")

# ====================================================================
# PHASE 4 : GREEDY ALGORITHM - MAX PROFIT BUY/SELL SIGNALS
# ====================================================================
def greedy_max_profit(prices):
    """Greedy: buy at every local valley, sell at the next peak (unlimited trades).
    Locally optimal choice (capture every upward move) gives the global optimum.
    Time O(n), Space O(1)."""
    trades, profit, i, n = [], 0.0, 0, len(prices)
    while i < n - 1:
        while i < n - 1 and prices[i + 1] <= prices[i]: i += 1
        buy = i
        while i < n - 1 and prices[i + 1] >= prices[i]: i += 1
        if i > buy:
            trades.append((buy, i, prices[buy], prices[i])); profit += prices[i] - prices[buy]
    return profit, trades

# ====================================================================
# LIVE MARKET FEED
# ====================================================================
BASE = {  # symbol: (company, sector, start price)
    "AAPL": ("Apple", "Tech", 225.0), "MSFT": ("Microsoft", "Tech", 420.0),
    "GOOGL": ("Alphabet", "Tech", 170.0), "NVDA": ("Nvidia", "Tech", 130.0),
    "JPM": ("JPMorgan", "Finance", 210.0), "GS": ("Goldman Sachs", "Finance", 500.0),
    "XOM": ("Exxon", "Energy", 115.0), "CVX": ("Chevron", "Energy", 155.0),
    "TSLA": ("Tesla", "Auto", 250.0), "F": ("Ford", "Auto", 11.0),
}
HIST_LEN = 30

class Market:
    def __init__(self):
        self.live = False
        try:
            import yfinance as yf
            self.yf = yf; self.live = True
        except ImportError:
            pass
        self.stocks, self.history = {}, {}
        for s, (name, sec, p) in BASE.items():
            self.stocks[s] = {"symbol": s, "name": name, "sector": sec, "price": p, "change": 0.0}
            self.history[s] = Queue()          # sliding window of prices (queue)
            self.history[s].enqueue(p)
        if self.live:
            self._pull_live()
        else:
            for _ in range(HIST_LEN): self._simulate()
        self.bst, self.graph = BST(), Graph()
        self._build_structures()

    def _pull_live(self):
        try:
            for s in self.stocks:
                h = self.yf.Ticker(s).history(period="1mo")["Close"].tolist()[-HIST_LEN:]
                self.history[s] = Queue()
                for p in h: self.history[s].enqueue(float(p))
                self._set(s, h[-1])
        except Exception:
            print("(yfinance unavailable - using simulated feed)"); self.live = False

    def _set(self, s, price):
        old = self.stocks[s]["price"]
        self.stocks[s]["price"] = round(price, 2)
        self.stocks[s]["change"] = round((price - old) / old * 100, 2)

    def _simulate(self):
        for s in self.stocks:
            p = self.stocks[s]["price"] * (1 + random.gauss(0, 0.012))
            self._set(s, p)
            self.history[s].enqueue(round(p, 2))
            if len(self.history[s]) > HIST_LEN: self.history[s].dequeue()

    def tick(self):
        if self.live: self._pull_live()
        else: self._simulate()
        for s, d in self.stocks.items(): self.bst.insert(s, d)

    def _build_structures(self):
        by_sector = {}
        for s, d in self.stocks.items():
            self.bst.insert(s, d); by_sector.setdefault(d["sector"], []).append(s)
        for group in by_sector.values():
            for i in range(len(group)):
                for j in range(i + 1, len(group)): self.graph.add_edge(group[i], group[j])
        if self.graph.adj:   # link sectors so traversal reaches the whole market
            firsts = [g[0] for g in by_sector.values()]
            for a, b in zip(firsts, firsts[1:]): self.graph.add_edge(a, b)

    def prices(self, s): return list(self.history[s])

# ====================================================================
# MENU / APPLICATION FLOW
# ====================================================================
def show_table(rows):
    print(f"\n{'Symbol':<8}{'Company':<16}{'Sector':<9}{'Price':>9}{'Chg %':>8}")
    for d in rows:
        arrow = "▲" if d["change"] >= 0 else "▼"
        print(f"{d['symbol']:<8}{d['name']:<16}{d['sector']:<9}{d['price']:>9.2f}{d['change']:>7.2f}% {arrow}")

def pick_symbol(m):
    s = input("Symbol: ").strip().upper()
    if s not in m.stocks: print("Unknown symbol."); return None
    return s

def market_menu(m):
    n = int(input("Number of live ticks (1-10): ") or 1)
    for _ in range(max(1, min(n, 10))):
        m.tick()
        print(f"\n--- {'LIVE' if m.live else 'SIMULATED'} update {time.strftime('%H:%M:%S')} ---")
        show_table(merge_sort(list(m.stocks.values()), key=lambda d: -d["change"]))  # sorted: top gainers first
        time.sleep(0.7)

def portfolio_menu(m, pf, undo):
    while True:
        c = input("\nPortfolio: 1)Add 2)View 3)Update qty 4)Delete 5)Search 0)Back : ").strip()
        if c == "1":
            s = pick_symbol(m)
            if s:
                q = int(input("Quantity: "))
                pf.append({"symbol": s, "qty": q, "buy": m.stocks[s]["price"]})
                undo.push(("add", s)); print("Added.")
        elif c == "2":
            tot = 0
            print(f"\n{'Symbol':<8}{'Qty':>6}{'Buy':>10}{'Now':>10}{'P/L':>12}")
            for h in pf:
                now = m.stocks[h["symbol"]]["price"]; pl = (now - h["buy"]) * h["qty"]; tot += pl
                print(f"{h['symbol']:<8}{h['qty']:>6}{h['buy']:>10.2f}{now:>10.2f}{pl:>12.2f}")
            print(f"Total P/L: {tot:.2f}")
        elif c == "3":
            s = pick_symbol(m)
            if s: print("Updated." if pf.update("symbol", s, qty=int(input("New qty: "))) else "Not held.")
        elif c == "4":
            s = pick_symbol(m)
            if s: print("Deleted." if pf.delete("symbol", s) else "Not held.")
        elif c == "5":
            arr = merge_sort(list(pf), key=lambda d: d["symbol"])
            s = input("Symbol: ").strip().upper()
            i = binary_search(arr, lambda d: d["symbol"], s)
            print(f"Found: {arr[i]}" if i >= 0 else "Not in portfolio.")
        elif c == "0": return

def orders_menu(m, orders, undo):
    while True:
        c = input("\nOrders: 1)Place order(queue) 2)Execute next 3)View queue 4)Undo last add 0)Back : ").strip()
        if c == "1":
            s = pick_symbol(m)
            if s:
                side = input("BUY or SELL: ").upper(); q = int(input("Qty: "))
                orders.enqueue({"symbol": s, "side": side, "qty": q}); print("Order queued (FIFO).")
        elif c == "2":
            o = orders.dequeue()
            print(f"Executed {o['side']} {o['qty']} {o['symbol']} @ {m.stocks[o['symbol']]['price']}" if o else "Queue empty.")
        elif c == "3":
            print([f"{o['side']} {o['qty']} {o['symbol']}" for o in orders] or "Empty")
        elif c == "4":
            a = undo.pop()   # stack: last action undone first (LIFO)
            print(f"Undo stack top was: {a}  (use Portfolio > Delete to remove it)" if a else "Nothing to undo.")
        elif c == "0": return

def alert_menu(m):
    prices = {s: d["price"] for s, d in m.stocks.items()}
    print("Enter an expression using symbols, e.g.  (AAPL + MSFT) / 2   or   TSLA - F * 10")
    try: print("Result =", round(evaluate(input("> "), prices), 2))
    except Exception as e: print("Invalid expression:", e)

def tree_menu(m):
    print("\nBST in-order  (sorted):", m.bst.inorder())
    print("BST pre-order          :", m.bst.preorder())
    print("BST post-order         :", m.bst.post_order() if hasattr(m.bst, "post_order") else m.bst.postorder())
    bt = BinaryTree()
    for s in m.stocks: bt.insert(s, m.stocks[s])
    print("Root of BST:", m.bst.root.key, "| Root of plain binary tree:", bt.root.key)
    s = input("Search symbol in BST (O(log n)): ").strip().upper()
    d = m.bst.search(s); print(d if d else "Not found.")

def graph_menu(m):
    s = pick_symbol(m)
    if s:
        print("BFS (level by level):", m.graph.bfs(s))
        print("DFS (deep first)    :", m.graph.dfs(s))
        print("Direct neighbours (same sector):", m.graph.adj.get(s))

def search_sort_menu(m):
    rows = list(m.stocks.values())
    k = input("Sort by 1)Price 2)Change% 3)Symbol : ").strip()
    key = {"1": lambda d: d["price"], "2": lambda d: d["change"], "3": lambda d: d["symbol"]}.get(k, lambda d: d["price"])
    a = input("Algorithm 1)Merge 2)Quick 3)Insertion : ").strip()
    fn = {"1": merge_sort, "2": quick_sort, "3": insertion_sort}.get(a, merge_sort)
    show_table(fn(rows, key))
    s = input("\nLinear-search a symbol: ").strip().upper()
    i = linear_search(rows, lambda d: d["symbol"], s)
    print(f"Found at index {i}" if i >= 0 else "Not found")

def greedy_menu(m):
    s = pick_symbol(m)
    if not s: return
    p = m.prices(s)
    profit, trades = greedy_max_profit(p)
    print(f"\n{s}: last {len(p)} prices analysed with GREEDY peak-valley strategy")
    for b, sl, bp, sp in trades:
        print(f"  BUY day {b:>2} @ {bp:>8.2f}  ->  SELL day {sl:>2} @ {sp:>8.2f}  profit {sp - bp:>7.2f}")
    print(f"Maximum possible profit per share: {profit:.2f}" if trades else "No profitable trades in this window.")

def main():
    print("=" * 56 + "\n   LIVE STOCK MARKET ANALYSIS  (DSA Project)\n" + "=" * 56)
    user = auth()
    if not user: return
    m = Market()
    print("Data source:", "LIVE (yfinance)" if m.live else "SIMULATED live feed")
    pf, orders, undo = LinkedList(), Queue(), Stack()
    actions = {
        "1": ("Live market (auto-sorted by gainers)", lambda: market_menu(m)),
        "2": ("Portfolio manager (linked list CRUD)", lambda: portfolio_menu(m, pf, undo)),
        "3": ("Order queue / undo stack", lambda: orders_menu(m, orders, undo)),
        "4": ("Expression calculator (stack)", lambda: alert_menu(m)),
        "5": ("Binary tree & BST traversals", lambda: tree_menu(m)),
        "6": ("Sector graph BFS/DFS", lambda: graph_menu(m)),
        "7": ("Search & sort stocks", lambda: search_sort_menu(m)),
        "8": ("Algorithm performance comparison", lambda: compare_sorts()),
        "9": ("Greedy best buy/sell signals", lambda: greedy_menu(m)),
    }
    while True:
        print(f"\n===== MENU ({user}) =====")
        for k, (t, _) in actions.items(): print(f" {k}) {t}")
        print(" 0) Logout")
        c = input("Choice: ").strip()
        if c == "0": print("Goodbye!"); return
        if c in actions:
            try: actions[c][1]()
            except (ValueError, KeyboardInterrupt): print("Invalid input.")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].lower() in ("--web", "-w", "web"):
        import server
        server.run_server()
    else:
        main()

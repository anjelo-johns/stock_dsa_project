"""
MarketDSA - Role-Based Live Stock Trading & Quantitative DSA Server
- MySQL-backed authentication, user profiles, stock catalog, portfolios, orders & audit logs
- Mandatory login gate (no auto-login)
- Strict RBAC:
    * Customer ('user'): Live Market Watch, Personal Portfolio & Orders, Stock Analysis
    * Admin ('admin'): User & Stock Maintenance, Audit Logs, and all Data Structures & Algorithms labs
"""

import http.cookies
import http.server
import json
import math
import os
import random
import re
import secrets
import sys
import threading
import time
import urllib.parse
import webbrowser

import db as db_module
import main

PORT = 5000
WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
SESSION_COOKIE = "mdsa_session"
MAX_BODY_BYTES = 262_144  # 256 KB max JSON payload
FORMULA_RE = re.compile(r"^[A-Za-z0-9_+\-*/().\s]+$")

# Thread-safe shared state
market_lock = threading.RLock()
database = db_module.Database()
market = None
db_state = {"ready": False, "error": None}


def try_init_mysql():
    """Attempt to connect to MySQL and initialize marketdsa_db without blocking the terminal."""
    try:
        database.test_connection()
        database.init_database(main.BASE)
        sync_market_from_db()
        db_state["ready"] = True
        db_state["error"] = None
        return True, None
    except Exception as exc:
        db_state["ready"] = False
        db_state["error"] = str(exc)
        return False, str(exc)

# Active login sessions: token -> {"user_id": int, "username": str, "role": str}
SESSIONS = {}
# Per-user LIFO undo stacks in memory: user_id -> main.Stack()
USER_UNDO_STACKS = {}
# Login rate limiting: username_lower -> {"fails": int, "locked_until": float}
LOGIN_ATTEMPTS = {}
MAX_LOGIN_FAILS = 5
LOGIN_LOCKOUT_SEC = 60

# Background market tick control (Admin-configurable)
stream_state = {
    "enabled": True,
    "interval_sec": 3.0,
    "tick_count": 0,
}


def parse_qty(raw, max_qty=100_000):
    if isinstance(raw, bool):
        return None, "Quantity must be a whole number."
    try:
        qty = int(raw)
        if str(raw).strip() != str(qty) and not isinstance(raw, int):
            return None, "Quantity must be a whole integer."
    except (ValueError, TypeError):
        return None, "Quantity must be a valid whole number."
    if qty < 1 or qty > max_qty:
        return None, f"Quantity must be between 1 and {max_qty:,} shares."
    return qty, None


def validate_formula_expr(expr: str):
    s = (expr or "").strip()
    if not s:
        return None, "Formula expression cannot be empty."
    if len(s) > 200:
        return None, "Formula is too long (maximum 200 characters)."
    if not FORMULA_RE.match(s):
        return None, "Formula contains invalid characters. Use tickers, numbers, +, -, *, /, and parentheses."
    depth = 0
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return None, "Unbalanced parentheses in formula."
    if depth != 0:
        return None, "Unbalanced parentheses in formula."
    return s, None


def get_undo_stack(user_id: int) -> main.Stack:
    if user_id not in USER_UNDO_STACKS:
        USER_UNDO_STACKS[user_id] = main.Stack()
    return USER_UNDO_STACKS[user_id]


def build_user_linked_list(user_id: int) -> main.LinkedList:
    """Hydrate a user's MySQL holdings into our custom Singly Linked List."""
    ll = main.LinkedList()
    for row in database.get_user_portfolio(user_id):
        ll.append({
            "symbol": row["symbol"],
            "qty": int(row["qty"]),
            "buy": float(row["avg_buy_price"]),
        })
    return ll


def build_user_order_queue(user_id: int) -> main.Queue:
    """Hydrate a user's pending MySQL orders into our custom FIFO Queue."""
    q = main.Queue()
    for row in database.get_user_orders(user_id, status="PENDING", limit=100):
        q.enqueue({
            "id": int(row["id"]),
            "symbol": row["symbol"],
            "side": row["side"],
            "qty": int(row["qty"]),
            "created_at": row["created_at"],
        })
    return q


def rebuild_market_structures():
    """Rebuild BST and Sector Graph whenever stock catalog changes."""
    with market_lock:
        market.bst = main.BST()
        market.graph = main.Graph()
        market._build_structures()


def sync_market_from_db():
    """Load stocks catalog from MySQL into the live Market engine."""
    global market
    with market_lock:
        if market is None:
            market = main.Market()
        db_stocks = database.list_stocks()
        if not db_stocks:
            return

        new_stocks = {}
        new_history = {}
        for row in db_stocks:
            sym = row["symbol"].upper()
            price = float(row["price"])
            if sym in market.stocks:
                d = dict(market.stocks[sym])
                d["name"] = row["name"]
                d["sector"] = row["sector"]
                new_stocks[sym] = d
                new_history[sym] = market.history[sym]
            else:
                new_stocks[sym] = {
                    "symbol": sym,
                    "name": row["name"],
                    "sector": row["sector"],
                    "price": price,
                    "change": float(row.get("change_pct", 0.0)),
                }
                q = main.Queue()
                p = price
                pts = [p]
                for _ in range(main.HIST_LEN - 1):
                    p = max(1.0, round(p * (1 + random.gauss(0, 0.01)), 2))
                    pts.append(p)
                for pt in pts:
                    q.enqueue(pt)
                new_stocks[sym]["price"] = pts[-1]
                new_history[sym] = q

        market.stocks = new_stocks
        market.history = new_history
        rebuild_market_structures()


def background_market_ticker():
    """Runs gentle market ticks in the background so prices stay live for all users."""
    while True:
        interval = max(0.8, float(stream_state.get("interval_sec", 3.0)))
        time.sleep(interval)
        if not stream_state.get("enabled", True) or market is None:
            continue
        try:
            with market_lock:
                market.tick()
                stream_state["tick_count"] += 1
                # Persist updated prices to MySQL periodically (every 3 ticks)
                if stream_state["tick_count"] % 3 == 0:
                    try:
                        database.sync_stock_prices(market.stocks)
                    except Exception:
                        pass
        except Exception:
            pass


def bst_node_to_dict(node):
    if not node:
        return None
    return {
        "key": node.key,
        "symbol": node.data.get("symbol") if isinstance(node.data, dict) else str(node.data),
        "name": node.data.get("name", "") if isinstance(node.data, dict) else "",
        "sector": node.data.get("sector", "") if isinstance(node.data, dict) else "",
        "price": node.data.get("price", 0.0) if isinstance(node.data, dict) else 0.0,
        "left": bst_node_to_dict(node.left),
        "right": bst_node_to_dict(node.right),
    }


def tree_walk(node, mode):
    if not node:
        return []
    l = tree_walk(node.left, mode)
    r = tree_walk(node.right, mode)
    if mode == "in":
        return l + [node.key] + r
    if mode == "pre":
        return [node.key] + l + r
    return l + r + [node.key]


def run_all_phases_selftest():
    """Phase 4 Final Testing & Demonstration across all 4 syllabus phases."""
    checks = []

    # Phase 1: Linked List CRUD + Stack + Queue + Expression Evaluation
    t0 = time.perf_counter()
    ll = main.LinkedList()
    ll.append({"symbol": "AAPL", "qty": 10})
    ll.append({"symbol": "MSFT", "qty": 5})
    ll.update("symbol", "AAPL", qty=15)
    found_ll = ll.find("symbol", "AAPL")
    deleted_ll = ll.delete("symbol", "MSFT")
    st = main.Stack()
    st.push("BUY_AAPL"); st.push("SELL_MSFT")
    popped = st.pop()
    q = main.Queue()
    q.enqueue("ORD1"); q.enqueue("ORD2")
    deq = q.dequeue()
    expr_val = main.evaluate("(100 + 200) / 2", {})
    p1_ok = (found_ll and found_ll["qty"] == 15 and deleted_ll and ll.size == 1 and popped == "SELL_MSFT" and deq == "ORD1" and expr_val == 150.0)
    checks.append({
        "phase": "Phase 1",
        "name": "Linear DSA (Linked List CRUD, Stack, Queue, Expression Eval)",
        "passed": bool(p1_ok),
        "time_ms": round((time.perf_counter() - t0) * 1000, 3),
        "detail": f"LL size={ll.size}, Stack LIFO={popped}, Queue FIFO={deq}, Eval (100+200)/2={expr_val}",
    })

    # Phase 2: Binary Tree, BST Traversals & Search, Graph BFS/DFS
    t0 = time.perf_counter()
    with market_lock:
        bt = main.BinaryTree()
        for sym, d in market.stocks.items():
            bt.insert(sym, d)
        inorder = market.bst.inorder()
        sample_sym = next(iter(market.stocks.keys()))
        bst_hit = market.bst.search(sample_sym)
        bfs_order = market.graph.bfs(sample_sym)
        dfs_order = market.graph.dfs(sample_sym)
        total_stocks = len(market.stocks)
    p2_ok = (
        bt.root is not None
        and inorder == sorted(inorder)
        and bst_hit is not None
        and len(bfs_order) == total_stocks
        and len(dfs_order) == total_stocks
    )
    checks.append({
        "phase": "Phase 2",
        "name": "Hierarchical & Graph (Binary Tree, BST, BFS & DFS)",
        "passed": bool(p2_ok),
        "time_ms": round((time.perf_counter() - t0) * 1000, 3),
        "detail": f"BT root={bt.root.key if bt.root else '-'}, BST in-order sorted={len(inorder)} nodes, BFS/DFS reached {len(bfs_order)}/{total_stocks} stocks",
    })

    # Phase 3: Linear Search, Binary Search, Merge/Quick/Insertion Sort
    t0 = time.perf_counter()
    with market_lock:
        rows = list(market.stocks.values())
    m_sorted = main.merge_sort(rows, key=lambda d: d["symbol"])
    q_sorted = main.quick_sort(rows, key=lambda d: d["symbol"])
    i_sorted = main.insertion_sort(rows, key=lambda d: d["symbol"])
    target_sym = m_sorted[-1]["symbol"] if m_sorted else ""
    lin_idx = main.linear_search(m_sorted, lambda d: d["symbol"], target_sym)
    bin_idx = main.binary_search(m_sorted, lambda d: d["symbol"], target_sym)
    p3_ok = (
        [x["symbol"] for x in m_sorted] == [x["symbol"] for x in q_sorted] == [x["symbol"] for x in i_sorted]
        and lin_idx == bin_idx and bin_idx >= 0
    )
    checks.append({
        "phase": "Phase 3",
        "name": "Searching & Sorting (Linear/Binary + Merge/Quick/Insertion)",
        "passed": bool(p3_ok),
        "time_ms": round((time.perf_counter() - t0) * 1000, 3),
        "detail": f"All 3 sorts match ({len(m_sorted)} stocks); target '{target_sym}' found at idx {bin_idx}",
    })

    # Phase 4: Greedy Max-Profit Buy/Sell Algorithm
    t0 = time.perf_counter()
    test_prices = [100.0, 90.0, 120.0, 110.0, 150.0, 140.0]
    g_profit, g_trades = main.greedy_max_profit(test_prices)
    p4_ok = (round(g_profit, 2) == 70.0 and len(g_trades) == 2)
    checks.append({
        "phase": "Phase 4",
        "name": "Greedy Algorithm (Peak-Valley Max-Profit Signals, O(n))",
        "passed": bool(p4_ok),
        "time_ms": round((time.perf_counter() - t0) * 1000, 3),
        "detail": f"Test series [100,90,120,110,150,140] -> {len(g_trades)} trades, max profit = ${g_profit:.2f}",
    })

    return {
        "all_passed": all(c["passed"] for c in checks),
        "total": len(checks),
        "passed_count": sum(1 for c in checks if c["passed"]),
        "checks": checks,
    }


def get_enriched_stocks():
    with market_lock:
        stocks_list = []
        for s, d in market.stocks.items():
            p_hist = market.prices(s)
            item = dict(d)
            item["history"] = [round(p, 2) for p in p_hist[-14:]] if p_hist else [d["price"]]
            item["high"] = round(max(p_hist) if p_hist else d["price"], 2)
            item["low"] = round(min(p_hist) if p_hist else d["price"], 2)
            vol_seed = sum(ord(c) for c in s)
            item["volume"] = f"{round(((vol_seed * 17) % 850 + 110) / 10, 1)}M"
            stocks_list.append(item)
        return stocks_list


def format_portfolio_response(user_id: int):
    user = database.get_user_by_id(user_id)
    ll = build_user_linked_list(user_id)
    holdings = []
    total_invested = 0.0
    total_current = 0.0
    with market_lock:
        for item in ll:
            symbol = item["symbol"]
            qty = item["qty"]
            buy = item["buy"]
            stock_info = market.stocks.get(symbol, {})
            cur_price = stock_info.get("price", buy)
            invested = buy * qty
            current_val = cur_price * qty
            pl = current_val - invested
            pl_percent = ((cur_price - buy) / buy * 100) if buy > 0 else 0.0
            total_invested += invested
            total_current += current_val
            holdings.append({
                "symbol": symbol,
                "name": stock_info.get("name", symbol),
                "sector": stock_info.get("sector", "Other"),
                "qty": qty,
                "buy": round(buy, 2),
                "current": round(cur_price, 2),
                "market_value": round(current_val, 2),
                "pl": round(pl, 2),
                "pl_percent": round(pl_percent, 2),
            })

    return {
        "user_id": user_id,
        "username": user["username"] if user else "",
        "balance": round(float(user["balance"]), 2) if user else 0.0,
        "holdings": holdings,
        "total_invested": round(total_invested, 2),
        "total_current": round(total_current, 2),
        "total_pl": round(total_current - total_invested, 2),
        "size": ll.size,
    }


def execute_buy_for_user(user: dict, symbol: str, qty: int, record_order=True):
    """Execute a stock BUY for a user, updating MySQL balance, portfolio, orders, undo stack & audit log."""
    with market_lock:
        if symbol not in market.stocks:
            return False, "Unknown stock symbol.", None
        price = float(market.stocks[symbol]["price"])

    cost = round(price * qty, 2)
    fresh_user = database.get_user_by_id(user["id"])
    balance = float(fresh_user["balance"])
    if balance < cost:
        return False, f"Insufficient cash balance. Need ${cost:,.2f}, available ${balance:,.2f}.", None

    ll = build_user_linked_list(user["id"])
    existing = ll.find("symbol", symbol)
    if existing:
        old_qty = existing["qty"]
        old_buy = existing["buy"]
        new_qty = old_qty + qty
        new_avg = round(((old_qty * old_buy) + (qty * price)) / new_qty, 2)
        database.upsert_holding(user["id"], symbol, new_qty, new_avg)
        get_undo_stack(user["id"]).push({
            "op": "BUY_MORE",
            "symbol": symbol,
            "qty": qty,
            "prev_qty": old_qty,
            "prev_buy": old_buy,
            "cost": cost,
        })
    else:
        database.upsert_holding(user["id"], symbol, qty, price)
        get_undo_stack(user["id"]).push({
            "op": "BUY_NEW",
            "symbol": symbol,
            "qty": qty,
            "cost": cost,
        })

    new_balance = round(balance - cost, 2)
    database.update_balance(user["id"], new_balance)
    if record_order:
        database.create_order(user["id"], symbol, "BUY", qty, price, status="EXECUTED")
    database.log_event(
        user["id"],
        user["username"],
        user["role"],
        "TRADE_BUY",
        f"Bought {qty} {symbol} @ ${price:.2f} (Total ${cost:,.2f})",
    )
    return True, None, {"symbol": symbol, "side": "BUY", "qty": qty, "price": price, "total": cost, "balance": new_balance}


def execute_sell_for_user(user: dict, symbol: str, qty: int, record_order=True):
    """Execute a stock SELL for a user, crediting balance & updating MySQL portfolio."""
    with market_lock:
        if symbol not in market.stocks:
            return False, "Unknown stock symbol.", None
        price = float(market.stocks[symbol]["price"])

    ll = build_user_linked_list(user["id"])
    existing = ll.find("symbol", symbol)
    if not existing or existing["qty"] < qty:
        held = existing["qty"] if existing else 0
        return False, f"Insufficient shares of {symbol}. You hold {held} share(s).", None

    proceeds = round(price * qty, 2)
    fresh_user = database.get_user_by_id(user["id"])
    balance = float(fresh_user["balance"])
    old_qty = existing["qty"]
    old_buy = existing["buy"]
    rem_qty = old_qty - qty

    if rem_qty <= 0:
        database.delete_holding(user["id"], symbol)
    else:
        database.upsert_holding(user["id"], symbol, rem_qty, old_buy)

    new_balance = round(balance + proceeds, 2)
    database.update_balance(user["id"], new_balance)

    get_undo_stack(user["id"]).push({
        "op": "SELL",
        "symbol": symbol,
        "qty": qty,
        "prev_qty": old_qty,
        "prev_buy": old_buy,
        "proceeds": proceeds,
    })

    if record_order:
        database.create_order(user["id"], symbol, "SELL", qty, price, status="EXECUTED")
    database.log_event(
        user["id"],
        user["username"],
        user["role"],
        "TRADE_SELL",
        f"Sold {qty} {symbol} @ ${price:.2f} (Proceeds ${proceeds:,.2f})",
    )
    return True, None, {"symbol": symbol, "side": "SELL", "qty": qty, "price": price, "total": proceeds, "balance": new_balance}


class StockDSAHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def get_session_token(self):
        raw_cookie = self.headers.get("Cookie", "")
        if not raw_cookie:
            return None
        c = http.cookies.SimpleCookie()
        try:
            c.load(raw_cookie)
        except Exception:
            return None
        if SESSION_COOKIE in c:
            return c[SESSION_COOKIE].value
        return None

    def get_current_user(self):
        token = self.get_session_token()
        if not token or token not in SESSIONS:
            return None
        sess = SESSIONS[token]
        user = database.get_user_by_id(sess["user_id"])
        if not user or user["status"] != "active":
            SESSIONS.pop(token, None)
            return None
        # Sync role in case admin updated it
        sess["role"] = user["role"]
        return user

    def require_auth(self):
        user = self.get_current_user()
        if not user:
            self.send_json({"success": False, "error": "Authentication required. Please sign in."}, status=401)
            return None
        return user

    def require_admin(self):
        user = self.require_auth()
        if not user:
            return None
        if user["role"] != "admin":
            self.send_json({"success": False, "error": "Administrator access required."}, status=403)
            return None
        return user

    def send_json(self, data, status=200, extra_headers=None):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for k, v in extra_headers:
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, filepath, content_type):
        if not os.path.exists(filepath):
            self.send_error(404, "File Not Found")
            return
        with open(filepath, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(content)

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def _public_user_dict(self, u):
        return {
            "id": u["id"],
            "username": u["username"],
            "full_name": u["full_name"],
            "email": u["email"],
            "role": u["role"],
            "balance": round(float(u["balance"]), 2),
            "status": u["status"],
            "created_at": u["created_at"],
            "last_login": u["last_login"],
        }

    # ========================================================================
    # GET ENDPOINTS
    # ========================================================================
    def do_GET(self):
        try:
            self._handle_GET()
        except Exception as exc:
            import traceback
            traceback.print_exc()
            if self.path.startswith("/api/"):
                self.send_json({"success": False, "error": f"Internal server error: {exc}"}, status=500)
            else:
                self.send_error(500, f"Internal Server Error: {exc}")

    def _handle_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        # Static web assets
        if path in ("/", "/index.html"):
            return self.send_file(os.path.join(WEB_DIR, "index.html"), "text/html; charset=utf-8")
        elif path in ("/style.css", "/web/style.css"):
            return self.send_file(os.path.join(WEB_DIR, "style.css"), "text/css; charset=utf-8")
        elif path in ("/app.js", "/web/app.js"):
            return self.send_file(os.path.join(WEB_DIR, "app.js"), "application/javascript; charset=utf-8")

        # Public auth state check (used on startup to show MySQL Setup or Login Gate vs Portal)
        if path == "/api/auth/me":
            if not db_state["ready"]:
                return self.send_json({
                    "authenticated": False,
                    "db_ready": False,
                    "db_error": db_state["error"],
                    "db_config": {
                        "host": database.config["host"],
                        "port": database.config["port"],
                        "user": database.config["user"],
                        "database": database.config["database"],
                    },
                    "database": database.config["database"],
                    "live": False,
                })
            user = self.get_current_user()
            if not user:
                return self.send_json({
                    "authenticated": False,
                    "db_ready": True,
                    "database": database.config["database"],
                    "live": market.live if market else False,
                })
            return self.send_json({
                "authenticated": True,
                "db_ready": True,
                "user": self._public_user_dict(user),
                "database": database.config["database"],
                "live": market.live if market else False,
                "stream": stream_state,
            })

        if path.startswith("/api/") and not db_state["ready"]:
            return self.send_json({"success": False, "error": "MySQL database is not connected yet."}, status=503)

        # Authenticated endpoints (Customer & Admin)
        if path == "/api/status":
            user = self.require_auth()
            if not user:
                return
            ll = build_user_linked_list(user["id"])
            q = build_user_order_queue(user["id"])
            return self.send_json({
                "user": self._public_user_dict(user),
                "live": market.live,
                "stream": stream_state,
                "stocks_count": len(market.stocks),
                "portfolio_size": ll.size,
                "orders_count": len(q),
                "undo_count": len(get_undo_stack(user["id"])),
                "database": database.config["database"],
            })

        elif path in ("/api/market", "/api/stocks"):
            user = self.require_auth()
            if not user:
                return
            return self.send_json({
                "stocks": get_enriched_stocks(),
                "live": market.live,
                "stream_enabled": stream_state["enabled"],
                "timestamp": time.strftime("%H:%M:%S"),
            })

        elif path == "/api/portfolio":
            user = self.require_auth()
            if not user:
                return
            return self.send_json(format_portfolio_response(user["id"]))

        elif path == "/api/orders":
            user = self.require_auth()
            if not user:
                return
            pending = database.get_user_orders(user["id"], status="PENDING", limit=50)
            history = database.get_user_orders(user["id"], limit=40)
            with market_lock:
                for o in pending:
                    o["current_price"] = market.stocks.get(o["symbol"], {}).get("price", 0.0)
            return self.send_json({
                "orders": pending,
                "history": history,
                "count": len(pending),
            })

        elif path == "/api/undo/peek":
            user = self.require_auth()
            if not user:
                return
            target_uid = user["id"]
            if user["role"] == "admin" and "user_id" in query:
                try:
                    target_uid = int(query["user_id"][0])
                except ValueError:
                    pass
            st = get_undo_stack(target_uid)
            return self.send_json({"top": st.peek(), "empty": st.empty(), "size": len(st)})

        elif path in ("/api/analysis/signals", "/api/greedy"):
            user = self.require_auth()
            if not user:
                return
            default_sym = next(iter(market.stocks.keys()), "AAPL")
            symbol = query.get("symbol", [default_sym])[0].upper()
            with market_lock:
                if symbol not in market.stocks:
                    return self.send_json({"error": "Unknown symbol"}, status=400)
                prices = market.prices(symbol)
                stock_meta = dict(market.stocks[symbol])
            profit, trades_raw = main.greedy_max_profit(prices)
            trades = []
            for b, s, bp, sp in trades_raw:
                trades.append({
                    "buy_idx": b,
                    "sell_idx": s,
                    "buy_price": round(bp, 2),
                    "sell_price": round(sp, 2),
                    "profit": round(sp - bp, 2),
                })
            avg_price = round(sum(prices) / len(prices), 2) if prices else 0.0
            high_price = round(max(prices), 2) if prices else 0.0
            low_price = round(min(prices), 2) if prices else 0.0
            return self.send_json({
                "symbol": symbol,
                "name": stock_meta["name"],
                "sector": stock_meta["sector"],
                "current_price": stock_meta["price"],
                "change": stock_meta["change"],
                "avg_price": avg_price,
                "high_price": high_price,
                "low_price": low_price,
                "prices": [round(p, 2) for p in prices],
                "trades": trades,
                "max_profit": round(profit, 2),
            })

        # ====================================================================
        # ADMIN-ONLY GET ENDPOINTS (Maintenance + ALL DSA Lab Views)
        # ====================================================================
        elif path == "/api/admin/overview":
            if not self.require_admin():
                return
            overview = database.get_admin_overview()
            overview["stream"] = stream_state
            overview["live"] = market.live
            overview["active_sessions"] = len(SESSIONS)
            return self.send_json(overview)

        elif path == "/api/admin/users":
            if not self.require_admin():
                return
            return self.send_json({"users": database.list_users_with_stats()})

        elif path == "/api/admin/users/portfolio":
            admin = self.require_admin()
            if not admin:
                return
            try:
                uid = int(query.get("user_id", [str(admin["id"])])[0])
            except ValueError:
                uid = admin["id"]
            pf = format_portfolio_response(uid)
            pending = database.get_user_orders(uid, status="PENDING", limit=50)
            history = database.get_user_orders(uid, limit=30)
            st = get_undo_stack(uid)
            pf["pending_orders"] = pending
            pf["order_history"] = history
            pf["undo_top"] = st.peek()
            pf["undo_empty"] = st.empty()
            return self.send_json(pf)

        elif path == "/api/admin/logs":
            if not self.require_admin():
                return
            try:
                limit = max(1, min(int(query.get("limit", ["80"])[0]), 500))
            except (ValueError, TypeError):
                limit = 80
            return self.send_json({"logs": database.get_audit_logs(limit=limit)})

        elif path == "/api/bst":
            if not self.require_admin():
                return
            with market_lock:
                bt = main.BinaryTree()
                for sym, d in market.stocks.items():
                    bt.insert(sym, d)
                return self.send_json({
                    "root_key": market.bst.root.key if market.bst.root else None,
                    "inorder": market.bst.inorder(),
                    "preorder": market.bst.preorder(),
                    "postorder": market.bst.postorder(),
                    "tree": bst_node_to_dict(market.bst.root),
                    "bt_root_key": bt.root.key if bt.root else None,
                    "bt_inorder": tree_walk(bt.root, "in"),
                    "bt_preorder": tree_walk(bt.root, "pre"),
                    "bt_postorder": tree_walk(bt.root, "post"),
                    "bt_tree": bst_node_to_dict(bt.root),
                })

        elif path == "/api/graph":
            if not self.require_admin():
                return
            with market_lock:
                nodes = []
                by_sector = {}
                for s, d in market.stocks.items():
                    nodes.append({"id": s, "name": d["name"], "sector": d["sector"], "price": d["price"]})
                    by_sector.setdefault(d["sector"], []).append(s)
                edges = []
                added = set()
                for u, neighbors in market.graph.adj.items():
                    for v in neighbors:
                        pair = tuple(sorted([u, v]))
                        if pair not in added:
                            added.add(pair)
                            edges.append({"source": u, "target": v})
                return self.send_json({
                    "nodes": nodes,
                    "edges": edges,
                    "sectors": by_sector,
                    "adjacency_list": {k: list(v) for k, v in market.graph.adj.items()},
                })

        elif path == "/api/admin/selftest":
            if not self.require_admin():
                return
            return self.send_json(run_all_phases_selftest())

        if path.startswith("/api/"):
            return self.send_json({"success": False, "error": f"API endpoint not found: {path}"}, status=404)
        self.send_error(404, "Not Found")

    # ========================================================================
    # POST ENDPOINTS
    # ========================================================================
    def do_POST(self):
        try:
            self._handle_POST()
        except Exception as exc:
            import traceback
            traceback.print_exc()
            self.send_json({"success": False, "error": f"Internal server error: {exc}"}, status=500)

    def _handle_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        try:
            content_len = int(self.headers.get("Content-Length", 0))
        except (ValueError, TypeError):
            return self.send_json({"success": False, "error": "Invalid Content-Length header."}, status=400)
        if content_len < 0 or content_len > MAX_BODY_BYTES:
            return self.send_json({"success": False, "error": "Request payload too large."}, status=413)

        body = self.rfile.read(content_len).decode("utf-8", errors="replace") if content_len > 0 else "{}"
        try:
            req_data = json.loads(body) if body.strip() else {}
            if not isinstance(req_data, dict):
                return self.send_json({"success": False, "error": "Request body must be a JSON object."}, status=400)
        except Exception:
            return self.send_json({"success": False, "error": "Malformed JSON payload."}, status=400)

        if not db_state["ready"]:
            # Re-read db_config.json dynamically in case user just saved their MySQL password
            database.config = database.load_config()
            ok, err = try_init_mysql()
            if not ok:
                return self.send_json(
                    {
                        "success": False,
                        "error": f"MySQL connection failed ({err}). Set your MySQL root password in db_config.json and try again.",
                    },
                    status=503,
                )

        # ---------------- PUBLIC AUTH ENDPOINTS ----------------
        if path == "/api/auth/register":
            username = str(req_data.get("username", "")).strip()
            password = str(req_data.get("password", ""))
            confirm_pw = req_data.get("confirm_password")
            full_name = str(req_data.get("full_name", "")).strip()
            email = str(req_data.get("email", "")).strip()

            if confirm_pw is not None and password != str(confirm_pw):
                return self.send_json({"success": False, "error": "Passwords do not match."}, status=400)

            # Public registration ALWAYS creates a customer ('user') account with required profile fields
            user, err = database.create_user(
                username=username,
                password=password,
                full_name=full_name,
                email=email,
                role="user",
                balance=100000.00,
                require_profile=True,
            )
            if err:
                return self.send_json({"success": False, "error": err}, status=400)

            token = secrets.token_hex(32)
            SESSIONS[token] = {"user_id": user["id"], "username": user["username"], "role": user["role"]}
            database.log_event(user["id"], user["username"], user["role"], "REGISTER", f"Customer registered ({user['email']})")
            cookie_hdr = f"{SESSION_COOKIE}={token}; Path=/; HttpOnly; SameSite=Lax"
            return self.send_json(
                {
                    "success": True,
                    "user": self._public_user_dict(user),
                    "database": database.config["database"],
                    "live": market.live if market else False,
                    "stream": stream_state,
                },
                extra_headers=[("Set-Cookie", cookie_hdr)],
            )

        elif path == "/api/auth/login":
            username = str(req_data.get("username", "")).strip()
            password = str(req_data.get("password", ""))
            if not username or not password:
                return self.send_json({"success": False, "error": "Please enter both username and password."}, status=400)

            key = username.lower()
            now = time.time()
            attempt = LOGIN_ATTEMPTS.get(key, {"fails": 0, "locked_until": 0.0})
            if attempt["locked_until"] > now:
                wait_s = int(math.ceil(attempt["locked_until"] - now))
                return self.send_json(
                    {"success": False, "error": f"Too many failed login attempts. Try again in {wait_s}s."},
                    status=429,
                )

            user, err = database.verify_login(username, password)
            if err:
                attempt["fails"] += 1
                if attempt["fails"] >= MAX_LOGIN_FAILS:
                    attempt["locked_until"] = now + LOGIN_LOCKOUT_SEC
                    attempt["fails"] = 0
                    LOGIN_ATTEMPTS[key] = attempt
                    return self.send_json(
                        {"success": False, "error": f"Too many failed attempts. Account sign-in temporarily locked for {LOGIN_LOCKOUT_SEC}s."},
                        status=429,
                    )
                LOGIN_ATTEMPTS[key] = attempt
                rem = MAX_LOGIN_FAILS - attempt["fails"]
                return self.send_json({"success": False, "error": f"{err} ({rem} attempt{'s' if rem != 1 else ''} left before cooldown)."}, status=401)

            LOGIN_ATTEMPTS.pop(key, None)
            token = secrets.token_hex(32)
            SESSIONS[token] = {"user_id": user["id"], "username": user["username"], "role": user["role"]}
            database.log_event(user["id"], user["username"], user["role"], "LOGIN", f"Signed in as {user['role'].upper()}")
            cookie_hdr = f"{SESSION_COOKIE}={token}; Path=/; HttpOnly; SameSite=Lax"
            return self.send_json(
                {
                    "success": True,
                    "user": self._public_user_dict(user),
                    "database": database.config["database"],
                    "live": market.live if market else False,
                    "stream": stream_state,
                },
                extra_headers=[("Set-Cookie", cookie_hdr)],
            )

        elif path == "/api/auth/logout":
            token = self.get_session_token()
            if token and token in SESSIONS:
                sess = SESSIONS.pop(token)
                database.log_event(sess["user_id"], sess["username"], sess["role"], "LOGOUT", "User signed out")
            cookie_hdr = f"{SESSION_COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"
            return self.send_json({"success": True}, extra_headers=[("Set-Cookie", cookie_hdr)])

        # ---------------- AUTHENTICATED CUSTOMER + ADMIN ENDPOINTS ----------------
        if path == "/api/market/sort":
            user = self.require_auth()
            if not user:
                return
            by = str(req_data.get("by", "change")).lower()
            if by not in ("price", "change", "symbol"):
                return self.send_json({"success": False, "error": "Invalid sort field."}, status=400)
            algo = str(req_data.get("algorithm", "merge")).lower() if user["role"] == "admin" else "merge"
            if algo not in ("merge", "quick", "insertion"):
                return self.send_json({"success": False, "error": "Invalid sort algorithm."}, status=400)
            key_fn = {
                "price": lambda d: d["price"],
                "change": lambda d: d["change"],
                "symbol": lambda d: d["symbol"],
            }[by]
            algo_fn = {
                "merge": main.merge_sort,
                "quick": main.quick_sort,
                "insertion": main.insertion_sort,
            }[algo]

            rows = get_enriched_stocks()
            t0 = time.perf_counter()
            sorted_rows = algo_fn(rows, key=key_fn)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            if req_data.get("descending", False):
                sorted_rows.reverse()

            return self.send_json({
                "stocks": sorted_rows,
                "elapsed_ms": round(elapsed_ms, 4),
                "algorithm": algo,
                "by": by,
            })

        elif path in ("/api/portfolio/add", "/api/portfolio/buy"):
            user = self.require_auth()
            if not user:
                return
            symbol = str(req_data.get("symbol", "")).strip().upper()
            qty, qerr = parse_qty(req_data.get("qty"))
            if qerr:
                return self.send_json({"success": False, "error": qerr}, status=400)
            ok, err, details = execute_buy_for_user(user, symbol, qty, record_order=True)
            if not ok:
                return self.send_json({"success": False, "error": err}, status=400)
            return self.send_json({"success": True, "trade": details})

        elif path == "/api/portfolio/sell":
            user = self.require_auth()
            if not user:
                return
            symbol = str(req_data.get("symbol", "")).strip().upper()
            qty, qerr = parse_qty(req_data.get("qty"))
            if qerr:
                return self.send_json({"success": False, "error": qerr}, status=400)
            ok, err, details = execute_sell_for_user(user, symbol, qty, record_order=True)
            if not ok:
                return self.send_json({"success": False, "error": err}, status=400)
            return self.send_json({"success": True, "trade": details})

        elif path == "/api/portfolio/delete":
            user = self.require_auth()
            if not user:
                return
            symbol = str(req_data.get("symbol", "")).strip().upper()
            if not symbol:
                return self.send_json({"success": False, "error": "Stock symbol is required."}, status=400)
            ll = build_user_linked_list(user["id"])
            existing = ll.find("symbol", symbol)
            if not existing:
                return self.send_json({"success": False, "error": "Position not found."}, status=404)
            ok, err, details = execute_sell_for_user(user, symbol, existing["qty"], record_order=True)
            if not ok:
                return self.send_json({"success": False, "error": err}, status=400)
            return self.send_json({"success": True, "trade": details})

        elif path == "/api/orders/add":
            user = self.require_auth()
            if not user:
                return
            symbol = str(req_data.get("symbol", "")).strip().upper()
            side = str(req_data.get("side", "BUY")).strip().upper()
            qty, qerr = parse_qty(req_data.get("qty"))
            if qerr:
                return self.send_json({"success": False, "error": qerr}, status=400)
            if side not in ("BUY", "SELL"):
                return self.send_json({"success": False, "error": "Order side must be BUY or SELL."}, status=400)
            with market_lock:
                if symbol not in market.stocks:
                    return self.send_json({"success": False, "error": f"Unknown stock symbol '{symbol}'."}, status=400)
                price = float(market.stocks[symbol]["price"])

            # Pre-validate cash / holdings before queueing
            if side == "BUY":
                est_cost = round(price * qty, 2)
                if float(user["balance"]) < est_cost:
                    return self.send_json(
                        {"success": False, "error": f"Insufficient cash balance to queue BUY {qty} {symbol} (est. ${est_cost:,.2f}, available ${float(user['balance']):,.2f})."},
                        status=400,
                    )
            else:
                ll = build_user_linked_list(user["id"])
                existing = ll.find("symbol", symbol)
                held = existing["qty"] if existing else 0
                if held < qty:
                    return self.send_json(
                        {"success": False, "error": f"Cannot queue SELL {qty} {symbol}: you currently hold {held} share(s)."},
                        status=400,
                    )

            oid = database.create_order(user["id"], symbol, side, qty, price, status="PENDING")
            database.log_event(user["id"], user["username"], user["role"], "ORDER_QUEUED", f"Queued {side} {qty} {symbol} (Order #{oid})")
            pending = database.get_user_orders(user["id"], status="PENDING")
            return self.send_json({"success": True, "order_id": oid, "count": len(pending)})

        elif path == "/api/orders/execute":
            user = self.require_auth()
            if not user:
                return
            target_uid = user["id"]
            if user["role"] == "admin" and req_data.get("user_id"):
                try:
                    target_uid = int(req_data["user_id"])
                except (ValueError, TypeError):
                    return self.send_json({"success": False, "error": "Invalid user ID."}, status=400)
            target_user = database.get_user_by_id(target_uid)
            if not target_user:
                return self.send_json({"success": False, "error": "Target user not found."}, status=404)

            q = build_user_order_queue(target_uid)
            if q.empty():
                return self.send_json({"success": False, "error": "Order queue is empty."}, status=400)
            o = q.dequeue()
            if o["side"] == "BUY":
                ok, err, details = execute_buy_for_user(target_user, o["symbol"], o["qty"], record_order=False)
            else:
                ok, err, details = execute_sell_for_user(target_user, o["symbol"], o["qty"], record_order=False)
            if not ok:
                return self.send_json({"success": False, "error": err}, status=400)

            database.mark_order_executed(o["id"], details["price"], o["qty"])
            return self.send_json({"success": True, "executed": details})

        elif path == "/api/orders/cancel":
            user = self.require_auth()
            if not user:
                return
            try:
                order_id = int(req_data.get("order_id", 0))
            except (ValueError, TypeError):
                return self.send_json({"success": False, "error": "Invalid order ID."}, status=400)
            if order_id <= 0:
                return self.send_json({"success": False, "error": "Invalid order ID."}, status=400)
            ok = database.cancel_order(user["id"], order_id)
            if not ok:
                return self.send_json({"success": False, "error": "Pending order not found or already processed."}, status=404)
            database.log_event(user["id"], user["username"], user["role"], "ORDER_CANCELLED", f"Cancelled pending order #{order_id}")
            return self.send_json({"success": True})

        elif path == "/api/calculator/evaluate":
            user = self.require_admin()
            if not user:
                return
            expr, ferr = validate_formula_expr(req_data.get("expression", ""))
            if ferr:
                return self.send_json({"success": False, "error": ferr}, status=400)
            with market_lock:
                prices = {s: d["price"] for s, d in market.stocks.items()}
            try:
                res = main.evaluate(expr, prices)
                if res is None or not math.isfinite(float(res)):
                    return self.send_json({"success": False, "error": "Formula produced an undefined numeric result."}, status=400)
                used_vars = {k: v for k, v in prices.items() if re.search(rf"\b{re.escape(k)}\b", expr.upper())}
                return self.send_json({
                    "success": True,
                    "expression": expr,
                    "result": round(float(res), 4),
                    "variables": used_vars,
                })
            except ZeroDivisionError:
                return self.send_json({"success": False, "error": "Division by zero is not allowed."}, status=400)
            except ValueError as e:
                return self.send_json({"success": False, "error": f"Unknown stock symbol or invalid number in formula ({e})."}, status=400)
            except Exception:
                return self.send_json({"success": False, "error": "Invalid formula syntax. Example: (AAPL + MSFT) / 2"}, status=400)

        # ---------------- ADMIN-ONLY POST ENDPOINTS ----------------
        elif path == "/api/market/tick":
            admin = self.require_admin()
            if not admin:
                return
            with market_lock:
                market.tick()
                stream_state["tick_count"] += 1
                try:
                    database.sync_stock_prices(market.stocks)
                except Exception:
                    pass
            return self.send_json({
                "success": True,
                "stocks": get_enriched_stocks(),
                "timestamp": time.strftime("%H:%M:%S"),
            })

        elif path == "/api/admin/stream":
            admin = self.require_admin()
            if not admin:
                return
            if "enabled" in req_data:
                stream_state["enabled"] = bool(req_data["enabled"])
            if "interval_sec" in req_data:
                try:
                    iv = float(req_data["interval_sec"])
                    if not math.isfinite(iv):
                        raise ValueError()
                except (ValueError, TypeError):
                    return self.send_json({"success": False, "error": "Invalid interval value."}, status=400)
                stream_state["interval_sec"] = max(0.8, min(30.0, iv))
            database.log_event(
                admin["id"], admin["username"], "admin", "STREAM_CONFIG",
                f"Auto-stream={'ON' if stream_state['enabled'] else 'OFF'}, interval={stream_state['interval_sec']}s",
            )
            return self.send_json({"success": True, "stream": stream_state})

        elif path == "/api/admin/users/create":
            admin = self.require_admin()
            if not admin:
                return
            user, err = database.create_user(
                username=str(req_data.get("username", "")),
                password=str(req_data.get("password", "")),
                full_name=str(req_data.get("full_name", "")),
                email=str(req_data.get("email", "")),
                role=str(req_data.get("role", "user")),
                balance=req_data.get("balance", 100000.00),
                require_profile=False,
            )
            if err:
                return self.send_json({"success": False, "error": err}, status=400)
            database.log_event(
                admin["id"], admin["username"], "admin", "ADMIN_CREATE_USER",
                f"Created {user['role'].upper()} account '{user['username']}'",
            )
            return self.send_json({"success": True, "user": self._public_user_dict(user)})

        elif path == "/api/admin/users/update":
            admin = self.require_admin()
            if not admin:
                return
            try:
                uid = int(req_data.get("user_id", 0))
            except (ValueError, TypeError):
                return self.send_json({"success": False, "error": "Invalid user ID."}, status=400)
            target = database.get_user_by_id(uid)
            if not target:
                return self.send_json({"success": False, "error": "User not found."}, status=404)
            if uid == admin["id"] and req_data.get("status") == "disabled":
                return self.send_json({"success": False, "error": "You cannot disable your own admin account."}, status=400)
            if uid == admin["id"] and req_data.get("role") == "user":
                return self.send_json({"success": False, "error": "You cannot demote your own admin account."}, status=400)

            # Prevent removing the last active administrator
            if target["role"] == "admin" and target["status"] == "active":
                if (req_data.get("status") == "disabled" or req_data.get("role") == "user") and database.count_active_admins() <= 1:
                    return self.send_json({"success": False, "error": "At least one active administrator must remain."}, status=400)

            ok, err = database.update_user_admin(
                user_id=uid,
                role=req_data.get("role"),
                status=req_data.get("status"),
                balance=req_data.get("balance"),
                full_name=req_data.get("full_name"),
                email=req_data.get("email"),
                new_password=req_data.get("new_password"),
            )
            if err:
                return self.send_json({"success": False, "error": err}, status=400)
            database.log_event(
                admin["id"], admin["username"], "admin", "ADMIN_UPDATE_USER",
                f"Updated user '{target['username']}' (fields: {', '.join(k for k in req_data if k not in ('user_id', 'new_password'))})",
            )
            return self.send_json({"success": ok})

        elif path == "/api/admin/users/delete":
            admin = self.require_admin()
            if not admin:
                return
            try:
                uid = int(req_data.get("user_id", 0))
            except (ValueError, TypeError):
                return self.send_json({"success": False, "error": "Invalid user ID."}, status=400)
            if uid == admin["id"]:
                return self.send_json({"success": False, "error": "You cannot delete your own active admin account."}, status=400)
            target = database.get_user_by_id(uid)
            if not target:
                return self.send_json({"success": False, "error": "User not found."}, status=404)
            if target["role"] == "admin" and target["status"] == "active" and database.count_active_admins() <= 1:
                return self.send_json({"success": False, "error": "Cannot delete the last active administrator."}, status=400)

            ok = database.delete_user(uid)
            for tok in list(SESSIONS.keys()):
                if SESSIONS[tok]["user_id"] == uid:
                    SESSIONS.pop(tok, None)
            database.log_event(admin["id"], admin["username"], "admin", "ADMIN_DELETE_USER", f"Deleted user '{target['username']}'")
            return self.send_json({"success": ok})

        elif path == "/api/admin/stocks/save":
            admin = self.require_admin()
            if not admin:
                return
            validated, err = db_module.validate_stock_fields(
                req_data.get("symbol", ""),
                req_data.get("name", ""),
                req_data.get("sector", ""),
                req_data.get("price"),
            )
            if err:
                return self.send_json({"success": False, "error": err}, status=400)
            sym, name, sector, price = validated

            database.upsert_stock(sym, name, sector, price, 0.0)
            with market_lock:
                if sym in market.stocks:
                    market.stocks[sym]["name"] = name
                    market.stocks[sym]["sector"] = sector
                    market._set(sym, price)
                    market.history[sym].enqueue(round(price, 2))
                    if len(market.history[sym]) > main.HIST_LEN:
                        market.history[sym].dequeue()
                else:
                    market.stocks[sym] = {"symbol": sym, "name": name, "sector": sector, "price": round(price, 2), "change": 0.0}
                    q = main.Queue()
                    p = price
                    pts = []
                    for _ in range(main.HIST_LEN - 1):
                        p = max(1.0, round(p * (1 + random.gauss(0, 0.008)), 2))
                        pts.append(p)
                    pts.append(round(price, 2))
                    for pt in pts:
                        q.enqueue(pt)
                    market.history[sym] = q
                rebuild_market_structures()

            database.log_event(admin["id"], admin["username"], "admin", "STOCK_SAVED", f"Saved stock {sym} ({name}, {sector}) @ ${price:.2f}")
            return self.send_json({"success": True})

        elif path == "/api/admin/stocks/delete":
            admin = self.require_admin()
            if not admin:
                return
            sym = str(req_data.get("symbol", "")).strip().upper()
            if not sym or not db_module.SYMBOL_RE.match(sym):
                return self.send_json({"success": False, "error": "Valid stock symbol required."}, status=400)
            with market_lock:
                if len(market.stocks) <= 1:
                    return self.send_json({"success": False, "error": "Cannot delist the last remaining stock in the market."}, status=400)
                if sym not in market.stocks:
                    return self.send_json({"success": False, "error": f"Stock '{sym}' not found."}, status=404)
                ok = database.delete_stock(sym)
                market.stocks.pop(sym, None)
                market.history.pop(sym, None)
                rebuild_market_structures()
            database.log_event(admin["id"], admin["username"], "admin", "STOCK_DELETED", f"Removed stock {sym} from market catalog")
            return self.send_json({"success": ok})

        elif path == "/api/portfolio/search":
            admin = self.require_admin()
            if not admin:
                return
            try:
                target_uid = int(req_data.get("user_id") or admin["id"])
            except (ValueError, TypeError):
                return self.send_json({"success": False, "error": "Invalid user ID."}, status=400)
            symbol = str(req_data.get("symbol", "")).strip().upper()
            if not symbol or not db_module.SYMBOL_RE.match(symbol):
                return self.send_json({"success": False, "error": "Enter a valid ticker symbol (e.g. AAPL)."}, status=400)
            ll = build_user_linked_list(target_uid)
            arr = main.merge_sort(list(ll), key=lambda d: d["symbol"])
            idx = main.binary_search(arr, lambda d: d["symbol"], symbol)
            found = arr[idx] if idx >= 0 else None
            return self.send_json({"found": found is not None, "item": found, "index": idx, "sorted_count": len(arr)})

        elif path == "/api/undo":
            admin = self.require_admin()
            if not admin:
                return
            try:
                target_uid = int(req_data.get("user_id") or admin["id"])
            except (ValueError, TypeError):
                return self.send_json({"success": False, "error": "Invalid user ID."}, status=400)
            st = get_undo_stack(target_uid)
            if st.empty():
                return self.send_json({"success": False, "error": "LIFO undo stack is empty for this user."})
            action = st.pop()
            target_user = database.get_user_by_id(target_uid)
            if not target_user:
                return self.send_json({"success": False, "error": "User not found."}, status=404)

            op = action["op"]
            sym = action["symbol"]
            bal = float(target_user["balance"])
            if op == "BUY_NEW":
                database.delete_holding(target_uid, sym)
                database.update_balance(target_uid, bal + action["cost"])
            elif op == "BUY_MORE":
                database.upsert_holding(target_uid, sym, action["prev_qty"], action["prev_buy"])
                database.update_balance(target_uid, bal + action["cost"])
            elif op == "SELL":
                database.upsert_holding(target_uid, sym, action["prev_qty"], action["prev_buy"])
                database.update_balance(target_uid, max(0.0, bal - action["proceeds"]))

            database.log_event(admin["id"], admin["username"], "admin", "LIFO_ROLLBACK", f"Rolled back {op} {action['qty']} {sym} for {target_user['username']}")
            return self.send_json({"success": True, "undone": action})

        elif path == "/api/bst/search":
            if not self.require_admin():
                return
            symbol = str(req_data.get("symbol", "")).strip().upper()
            if not symbol or not db_module.SYMBOL_RE.match(symbol):
                return self.send_json({"success": False, "error": "Enter a valid ticker symbol (e.g. NVDA)."}, status=400)
            steps = []
            found = None
            with market_lock:
                cur = market.bst.root
                while cur:
                    steps.append(cur.key)
                    if symbol == cur.key:
                        found = cur.data
                        break
                    cur = cur.left if symbol < cur.key else cur.right
            return self.send_json({
                "symbol": symbol,
                "found": found is not None,
                "data": found,
                "steps": steps,
                "comparisons": len(steps),
            })

        elif path == "/api/graph/traverse":
            if not self.require_admin():
                return
            symbol = str(req_data.get("symbol", "AAPL")).strip().upper()
            algo = str(req_data.get("algorithm", "bfs")).strip().lower()
            if algo not in ("bfs", "dfs"):
                return self.send_json({"success": False, "error": "Algorithm must be 'bfs' or 'dfs'."}, status=400)
            with market_lock:
                if symbol not in market.graph.adj:
                    return self.send_json({"success": False, "error": "Unknown vertex symbol."}, status=400)
                path_result = market.graph.bfs(symbol) if algo == "bfs" else market.graph.dfs(symbol)
                neighbors = list(market.graph.adj.get(symbol, []))
            return self.send_json({
                "algorithm": algo.upper(),
                "start": symbol,
                "path": path_result,
                "neighbors": neighbors,
            })

        elif path == "/api/benchmark":
            if not self.require_admin():
                return
            try:
                n = int(req_data.get("n", 2000))
            except (ValueError, TypeError):
                return self.send_json({"success": False, "error": "Dataset size N must be a valid integer."}, status=400)
            n = max(50, min(n, 10000))
            data = [random.random() for _ in range(n)]
            results = {}
            for name, fn, cx in [
                ("Insertion Sort", main.insertion_sort, "O(n^2)"),
                ("Merge Sort", main.merge_sort, "O(n log n)"),
                ("Quick Sort", main.quick_sort, "O(n log n)"),
            ]:
                t = time.perf_counter()
                fn(data)
                elapsed = (time.perf_counter() - t) * 1000
                results[name] = {"time_ms": round(elapsed, 2), "complexity": cx}

            s = sorted(data)
            target = s[-1]
            t = time.perf_counter()
            for _ in range(200):
                main.linear_search(s, lambda x: x, target)
            linear_t = (time.perf_counter() - t) * 1000 / 200

            t = time.perf_counter()
            for _ in range(200):
                main.binary_search(s, lambda x: x, target)
            binary_t = (time.perf_counter() - t) * 1000 / 200

            return self.send_json({
                "n": n,
                "sorting": results,
                "searching": {
                    "linear_ms": round(linear_t, 4),
                    "binary_ms": round(binary_t, 4),
                    "speedup": round(linear_t / binary_t, 1) if binary_t > 0 else "∞",
                },
            })

        elif path == "/api/admin/portfolio/create":
            admin = self.require_admin()
            if not admin:
                return
            try:
                target_uid = int(req_data.get("user_id") or admin["id"])
            except (ValueError, TypeError):
                return self.send_json({"success": False, "error": "Invalid user ID."}, status=400)
            target_user = database.get_user_by_id(target_uid)
            if not target_user:
                return self.send_json({"success": False, "error": "Target user not found."}, status=404)
            symbol = str(req_data.get("symbol", "")).strip().upper()
            qty, qerr = parse_qty(req_data.get("qty"))
            if qerr:
                return self.send_json({"success": False, "error": qerr}, status=400)
            ok, err, details = execute_buy_for_user(target_user, symbol, qty, record_order=True)
            if not ok:
                return self.send_json({"success": False, "error": err}, status=400)
            return self.send_json({"success": True, "trade": details})

        elif path == "/api/admin/portfolio/update":
            admin = self.require_admin()
            if not admin:
                return
            try:
                target_uid = int(req_data.get("user_id") or admin["id"])
            except (ValueError, TypeError):
                return self.send_json({"success": False, "error": "Invalid user ID."}, status=400)
            target_user = database.get_user_by_id(target_uid)
            if not target_user:
                return self.send_json({"success": False, "error": "Target user not found."}, status=404)
            symbol = str(req_data.get("symbol", "")).strip().upper()
            qty, qerr = parse_qty(req_data.get("qty"))
            if qerr:
                return self.send_json({"success": False, "error": qerr}, status=400)
            ll = build_user_linked_list(target_uid)
            existing = ll.find("symbol", symbol)
            if not existing:
                return self.send_json({"success": False, "error": f"Node '{symbol}' not found in user's Linked List."}, status=404)
            database.upsert_holding(target_uid, symbol, qty, existing["buy"])
            database.log_event(admin["id"], admin["username"], "admin", "LL_UPDATE", f"Updated Linked List node {symbol} qty {existing['qty']} -> {qty} for {target_user['username']}")
            return self.send_json({"success": True})

        elif path == "/api/admin/portfolio/delete":
            admin = self.require_admin()
            if not admin:
                return
            try:
                target_uid = int(req_data.get("user_id") or admin["id"])
            except (ValueError, TypeError):
                return self.send_json({"success": False, "error": "Invalid user ID."}, status=400)
            target_user = database.get_user_by_id(target_uid)
            if not target_user:
                return self.send_json({"success": False, "error": "Target user not found."}, status=404)
            symbol = str(req_data.get("symbol", "")).strip().upper()
            ll = build_user_linked_list(target_uid)
            existing = ll.find("symbol", symbol)
            if not existing:
                return self.send_json({"success": False, "error": f"Node '{symbol}' not found in user's Linked List."}, status=404)
            ok, err, details = execute_sell_for_user(target_user, symbol, existing["qty"], record_order=True)
            if not ok:
                return self.send_json({"success": False, "error": err}, status=400)
            return self.send_json({"success": True, "trade": details})

        elif path == "/api/search/compare":
            if not self.require_admin():
                return
            symbol = str(req_data.get("symbol", "")).strip().upper()
            if not symbol or not db_module.SYMBOL_RE.match(symbol):
                return self.send_json({"success": False, "error": "Enter a valid stock symbol (e.g. NVDA)."}, status=400)
            with market_lock:
                arr = main.merge_sort(list(market.stocks.values()), key=lambda d: d["symbol"])
            lin_steps = []
            lin_idx = -1
            for i, x in enumerate(arr):
                lin_steps.append(x["symbol"])
                if x["symbol"] == symbol:
                    lin_idx = i
                    break
            bin_steps = []
            bin_idx = -1
            lo, hi = 0, len(arr) - 1
            while lo <= hi:
                mid = (lo + hi) // 2
                k = arr[mid]["symbol"]
                bin_steps.append(k)
                if k == symbol:
                    bin_idx = mid
                    break
                if k < symbol:
                    lo = mid + 1
                else:
                    hi = mid - 1
            return self.send_json({
                "success": True,
                "symbol": symbol,
                "found": bin_idx >= 0,
                "stock": arr[bin_idx] if bin_idx >= 0 else None,
                "total": len(arr),
                "linear": {"index": lin_idx, "comparisons": len(lin_steps), "steps": lin_steps},
                "binary": {"index": bin_idx, "comparisons": len(bin_steps), "steps": bin_steps},
            })

        return self.send_json({"success": False, "error": f"API endpoint not found: {path}"}, status=404)


def open_browser(port):
    time.sleep(0.8)
    url = f"http://127.0.0.1:{port}"
    print(f"[*] Opening login portal at {url} ...")

    browser_candidates = [
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]

    import subprocess

    for b_path in browser_candidates:
        if os.path.exists(b_path):
            try:
                subprocess.Popen([b_path, url])
                return
            except Exception:
                continue

    try:
        webbrowser.open(url)
    except Exception:
        print(f"[!] Please open your browser manually and visit: {url}")


def run_server():
    global PORT
    print("[*] Connecting to MySQL database...")
    ok, err = try_init_mysql()
    if ok:
        print(f"[OK] MySQL connected: {database.config['user']}@{database.config['host']}:{database.config['port']}/{database.config['database']}")
    else:
        print(f"[WARN] MySQL connection failed: {err}")
        print("[HINT] Set your MySQL password in db_config.json (field: \"password\") so login & storage connect automatically.")

    threading.Thread(target=background_market_ticker, daemon=True).start()

    httpd = None
    for p in [5000, 5050, 8000, 8080, 8888]:
        try:
            httpd = http.server.ThreadingHTTPServer(("", p), StockDSAHandler)
            PORT = p
            break
        except OSError as e:
            print(f"[!] Port {p} unavailable ({e}), trying next port...")
            continue

    if not httpd:
        print("[ERROR] Could not bind to any port in [5000, 5050, 8000, 8080, 8888].")
        return

    feed_label = ("LIVE (yfinance)" if market.live else "SIMULATED (Random Walk)") if market else "WAITING FOR DB"
    print("=" * 68)
    print(" MARKETDSA - Role-Based Stock Market & DSA Platform (MySQL Edition)")
    print(f" Login Portal : http://127.0.0.1:{PORT}")
    print(f" MySQL DB     : {database.config['database']} @ {database.config['host']}:{database.config['port']} ({'CONNECTED' if ok else 'SETUP NEEDED'})")
    print(f" Data Feed    : {feed_label}")
    print(" Default Admin: username 'admin' / password 'admin123'")
    print(" Server is running. Press Ctrl+C in this window to stop.")
    print("=" * 68)

    threading.Thread(target=open_browser, args=(PORT,), daemon=True).start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()


if __name__ == "__main__":
    run_server()

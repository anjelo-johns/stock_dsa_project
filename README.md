# MarketDSA · Live Stock Market & Quantitative Trading Platform (MySQL Edition)

A role-based real-time stock trading and analytics platform powered by a **MySQL** database (`marketdsa_db`) and core Data Structures & Algorithms.

---

## 🚀 How to Run

### 1. Start the Web Platform (Opens Login Gate)
```powershell
.\run.bat
```
- Connects to local **MySQL** (on first run, if your MySQL `root` account has a password, the console will prompt you once and save it to `db_config.json`).
- Automatically creates the `marketdsa_db` database & tables (`users`, `stocks`, `portfolios`, `orders`, `audit_logs`), seeds the default stock catalog, and migrates any legacy `users.json` accounts.
- Opens **http://127.0.0.1:5000** directly at the **Login / Register Portal**.

### 2. Inspect Database in MySQL Command Line
```powershell
.\mysql_console.bat
```
Or manually in CMD:
```cmd
mysql -u root -p marketdsa_db
```
You can also inspect or run the standalone SQL schema directly via [schema.sql](schema.sql).

---

## 📚 Student Project Guides & Presentation
- **[MarketDSA_Customer_Perspective_DSA_Guide.pdf](MarketDSA_Customer_Perspective_DSA_Guide.pdf)**: Explains Phases 1 to 4 through the User (Customer) trading journey, with speech scripts and mapping tables.
- **[MarketDSA_Exam_Writing_Sheet.pdf](MarketDSA_Exam_Writing_Sheet.pdf)**: Dedicated 4-page exam writing sheet formatted specifically for writing answers in an exam booklet (all 6 practical headings + easy pen-and-paper diagrams).
- **[MarketDSA_DSA_Practical_Presentation.pptx](MarketDSA_DSA_Practical_Presentation.pptx)**: Redesigned high-impact PowerPoint presentation with large readable fonts (14–18pt), clean card layouts, and punchy bullet points.
- **[MarketDSA_Student_Guide_and_Viva_Defense.pdf](MarketDSA_Student_Guide_and_Viva_Defense.pdf)**: Complete 4-page simplified manual covering system architecture, 2-act live demonstration script, phase-by-phase syllabus breakdown (Phases 1–4), Big-O complexity comparison table, and top viva examination Q&As.
- To re-generate any asset at any time:
  ```powershell
  python generate_customer_dsa_pdf.py
  python generate_exam_pdf.py
  python generate_clean_ppt.py
  python generate_pdf_guide.py
  ```

### 👤 Customer Portal (`role = 'user'`) — Groww-Style Stock Trading
Customers register directly from the Login screen (starting with a **$100,000** virtual cash wallet) and see **only** the stock buying, selling & charting features:
- **📈 Explore Stocks:** Live Top Gainer / Top Loser strip, search, sector filter, live quotes & sparklines, and 1-click **Buy**, **Sell**, and **Chart** actions.
- **💼 Holdings & Orders:** Personal cash balance, holdings, P&L, instant Buy/Sell, pending orders, and persistent MySQL trade history.
- **📊 Charts & Insights:** Interactive price trend chart with Buy/Sell zones, period High/Low/Avg stats, and direct Buy/Sell buttons.

### 🛡️ Admin Console (`role = 'admin'`) — Maintenance + Syllabus Phases 1–4
Default administrator credentials: **`admin` / `admin123`**
- **🛡️ Admin & Users DB:** Manage registered users (create admin/customer, toggle active/disabled, change roles, adjust cash balances, delete), add/edit/delist stocks in MySQL (auto-rebuilding trees & graph), and view live `audit_logs`.
- **🔗 Phase 1: Linear DSA:** Inspect any user's **Singly Linked List** with full **CRUD (Create, Read, Update, Delete)** + RAM node chain, **FIFO Order Queue** (linked-list backed), **LIFO Undo Stack** (linked-list backed), and **Stack Expression Evaluator**.
- **🌐 Phase 2: Trees & Graph:** Toggle between **Plain Binary Tree** and **Binary Search Tree (BST)** with **In-Order / Pre-Order / Post-Order** traversals + $O(\log n)$ BST lookup, plus **Sector Graph** visual, **Adjacency List** table, and **BFS / DFS** traversals.
- **⚡ Phase 3: Search & Sort:** Live workflow **Linear Search $O(n)$ vs. Binary Search $O(\log n)$** step comparison, **Merge / Quick / Insertion Sort** performance benchmarks, and live market sorting.
- **🎯 Phase 4: Greedy & Tests:** **Greedy Max-Profit Buy/Sell Algorithm ($O(n)$ time, $O(1)$ space)** integrated into the platform + **Final 4-Phase Automated Verification Suite**.

import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

def create_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # Premium Modern Theme Colors
    BG_SLIDE = RGBColor(10, 15, 29)       # #0A0F1D (Deep Obsidian Navy)
    BG_CARD = RGBColor(18, 27, 46)        # #121B2E (Card Surface)
    BORDER_CARD = RGBColor(40, 56, 84)    # #283854 (Subtle Card Border)
    
    TEXT_WHITE = RGBColor(255, 255, 255) # Pure White
    TEXT_BODY = RGBColor(226, 232, 240)  # #E2E8F0 (High Contrast Light Gray)
    TEXT_MUTED = RGBColor(148, 163, 184) # #94A3B8 (Soft Slate)

    ACCENT_CYAN = RGBColor(56, 189, 248) # #38BDF8 (Sky/Cyan Highlight)
    ACCENT_GREEN = RGBColor(52, 211, 153)# #34D399 (Emerald Green)
    ACCENT_AMBER = RGBColor(251, 191, 36)# #FBBF24 (Gold / Amber)
    ACCENT_ROSE = RGBColor(251, 113, 133)# #FB7185 (Rose / Bear)

    def set_slide_background(slide):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = BG_SLIDE
        bg.line.fill.background()
        return bg

    def add_slide_header(slide, title_text, category_text):
        set_slide_background(slide)

        # Category Pill / Tag
        cat_box = slide.shapes.add_textbox(Inches(0.9), Inches(0.42), Inches(11.5), Inches(0.35))
        tf_cat = cat_box.text_frame
        tf_cat.word_wrap = True
        tf_cat.margin_left = tf_cat.margin_right = tf_cat.margin_top = tf_cat.margin_bottom = 0
        p_cat = tf_cat.paragraphs[0]
        p_cat.text = category_text.upper()
        p_cat.font.size = Pt(11)
        p_cat.font.bold = True
        p_cat.font.color.rgb = ACCENT_CYAN
        p_cat.font.name = "Calibri"

        # Main Title
        title_box = slide.shapes.add_textbox(Inches(0.9), Inches(0.75), Inches(11.5), Inches(0.6))
        tf_title = title_box.text_frame
        tf_title.word_wrap = True
        tf_title.margin_left = tf_title.margin_right = tf_title.margin_top = tf_title.margin_bottom = 0
        p_title = tf_title.paragraphs[0]
        p_title.text = title_text
        p_title.font.size = Pt(26)
        p_title.font.bold = True
        p_title.font.color.rgb = TEXT_WHITE
        p_title.font.name = "Calibri"

        # Divider line
        div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(1.4), Inches(11.533), Inches(0.015))
        div.fill.solid()
        div.fill.fore_color.rgb = BORDER_CARD
        div.line.fill.background()

    def add_card(slide, left, top, width, height, title, subtitle=None, badge=None, badge_color=ACCENT_CYAN):
        # Card shape
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = BG_CARD
        card.line.color.rgb = BORDER_CARD
        card.line.width = Pt(1.5)

        # Header Box inside card
        tb = slide.shapes.add_textbox(left + Inches(0.3), top + Inches(0.25), width - Inches(0.6), Inches(0.7))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(18)
        p.font.bold = True
        p.font.color.rgb = ACCENT_CYAN
        p.font.name = "Calibri"

        if subtitle:
            p2 = tf.add_paragraph()
            p2.text = subtitle
            p2.font.size = Pt(11)
            p2.font.color.rgb = TEXT_MUTED
            p2.font.name = "Calibri"

        # Optional top-right badge inside card
        if badge:
            bb = slide.shapes.add_textbox(left + width - Inches(2.2), top + Inches(0.25), Inches(1.9), Inches(0.4))
            tf_b = bb.text_frame
            tf_b.word_wrap = True
            p_b = tf_b.paragraphs[0]
            p_b.text = badge
            p_b.font.size = Pt(12)
            p_b.font.bold = True
            p_b.font.color.rgb = badge_color
            p_b.alignment = PP_ALIGN.RIGHT

        # Content Box for bullet points
        content_box = slide.shapes.add_textbox(left + Inches(0.3), top + Inches(0.95), width - Inches(0.6), height - Inches(1.1))
        tf_c = content_box.text_frame
        tf_c.word_wrap = True
        tf_c.margin_left = tf_c.margin_right = tf_c.margin_top = tf_c.margin_bottom = 0
        return tf_c

    def add_bullet(tf, text, is_bold_start=True, font_size=14):
        p = tf.add_paragraph() if len(tf.paragraphs[0].text) > 0 else tf.paragraphs[0]
        p.font.size = Pt(font_size)
        p.font.name = "Calibri"
        p.space_after = Pt(12)
        p.text = text

        # Style first run
        if ":" in text and is_bold_start:
            parts = text.split(":", 1)
            p.text = ""
            r1 = p.add_run()
            r1.text = parts[0] + ":"
            r1.font.bold = True
            r1.font.color.rgb = TEXT_WHITE
            r2 = p.add_run()
            r2.text = parts[1]
            r2.font.color.rgb = TEXT_BODY
        else:
            p.font.color.rgb = TEXT_BODY

    # =========================================================================
    # SLIDE 1: TITLE SLIDE (Clean, Bold, Impactful)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_background(s1)

    # Ambient Frame
    frame = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.2), Inches(1.0), Inches(10.933), Inches(5.5))
    frame.fill.solid()
    frame.fill.fore_color.rgb = RGBColor(15, 23, 42)
    frame.line.color.rgb = RGBColor(40, 56, 84)
    frame.line.width = Pt(2)

    tb = s1.shapes.add_textbox(Inches(1.8), Inches(1.6), Inches(9.7), Inches(4.3))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = "DATA STRUCTURES AND ALGORITHMS PRACTICAL"
    p0.font.size = Pt(13)
    p0.font.bold = True
    p0.font.color.rgb = ACCENT_CYAN
    p0.space_after = Pt(14)

    p1 = tf.add_paragraph()
    p1.text = "MarketDSA: Stock Trading & Analytics Platform"
    p1.font.size = Pt(32)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_WHITE
    p1.space_after = Pt(14)

    p2 = tf.add_paragraph()
    p2.text = "Full-Stack Implementation of Syllabus Phases 1 to 4 with MySQL 8.0"
    p2.font.size = Pt(16)
    p2.font.color.rgb = ACCENT_GREEN
    p2.space_after = Pt(32)

    p3 = tf.add_paragraph()
    p3.text = "Presenter: Anjelo Johns  •  Degree: MCA / B.Tech Computer Science\nTech Stack: Python 3, MySQL 8.0, HTML5/CSS3/JS  •  Status: 4/4 Phases Passed"
    p3.font.size = Pt(13.5)
    p3.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 2: 1. INTRODUCTION & THE CORE CONCEPT
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    add_slide_header(s2, "1. Introduction to the Project", "TOPIC 1 & 2")

    tf1 = add_card(s2, Inches(0.9), Inches(1.7), Inches(5.6), Inches(5.2), "The Trading Platform (Groww-Style)", "What the user experiences", "RETAIL APP", ACCENT_GREEN)
    add_bullet(tf1, "Real-World Goal: Simulates a modern fintech trading app like Groww with real-time stock price changes.", font_size=15)
    add_bullet(tf1, "Virtual Trading Wallet: Every customer gets $100,000 cash to buy and sell stocks with live profit/loss updates.", font_size=15)
    add_bullet(tf1, "Zero Jargon: Customers see clean charts and instant Buy/Sell buttons—no confusing textbook terminology.", font_size=15)
    add_bullet(tf1, "Persistent Database: All accounts, stocks, and trade orders are saved permanently in MySQL 8.0.", font_size=15)

    tf2 = add_card(s2, Inches(6.8), Inches(1.7), Inches(5.6), Inches(5.2), "The Secret DSA Engine (Admin Lab)", "How computer science powers it", "ADMIN LAB", ACCENT_CYAN)
    add_bullet(tf2, "Academic Core: Behind the retail interface lies a full Data Structures & Algorithms laboratory for university evaluation.", font_size=15)
    add_bullet(tf2, "Role-Based Security: Admin login (admin / admin123) unlocks interactive visualizers for all 4 syllabus phases.", font_size=15)
    add_bullet(tf2, "Interactive Visualizers: Watch memory pointers update, trees balance, and sorting algorithms benchmark live.", font_size=15)
    add_bullet(tf2, "Automated Proof: Built-in 4-phase testing suite verifies all algorithms with one click (4/4 Passed).", font_size=15)

    # =========================================================================
    # SLIDE 3: 2. PHASE 1 — LINEAR DATA STRUCTURES
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    add_slide_header(s3, "2. Phase 1 — Linear Data Structures", "SYLLABUS PHASE 1")

    # 3 Cards Side by Side
    w_card3 = Inches(3.64)

    tf_ll = add_card(s3, Inches(0.9), Inches(1.7), w_card3, Inches(5.2), "1. Singly Linked List", "Portfolio Storage & CRUD", "O(1) / O(n)")
    add_bullet(tf_ll, "Train Analogy: Each carriage (Node) carries Stock, Shares, Price, pointing to next carriage.", font_size=14)
    add_bullet(tf_ll, "Dynamic Memory: Allocates memory per stock—avoids array reallocation overhead.", font_size=14)
    add_bullet(tf_ll, "Full CRUD: Create (insert head), Read (traverse), Update (shares), Delete (unlink pointer).", font_size=14)
    add_bullet(tf_ll, "RAM Chain Visualizer: Live UI displays HEAD -> [TCS | 10] -> NULL in real time.", font_size=14)

    tf_q = add_card(s3, Inches(4.84), Inches(1.7), w_card3, Inches(5.2), "2. FIFO Queue", "Order Execution Pipeline", "O(1)")
    add_bullet(tf_q, "Movie Line Analogy: First-In, First-Out. Earliest order placed is executed first.", font_size=14)
    add_bullet(tf_q, "Exchange Matching: Customers submit orders into the queue tail; server executes from queue head.", font_size=14)
    add_bullet(tf_q, "Instant Execution: Enqueue in O(1) time, Dequeue in O(1) time.", font_size=14)
    add_bullet(tf_q, "Live Queue Lane: Visual queue track shows pending trades waiting for execution.", font_size=14)

    tf_st = add_card(s3, Inches(8.78), Inches(1.7), w_card3, Inches(5.2), "3. LIFO Stack & Formula", "Trade Undo & Evaluation", "O(1)")
    add_bullet(tf_st, "Plate Stack Analogy: Last-In, First-Out. Topmost item is removed first.", font_size=14)
    add_bullet(tf_st, "Trade Undo Button: Clicking Undo pops the last trade, restoring wallet cash & shares.", font_size=14)
    add_bullet(tf_st, "Shunting-Yard Evaluator: Uses Operator Stack & Value Stack to parse financial formulas.", font_size=14)
    add_bullet(tf_st, "Safe Parsing: Evaluates (AAPL + MSFT) / 2 without using insecure eval().", font_size=14)

    # =========================================================================
    # SLIDE 4: 3. PHASE 2 — TREES & GRAPH STRUCTURES
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    add_slide_header(s4, "3. Phase 2 — Trees & Graph Structures", "SYLLABUS PHASE 2")

    tf_bst = add_card(s4, Inches(0.9), Inches(1.7), Inches(5.6), Inches(5.2), "Binary Search Tree (BST)", "Smart Hierarchical Directory", "O(log n)", ACCENT_CYAN)
    add_bullet(tf_bst, "The Smart Tree Rule: Smaller stocks on Left, Bigger stocks on Right (Left < Root < Right).", font_size=15)
    add_bullet(tf_bst, "Fast Search: Halves the search space at each step—locates stocks in logarithmic O(log n) time.", font_size=15)
    add_bullet(tf_bst, "In-Order Traversal (L -> Root -> R): Systematically yields stocks in sorted A-to-Z alphabetical order!", font_size=15)
    add_bullet(tf_bst, "Pre-Order & Post-Order: Pre-order visits Root first (cloning); Post-order visits leaves first (valuation).", font_size=15)
    add_bullet(tf_bst, "Interactive Toggle: Admin can toggle Plain Binary Tree vs BST on live SVG canvas.", font_size=15)

    tf_gr = add_card(s4, Inches(6.8), Inches(1.7), Inches(5.6), Inches(5.2), "Sector Correlation Graph", "Adjacency List with BFS & DFS", "O(V + E)", ACCENT_GREEN)
    add_bullet(tf_gr, "Network Model: Vertices (V) represent market sectors (Tech, Finance); Edges (E) represent links.", font_size=15)
    add_bullet(tf_gr, "Adjacency List: Consumes O(V + E) memory instead of O(V²) matrix—ideal for sparse sector networks.", font_size=15)
    add_bullet(tf_gr, "BFS Traversal (Queue): Explores level-by-level like water ripples—simulates market shock ripple effect.", font_size=15)
    add_bullet(tf_gr, "DFS Traversal (Stack): Dives deep into one sector line to the bottom—simulates supply-chain collapse.", font_size=15)
    add_bullet(tf_gr, "Canvas Animation: Admin selects a start stock and runs live animated BFS and DFS traversals.", font_size=15)

    # =========================================================================
    # SLIDE 5: 4. PHASE 3 — SEARCHING & SORTING OPERATIONS
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    add_slide_header(s5, "4. Phase 3 — Searching & Sorting Operations", "SYLLABUS PHASE 3")

    tf_search = add_card(s5, Inches(0.9), Inches(1.7), Inches(5.6), Inches(5.2), "Searching: Linear vs. Binary Search", "Side-by-side workflow comparison", "O(log n) vs O(n)", ACCENT_CYAN)
    add_bullet(tf_search, "Linear Search O(n): Checks every item one-by-one from index 0 to N-1. Required for unsorted lists.", font_size=15)
    add_bullet(tf_search, "Binary Search O(log n): Cuts the sorted list in half at each step. Discards 50% of elements each check.", font_size=15)
    add_bullet(tf_search, "Live Comparison Proof: Finding 'WIPRO' takes 10 steps in Linear Search, but only 3 steps in Binary Search!", font_size=15)
    add_bullet(tf_search, "Big Data Scale: On 1,000,000 items, Linear Search needs up to 1,000,000 checks; Binary needs only 20 checks.", font_size=15)
    add_bullet(tf_search, "Workflow Use: Embedded directly into Customer Watchlist search and Admin stock lookup.", font_size=15)

    tf_sort = add_card(s5, Inches(6.8), Inches(1.7), Inches(5.6), Inches(5.2), "Sorting: 3 Algorithms & Live Benchmarks", "Wall-clock latency in microseconds", "BENCHMARK", ACCENT_AMBER)
    add_bullet(tf_sort, "1. Insertion Sort O(n²): Like sorting playing cards in your hand. Adaptive for small data, slow on large data.", font_size=15)
    add_bullet(tf_sort, "2. Merge Sort O(n log n): Divides array into halves, sorts each, and merges. Stable and guaranteed O(n log n).", font_size=15)
    add_bullet(tf_sort, "3. Quick Sort O(n log n): Pivot partitioning with high CPU cache locality. Super fast in practice.", font_size=15)
    add_bullet(tf_sort, "Live Benchmark Suite: Measures CPU wall-clock latency on 500, 1000, 2000, and 5000 elements.", font_size=15)
    add_bullet(tf_sort, "Live Market Sorter: 1-click sorting of live stocks by % Change, Share Price, or Ticker symbol.", font_size=15)

    # =========================================================================
    # SLIDE 6: 5. PHASE 4 — GREEDY ALGORITHM & FINAL TESTING
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    add_slide_header(s6, "5. Phase 4 — Greedy Strategy & Verification", "SYLLABUS PHASE 4")

    tf_greedy = add_card(s6, Inches(0.9), Inches(1.7), Inches(5.6), Inches(5.2), "Greedy Peak-Valley Trading Strategy", "Maximum profit with zero missed gains", "O(n) TIME / O(1) SPACE", ACCENT_GREEN)
    add_bullet(tf_greedy, "The Goal: Maximize trading profit with unlimited buy/sell transactions on historical stock prices.", font_size=15)
    add_bullet(tf_greedy, "The Greedy Choice: Whenever tomorrow's price is higher than today (P[i+1] > P[i]), buy today and sell tomorrow!", font_size=15)
    add_bullet(tf_greedy, "Mathematical Proof: Summing all upward jumps strictly equals the full climb from bottom valley to highest peak.", font_size=15)
    add_bullet(tf_greedy, "Efficiency: Operates in a single pass taking O(n) time and O(1) memory—far faster than Dynamic Programming tables.", font_size=15)
    add_bullet(tf_greedy, "Visual Chart: Interactive canvas plots green BUY triangles at valleys and red SELL triangles at peaks.", font_size=15)

    tf_test = add_card(s6, Inches(6.8), Inches(1.7), Inches(5.6), Inches(5.2), "Automated 4-Phase Verification Suite", "100% in-memory automated audit", "4 / 4 PASSED", ACCENT_CYAN)
    add_bullet(tf_test, "One-Click Audit: Admin clicks 'Run All 4 Phases Verification' to test every syllabus requirement in memory.", font_size=15)
    add_bullet(tf_test, "Phase 1 Verified: Linked List CRUD, FIFO Queue execution, LIFO Undo, Shunting-Yard Evaluator -> PASSED.", font_size=15)
    add_bullet(tf_test, "Phase 2 Verified: Binary Tree storage, In/Pre/Post-order traversals, BST O(log n) lookup, Graph BFS/DFS -> PASSED.", font_size=15)
    add_bullet(tf_test, "Phase 3 Verified: Linear vs Binary search correctness, Merge/Quick/Insertion sort benchmarks -> PASSED.", font_size=15)
    add_bullet(tf_test, "Phase 4 Verified: Greedy Peak-Valley strategy optimal profit calculations on test arrays -> PASSED.", font_size=15)

    # =========================================================================
    # SLIDE 7: 6. SOFTWARE CONFIGURATION & TECH STACK
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    add_slide_header(s7, "6. Software Configuration & Tech Stack", "SYSTEM DESIGN")

    tf_c1 = add_card(s7, Inches(0.9), Inches(1.7), w_card3, Inches(5.2), "Frontend Tier", "Modern, Fast, Pure Web", "HTML5 / CSS3 / JS")
    add_bullet(tf_c1, "Zero Heavy Frameworks: Built with pure HTML5, CSS3, and modern Vanilla JS (ES6+).", font_size=14)
    add_bullet(tf_c1, "Groww-Inspired Dark UI: Glassmorphism, ambient lighting, and CSS Grid layout.", font_size=14)
    add_bullet(tf_c1, "Dynamic Visuals: HTML5 Canvas for price charts, inline SVG for trees and sector graphs.", font_size=14)
    add_bullet(tf_c1, "Instant Loading: Boots in milliseconds with zero webpack/npm build overhead.", font_size=14)

    tf_c2 = add_card(s7, Inches(4.84), Inches(1.7), w_card3, Inches(5.2), "Backend Tier", "Python 3 HTTP Engine", "PYTHON 3.14")
    add_bullet(tf_c2, "Native HTTP Server: Built using Python http.server with REST API endpoints.", font_size=14)
    add_bullet(tf_c2, "Session Auth: HTTP-only session cookies with role authorization (user vs admin).", font_size=14)
    add_bullet(tf_c2, "Live Market Ticker: Background daemon thread generates realistic price ticks.", font_size=14)
    add_bullet(tf_c2, "Password Security: PBKDF2-HMAC-SHA256 salted hashing with 100,000 rounds.", font_size=14)

    tf_c3 = add_card(s7, Inches(8.78), Inches(1.7), w_card3, Inches(5.2), "Database Tier", "MySQL 8.0 Persistence", "MYSQL 8.0")
    add_bullet(tf_c3, "Database: Local MySQL 8.0 Community Server running on 127.0.0.1:3306 (marketdsa_db).", font_size=14)
    add_bullet(tf_c3, "5 Core Tables: users, stocks, portfolios, orders, and audit_logs.", font_size=14)
    add_bullet(tf_c3, "PyMySQL Pooling: Parameterized queries protect against SQL injection attacks.", font_size=14)
    add_bullet(tf_c3, "Automation: run.bat automatically verifies tables and seeds stocks on startup.", font_size=14)

    # =========================================================================
    # SLIDE 8: 7. ALGORITHM PROCESS FLOW (Clean Diagrams & Steps)
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    add_slide_header(s8, "7. Algorithm Design & Process Flow", "FLOWCHARTS & ARCHITECTURE")

    tf_f1 = add_card(s8, Inches(0.9), Inches(1.7), Inches(5.6), Inches(5.2), "Order Execution & Undo Flow", "Phase 1: Queue & Stack pipeline", "PROCESS FLOW 1", ACCENT_CYAN)
    add_bullet(tf_f1, "Step 1: Customer submits Buy/Sell order -> Enqueued at Tail of FIFO Queue (O(1)).", font_size=15)
    add_bullet(tf_f1, "Step 2: Exchange worker pops oldest order from Queue Head (O(1)) and matches it.", font_size=15)
    add_bullet(tf_f1, "Step 3: User's portfolio Singly Linked List updates in RAM and commits to MySQL.", font_size=15)
    add_bullet(tf_f1, "Step 4: Executed trade pushed to top of LIFO Undo Stack for rollback protection.", font_size=15)
    add_bullet(tf_f1, "Step 5: User clicks 'Undo' -> Stack pops topmost trade (O(1)) and reverses cash & shares.", font_size=15)

    tf_f2 = add_card(s8, Inches(6.8), Inches(1.7), Inches(5.6), Inches(5.2), "BST Search & Greedy Execution Flow", "Phase 2 & 4: Optimal algorithms", "PROCESS FLOW 2", ACCENT_GREEN)
    add_bullet(tf_f2, "BST Search: Compare Target with Current Node: if Target < Node branch Left, else branch Right.", font_size=15)
    add_bullet(tf_f2, "In-Order Traversal: Recursively visit Left Subtree -> Node -> Right Subtree = Sorted A-to-Z list.", font_size=15)
    add_bullet(tf_f2, "Graph BFS: Uses a Queue to explore adjacent sectors level-by-level (simulates ripple shock).", font_size=15)
    add_bullet(tf_f2, "Graph DFS: Uses a Stack to trace deep supply chains to the end (simulates cascading collapse).", font_size=15)
    add_bullet(tf_f2, "Greedy Loop: For day i from 0 to N-2, if Price[i+1] > Price[i], accumulate profit and buy/sell.", font_size=15)

    # =========================================================================
    # SLIDE 9: 8. MASTER BIG-O COMPLEXITY REFERENCE TABLE (Large & Readable)
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    add_slide_header(s9, "8. Master Big-O Complexity Reference Table", "EXAMINATION CHEATSHEET")

    rows = 9
    cols = 4
    left = Inches(0.9)
    top = Inches(1.7)
    width = Inches(11.533)
    height = Inches(5.1)

    table_shape = s9.shapes.add_table(rows, cols, left, top, width, height)
    tbl = table_shape.table

    tbl.columns[0].width = Inches(3.2)
    tbl.columns[1].width = Inches(2.3)
    tbl.columns[2].width = Inches(2.0)
    tbl.columns[3].width = Inches(4.033)

    table_data = [
        ["Component / Algorithm", "Time Complexity", "Space", "Role in MarketDSA Platform"],
        ["Singly Linked List", "O(1) insert / O(n) search", "O(n)", "Dynamic portfolio memory management"],
        ["FIFO Order Queue", "O(1) enqueue / dequeue", "O(n)", "Exchange order matching pipeline"],
        ["LIFO Undo Stack", "O(1) push / pop", "O(n)", "Transaction rollback and undo button"],
        ["Binary Search Tree (BST)", "O(log n) average", "O(n)", "Logarithmic stock symbol lookup"],
        ["Sector Graph (BFS / DFS)", "O(V + E)", "O(V + E)", "Market sector shock & contagion analysis"],
        ["Binary Search", "O(log n)", "O(1)", "Live watchlist search (3 steps vs 10)"],
        ["Merge Sort / Quick Sort", "O(n log n)", "O(n) / O(1)", "Wall-clock sorting latency benchmarks"],
        ["Greedy Peak-Valley Strategy", "O(n) single pass", "O(1)", "Maximum stock profit inflection trading"]
    ]

    for r_idx, row in enumerate(table_data):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.text = val
            p = cell.text_frame.paragraphs[0]
            p.font.name = "Calibri"
            if r_idx == 0:
                p.font.size = Pt(13)
                p.font.bold = True
                p.font.color.rgb = TEXT_WHITE
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(15, 23, 42)
            else:
                p.font.size = Pt(12)
                p.font.color.rgb = TEXT_WHITE if c_idx == 0 else (ACCENT_GREEN if c_idx == 1 else TEXT_BODY)
                cell.fill.solid()
                cell.fill.fore_color.rgb = BG_CARD if r_idx % 2 == 1 else RGBColor(14, 21, 36)

    # =========================================================================
    # SLIDE 10: 9. CONCLUSION & FUTURE ENHANCEMENTS
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    add_slide_header(s10, "9. Conclusion and Future Enhancements", "SUMMARY & OUTLOOK")

    tf_con = add_card(s10, Inches(0.9), Inches(1.7), Inches(5.6), Inches(5.2), "Key Academic Conclusions", "What this project proves", "ACHIEVEMENTS", ACCENT_GREEN)
    add_bullet(tf_con, "Curriculum Synthesis: Successfully integrated all 4 syllabus phases into one real working software system.", font_size=15)
    add_bullet(tf_con, "Theory into Practice: Proved that Linked Lists, BSTs, and Graphs are not just theory, but power real trading.", font_size=15)
    add_bullet(tf_con, "Clean Role Separation: Retail customers get a smooth Groww experience, while admins get the full DSA laboratory.", font_size=15)
    add_bullet(tf_con, "Data Durability: Linked volatile RAM pointer chains with permanent, ACID-compliant MySQL relational storage.", font_size=15)
    add_bullet(tf_con, "Empirical Validation: Big-O complexity theory was validated through live wall-clock microsecond benchmarks.", font_size=15)

    tf_fut = add_card(s10, Inches(6.8), Inches(1.7), Inches(5.6), Inches(5.2), "Future Roadmap & Enhancements", "Where the platform can go next", "ROADMAP", ACCENT_CYAN)
    add_bullet(tf_fut, "1. Self-Balancing Trees (AVL): Add tree rotations to guarantee O(log n) height even with sorted data.", font_size=15)
    add_bullet(tf_fut, "2. Full-Duplex WebSockets: Transition from client HTTP polling to live WebSocket streams for instant quotes.", font_size=15)
    add_bullet(tf_fut, "3. AI Quantitative Models: Combine LSTM neural networks with the Greedy algorithm for predictive price forecasting.", font_size=15)
    add_bullet(tf_fut, "4. Priority Queue Engine: Implement Binary Heaps to match orders by both Price and Time priority.", font_size=15)
    add_bullet(tf_fut, "5. Graph Order Routing: Use Dijkstra's shortest path algorithm to route orders across multiple exchanges.", font_size=15)

    # =========================================================================
    # SLIDE 11: 10. THANK YOU & VIVA DEFENSE
    # =========================================================================
    s11 = prs.slides.add_slide(blank_layout)
    set_slide_background(s11)

    frame_end = s11.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.5), Inches(1.2), Inches(10.333), Inches(5.1))
    frame_end.fill.solid()
    frame_end.fill.fore_color.rgb = RGBColor(15, 23, 42)
    frame_end.line.color.rgb = RGBColor(40, 56, 84)
    frame_end.line.width = Pt(2)

    tb = s11.shapes.add_textbox(Inches(2.0), Inches(1.7), Inches(9.333), Inches(4.1))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = "THANK YOU!"
    p0.font.size = Pt(40)
    p0.font.bold = True
    p0.font.color.rgb = ACCENT_CYAN
    p0.alignment = PP_ALIGN.CENTER
    p0.space_after = Pt(12)

    p1 = tf.add_paragraph()
    p1.text = "MarketDSA: Ready for Live Demonstration & Viva Examination"
    p1.font.size = Pt(22)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_WHITE
    p1.alignment = PP_ALIGN.CENTER
    p1.space_after = Pt(20)

    p2 = tf.add_paragraph()
    p2.text = "• Web Terminal: http://127.0.0.1:5000\n• MySQL Database: marketdsa_db (127.0.0.1:3306)\n• Automated Self-Test Verification: 4 / 4 PHASES PASSED"
    p2.font.size = Pt(15)
    p2.font.color.rgb = ACCENT_GREEN
    p2.alignment = PP_ALIGN.CENTER

    ppt_path_primary = r"d:\DS\stock_dsa_project\MarketDSA_DSA_Practical_Presentation.pptx"
    ppt_path_compat = r"d:\DS\stock_dsa_project\MarketDSA_Practical_Presentation.pptx"

    prs.save(ppt_path_primary)
    print(f"[SUCCESS] Clean, large-font PPT saved at: {ppt_path_primary}")

    try:
        prs.save(ppt_path_compat)
        print(f"[SUCCESS] Also updated: {ppt_path_compat}")
    except PermissionError:
        print(f"[NOTICE] {ppt_path_compat} is currently open in PowerPoint/viewer. Using primary {ppt_path_primary}.")

    return ppt_path_primary

if __name__ == "__main__":
    create_presentation()

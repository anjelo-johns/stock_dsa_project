import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

def create_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # Theme Colors
    C_NAVY_DARK = RGBColor(15, 23, 42)     # #0F172A (Deep Slate Header/Accent)
    C_BLUE = RGBColor(29, 78, 216)         # #1D4ED8 (Primary Vibrant Blue)
    C_TEAL = RGBColor(13, 148, 136)        # #0D9488 (Teal Green)
    C_TEXT_DARK = RGBColor(30, 41, 59)     # #1E293B (Main Charcoal Text)
    C_TEXT_MUTED = RGBColor(100, 116, 139) # #64748B (Muted Gray Text)
    C_CARD_BG = RGBColor(248, 250, 252)    # #F8FAFC (Card Background)
    C_CARD_BORDER = RGBColor(226, 232, 240)# #E2E8F0 (Card Border)
    C_WHITE = RGBColor(255, 255, 255)
    C_GREEN = RGBColor(21, 128, 61)        # #15803D (Success Green)

    def add_header(slide, title_text, category_text="DATA STRUCTURES & ALGORITHMS PRACTICAL"):
        # Top banner category
        cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(0.35))
        tf_cat = cat_box.text_frame
        tf_cat.word_wrap = True
        tf_cat.margin_left = tf_cat.margin_right = tf_cat.margin_top = tf_cat.margin_bottom = 0
        p_cat = tf_cat.paragraphs[0]
        p_cat.text = category_text.upper()
        p_cat.font.size = Pt(10)
        p_cat.font.bold = True
        p_cat.font.color.rgb = C_BLUE
        p_cat.font.name = "Calibri"

        # Main Title
        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.72), Inches(11.7), Inches(0.55))
        tf_title = title_box.text_frame
        tf_title.word_wrap = True
        tf_title.margin_left = tf_title.margin_right = tf_title.margin_top = tf_title.margin_bottom = 0
        p_title = tf_title.paragraphs[0]
        p_title.text = title_text
        p_title.font.size = Pt(22)
        p_title.font.bold = True
        p_title.font.color.rgb = C_NAVY_DARK
        p_title.font.name = "Calibri"

        # Subtle divider line
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.35), Inches(11.733), Inches(0.02))
        line.fill.solid()
        line.fill.fore_color.rgb = C_CARD_BORDER
        line.line.color.rgb = C_CARD_BORDER

    def add_card(slide, left, top, width, height, bg_color=C_CARD_BG, border_color=C_CARD_BORDER):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = bg_color
        card.line.color.rgb = border_color
        card.line.width = Pt(1)
        return card

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    slide1 = prs.slides.add_slide(blank_layout)

    # Background accent card
    bg_cover = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg_cover.fill.solid()
    bg_cover.fill.fore_color.rgb = C_NAVY_DARK
    bg_cover.line.fill.background()

    # Inner decorative accent box
    accent_bar = slide1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.2), Inches(1.2), Inches(10.933), Inches(5.1))
    accent_bar.fill.solid()
    accent_bar.fill.fore_color.rgb = RGBColor(30, 41, 59)
    accent_bar.line.color.rgb = RGBColor(51, 65, 85)
    accent_bar.line.width = Pt(1.5)

    tb = slide1.shapes.add_textbox(Inches(1.6), Inches(1.6), Inches(10.1), Inches(4.3))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = "DATA STRUCTURES AND ALGORITHMS PRACTICAL"
    p0.font.size = Pt(13)
    p0.font.bold = True
    p0.font.color.rgb = RGBColor(56, 189, 248) # Light Sky Blue
    p0.space_after = Pt(12)

    p1 = tf.add_paragraph()
    p1.text = "MarketDSA: Real-Time Stock Trading & Quantitative Analytics Platform"
    p1.font.size = Pt(28)
    p1.font.bold = True
    p1.font.color.rgb = C_WHITE
    p1.space_after = Pt(12)

    p2 = tf.add_paragraph()
    p2.text = "A Role-Based Full-Stack Implementation of Linear, Hierarchical, Graph & Greedy Algorithms with MySQL 8.0"
    p2.font.size = Pt(14)
    p2.font.color.rgb = RGBColor(203, 213, 225)
    p2.space_after = Pt(28)

    p3 = tf.add_paragraph()
    p3.text = "Presenter / Student: Anjelo Johns  •  Degree: MCA / B.Tech Computer Science\nCourse: Data Structures & Algorithms Lab (Phases 1–4)  •  Stack: Python, MySQL 8.0, HTML5/CSS3/JS"
    p3.font.size = Pt(11.5)
    p3.font.color.rgb = RGBColor(148, 163, 184)

    # =========================================================================
    # SLIDE 2: INTRODUCTION TO THE PROJECT
    # =========================================================================
    slide2 = prs.slides.add_slide(blank_layout)
    add_header(slide2, "2. Introduction to the Project / Case Study")

    # Card 1: The Problem & Concept
    add_card(slide2, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.2))
    tb = slide2.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(5.2), Inches(4.8))
    tf = tb.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "Project Overview & Real-World Goal"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = C_BLUE
    p.space_after = Pt(10)

    bullets1 = [
        "<b>Fintech Simulation:</b> Built a production-style stock trading platform modeled after modern retail apps like <b>Groww</b> and <b>Zerodha</b>.",
        "<b>Academic Purpose:</b> Directly demonstrates how modern financial exchanges rely on fundamental <b>Data Structures and Algorithms</b> under the hood.",
        "<b>Customer Experience:</b> Retail users get a sleek, jargon-free interface with a $100,000 virtual cash wallet, real-time quotes, portfolio P&L, and interactive charts.",
        "<b>Zero Inconvenience:</b> No confusing DSA terms are shown to retail customers—ensuring authentic consumer app design."
    ]
    for b in bullets1:
        p = tf.add_paragraph()
        p.text = b.replace("<b>", "").replace("</b>", "")
        p.font.size = Pt(11)
        p.font.color.rgb = C_TEXT_DARK
        p.space_after = Pt(8)

    # Card 2: Architecture & RBAC
    add_card(slide2, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.2))
    tb = slide2.shapes.add_textbox(Inches(7.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf = tb.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "3-Tier Architecture & Dual Roles"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = C_TEAL
    p.space_after = Pt(10)

    bullets2 = [
        "<b>1. Client Tier (Role-Based Access Control):</b>\n• <i>Customer:</i> Explore live stocks, Buy/Sell, Track Holdings & P&L.\n• <i>Admin:</i> Full database CRUD + Interactive DSA Laboratory.",
        "<b>2. Application Tier (Python 3 HTTP Server):</b>\n• Stateful cookie session authentication.\n• In-memory execution engines for all 4 syllabus phases.\n• Real-time stock ticker thread generating live price fluctuations.",
        "<b>3. Database Tier (MySQL 8.0 Persistence):</b>\n• 5 relational tables: <code>users</code>, <code>stocks</code>, <code>portfolios</code>, <code>orders</code>, <code>audit_logs</code>.\n• Salting & PBKDF2-HMAC-SHA256 password hashing for security."
    ]
    for b in bullets2:
        p = tf.add_paragraph()
        p.text = b.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "").replace("<code>", "").replace("</code>", "")
        p.font.size = Pt(10.5)
        p.font.color.rgb = C_TEXT_DARK
        p.space_after = Pt(8)

    # =========================================================================
    # SLIDE 3: PHASE 1 - LINEAR DATA STRUCTURES
    # =========================================================================
    slide3 = prs.slides.add_slide(blank_layout)
    add_header(slide3, "3. Project Description: Phase 1 — Linear Data Structures")

    cards_p1 = [
        (Inches(0.8), Inches(1.6), Inches(5.6), Inches(2.5), "1. Singly Linked List (Portfolio Storage & CRUD)", [
            "• <b>Train Analogy:</b> Each carriage (Node) holds Stock Symbol, Shares, and Avg Price, pointing to the next node.",
            "• <b>Create:</b> Insert new stock holding in O(1) time at head.",
            "• <b>Read:</b> Traverse pointer chain from HEAD to NULL to display holdings.",
            "• <b>Update & Delete:</b> Modifies shares in place or unlinks node (prev.next = curr.next) in O(1) after lookup.",
            "• <b>Visualizer:</b> Renders live RAM memory chain with pointer arrows in the Admin view."
        ]),
        (Inches(6.8), Inches(1.6), Inches(5.7), Inches(2.5), "2. FIFO Queue (Order Execution Pipeline)", [
            "• <b>Movie Ticket Line Analogy:</b> First-In, First-Out queue built on a linked list with distinct Head (dequeue) and Tail (enqueue) pointers.",
            "• <b>Financial Application:</b> Real-world exchange order matching.",
            "• <b>Execution:</b> Oldest pending customer buy/sell order executes first.",
            "• <b>Complexity:</b> Enqueue in O(1) time, Dequeue in O(1) time."
        ]),
        (Inches(0.8), Inches(4.3), Inches(5.6), Inches(2.5), "3. LIFO Stack (Trade Undo & Rollback)", [
            "• <b>Stack of Plates Analogy:</b> Last-In, First-Out stack using head-insertion linked nodes (push and pop).",
            "• <b>Financial Application:</b> Transaction reversal / trade mistake rollback.",
            "• <b>Execution:</b> Clicking 'Undo' pops the top trade off the stack, restoring previous wallet balance and share count in O(1) time."
        ]),
        (Inches(6.8), Inches(4.3), Inches(5.7), Inches(2.5), "4. Stack-Based Financial Expression Evaluator", [
            "• <b>Shunting-Yard Dual-Stack Algorithm:</b> Parses and evaluates infix valuation formulas without insecure eval().",
            "• <b>Operator Stack:</b> Manages operator precedence (+, -, *, /).",
            "• <b>Value Stack:</b> Resolves dynamic stock metrics (e.g. (AAPL + MSFT) / 2).",
            "• <b>Complexity:</b> O(L) time and space where L = expression length."
        ])
    ]

    for left, top, width, height, title, items in cards_p1:
        add_card(slide3, left, top, width, height)
        tb = slide3.shapes.add_textbox(left + Inches(0.15), top + Inches(0.15), width - Inches(0.3), height - Inches(0.3))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(12)
        p.font.bold = True
        p.font.color.rgb = C_BLUE
        p.space_after = Pt(4)
        for it in items:
            p = tf.add_paragraph()
            p.text = it.replace("<b>", "").replace("</b>", "")
            p.font.size = Pt(9.5)
            p.font.color.rgb = C_TEXT_DARK
            p.space_after = Pt(2)

    # =========================================================================
    # SLIDE 4: PHASE 2 - HIERARCHICAL & GRAPH STRUCTURES
    # =========================================================================
    slide4 = prs.slides.add_slide(blank_layout)
    add_header(slide4, "3. Project Description: Phase 2 — Hierarchical & Graph Structures")

    cards_p2 = [
        (Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.2), "Binary Tree vs. Binary Search Tree (BST)", [
            "• <b>Plain Binary Tree:</b> Stores stock records hierarchically in level-order fashion without key ordering constraints.",
            "• <b>Binary Search Tree (The Smart Tree):</b> Enforces the binary search invariant: Left Subtree < Root < Right Subtree.",
            "• <b>Logarithmic Retrieval:</b> Average lookup time is O(log n), eliminating linear scanning across the stock catalog.",
            "• <b>Three Fundamental Tree Traversals:</b>\n"
            "  1. <i>In-Order (Left &rarr; Root &rarr; Right):</i> Systematically produces stock tickers in <b>strictly sorted A-to-Z alphabetical order</b>.\n"
            "  2. <i>Pre-Order (Root &rarr; Left &rarr; Right):</i> Visited root first; used for serializing and creating backup copies of the tree.\n"
            "  3. <i>Post-Order (Left &rarr; Right &rarr; Root):</i> Visited children first; used for bottom-up portfolio valuation and memory cleanup.",
            "• <b>Interactive UI:</b> Admin can toggle between Plain Tree and BST with a live SVG tree visualizer and search path tracer."
        ]),
        (Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.2), "Market Sector Correlation Graph (BFS & DFS)", [
            "• <b>Graph Representation (Adjacency List):</b> Models interconnected stock sectors (Technology, Finance, Energy, Auto, Healthcare) as vertices V and cross-sector liquidity links as edges E.",
            "• <b>Why Adjacency List:</b> Consumes only O(V + E) memory instead of O(V²) for dense matrices, ideal for sparse market relationships.",
            "• <b>Breadth-First Search (BFS - Water Ripple):</b>\n"
            "  • Implemented using a <b>FIFO Queue</b>.\n"
            "  • Explores neighboring sectors layer-by-layer.\n"
            "  • Simulates the ripple effect of an immediate market shock across adjacent sectors.\n"
            "  • Complexity: O(V + E) time, O(V) space.",
            "• <b>Depth-First Search (DFS - Deep Contagion):</b>\n"
            "  • Implemented using a <b>LIFO Stack / Recursion</b>.\n"
            "  • Traces deep supply-chain dependency branches to the very bottom before backtracking.\n"
            "  • Simulates vertical cascading failures across interdependent industries."
        ])
    ]

    for left, top, width, height, title, items in cards_p2:
        add_card(slide4, left, top, width, height)
        tb = slide4.shapes.add_textbox(left + Inches(0.2), top + Inches(0.2), width - Inches(0.4), height - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = C_BLUE
        p.space_after = Pt(8)
        for it in items:
            p = tf.add_paragraph()
            p.text = it.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "").replace("&rarr;", "->")
            p.font.size = Pt(10)
            p.font.color.rgb = C_TEXT_DARK
            p.space_after = Pt(5)

    # =========================================================================
    # SLIDE 5: PHASE 3 - SEARCHING & SORTING OPERATIONS
    # =========================================================================
    slide5 = prs.slides.add_slide(blank_layout)
    add_header(slide5, "3. Project Description: Phase 3 — Searching & Sorting Operations")

    cards_p3 = [
        (Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.2), "Searching: Linear Search vs. Binary Search", [
            "• <b>Linear Search O(n):</b> Sequentially checks each stock one by one from index 0 to N-1. Necessary when data is unsorted.",
            "• <b>Binary Search O(log n):</b> Operates on a sorted array of stocks. Repeatedly calculates mid = (low + high) / 2 and discards half the remaining items at each step.",
            "• <b>Live Workflow Step Comparison:</b>\n"
            "  • Finding <code>WIPRO</code> in a 10-stock watchlist:\n"
            "  • <i>Linear Search:</i> Takes <b>10 sequential comparisons</b>.\n"
            "  • <i>Binary Search:</i> Locates it in only <b>3 comparisons</b>!\n"
            "• <b>Mathematical Intuition:</b> For 1,000,000 stocks, Linear Search needs up to 1,000,000 checks; Binary Search needs at most 20 checks (log₂ 1,000,000 ≈ 20).",
            "• <b>Workflow Integration:</b> Embedded into both the Customer Watchlist search bar and Admin portfolio scanner."
        ]),
        (Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.2), "Sorting: Three Algorithms & Performance Benchmark", [
            "• <b>1. Insertion Sort O(n²):</b>\n"
            "  • Like sorting playing cards in hand one by one.\n"
            "  • Adaptive: achieves near O(n) on nearly-sorted market lists, but exhibits quadratic latency spikes on large catalogs.",
            "• <b>2. Merge Sort O(n log n):</b>\n"
            "  • Stable divide-and-conquer algorithm.\n"
            "  • Guaranteed deterministic O(n log n) in all cases (worst, avg, best). Requires O(n) auxiliary memory.",
            "• <b>3. Quick Sort O(n log n) expected:</b>\n"
            "  • In-place pivot partitioning with high CPU cache locality.\n"
            "• <b>Live Latency Benchmark Suite:</b>\n"
            "  • Measures exact CPU wall-clock microseconds (µs) across varying dataset sizes (N = 500, 1000, 2000, 5000).\n"
            "• <b>Live Market Sorter:</b> Allows 1-click sorting of live stocks by % Change, Price, or Ticker."
        ])
    ]

    for left, top, width, height, title, items in cards_p3:
        add_card(slide5, left, top, width, height)
        tb = slide5.shapes.add_textbox(left + Inches(0.2), top + Inches(0.2), width - Inches(0.4), height - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = C_BLUE
        p.space_after = Pt(8)
        for it in items:
            p = tf.add_paragraph()
            p.text = it.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "").replace("<code>", "").replace("</code>", "")
            p.font.size = Pt(10)
            p.font.color.rgb = C_TEXT_DARK
            p.space_after = Pt(5)

    # =========================================================================
    # SLIDE 6: PHASE 4 - GREEDY ALGORITHM & FINAL TESTING
    # =========================================================================
    slide6 = prs.slides.add_slide(blank_layout)
    add_header(slide6, "3. Project Description: Phase 4 — Greedy Algorithm & Final Testing")

    cards_p4 = [
        (Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.2), "Greedy Peak-Valley Stock Trading Strategy", [
            "• <b>The Problem:</b> Given historical stock price series [P₀, P₁, ..., Pₙ₋₁], achieve maximum possible cumulative trading profit with unlimited allowable buy/sell transactions.",
            "• <b>The Greedy Choice Property:</b> At every day i, if tomorrow's price is higher than today (P[i+1] > P[i]), make an immediate greedy decision to buy at P[i] and sell at P[i+1].\n"
            "  $$\\text{Total Profit} = \\sum_{i=0}^{n-2} \\max(0, P_{i+1} - P_i)$$",
            "• <b>Proof of Optimality:</b> Any rising trend from valley A to peak C satisfies (P_C - P_A) = (P_B - P_A) + (P_C - P_B). Summing all positive jumps captures all multi-day gains with zero missed profits.",
            "• <b>Efficiency:</b> Runs in a single pass: <b>O(n) time</b> and <b>O(1) auxiliary space</b>, avoiding the O(n·k) table overhead of Dynamic Programming.",
            "• <b>UI Integration:</b> Visualizes green buy triangles at valleys and red sell triangles at peaks on interactive canvas charts."
        ]),
        (Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.2), "Automated 4-Phase System Verification Suite", [
            "• <b>One-Click Regression Test Suite:</b> Admin can click <i>'Run All 4 Phases Verification'</i> to trigger automated backend tests across all syllabus phases in RAM.",
            "• <b>Audit Coverage:</b>\n"
            "  1. <i>Phase 1:</i> Singly Linked List CRUD, FIFO Queue matching, LIFO Stack rollback, and Shunting-Yard evaluator -> <b>PASSED</b>\n"
            "  2. <i>Phase 2:</i> Binary Tree storage, In/Pre/Post-order traversals, BST O(log n) lookup, and Graph BFS/DFS -> <b>PASSED</b>\n"
            "  3. <i>Phase 3:</i> Linear vs. Binary search correctness and Merge, Quick, and Insertion sort benchmarking -> <b>PASSED</b>\n"
            "  4. <i>Phase 4:</i> Greedy Peak-Valley strategy optimal profit calculations on test arrays -> <b>PASSED</b>",
            "• <b>Definitive Examiner Proof:</b> Badge updates to <b>ALL 4 PHASES PASSED</b> with exact microsecond execution timings."
        ])
    ]

    for left, top, width, height, title, items in cards_p4:
        add_card(slide6, left, top, width, height)
        tb = slide6.shapes.add_textbox(left + Inches(0.2), top + Inches(0.2), width - Inches(0.4), height - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = C_BLUE
        p.space_after = Pt(8)
        for it in items:
            p = tf.add_paragraph()
            p.text = it.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "")
            p.font.size = Pt(10)
            p.font.color.rgb = C_TEXT_DARK
            p.space_after = Pt(5)

    # =========================================================================
    # SLIDE 7: SOFTWARE CONFIGURATION
    # =========================================================================
    slide7 = prs.slides.add_slide(blank_layout)
    add_header(slide7, "4. Software Configuration & Technology Stack")

    config_cols = [
        (Inches(0.8), Inches(1.6), Inches(3.6), Inches(5.2), "Backend Environment", [
            "• <b>Programming Language:</b> Python 3.10+ (Tested on Python 3.14)",
            "• <b>HTTP Web Server:</b> Native <code>http.server</code> with custom REST routing & JSON handlers",
            "• <b>Concurrency:</b> Background daemon thread for live simulated price ticks",
            "• <b>Session Management:</b> Secure HTTP-only cookies with role authorization",
            "• <b>Database Driver:</b> <code>PyMySQL</code> with connection pooling & auto-reconnect",
            "• <b>Security:</b> PBKDF2-HMAC-SHA256 password hashing (100k rounds + salt)"
        ]),
        (Inches(4.8), Inches(1.6), Inches(3.7), Inches(5.2), "Database Configuration", [
            "• <b>Database Engine:</b> MySQL 8.0 Community Server",
            "• <b>Host & Port:</b> 127.0.0.1 : 3306",
            "• <b>Database Name:</b> <code>marketdsa_db</code>",
            "• <b>Relational Tables:</b>\n"
            "  1. <code>users</code> (id, username, password_hash, role, balance, status)\n"
            "  2. <code>stocks</code> (symbol, name, sector, price, pe, eps, volume)\n"
            "  3. <code>portfolios</code> (user_id, symbol, shares, buy_price)\n"
            "  4. <code>orders</code> (id, user_id, symbol, side, qty, price, status)\n"
            "  5. <code>audit_logs</code> (id, user_id, action, details, timestamp)",
            "• <b>ACID Guarantees:</b> Foreign keys, unique constraints, and transaction rollback."
        ]),
        (Inches(8.9), Inches(1.6), Inches(3.6), Inches(5.2), "Frontend & Tools", [
            "• <b>Client Architecture:</b> Pure HTML5, Modern CSS3 & Vanilla JavaScript (ES6+)",
            "• <b>UI Theme:</b> Financial Institutional Dark Theme with CSS Variables",
            "• <b>Visualization:</b> HTML5 Canvas API (Price Charts) & Inline SVG (BST and Graphs)",
            "• <b>Zero Framework Overhead:</b> No React/Angular/Vue dependencies—fast, pure web execution",
            "• <b>Launch Automation:</b> <code>run.bat</code> (Port cleanup, DB check, server boot, browser auto-launch)",
            "• <b>DB CLI Tool:</b> <code>mysql_console.bat</code> for instant terminal inspection"
        ])
    ]

    for left, top, width, height, title, items in config_cols:
        add_card(slide7, left, top, width, height)
        tb = slide7.shapes.add_textbox(left + Inches(0.15), top + Inches(0.15), width - Inches(0.3), height - Inches(0.3))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = C_BLUE
        p.space_after = Pt(8)
        for it in items:
            p = tf.add_paragraph()
            p.text = it.replace("<b>", "").replace("</b>", "").replace("<code>", "").replace("</code>", "")
            p.font.size = Pt(9.5)
            p.font.color.rgb = C_TEXT_DARK
            p.space_after = Pt(5)

    # =========================================================================
    # SLIDE 8: ALGORITHM DESIGN & PROCESS FLOW (PART 1: LINEAR & TREES)
    # =========================================================================
    slide8 = prs.slides.add_slide(blank_layout)
    add_header(slide8, "5. Algorithm Design & Process Flow: Linear Structures & Trees")

    cards_flow1 = [
        (Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.2), "Process Flow 1: Singly Linked List & Queue/Stack", [
            "<b>Singly Linked List Node Structure:</b>\n"
            "<code>[ Symbol | Shares | BuyPrice | NextPointer ] &rarr; [ Next Node ]</code>\n"
            "• <i>Insert Node (Head):</i> NewNode.next = HEAD; HEAD = NewNode  (O(1))\n"
            "• <i>Delete Node:</i> prev.next = curr.next; curr = None  (O(1) swing)\n\n"
            "<b>FIFO Order Queue Matching Flow:</b>\n"
            "1. Customer places stock order -> Enqueued at Tail (order_queue.append())\n"
            "2. Exchange worker ticks -> Dequeued from Head (order_queue.pop(0))\n"
            "3. Stock balance deducted, holdings updated in MySQL, trade logged.\n\n"
            "<b>LIFO Undo Stack Rollback Flow:</b>\n"
            "1. Successful trade -> Push transaction state to Stack (undo_stack.push())\n"
            "2. Trader clicks 'Undo' -> Pop topmost record (undo_stack.pop())\n"
            "3. Reverse cash and shares in user's Linked List and MySQL."
        ]),
        (Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.2), "Process Flow 2: Binary Search Tree (BST) Indexing", [
            "<b>BST Property & Insertion Invariant:</b>\n"
            "For every node N with key K:\n"
            "• Keys in LeftSubtree(N) < K\n"
            "• Keys in RightSubtree(N) > K\n\n"
            "<b>BST Logarithmic Search Flow (O(log n)):</b>\n"
            "1. Start at Root node.\n"
            "2. If Target == Current.key -> Found!\n"
            "3. If Target < Current.key -> Branch Left.\n"
            "4. If Target > Current.key -> Branch Right.\n"
            "5. Repeat until found or NULL leaf reached.\n\n"
            "<b>In-Order Traversal Flow (Produces Sorted List):</b>\n"
            "1. Recursively traverse Left Subtree: InOrder(node.left)\n"
            "2. Visit / Output Current Node: print(node.symbol)\n"
            "3. Recursively traverse Right Subtree: InOrder(node.right)\n"
            "<i>Result:</i> Mathematically guarantees ascending alphabetical order!"
        ])
    ]

    for left, top, width, height, title, items in cards_flow1:
        add_card(slide8, left, top, width, height)
        tb = slide8.shapes.add_textbox(left + Inches(0.2), top + Inches(0.2), width - Inches(0.4), height - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = C_BLUE
        p.space_after = Pt(8)
        for it in items:
            p = tf.add_paragraph()
            p.text = it.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "").replace("&rarr;", "->").replace("<code>", "").replace("</code>", "")
            p.font.size = Pt(10)
            p.font.color.rgb = C_TEXT_DARK
            p.space_after = Pt(4)

    # =========================================================================
    # SLIDE 9: ALGORITHM DESIGN & PROCESS FLOW (PART 2: GRAPH, SEARCH & GREEDY)
    # =========================================================================
    slide9 = prs.slides.add_slide(blank_layout)
    add_header(slide9, "5. Algorithm Design & Process Flow: Graph, Search & Greedy")

    cards_flow2 = [
        (Inches(0.8), Inches(1.6), Inches(3.6), Inches(5.2), "Graph Traversals (BFS & DFS)", [
            "<b>Adjacency List:</b>\n"
            "Adj[Vertex] = [Neighbors]\n\n"
            "<b>BFS (Queue Ripple):</b>\n"
            "1. Enqueue StartVertex; mark visited.\n"
            "2. While Queue not empty:\n"
            "   • v = Queue.dequeue()\n"
            "   • Visit v\n"
            "   • For each unvisited neighbor u of v:\n"
            "       mark u visited; Queue.enqueue(u)\n"
            "<i>Use:</i> Shock radius simulation.\n\n"
            "<b>DFS (Stack Contagion):</b>\n"
            "1. Push StartVertex; mark visited.\n"
            "2. While Stack not empty:\n"
            "   • v = Stack.pop()\n"
            "   • Visit v\n"
            "   • For neighbor u: push u\n"
            "<i>Use:</i> Supply-chain deep collapse."
        ]),
        (Inches(4.8), Inches(1.6), Inches(3.7), Inches(5.2), "Binary Search Flowchart", [
            "<b>Binary Search (Divide & Conquer):</b>\n\n"
            "1. Set low = 0, high = N - 1.\n"
            "2. While low <= high:\n"
            "   • mid = floor((low + high) / 2)\n"
            "   • If Array[mid] == Target:\n"
            "       Return Found (mid)\n"
            "   • Else if Array[mid] < Target:\n"
            "       low = mid + 1  (Discard Left)\n"
            "   • Else:\n"
            "       high = mid - 1 (Discard Right)\n"
            "3. If low > high: Target not in list.\n\n"
            "<b>Comparisons on 1,000 Stocks:</b>\n"
            "• Linear Search: up to 1,000 steps\n"
            "• Binary Search: at most 10 steps!"
        ]),
        (Inches(8.9), Inches(1.6), Inches(3.6), Inches(5.2), "Greedy Peak-Valley Flow", [
            "<b>Greedy Maximum Profit Flow:</b>\n\n"
            "1. Initialize total_profit = 0\n"
            "2. Loop i from 0 to N - 2:\n"
            "   • diff = Price[i + 1] - Price[i]\n"
            "   • If diff > 0:\n"
            "       total_profit += diff\n"
            "       Mark Buy at Price[i]\n"
            "       Mark Sell at Price[i+1]\n"
            "3. Return total_profit\n\n"
            "<b>Key Insight:</b>\n"
            "Local optimum (buying every up-day) strictly equals global optimum for unlimited transactions.\n"
            "• Time Complexity: <b>O(n)</b>\n"
            "• Auxiliary Space: <b>O(1)</b>"
        ])
    ]

    for left, top, width, height, title, items in cards_flow2:
        add_card(slide9, left, top, width, height)
        tb = slide9.shapes.add_textbox(left + Inches(0.15), top + Inches(0.15), width - Inches(0.3), height - Inches(0.3))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = C_BLUE
        p.space_after = Pt(6)
        for it in items:
            p = tf.add_paragraph()
            p.text = it.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "")
            p.font.size = Pt(9.5)
            p.font.color.rgb = C_TEXT_DARK
            p.space_after = Pt(3)

    # =========================================================================
    # SLIDE 10: BIG-O COMPLEXITY COMPARISON TABLE
    # =========================================================================
    slide10 = prs.slides.add_slide(blank_layout)
    add_header(slide10, "5. Big-O Complexity Comparison Reference Table")

    rows = 11
    cols = 5
    left = Inches(0.8)
    top = Inches(1.6)
    width = Inches(11.733)
    height = Inches(5.1)

    table_shape = slide10.shapes.add_table(rows, cols, left, top, width, height)
    tbl = table_shape.table

    tbl.columns[0].width = Inches(2.2)
    tbl.columns[1].width = Inches(2.5)
    tbl.columns[2].width = Inches(2.0)
    tbl.columns[3].width = Inches(1.8)
    tbl.columns[4].width = Inches(3.233)

    data = [
        ["Phase & Component", "Data Structure / Algorithm", "Time Complexity", "Space Complexity", "Real-World Platform Role"],
        ["Phase 1: Linear", "Singly Linked List", "O(n) search, O(1) ins", "O(n)", "Dynamic RAM portfolio holdings CRUD"],
        ["Phase 1: Linear", "FIFO Queue", "O(1) enqueue / dequeue", "O(n)", "Chronological order matching queue"],
        ["Phase 1: Linear", "LIFO Stack", "O(1) push / pop", "O(n)", "Trade rollback and transaction undo"],
        ["Phase 1: Linear", "Shunting-Yard Evaluator", "O(L) expression length", "O(L)", "Evaluates (AAPL + MSFT)/2 formulas"],
        ["Phase 2: Hierarchical", "Binary Search Tree (BST)", "O(log n) avg, O(n) worst", "O(n)", "Logarithmic stock symbol search"],
        ["Phase 2: Graph", "Adjacency List (BFS/DFS)", "O(V + E)", "O(V + E)", "Sector shock ripple & contagion"],
        ["Phase 3: Searching", "Linear Search vs Binary", "O(n) vs O(log n)", "O(1)", "Watchlist search (10 checks vs 3)"],
        ["Phase 3: Sorting", "Merge Sort", "O(n log n) guaranteed", "O(n)", "Stable sorting of live market cards"],
        ["Phase 3: Sorting", "Quick Sort / Insertion Sort", "O(n log n) / O(n²)", "O(log n) / O(1)", "Performance latency benchmarks"],
        ["Phase 4: Problem Solving", "Greedy Peak-Valley Strategy", "O(n) single pass", "O(1)", "Max profit inflection signals"]
    ]

    for r_idx, row in enumerate(data):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.text = val
            p = cell.text_frame.paragraphs[0]
            p.font.name = "Calibri"
            p.font.size = Pt(9.5) if r_idx > 0 else Pt(10)
            if r_idx == 0:
                p.font.bold = True
                p.font.color.rgb = C_WHITE
                cell.fill.solid()
                cell.fill.fore_color.rgb = C_NAVY_DARK
            else:
                p.font.color.rgb = C_TEXT_DARK
                cell.fill.solid()
                cell.fill.fore_color.rgb = C_CARD_BG if r_idx % 2 == 1 else C_WHITE

    # =========================================================================
    # SLIDE 11: CONCLUSION & FUTURE ENHANCEMENTS
    # =========================================================================
    slide11 = prs.slides.add_slide(blank_layout)
    add_header(slide11, "6. Conclusion and Future Enhancements")

    cards_conc = [
        (Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.2), "Key Academic Conclusions", [
            "• <b>Full Synthesis of Curriculum:</b> Successfully integrated all 4 syllabus phases (Linear Lists, Stacks, Queues, Binary Trees, BSTs, Graphs, Searches, Sorts, and Greedy Algorithms) into one operational platform.",
            "• <b>Real-World Validation:</b> Proved that fundamental Data Structures are not merely academic textbook exercises, but form the actual backbone of modern high-frequency trading terminals.",
            "• <b>Clean Architecture:</b> Maintained complete separation between retail customer usability (Groww-style) and administrator algorithm analytics (DSA laboratory).",
            "• <b>Data Integrity:</b> Reconciled volatile RAM pointer memory chains with permanent, ACID-compliant MySQL 8.0 relational tables.",
            "• <b>Empirical Big-O Proof:</b> Demonstrated that theoretical algorithmic efficiencies match actual wall-clock execution benchmarks."
        ]),
        (Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.2), "Future Roadmap & Enhancements", [
            "• <b>1. Self-Balancing Trees (AVL / Red-Black):</b> Upgrade the BST with automated tree rotations during insertion to strictly prevent skewed linear degradation (guaranteeing O(log n) worst case).",
            "• <b>2. Full-Duplex WebSockets:</b> Transition from client HTTP polling to live WebSocket streams for sub-millisecond stock price push broadcasts.",
            "• <b>3. Machine Learning Quantitative Models:</b> Integrate LSTM neural networks or ARIMA time-series models alongside the Greedy algorithm for predictive price forecasting.",
            "• <b>4. Distributed Order Matching Engine:</b> Implement Priority Queues (Binary Heaps) for multi-trader price-time priority matching at exchange scale.",
            "• <b>5. Multi-Exchange Graph Routing:</b> Expand the graph module with Dijkstra's shortest-path algorithm to route orders across multiple exchanges for best execution."
        ])
    ]

    for left, top, width, height, title, items in cards_conc:
        add_card(slide11, left, top, width, height)
        tb = slide11.shapes.add_textbox(left + Inches(0.2), top + Inches(0.2), width - Inches(0.4), height - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = C_BLUE
        p.space_after = Pt(8)
        for it in items:
            p = tf.add_paragraph()
            p.text = it.replace("<b>", "").replace("</b>", "")
            p.font.size = Pt(10)
            p.font.color.rgb = C_TEXT_DARK
            p.space_after = Pt(5)

    # =========================================================================
    # SLIDE 12: THANK YOU / VIVA DEFENSE
    # =========================================================================
    slide12 = prs.slides.add_slide(blank_layout)

    # Background accent card
    bg_end = slide12.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg_end.fill.solid()
    bg_end.fill.fore_color.rgb = C_NAVY_DARK
    bg_end.line.fill.background()

    accent_bar = slide12.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.5), Inches(1.3), Inches(10.333), Inches(4.9))
    accent_bar.fill.solid()
    accent_bar.fill.fore_color.rgb = RGBColor(30, 41, 59)
    accent_bar.line.color.rgb = RGBColor(51, 65, 85)
    accent_bar.line.width = Pt(1.5)

    tb = slide12.shapes.add_textbox(Inches(2.0), Inches(1.8), Inches(9.333), Inches(3.9))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = "THANK YOU!"
    p0.font.size = Pt(36)
    p0.font.bold = True
    p0.font.color.rgb = RGBColor(56, 189, 248)
    p0.alignment = PP_ALIGN.CENTER
    p0.space_after = Pt(10)

    p1 = tf.add_paragraph()
    p1.text = "MarketDSA: Live Demonstration & Viva Examination Defense"
    p1.font.size = Pt(20)
    p1.font.bold = True
    p1.font.color.rgb = C_WHITE
    p1.alignment = PP_ALIGN.CENTER
    p1.space_after = Pt(16)

    p2 = tf.add_paragraph()
    p2.text = "Ready for Practical Demonstration & Viva Questions\n\n• Local Web Terminal: http://127.0.0.1:5000\n• Database: MySQL 8.0 (marketdsa_db)\n• Automated Self-Test Status: 4 / 4 PHASES PASSED"
    p2.font.size = Pt(13)
    p2.font.color.rgb = RGBColor(203, 213, 225)
    p2.alignment = PP_ALIGN.CENTER

    ppt_path = r"d:\DS\stock_dsa_project\MarketDSA_Practical_Presentation.pptx"
    prs.save(ppt_path)
    print(f"[SUCCESS] Presentation saved at: {ppt_path}")
    return ppt_path

if __name__ == "__main__":
    create_deck()

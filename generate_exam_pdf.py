import os
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

class ExamNumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas for page numbering ('Page X of Y') and clean exam headers.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_exam_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_exam_decorations(self, page_count):
        self.saveState()
        # Header on later pages
        if self._pageNumber > 1:
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(colors.HexColor("#0F172A"))
            self.drawString(54, 802, "DATA STRUCTURES & ALGORITHMS PRACTICAL — EXAM WRITING SHEET")
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#64748B"))
            self.drawRightString(541, 802, "MarketDSA Project")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.6)
            self.line(54, 795, 541, 795)

        # Footer on all pages
        self.setStrokeColor(colors.HexColor("#E2E8F0"))
        self.setLineWidth(0.6)
        self.line(54, 45, 541, 45)

        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#0284C7"))
        self.drawString(54, 32, "EXAM PREPARATION MATERIAL • WRITE THESE EXACT HEADINGS & POINTS IN YOUR ANSWER BOOKLET")
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(541, 32, page_str)
        self.restoreState()

def build_exam_pdf():
    pdf_filename = r"d:\DS\stock_dsa_project\MarketDSA_Exam_Writing_Sheet.pdf"
    doc = SimpleDocTemplate(
        pdf_filename,
        pagesize=A4,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    usable_width = 541 - 54  # 487 points

    # High-Contrast Exam Palette
    NAVY = colors.HexColor("#0F172A")
    BLUE = colors.HexColor("#1D4ED8")
    TEAL = colors.HexColor("#0F766E")
    TEXT_MAIN = colors.HexColor("#1E293B")
    TEXT_MUTED = colors.HexColor("#475569")
    BG_LIGHT = colors.HexColor("#F8FAFC")
    BG_BOX = colors.HexColor("#F1F5F9")
    BORDER = colors.HexColor("#CBD5E1")

    styles = getSampleStyleSheet()

    # Custom Clean Styles
    exam_title = ParagraphStyle(
        'ExamTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=NAVY,
        alignment=1,
        spaceAfter=3
    )

    exam_sub = ParagraphStyle(
        'ExamSub',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=BLUE,
        alignment=1,
        spaceAfter=8
    )

    sec_heading = ParagraphStyle(
        'SecHeading',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=15,
        textColor=NAVY,
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )

    sub_heading = ParagraphStyle(
        'SubHeading',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=13,
        textColor=BLUE,
        spaceBefore=6,
        spaceAfter=2,
        keepWithNext=True
    )

    body = ParagraphStyle(
        'ExamBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=TEXT_MAIN,
        spaceAfter=3
    )

    bullet = ParagraphStyle(
        'ExamBullet',
        parent=body,
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=2.5
    )

    code_diagram = ParagraphStyle(
        'DiagramStyle',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=7.5,
        leading=9.5,
        textColor=NAVY
    )

    table_header = ParagraphStyle(
        'TH',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        textColor=colors.white
    )

    table_cell = ParagraphStyle(
        'TC',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.5,
        leading=9.5,
        textColor=TEXT_MAIN
    )

    table_cell_bold = ParagraphStyle(
        'TCB',
        parent=table_cell,
        fontName='Helvetica-Bold'
    )

    def draw_box_diagram(text):
        p = Paragraph(text.replace(" ", "&nbsp;").replace("\n", "<br/>"), code_diagram)
        t = Table([[p]], colWidths=[usable_width])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), BG_BOX),
            ('BOX', (0,0), (-1,-1), 1, BORDER),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        return t

    story = []

    # =========================================================================
    # HEADER / TITLE BANNER
    # =========================================================================
    story.append(Paragraph("DATA STRUCTURES AND ALGORITHMS PRACTICAL", exam_title))
    story.append(Paragraph("EXAM ANSWER BOOKLET WRITING SHEET (EASY MEMORY FORMAT)", exam_sub))
    story.append(HRFlowable(width="100%", thickness=1.5, color=BLUE, spaceBefore=0, spaceAfter=8))

    # Exam Metadata Info Strip
    meta_data = [
        [
            Paragraph("<b>Subject:</b> Data Structures & Algorithms Lab", body),
            Paragraph("<b>Degree:</b> MCA / B.Tech Computer Science", body),
            Paragraph("<b>Platform:</b> MarketDSA (Python + MySQL)", body)
        ]
    ]
    t_meta = Table(meta_data, colWidths=[usable_width*0.35, usable_width*0.35, usable_width*0.30])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), BG_LIGHT),
        ('BOX', (0,0), (-1,-1), 1, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 6))

    # =========================================================================
    # 1. TITLE OF THE PROJECT / CASE STUDY
    # =========================================================================
    story.append(Paragraph("1. Title of the Project / Case Study", sec_heading))
    story.append(Paragraph(
        "<b>Project Title:</b> MarketDSA: Real-Time Stock Trading and Quantitative Analytics Platform",
        bullet
    ))
    story.append(Paragraph(
        "<b>Subtitle:</b> A Role-Based Implementation of Linear, Hierarchical, Graph, and Greedy Algorithms with Persistent MySQL Storage.",
        bullet
    ))
    story.append(Paragraph(
        "<b>Core Domain:</b> Financial Technology (Fintech) and High-Frequency Exchange Simulation.",
        bullet
    ))

    # =========================================================================
    # 2. INTRODUCTION TO THE PROJECT / CASE STUDY
    # =========================================================================
    story.append(Spacer(1, 4))
    story.append(Paragraph("2. Introduction to the Project / Case Study", sec_heading))
    intro_pts = [
        "<b>Project Overview:</b> MarketDSA is a simulated real-time stock trading and portfolio analysis platform modeled after modern retail applications like Groww and Zerodha.",
        "<b>Problem Statement:</b> Real-world stock exchanges process millions of buy/sell orders every second. Standard static or array-based data structures cause high memory fragmentation and slow O(n) search delays during heavy trading activity.",
        "<b>Proposed Solution:</b> MarketDSA combines custom in-memory Data Structures (Linked Lists, FIFO Queues, LIFO Stacks, Binary Search Trees, and Graphs) for fast O(1) and O(log n) real-time processing, backed by a persistent MySQL 8.0 relational database for transaction durability.",
        "<b>Dual-Role Architecture (RBAC):</b>"
        "<br/>&nbsp;&nbsp;• <b>Customer Portal (role = 'user'):</b> Clean retail dashboard with a $100,000 virtual cash wallet, live quotes, portfolio holdings, P&L calculations, and charts. Zero DSA textbook jargon is shown to end users."
        "<br/>&nbsp;&nbsp;• <b>Administrator Portal (role = 'admin'):</b> Full database maintenance plus an interactive DSA laboratory visualizing all 4 syllabus phases."
    ]
    for p in intro_pts:
        story.append(Paragraph(f"• {p}", bullet))

    # =========================================================================
    # 3. PROJECT / CASE STUDY DESCRIPTION (ALL 4 PHASES)
    # =========================================================================
    story.append(Spacer(1, 4))
    story.append(Paragraph("3. Project Description (Detailed Breakdown of All 4 Phases)", sec_heading))

    # Phase 1
    story.append(Paragraph("Phase 1: Linear Data Structures", sub_heading))
    p1_pts = [
        "<b>1. Singly Linked List (Portfolio Storage & CRUD):</b>"
        "<br/>&nbsp;&nbsp;• Stores stock holdings dynamically in memory. Each node contains: <code>Symbol</code>, <code>Shares</code>, <code>BuyPrice</code>, and a pointer <code>next</code>."
        "<br/>&nbsp;&nbsp;• <b>Create (Insert):</b> New stock nodes are inserted at the head in <b>O(1)</b> time."
        "<br/>&nbsp;&nbsp;• <b>Read (Traverse):</b> Iterates from HEAD to NULL to compute total portfolio valuation in <b>O(n)</b> time."
        "<br/>&nbsp;&nbsp;• <b>Update:</b> Modifies share count and weighted cost directly in the node."
        "<br/>&nbsp;&nbsp;• <b>Delete:</b> Unlinks node by adjusting pointers: <code>prev.next = curr.next</code> in <b>O(1)</b> time after lookup.",

        "<b>2. FIFO Queue (Order Matching Pipeline):</b>"
        "<br/>&nbsp;&nbsp;• Implemented using a linked list with distinct <b>Head (dequeue)</b> and <b>Tail (enqueue)</b> pointers."
        "<br/>&nbsp;&nbsp;• Operates on First-In, First-Out (FIFO) principle. Oldest customer order executes first."
        "<br/>&nbsp;&nbsp;• Time Complexity: Enqueue = <b>O(1)</b>, Dequeue = <b>O(1)</b>.",

        "<b>3. LIFO Stack (Trade Rollback & Undo):</b>"
        "<br/>&nbsp;&nbsp;• Implemented using head-insertion linked nodes (<code>push</code> and <code>pop</code> in <b>O(1)</b>)."
        "<br/>&nbsp;&nbsp;• Operates on Last-In, First-Out (LIFO) principle. Clicking 'Undo' pops the topmost trade off the stack and reverses balance/shares.",

        "<b>4. Stack-Based Financial Expression Evaluator:</b>"
        "<br/>&nbsp;&nbsp;• Implements Dijkstra's dual-stack <b>Shunting-Yard algorithm</b> (Operator Stack & Value Stack)."
        "<br/>&nbsp;&nbsp;• Evaluates valuation formulas like <code>(AAPL + MSFT) / 2</code> safely without insecure Python <code>eval()</code> in <b>O(L)</b> time."
    ]
    for p in p1_pts:
        story.append(Paragraph(f"• {p}", bullet))

    # Phase 2
    story.append(Spacer(1, 4))
    story.append(Paragraph("Phase 2: Hierarchical and Graph Structures", sub_heading))
    p2_pts = [
        "<b>1. Binary Tree vs. Binary Search Tree (BST):</b>"
        "<br/>&nbsp;&nbsp;• <b>Plain Binary Tree:</b> Stores stock records hierarchically in simple level-order."
        "<br/>&nbsp;&nbsp;• <b>Binary Search Tree (BST):</b> Enforces the binary search invariant: <code>LeftSubtree &lt; Root &lt; RightSubtree</code>."
        "<br/>&nbsp;&nbsp;• Enables logarithmic stock lookup in average <b>O(log n)</b> time.",

        "<b>2. Three Tree Traversals:</b>"
        "<br/>&nbsp;&nbsp;• <b>In-Order (Left &rarr; Root &rarr; Right):</b> Systematically produces stock tickers in <b>strictly sorted A-to-Z alphabetical order</b>."
        "<br/>&nbsp;&nbsp;• <b>Pre-Order (Root &rarr; Left &rarr; Right):</b> Visits Root first; used for serializing and creating backup snapshots of the tree."
        "<br/>&nbsp;&nbsp;• <b>Post-Order (Left &rarr; Right &rarr; Root):</b> Visits children first; used for bottom-up portfolio valuation and memory cleanup.",

        "<b>3. Sector Correlation Graph (Adjacency List with BFS & DFS):</b>"
        "<br/>&nbsp;&nbsp;• Vertices (V) represent market sectors (Tech, Finance, Energy, Auto); Edges (E) represent trading links."
        "<br/>&nbsp;&nbsp;• Stored as an <b>Adjacency List</b> taking optimal <b>O(V + E)</b> memory (better than O(V²) matrix)."
        "<br/>&nbsp;&nbsp;• <b>BFS (Queue-Driven):</b> Explores level-by-level (water ripple) to simulate systemic market shock radius in <b>O(V + E)</b>."
        "<br/>&nbsp;&nbsp;• <b>DFS (Stack-Driven):</b> Explores deep dependency branches to the end to simulate supply-chain contagion in <b>O(V + E)</b>."
    ]
    for p in p2_pts:
        story.append(Paragraph(f"• {p}", bullet))

    # Phase 3
    story.append(Spacer(1, 4))
    story.append(Paragraph("Phase 3: Searching and Sorting Operations", sub_heading))
    p3_pts = [
        "<b>1. Linear Search vs. Binary Search:</b>"
        "<br/>&nbsp;&nbsp;• <b>Linear Search O(n):</b> Sequentially scans every element from index 0 to N-1. Used for unsorted market watchlists."
        "<br/>&nbsp;&nbsp;• <b>Binary Search O(log n):</b> Cuts the sorted search space in half at each step. Discards 50% of stocks every comparison."
        "<br/>&nbsp;&nbsp;• <i>Proof:</i> On a 10-stock list, searching for 'WIPRO' takes 10 checks in Linear Search, but only <b>3 checks</b> in Binary Search!",

        "<b>2. Three Sorting Techniques & Latency Benchmarks:</b>"
        "<br/>&nbsp;&nbsp;• <b>Insertion Sort O(n²):</b> Card-sorting technique. Adaptive and fast for nearly-sorted lists, but slow on large datasets."
        "<br/>&nbsp;&nbsp;• <b>Merge Sort O(n log n):</b> Divide-and-conquer stable sort with guaranteed O(n log n) in all cases (requires O(n) space)."
        "<br/>&nbsp;&nbsp;• <b>Quick Sort O(n log n):</b> In-place pivot partitioning with high CPU cache locality."
        "<br/>&nbsp;&nbsp;• <i>Live Benchmarks:</i> Tested on 500, 1000, 2000, and 5000 elements, measuring real CPU wall-clock latency in microseconds (µs)."
    ]
    for p in p3_pts:
        story.append(Paragraph(f"• {p}", bullet))

    # Phase 4
    story.append(Spacer(1, 4))
    story.append(Paragraph("Phase 4: Basic Algorithmic Problem Solving (Greedy Technique) & Testing", sub_heading))
    p4_pts = [
        "<b>1. Greedy Peak-Valley Maximum Profit Strategy:</b>"
        "<br/>&nbsp;&nbsp;• <b>Problem:</b> Maximize cumulative stock profit under unlimited allowable transactions on historical prices [P₀, P₁, ..., Pₙ₋₁]."
        "<br/>&nbsp;&nbsp;• <b>The Greedy Choice Property:</b> At every day i, if tomorrow's price is higher than today (P[i+1] &gt; P[i]), buy today and sell tomorrow:"
        "<br/>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<code>Total Profit = &Sigma; max(0, P[i+1] - P[i])</code>"
        "<br/>&nbsp;&nbsp;• <b>Proof of Optimality:</b> For any rising run from valley A to peak C, (P_C - P_A) = (P_B - P_A) + (P_C - P_B). Summing all local upward slopes captures the complete gain without missing any profit."
        "<br/>&nbsp;&nbsp;• <b>Complexity:</b> Runs in a single pass: <b>O(n) time</b> and <b>O(1) auxiliary space</b>, avoiding O(n·k) Dynamic Programming tables.",

        "<b>2. Automated 4-Phase System Verification Suite:</b>"
        "<br/>&nbsp;&nbsp;• One-click automated test harness testing all 4 syllabus phases in RAM, returning <b>4 / 4 ALL PASSED</b>."
    ]
    for p in p4_pts:
        story.append(Paragraph(f"• {p}", bullet))

    # =========================================================================
    # 4. SOFTWARE CONFIGURATION
    # =========================================================================
    story.append(Spacer(1, 4))
    story.append(Paragraph("4. Software Configuration", sec_heading))

    conf_table_data = [
        [Paragraph("<b>Layer / Component</b>", table_header), Paragraph("<b>Technology / Tool</b>", table_header), Paragraph("<b>Exam Specification / Purpose</b>", table_header)],
        [Paragraph("Operating System", table_cell_bold), Paragraph("Windows 10 / 11", table_cell), Paragraph("PowerShell and Command Prompt execution environment", table_cell)],
        [Paragraph("Backend Language", table_cell_bold), Paragraph("Python 3.10+ (Tested 3.14)", table_cell), Paragraph("Core algorithmic engine and REST API routing", table_cell)],
        [Paragraph("Web Server", table_cell_bold), Paragraph("Python native http.server", table_cell), Paragraph("Multi-threaded local web server on port 5000", table_cell)],
        [Paragraph("Database Engine", table_cell_bold), Paragraph("MySQL 8.0 Community", table_cell), Paragraph("Relational storage on 127.0.0.1:3306 (marketdsa_db)", table_cell)],
        [Paragraph("Database Driver", table_cell_bold), Paragraph("PyMySQL 1.2.4", table_cell), Paragraph("Connection pooling, parameterized SQL queries", table_cell)],
        [Paragraph("Security / Crypto", table_cell_bold), Paragraph("PBKDF2-HMAC-SHA256", table_cell), Paragraph("Salted password hashing with 100,000 rounds", table_cell)],
        [Paragraph("Frontend UI", table_cell_bold), Paragraph("HTML5, CSS3, Vanilla JS", table_cell), Paragraph("Institutional dark theme, responsive grid, zero heavy frameworks", table_cell)],
        [Paragraph("Visual Rendering", table_cell_bold), Paragraph("HTML5 Canvas & Inline SVG", table_cell), Paragraph("Real-time price charts, BST and Sector Graph renderers", table_cell)]
    ]
    t_conf = Table(conf_table_data, colWidths=[usable_width*0.25, usable_width*0.30, usable_width*0.45])
    t_conf.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), NAVY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(t_conf)

    # =========================================================================
    # 5. ALGORITHM DESIGN AND PROCESS FLOW (EXAM DIAGRAMS)
    # =========================================================================
    story.append(Spacer(1, 6))
    story.append(Paragraph("5. Algorithm Design and Process Flow (Diagrams to Draw in Exam)", sec_heading))
    story.append(Paragraph("<i>Draw these exact simple box diagrams and flowcharts in your exam booklet:</i>", body))

    # Diagram 1: Linked List
    story.append(Paragraph("Diagram 1: Singly Linked List Node Memory Chain (Phase 1)", sub_heading))
    diag1_text = (
        "[HEAD] ---> [ Node: TCS | 10 sh | $3450 | next ] ---> [ Node: INFY | 5 sh | $1480 | next ] ---> NULL\n"
        "             ^                                         ^\n"
        "             |--- Pointers swing on Delete: prev.next = curr.next ---|"
    )
    story.append(draw_box_diagram(diag1_text))

    # Diagram 2: Queue & Stack
    story.append(Spacer(1, 3))
    story.append(Paragraph("Diagram 2: FIFO Queue & LIFO Stack Order Pipeline (Phase 1)", sub_heading))
    diag2_text = (
        "FIFO QUEUE (Order Matching):  [Enqueue: Tail] ---> [Order 3] ---> [Order 2] ---> [Order 1] ---> [Dequeue: Head (Oldest Executes First)]\n\n"
        "LIFO STACK (Trade Rollback):   [Push: New Trade] v   ^ [Pop: Undo Last Trade]\n"
        "                               |  [Trade #3: TOP OF STACK]  |\n"
        "                               |  [Trade #2: Earlier Trade] |\n"
        "                               |  [Trade #1: Initial Base ] |"
    )
    story.append(draw_box_diagram(diag2_text))

    # Diagram 3: BST
    story.append(Spacer(1, 3))
    story.append(Paragraph("Diagram 3: Binary Search Tree (BST) Hierarchy & In-Order Traversal (Phase 2)", sub_heading))
    diag3_text = (
        "                         [ INFY ]                <--- ROOT\n"
        "                        /        \\\n"
        "               [ HDFC ]            [ TCS ]       <--- Left < Root < Right Property\n"
        "              /                         \\\n"
        "         [ AAPL ]                     [ WIPRO ]\n\n"
        "In-Order Traversal (Left -> Root -> Right): AAPL -> HDFC -> INFY -> TCS -> WIPRO  (Strictly Alphabetical A-to-Z!)"
    )
    story.append(draw_box_diagram(diag3_text))

    # Diagram 4: Sector Graph
    story.append(Spacer(1, 3))
    story.append(Paragraph("Diagram 4: Sector Correlation Graph (Adjacency List) with BFS & DFS (Phase 2)", sub_heading))
    diag4_text = (
        "  [ Tech ] <=========> [ Finance ]        ADJACENCY LIST REPRESENTATION:\n"
        "     ^                     ^              Adj[Tech]    = [ Finance, Auto ]\n"
        "     |                     |              Adj[Finance] = [ Tech, Energy ]\n"
        "     v                     v              Adj[Energy]  = [ Finance, Auto ]\n"
        "  [ Auto ] <=========> [ Energy ]         Adj[Auto]    = [ Tech, Energy ]\n\n"
        "BFS (Queue): Tech -> Finance -> Auto -> Energy   (Water ripple level-by-level shock)\n"
        "DFS (Stack): Tech -> Finance -> Energy -> Auto   (Deep supply-chain cascading collapse)"
    )
    story.append(draw_box_diagram(diag4_text))

    # Diagram 5: Greedy Curve
    story.append(Spacer(1, 3))
    story.append(Paragraph("Diagram 5: Greedy Peak-Valley Maximum Profit Strategy (Phase 4)", sub_heading))
    diag5_text = (
        "Price ($)\n"
        "  ^                         Peak 2 (SELL: ▼)\n"
        "  |                            /\\\n"
        "  |          Peak 1 (SELL: ▼) /  \\\n"
        "  |              /\\          /    \\\n"
        "  |             /  \\        /      \\\n"
        "  |            /    \\      /        \\\n"
        "  |           /      \\    /          \\\n"
        "  |          /        \\  /            \\\n"
        "  |         /       Valley 2 (BUY: ▲)\n"
        "  |  Valley 1 (BUY: ▲)\n"
        "  +---------------------------------------------> Time (Days)\n"
        "  RULE: If P[i+1] > P[i], buy at P[i] and sell at P[i+1]. Sum of all positive slopes = Global Max Profit in O(n) time!"
    )
    story.append(draw_box_diagram(diag5_text))

    # =========================================================================
    # 6. CONCLUSION AND FUTURE ENHANCEMENTS
    # =========================================================================
    story.append(Spacer(1, 4))
    story.append(Paragraph("6. Conclusion and Future Enhancements", sec_heading))

    conc_pts = [
        "<b>Academic Conclusions:</b>"
        "<br/>&nbsp;&nbsp;1. Successfully synthesized all 4 syllabus phases (Linear Lists, Queues, Stacks, BSTs, Graphs, Searches, Sorts, and Greedy Algorithms) into a single production-style platform."
        "<br/>&nbsp;&nbsp;2. Proved empirically that abstract Data Structures form the genuine backbone of high-frequency fintech and exchange architectures."
        "<br/>&nbsp;&nbsp;3. Successfully maintained clean Role-Based Access Control: retail customers enjoy a modern Groww-style UI, while administrators access the full algorithmic laboratory."
        "<br/>&nbsp;&nbsp;4. Achieved 100% data durability by linking in-memory RAM pointer data structures with ACID-compliant MySQL 8.0 relational tables.",

        "<b>Future Enhancements:</b>"
        "<br/>&nbsp;&nbsp;1. <b>Self-Balancing Trees (AVL / Red-Black):</b> Implement automatic tree rotations on insertion to strictly prevent skewed degradation (guaranteeing O(log n) worst-case height)."
        "<br/>&nbsp;&nbsp;2. <b>Full-Duplex WebSockets:</b> Upgrade HTTP polling to real-time WebSocket event streams for sub-millisecond stock price push updates."
        "<br/>&nbsp;&nbsp;3. <b>Machine Learning Predictive Models:</b> Integrate LSTM neural networks alongside the Greedy algorithm for predictive technical price forecasting."
        "<br/>&nbsp;&nbsp;4. <b>Priority Queue Matching Engine:</b> Implement Binary Heaps to match market orders based on both Price-Time Priority at high exchange scale."
    ]
    for p in conc_pts:
        story.append(Paragraph(f"• {p}", bullet))

    doc.build(story, canvasmaker=ExamNumberedCanvas)
    print(f"[SUCCESS] Exam Writing Sheet generated at: {pdf_filename}")
    return pdf_filename

if __name__ == "__main__":
    build_exam_pdf()

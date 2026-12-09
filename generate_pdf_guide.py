import os
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically compute and print total page count ('Page X of Y')
    along with running headers and footers.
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
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        # Header on pages after cover
        if self._pageNumber > 1:
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(colors.HexColor("#0F172A"))
            self.drawString(54, 802, "MarketDSA — Easy Student Guide & Viva Cheatsheet")
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#64748B"))
            self.drawRightString(541, 802, "Simple & Clear Project Manual")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.6)
            self.line(54, 795, 541, 795)

        # Footer on all pages
        self.setStrokeColor(colors.HexColor("#E2E8F0"))
        self.setLineWidth(0.6)
        self.line(54, 45, 541, 45)

        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawString(54, 32, "MarketDSA Project Manual • Prepared for Quick Understanding and Exam Viva Success")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(541, 32, page_str)
        self.restoreState()

def build_pdf():
    pdf_filename = r"d:\DS\stock_dsa_project\MarketDSA_Student_Guide_and_Viva_Defense.pdf"
    doc = SimpleDocTemplate(
        pdf_filename,
        pagesize=A4,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    usable_width = 541 - 54  # 487 points

    # Fresh, Friendly Palette
    NAVY = colors.HexColor("#0F172A")
    BLUE = colors.HexColor("#1D4ED8")
    TEAL = colors.HexColor("#0F766E")
    GREEN = colors.HexColor("#15803D")
    TEXT_MAIN = colors.HexColor("#1E293B")
    TEXT_MUTED = colors.HexColor("#475569")
    BG_CARD = colors.HexColor("#F8FAFC")
    BORDER = colors.HexColor("#E2E8F0")

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=NAVY,
        spaceAfter=4
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=11,
        leading=15,
        textColor=BLUE,
        spaceAfter=10
    )

    h1_style = ParagraphStyle(
        'H1',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=16,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=4,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'H2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10.5,
        leading=14,
        textColor=BLUE,
        spaceBefore=8,
        spaceAfter=3,
        keepWithNext=True
    )

    h3_style = ParagraphStyle(
        'H3',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=13,
        textColor=TEAL,
        spaceBefore=5,
        spaceAfter=2,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12.5,
        textColor=TEXT_MAIN,
        spaceAfter=4
    )

    bullet_style = ParagraphStyle(
        'Bullet',
        parent=body_style,
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=3
    )

    tip_style = ParagraphStyle(
        'TipText',
        parent=body_style,
        fontSize=8,
        leading=11.5,
        textColor=colors.HexColor("#0369A1")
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
        leading=10,
        textColor=TEXT_MAIN
    )

    table_cell_bold = ParagraphStyle(
        'TCB',
        parent=table_cell,
        fontName='Helvetica-Bold'
    )

    say_style = ParagraphStyle(
        'SayText',
        parent=body_style,
        fontName='Helvetica-Oblique',
        fontSize=8,
        leading=11.5,
        textColor=colors.HexColor("#065F46")
    )

    def card_box(text, title="Quick Tip"):
        content = [
            Paragraph(f"<b>{title}:</b>", ParagraphStyle('CBT', parent=tip_style, fontName='Helvetica-Bold')),
            Spacer(1, 2),
            Paragraph(text, tip_style)
        ]
        t = Table([[content]], colWidths=[usable_width])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F0F9FF")),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#38BDF8")),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        return t

    story = []

    # =========================================================================
    # HEADER / TITLE
    # =========================================================================
    story.append(Paragraph("MarketDSA: Simple Student Guide & Viva Cheatsheet", title_style))
    story.append(Paragraph("A Clear, Step-by-Step Guide to Understand, Run, and Explain Your DSA Project Easily", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=BLUE, spaceBefore=0, spaceAfter=8))

    # Fast summary table
    summary_data = [
        [
            Paragraph("<b>What is this project?</b> A stock trading app (like Groww) powered by DSA in Python & MySQL.", body_style),
            Paragraph("<b>Default Admin:</b> <code>admin</code> / password: <code>admin123</code>", body_style)
        ],
        [
            Paragraph("<b>How to start?</b> Run <code>.\\run.bat</code> in terminal & browser opens automatically.", body_style),
            Paragraph("<b>Test Status:</b> 4 / 4 Syllabus Phases Verified & Passed.", body_style)
        ]
    ]
    t_sum = Table(summary_data, colWidths=[usable_width*0.58, usable_width*0.42])
    t_sum.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), BG_CARD),
        ('BOX', (0,0), (-1,-1), 1, BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 7),
        ('RIGHTPADDING', (0,0), (-1,-1), 7),
    ]))
    story.append(t_sum)
    story.append(Spacer(1, 8))

    # =========================================================================
    # SECTION 1: THE BIG PICTURE IN SIMPLE WORDS
    # =========================================================================
    story.append(Paragraph("1. The Big Picture (Understand Your Project in 2 Minutes)", h1_style))
    story.append(Paragraph(
        "Think of this project as having two distinct parts:",
        body_style
    ))
    story.append(Paragraph(
        "• <b>Part 1: The Customer Side (Groww-style trading app):</b> "
        "A regular customer logs in with virtual cash ($100,000). They can search for real stocks (TCS, Infosys, Reliance, Apple), "
        "view live prices, click 'Buy' or 'Sell', see their portfolio profit/loss, and look at clean price charts. "
        "<i>Customers see zero technical jargon—just a smooth, modern trading experience.</i>",
        bullet_style
    ))
    story.append(Paragraph(
        "• <b>Part 2: The Admin Side (The DSA Secret Laboratory):</b> "
        "When you log in as <code>admin</code>, you get access to all the Data Structures & Algorithms from your syllabus. "
        "You can see how stocks are stored in <b>Linked Lists</b>, how trades wait in a <b>FIFO Queue</b>, how mistakes are undone with a <b>LIFO Stack</b>, "
        "how stocks are organized in a <b>Binary Search Tree (BST)</b>, and how markets interact via a <b>Graph (BFS/DFS)</b>.",
        bullet_style
    ))
    story.append(Paragraph(
        "• <b>Part 3: The MySQL Database (Permanent Storage):</b> "
        "Every user account, stock price, and trade is permanently saved in MySQL (<code>marketdsa_db</code>). "
        "Even if your computer turns off, all data is safely preserved.",
        bullet_style
    ))
    story.append(Spacer(1, 6))

    # =========================================================================
    # SECTION 2: HOW TO RUN & PERFORM THE PROJECT
    # =========================================================================
    story.append(Paragraph("2. How to Start the Project (The 1-Step Launch)", h1_style))
    story.append(Paragraph(
        "1. Open your terminal (PowerShell or Command Prompt) in the folder <code>d:\\DS\\stock_dsa_project</code>.<br/>"
        "2. Type this single command and press Enter:",
        body_style
    ))

    cmd_box = [[Paragraph("<font face='Courier' color='#FFFFFF'><b>.\\run.bat</b></font>", body_style)]]
    t_cmd = Table(cmd_box, colWidths=[usable_width])
    t_cmd.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), NAVY),
        ('BOX', (0,0), (-1,-1), 1, NAVY),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(t_cmd)
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "<b>That's it!</b> The script automatically connects to MySQL, starts the Python server, and opens your browser at the Login screen.",
        body_style
    ))
    story.append(Spacer(1, 6))

    # =========================================================================
    # SECTION 3: THE 4 SYLLABUS PHASES IN PLAIN ENGLISH
    # =========================================================================
    story.append(Paragraph("3. The 4 Syllabus Phases Explained in Simple English", h1_style))
    story.append(Paragraph(
        "Here is what each phase in your handwritten syllabus means in simple, plain language:",
        body_style
    ))

    # Phase 1
    story.append(Paragraph("Phase 1: Linear Data Structures (Lists, Queues, Stacks)", h2_style))
    p1_simple = [
        "<b>1. Singly Linked List (Train Analogy):</b> Think of a linked list like a train. Each carriage (Node) carries stock information "
        "(Symbol, Shares, Price) and is hooked to the next carriage using a pointer (<code>next</code>).<br/>"
        "• <b>Create:</b> Hook a new carriage to the train.<br/>"
        "• <b>Read:</b> Walk from the engine (HEAD) to the last carriage (NULL) to view all holdings.<br/>"
        "• <b>Update:</b> Change the number of shares in a carriage.<br/>"
        "• <b>Delete:</b> Unhook a carriage and connect its previous neighbor directly to its next neighbor (<code>prev.next = curr.next</code>).",

        "<b>2. Queue (FIFO - First-In, First-Out):</b> Like people waiting in line at a movie ticket counter. "
        "The first customer in line buys their ticket first. In MarketDSA, stock orders are queued in order: oldest order executes first.",

        "<b>3. Stack (LIFO - Last-In, First-Out):</b> Like a stack of plates in a cafeteria. "
        "You place a clean plate on top, and you take the top plate first. In MarketDSA, this powers the 'Undo' button: "
        "clicking Undo pops your most recent trade and cancels it.",

        "<b>4. Expression Evaluator (Shunting-Yard):</b> Evaluates math expressions like <code>(AAPL + MSFT) / 2</code> using two stacks: "
        "an Operator Stack (for <code>+</code>, <code>-</code>, <code>*</code>, <code>/</code>) and a Value Stack (for numbers)."
    ]
    for p in p1_simple:
        story.append(Paragraph(p, bullet_style))

    # Phase 2
    story.append(Spacer(1, 4))
    story.append(Paragraph("Phase 2: Hierarchical & Graph Structures (Trees & Graphs)", h2_style))
    p2_simple = [
        "<b>1. Binary Tree vs. Binary Search Tree (BST):</b><br/>"
        "• <b>Plain Binary Tree:</b> Just stores stock nodes with up to 2 children each, in simple level order.<br/>"
        "• <b>Binary Search Tree (BST - Smart Tree):</b> Follows one strict rule: <b>Smaller stocks go Left, Bigger stocks go Right</b>. "
        "Because of this rule, searching for a stock is super fast (cut-in-half search, <b>O(log n)</b>).",

        "<b>2. Three Tree Traversals (How to read the tree):</b><br/>"
        "• <b>In-Order (Left &rarr; Node &rarr; Right):</b> Reads the tree from smallest to biggest. Magic result: gives stocks in <b>A-to-Z alphabetical order</b>!<br/>"
        "• <b>Pre-Order (Node &rarr; Left &rarr; Right):</b> Visits parent before children. Used to create a backup copy of the tree.<br/>"
        "• <b>Post-Order (Left &rarr; Right &rarr; Node):</b> Visits children before parent. Used to calculate total portfolio value from the ground up.",

        "<b>3. Sector Graph (BFS vs DFS):</b><br/>"
        "• Represents sectors (Tech, Banking, Energy) connected like a spiderweb.<br/>"
        "• <b>BFS (Breadth-First Search - Water Ripple):</b> Uses a <b>Queue</b>. Explores all direct neighbors first, like ripples when a stone hits water. "
        "Simulates how a shock in Tech immediately touches nearby sectors.<br/>"
        "• <b>DFS (Depth-First Search - Maze Walker):</b> Uses a <b>Stack</b>. Follows one single path all the way down to the end before coming back. "
        "Simulates a deep supply-chain collapse."
    ]
    for p in p2_simple:
        story.append(Paragraph(p, bullet_style))

    # Phase 3
    story.append(Spacer(1, 4))
    story.append(Paragraph("Phase 3: Searching & Sorting Operations", h2_style))
    p3_simple = [
        "<b>1. Linear Search vs. Binary Search:</b><br/>"
        "• <b>Linear Search:</b> Checking every locker one by one from left to right. Slow for big lists (<b>O(n)</b>).<br/>"
        "• <b>Binary Search:</b> Opening the middle locker, seeing if your item is higher or lower, and throwing away half the lockers. "
        "Takes only <b>3 steps</b> to find a stock in 10 stocks, instead of 10 steps (<b>O(log n)</b>).",

        "<b>2. Three Sorting Techniques:</b><br/>"
        "• <b>Insertion Sort (O(n&sup2;)):</b> Like sorting playing cards in your hand one by one. Good for small lists, slow for huge lists.<br/>"
        "• <b>Merge Sort (O(n log n)):</b> Cuts the list into two halves, sorts each half, and neatly merges them back together. Very reliable.<br/>"
        "• <b>Quick Sort (O(n log n)):</b> Picks one element (pivot), puts all smaller items to the left and larger to the right. Fast in practice."
    ]
    for p in p3_simple:
        story.append(Paragraph(p, bullet_style))

    # Phase 4
    story.append(Spacer(1, 4))
    story.append(Paragraph("Phase 4: Greedy Algorithm & Automated Verification", h2_style))
    p4_simple = [
        "<b>1. Greedy Peak-Valley Strategy:</b><br/>"
        "• <b>The Rule:</b> Whenever a stock price is going up tomorrow, buy today and sell tomorrow! Add up all the upward price jumps.<br/>"
        "• <b>Why it's Greedy & Optimal:</b> By greedily taking every single positive price increase (Valley to Peak), "
        "you mathematically achieve the absolute maximum profit without needing complicated code. Runs in <b>O(n) time</b> and <b>O(1) memory</b>.",

        "<b>2. Automated 4-Phase System Self-Test:</b><br/>"
        "Clicking one button executes automated test scripts across all 4 phases and prints <b>4 / 4 ALL PASSED</b>."
    ]
    for p in p4_simple:
        story.append(Paragraph(p, bullet_style))

    story.append(Spacer(1, 6))

    # =========================================================================
    # SECTION 4: STEP-BY-STEP ADMIN OPERATING GUIDE (WHAT TO CLICK & SAY)
    # =========================================================================
    story.append(Paragraph("4. Step-by-Step Administrator Website Guide (What to Click & What to Say)", h1_style))
    story.append(Paragraph(
        "Here is exactly what to click on each tab during your live practical demonstration, and the exact words to say to your teacher:",
        body_style
    ))

    # How to Log In
    story.append(Paragraph("Step 1: Sign in as Administrator", h2_style))
    story.append(Paragraph(
        "• Enter Username: <code>admin</code> and Password: <code>admin123</code>, then click <b>Sign In to Workspace</b>.<br/>"
        "• Notice the top navigation bar unlocks 5 Admin tabs.",
        body_style
    ))
    story.append(Paragraph(
        "<i>What to say:</i> 'Sir/Ma'am, the website has Role-Based Access Control. Customers see a clean retail trading app, "
        "while the Administrator has full access to the database and the Data Structures laboratory.'",
        say_style
    ))

    # Tab 1: Admin & Users DB
    story.append(Spacer(1, 4))
    story.append(Paragraph("Step 2: Admin Tab 1 — Admin & Users DB", h2_style))
    story.append(Paragraph(
        "• <b>Create User:</b> Fill in Username, Password, Cash ($100,000) and click <b>Add User</b>.<br/>"
        "• <b>Manage User:</b> Show the table where you can click <i>Make Admin</i>, <i>Disable</i>, <i>Edit Cash</i>, or <i>Delete</i>.<br/>"
        "• <b>Add Stock:</b> Enter Symbol (e.g. <code>META</code>), Name, Sector, Price and click <b>Save Stock</b>. This auto-updates the BST and Graph!<br/>"
        "• <b>Audit Logs:</b> Show the bottom table recording every trade and admin action with timestamps.",
        body_style
    ))
    story.append(Paragraph(
        "<i>What to say:</i> 'All accounts, stocks, and audit logs are stored permanently in MySQL 8.0 with encrypted passwords.'",
        say_style
    ))

    # Tab 2: Phase 1 Linear DSA
    story.append(Spacer(1, 4))
    story.append(Paragraph("Step 3: Admin Tab 2 — Phase 1: Linear DSA Lab", h2_style))
    story.append(Paragraph(
        "• <b>Inspect User:</b> In the top-right dropdown, select a user (e.g. <code>Anjelo</code>) and click <b>↻ Reload State</b>.<br/>"
        "• <b>Demonstrate Linked List CRUD:</b><br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;1. <i>Create:</i> Pick a stock, enter 10 shares, click <b>+ Insert Node (Buy)</b>.<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;2. <i>Look at RAM Chain:</i> Point to the visual track: <code>HEAD &rarr; [Node: TCS | 10 sh] &rarr; NULL</code>.<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;3. <i>Update:</i> Change shares in the table and click Update.<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;4. <i>Delete:</i> Click <b>Delete Node</b>. Explain that pointers are unlinked (<code>prev.next = curr.next</code>).<br/>"
        "• <b>Demonstrate FIFO Queue:</b> Click <b>⚡ Dequeue & Execute Front Order</b> to process orders first-come, first-served.<br/>"
        "• <b>Demonstrate LIFO Stack:</b> Click <b>Pop & Rollback Top</b> to undo the last trade action.<br/>"
        "• <b>Demonstrate Formula Evaluator:</b> Enter <code>(AAPL + MSFT) / 2</code> and click <b>Evaluate</b>. Show the operator stack and value stack.",
        body_style
    ))
    story.append(Paragraph(
        "<i>What to say:</i> 'In Phase 1, portfolio holdings are managed in RAM using a custom Singly Linked List with full CRUD operations, "
        "orders are executed via a FIFO Queue, and transactions are rolled back using a LIFO Stack.'",
        say_style
    ))

    # Tab 3: Phase 2 Trees & Graph
    story.append(Spacer(1, 4))
    story.append(Paragraph("Step 4: Admin Tab 3 — Phase 2: Trees & Graph Lab", h2_style))
    story.append(Paragraph(
        "• <b>Toggle Tree:</b> Click <b>Show Plain Binary Tree</b>, then click <b>Show Binary Search Tree (BST)</b> to show the structural difference.<br/>"
        "• <b>Show Traversals:</b> Point to the three rows under the tree:<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;• <b>In-Order:</b> Show that the stocks appear in alphabetical A-to-Z order!<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;• <b>Pre-Order:</b> Shows Root visited first.<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;• <b>Post-Order:</b> Shows Children visited before Root.<br/>"
        "• <b>BST Search:</b> Type <code>NVDA</code> in the box and click <b>Lookup</b>. Show the path and $O(\\log n)$ comparison count.<br/>"
        "• <b>Graph BFS & DFS:</b> Pick a start stock and click <b>BFS</b> (Queue ripple) and <b>DFS</b> (Stack depth contagion).",
        body_style
    ))
    story.append(Paragraph(
        "<i>What to say:</i> 'In Phase 2, the BST allows logarithmic O(log n) stock lookup. In-order traversal naturally yields sorted stocks. "
        "The Adjacency List graph models market sectors, traversed with BFS and DFS.'",
        say_style
    ))

    # Tab 4: Phase 3 Search & Sort
    story.append(Spacer(1, 4))
    story.append(Paragraph("Step 5: Admin Tab 4 — Phase 3: Search & Sort Lab", h2_style))
    story.append(Paragraph(
        "• <b>Compare Searches:</b> Type <code>TSLA</code> and click <b>Compare Searches</b>. Point out that Linear Search checked 10 items, but Binary Search found it in only 3 steps!<br/>"
        "• <b>Run Benchmarks:</b> Click <b>⚡ Run Performance Comparison</b>. Show the live elapsed times:<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;• Merge Sort: $O(n \\log n)$ ultra fast.<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;• Quick Sort: $O(n \\log n)$ ultra fast.<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;• Insertion Sort: $O(n^2)$ slower on larger datasets.<br/>"
        "• <b>Live Sorter:</b> Under <i>Live Market Stock Sorter</i>, select <i>Price</i> and <i>Merge Sort</i>, then click <b>Sort Stocks</b>.",
        body_style
    ))
    story.append(Paragraph(
        "<i>What to say:</i> 'In Phase 3, we prove Binary Search is exponentially faster than Linear Search, and we benchmark Merge, Quick, and Insertion Sort.'",
        say_style
    ))

    # Tab 5: Phase 4 Greedy & Tests
    story.append(Spacer(1, 4))
    story.append(Paragraph("Step 6: Admin Tab 5 — Phase 4: Greedy & Automated Verification", h2_style))
    story.append(Paragraph(
        "• <b>Run Greedy Strategy:</b> Select a stock (e.g. <code>TCS</code>) and click <b>Run Greedy Strategy</b>.<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;• Show the green triangles (Buy at Valleys) and red triangles (Sell at Peaks).<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;• Point to the Max Profit badge: explains the greedy choice property.<br/>"
        "• <b>Run 4-Phase Verification:</b> Scroll down and click <b>✅ Run All 4 Phases Verification</b>.<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;• The system runs tests for Phase 1, Phase 2, Phase 3, and Phase 4 in memory.<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;• All rows show <font color='#0F766E'><b>PASSED</b></font> and the badge turns green: <b>ALL 4 PHASES PASSED</b>.",
        body_style
    ))
    story.append(Paragraph(
        "<i>What to say:</i> 'In Phase 4, the Greedy algorithm captures every upward price movement in O(n) time and O(1) space. "
        "Finally, our automated test suite validates all 4 syllabus phases with 100% pass rate.'",
        say_style
    ))

    story.append(Spacer(1, 8))

    # =========================================================================
    # SECTION 5: EASY VIVA CHEATSHEET
    # =========================================================================
    story.append(Paragraph("5. Viva Examination Cheatsheet (Questions & 1-Line Answers)", h1_style))
    story.append(Paragraph(
        "Memorize these short, direct answers for your viva examination:",
        body_style
    ))

    qa_list = [
        (
            "Q1: Why use a Linked List instead of a standard Python list?",
            "A: Python lists use contiguous arrays that need memory reallocation and element shifting. A Linked List allocates memory dynamically per node and allows O(1) insertion and deletion by updating pointers."
        ),
        (
            "Q2: Why does In-Order traversal of a BST always give sorted stocks?",
            "A: In a BST, all left children are smaller and all right children are larger. Since In-Order visits Left &rarr; Node &rarr; Right, it naturally visits elements from smallest to largest in alphabetical order."
        ),
        (
            "Q3: What is the difference between BFS and DFS in your project?",
            "A: BFS uses a Queue to explore neighbors level-by-level (simulating market ripple shock). DFS uses a Stack/recursion to explore deep dependency paths to the end (simulating supply-chain collapse)."
        ),
        (
            "Q4: Why is Binary Search faster than Linear Search?",
            "A: Linear Search checks every element one by one in O(n) time. Binary Search repeatedly divides the sorted search space in half, finding the stock in O(log n) time (e.g. 3 steps instead of 10)."
        ),
        (
            "Q5: Which sorting algorithm is the fastest and why?",
            "A: Merge Sort and Quick Sort both run in O(n log n) time. Merge Sort is stable and guaranteed O(n log n). Quick Sort is in-place and has great CPU cache locality. Insertion Sort is O(n²) and slower for large data."
        ),
        (
            "Q6: Why use a Greedy Algorithm for stock profit in Phase 4?",
            "A: For unlimited transactions, every local upward price jump contributes to the global maximum profit. Summing all positive jumps gives the optimal profit in just O(n) time and O(1) space without needing heavy Dynamic Programming."
        ),
        (
            "Q7: Where is user and trade data saved permanently?",
            "A: Everything is saved in MySQL 8.0 (marketdsa_db) across 5 tables: users, stocks, portfolios, orders, and audit_logs, ensuring zero data loss on restart."
        )
    ]

    for q, a in qa_list:
        story.append(Paragraph(f"<b>{q}</b>", ParagraphStyle('VQ', parent=body_style, fontName='Helvetica-Bold', textColor=NAVY)))
        story.append(Paragraph(f"<b>Answer:</b> {a}", ParagraphStyle('VA', parent=body_style, textColor=TEXT_MAIN, spaceAfter=4)))

    story.append(Spacer(1, 10))

    # =========================================================================
    # SECTION 6: QUICK COMPLEXITY SUMMARY TABLE
    # =========================================================================
    story.append(Paragraph("6. Quick Big-O Complexity Reference Table", h1_style))
    quick_table = [
        [
            Paragraph("<b>Component</b>", table_header),
            Paragraph("<b>Data Structure</b>", table_header),
            Paragraph("<b>Average Time</b>", table_header),
            Paragraph("<b>Space</b>", table_header),
            Paragraph("<b>Purpose in MarketDSA</b>", table_header)
        ],
        [
            Paragraph("Portfolio Holdings", table_cell_bold),
            Paragraph("Singly Linked List", table_cell),
            Paragraph("O(n) search / O(1) ins", table_cell),
            Paragraph("O(n)", table_cell),
            Paragraph("Dynamic RAM node chain CRUD", table_cell)
        ],
        [
            Paragraph("Order Execution", table_cell_bold),
            Paragraph("FIFO Queue", table_cell),
            Paragraph("O(1) enqueue / dequeue", table_cell),
            Paragraph("O(n)", table_cell),
            Paragraph("Oldest order executes first", table_cell)
        ],
        [
            Paragraph("Trade Rollback", table_cell_bold),
            Paragraph("LIFO Stack", table_cell),
            Paragraph("O(1) push / pop", table_cell),
            Paragraph("O(n)", table_cell),
            Paragraph("Undo last transaction", table_cell)
        ],
        [
            Paragraph("Formula Evaluator", table_cell_bold),
            Paragraph("Dual Stack", table_cell),
            Paragraph("O(Length)", table_cell),
            Paragraph("O(Length)", table_cell),
            Paragraph("Evaluate (AAPL + MSFT) / 2", table_cell)
        ],
        [
            Paragraph("Stock Directory", table_cell_bold),
            Paragraph("Binary Search Tree", table_cell),
            Paragraph("O(log n)", table_cell),
            Paragraph("O(n)", table_cell),
            Paragraph("Fast logarithmic symbol search", table_cell)
        ],
        [
            Paragraph("Sector Network", table_cell_bold),
            Paragraph("Adjacency List Graph", table_cell),
            Paragraph("O(V + E)", table_cell),
            Paragraph("O(V + E)", table_cell),
            Paragraph("BFS (ripple) & DFS (contagion)", table_cell)
        ],
        [
            Paragraph("Search Comparison", table_cell_bold),
            Paragraph("Linear vs Binary", table_cell),
            Paragraph("O(n) vs O(log n)", table_cell),
            Paragraph("O(1)", table_cell),
            Paragraph("10 steps vs 3 steps demo", table_cell)
        ],
        [
            Paragraph("Sorting Benchmarks", table_cell_bold),
            Paragraph("Merge / Quick / Insert", table_cell),
            Paragraph("O(n log n) vs O(n²)", table_cell),
            Paragraph("O(n) / O(1)", table_cell),
            Paragraph("Latency comparison in ms", table_cell)
        ],
        [
            Paragraph("Greedy Trading", table_cell_bold),
            Paragraph("Peak-Valley Strategy", table_cell),
            Paragraph("O(n)", table_cell),
            Paragraph("O(1)", table_cell),
            Paragraph("Max profit with buy/sell markers", table_cell)
        ]
    ]

    t_quick = Table(quick_table, colWidths=[usable_width*0.22, usable_width*0.23, usable_width*0.20, usable_width*0.12, usable_width*0.23])
    t_quick.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), NAVY),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_CARD])
    ]))
    story.append(t_quick)
    story.append(Spacer(1, 10))

    story.append(Paragraph(
        "<b>You are fully prepared! Follow these steps and you will score top marks in your project evaluation.</b>",
        ParagraphStyle('EndNote', parent=body_style, fontName='Helvetica-Bold', alignment=1, textColor=BLUE)
    ))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"[SUCCESS] Simple PDF generated at: {pdf_filename}")
    return pdf_filename

if __name__ == "__main__":
    build_pdf()

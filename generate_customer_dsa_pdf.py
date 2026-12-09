import os
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

class CustomerNumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas for page numbering ('Page X of Y') and clean headers.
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
            self.draw_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_decorations(self, page_count):
        self.saveState()
        if self._pageNumber > 1:
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(colors.HexColor("#0F172A"))
            self.drawString(54, 802, "MarketDSA — Customer Journey to DSA Mapping Guide")
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#64748B"))
            self.drawRightString(541, 802, "Phases 1 to 4 via User Actions")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.6)
            self.line(54, 795, 541, 795)

        # Running Footer on all pages
        self.setStrokeColor(colors.HexColor("#E2E8F0"))
        self.setLineWidth(0.6)
        self.line(54, 45, 541, 45)

        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#0D9488"))
        self.drawString(54, 32, "EXAM VIVA DEFENSE GUIDE • EXPLAINING DSA THROUGH RETAIL TRADING ACTIONS")
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(541, 32, page_str)
        self.restoreState()

def build_pdf():
    pdf_filename = r"d:\DS\stock_dsa_project\MarketDSA_Customer_Perspective_DSA_Guide.pdf"
    doc = SimpleDocTemplate(
        pdf_filename,
        pagesize=A4,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    usable_width = 541 - 54  # 487 points

    # Palette
    NAVY = colors.HexColor("#0F172A")
    BLUE = colors.HexColor("#1D4ED8")
    TEAL = colors.HexColor("#0F766E")
    GREEN = colors.HexColor("#16A34A")
    TEXT_MAIN = colors.HexColor("#1E293B")
    TEXT_MUTED = colors.HexColor("#475569")
    BG_CARD = colors.HexColor("#F8FAFC")
    BG_BOX = colors.HexColor("#F0FDF4")
    BORDER = colors.HexColor("#CBD5E1")

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=NAVY,
        alignment=1,
        spaceAfter=3
    )

    subtitle_style = ParagraphStyle(
        'DocSub',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=BLUE,
        alignment=1,
        spaceAfter=8
    )

    h1_style = ParagraphStyle(
        'Heading1',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=15,
        textColor=NAVY,
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'Heading2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=BLUE,
        spaceBefore=7,
        spaceAfter=2,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=TEXT_MAIN,
        spaceAfter=3
    )

    bullet_style = ParagraphStyle(
        'Bullet',
        parent=body_style,
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=2.5
    )

    quote_style = ParagraphStyle(
        'SayQuote',
        parent=body_style,
        fontName='Helvetica-Oblique',
        fontSize=8,
        leading=11.5,
        textColor=colors.HexColor("#065F46")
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

    def speech_card(text):
        p = Paragraph(f"<b>What to say to your Examiner:</b><br/>{text}", quote_style)
        t = Table([[p]], colWidths=[usable_width])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), BG_BOX),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#86EFAC")),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        return t

    story = []

    # =========================================================================
    # TITLE BANNER
    # =========================================================================
    story.append(Paragraph("MarketDSA: Explaining Phases 1–4 Through the Customer Journey", title_style))
    story.append(Paragraph("How Every User Click on the Groww-Style UI Triggers Data Structures & Algorithms Under the Hood", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=BLUE, spaceBefore=0, spaceAfter=8))

    # Intro metadata box
    meta = [
        [
            Paragraph("<b>Core Question:</b> Can we explain DSA Phases 1–4 through the User (Customer) part?", body_style),
            Paragraph("<b>Answer:</b> YES! This is the most impressive, high-scoring exam defense strategy.", body_style)
        ]
    ]
    t_meta = Table(meta, colWidths=[usable_width*0.55, usable_width*0.45])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), BG_CARD),
        ('BOX', (0,0), (-1,-1), 1, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 6))

    # =========================================================================
    # SECTION 1: WHY THIS PRESENTATION STYLE WINS TOP MARKS
    # =========================================================================
    story.append(Paragraph("1. Why Explaining Through the Customer Journey Wins Top Marks", h1_style))
    story.append(Paragraph(
        "Most students only show isolated textbook scripts. By walking your examiner through the <b>customer's daily trading journey</b> "
        "and revealing the exact Data Structure executed by each button click, you demonstrate true software engineering:",
        body_style
    ))
    story.append(Paragraph("• <b>Authentic User Experience:</b> Retail customers see zero academic jargon—they experience a clean, modern trading app like Groww with a $100,000 wallet.", bullet_style))
    story.append(Paragraph("• <b>The Hidden Algorithmic Engine:</b> Underneath the smooth UI, every single search, sort, order, portfolio calculation, and chart marker directly runs Phase 1, Phase 2, Phase 3, or Phase 4.", bullet_style))
    story.append(Paragraph("• <b>End-to-End Proof:</b> It proves that Data Structures are not just academic theory—they are the living engine of real-world financial platforms.", bullet_style))
    story.append(Spacer(1, 4))

    # =========================================================================
    # SECTION 2: THE 6 CUSTOMER ACTIONS MAPPED TO PHASES 1 TO 4
    # =========================================================================
    story.append(Paragraph("2. The 6 Customer Actions & Their Direct DSA Phase Mapping", h1_style))

    # Action 1: Search -> Phase 3
    story.append(Paragraph("Customer Action 1: Searching for a Stock (e.g. 'TCS') in Watchlist", h2_style))
    story.append(Paragraph("• <b>What the Customer Does:</b> Goes to the search bar and types <code>TCS</code>.", bullet_style))
    story.append(Paragraph("• <b>The DSA Running Behind the Scenes (Phase 3 — Binary Search):</b> The stock catalog is alphabetically sorted. Instead of checking every stock one-by-one from index 0 ($O(n)$ Linear Search), the backend executes <b>Binary Search ($O(\\log n)$)</b>. It inspects the midpoint, discards 50% of the remaining catalog, and locates 'TCS' in <b>only 3 comparisons</b> instead of 10!", bullet_style))
    story.append(speech_card('"Sir, when the customer types in the search bar, the app does not do a slow linear scan. It executes Binary Search in O(log n) time on the sorted stock directory, finding the stock in just 3 checks."'))

    # Action 2: Sort -> Phase 3
    story.append(Spacer(1, 4))
    story.append(Paragraph("Customer Action 2: Sorting the Stocks Table by 'Price' or 'Top Movers'", h2_style))
    story.append(Paragraph("• <b>What the Customer Does:</b> Selects 'Price (High to Low)' or 'Top Movers' from the sort dropdown.", bullet_style))
    story.append(Paragraph("• <b>The DSA Running Behind the Scenes (Phase 3 — Merge Sort & Quick Sort):</b> The system invokes <b>Merge Sort ($O(n \\log n)$)</b> or <b>Quick Sort ($O(n \\log n)$)</b> to partition and rearrange the live stock array. If the user slightly updates an already nearly-sorted list, <b>Insertion Sort ($O(n)$ adaptive)</b> completes the sort with minimal shifts.", bullet_style))
    story.append(speech_card('"When the customer sorts stocks by price, the UI invokes our Merge Sort and Quick Sort algorithms under the hood to reorganize the market cards in guaranteed O(n log n) time."'))

    # Action 3: Buy -> Phase 1
    story.append(Spacer(1, 4))
    story.append(Paragraph("Customer Action 3: Clicking 'Buy Stock' (e.g. 10 shares of INFY)", h2_style))
    story.append(Paragraph("• <b>What the Customer Does:</b> Clicks '+ Buy', enters 10 shares, and clicks 'Confirm Trade'.", bullet_style))
    story.append(Paragraph("• <b>The DSA Running Behind the Scenes (Phase 1 — FIFO Queue & Linked List CRUD):</b>"
        "<br/>&nbsp;&nbsp;1. <b>FIFO Queue ($O(1)$):</b> Stock exchanges must match trades chronologically. The customer order enters the <code>tail</code> of the user's <b>FIFO Order Queue</b>. When the exchange ticks, it is dequeued from the <code>head</code> in strict first-come, first-served order."
        "<br/>&nbsp;&nbsp;2. <b>Singly Linked List CREATE ($O(1)$):</b> Once matched, if this is a new stock, a new node <code>[INFY | 10 sh | $1480 | next]</code> is dynamically allocated and inserted at the <code>HEAD</code> of the user's portfolio Singly Linked List in $O(1)$ time."
        "<br/>&nbsp;&nbsp;3. <b>Singly Linked List UPDATE:</b> If the user already owns INFY, the list traverses to that node and updates the share count.", bullet_style))
    story.append(speech_card('"Every buy order first enters our FIFO Queue for fair chronological execution, and upon execution, it dynamically inserts a new node at the head of the user\'s Singly Linked List in O(1) time."'))

    # Action 4: Portfolio Holdings -> Phase 1
    story.append(Spacer(1, 4))
    story.append(Paragraph("Customer Action 4: Viewing 'Holdings & Orders' Portfolio & P&L", h2_style))
    story.append(Paragraph("• <b>What the Customer Does:</b> Opens their portfolio tab to view their owned shares, total invested cash, and live P&L.", bullet_style))
    story.append(Paragraph("• <b>The DSA Running Behind the Scenes (Phase 1 — Linked List READ & LIFO Stack):</b>"
        "<br/>&nbsp;&nbsp;1. <b>Linked List READ ($O(n)$):</b> To calculate total portfolio valuation, the backend starts at <code>HEAD</code> and traverses pointer-by-pointer to <code>NULL</code>: Total Value = &Sigma; (shares &times; live price)."
        "<br/>&nbsp;&nbsp;2. <b>LIFO Undo Stack ($O(1)$):</b> Every executed trade is pushed to the top of a <b>LIFO Stack</b>. If the customer accidentally placed a trade, clicking 'Undo' pops the topmost record off the stack, restoring wallet cash and deducting shares in $O(1)$ time.", bullet_style))
    story.append(speech_card('"Displaying portfolio holdings is a Singly Linked List pointer traversal from HEAD to NULL. And the Undo button is powered by popping the top record off our LIFO Stack."'))

    # Action 5: Chart & Insights -> Phase 4 & Phase 2
    story.append(Spacer(1, 4))
    story.append(Paragraph("Customer Action 5: Viewing 'Charts & Insights' Opportunity Signals", h2_style))
    story.append(Paragraph("• <b>What the Customer Does:</b> Selects a stock (e.g. 'RELIANCE') to inspect its price action chart.", bullet_style))
    story.append(Paragraph("• <b>The DSA Running Behind the Scenes (Phase 4 — Greedy Algorithm & Phase 2 — BST):</b>"
        "<br/>&nbsp;&nbsp;1. <b>Phase 2 (BST Lookup):</b> The stock's profile and price history are retrieved from the catalog using the <b>Binary Search Tree ($O(\\log n)$)</b> by branching left or right from the root."
        "<br/>&nbsp;&nbsp;2. <b>Phase 4 (Greedy Peak-Valley Strategy):</b> On the canvas chart, the customer sees smart green <b>▲ BUY</b> markers at local valleys and red <b>▼ SELL</b> markers at local peaks. These signals are calculated by running the <b>Greedy Algorithm</b> across historical prices in a single $O(n)$ pass (&Sigma; max(0, P[i+1] - P[i])), capturing maximum cumulative swing profit in $O(1)$ space!", bullet_style))
    story.append(speech_card('"On the Chart screen, the customer sees smart Buy and Sell signals. That is powered directly by our Phase 4 Greedy Peak-Valley algorithm running in O(n) time, and the stock is retrieved using our Phase 2 BST."'))

    # Action 6: Sector Filtering -> Phase 2
    story.append(Spacer(1, 4))
    story.append(Paragraph("Customer Action 6: Filtering by Sectors (Tech, Finance, Energy)", h2_style))
    story.append(Paragraph("• <b>What the Customer Does:</b> Filters stocks by 'Tech' or 'Finance' to inspect industry relationships.", bullet_style))
    story.append(Paragraph("• <b>The DSA Running Behind the Scenes (Phase 2 — Sector Graph with BFS & DFS):</b> Market sectors are modeled as an <b>Adjacency List Graph</b> G = (V, E). If Tech experiences high volatility, the app models how the shock ripples out to Finance using <b>Breadth-First Search (BFS)</b> through adjacent sector edges, or traces deep supply-chain contagion to Auto using <b>Depth-First Search (DFS)</b>.", bullet_style))
    story.append(speech_card('"Market sectors are modeled as an Adjacency List Graph. We use BFS (Queue) to simulate the level-by-level ripple effect when a market shock hits one sector."'))

    # =========================================================================
    # SECTION 3: MASTER SUMMARY TABLE
    # =========================================================================
    story.append(Spacer(1, 6))
    story.append(Paragraph("3. Master Summary Table: Customer Action to DSA Mapping", h1_style))

    table_data = [
        [Paragraph("<b>Customer Action on UI</b>", table_header), Paragraph("<b>What the Customer Sees</b>", table_header), Paragraph("<b>Underlying DSA Phase & Structure</b>", table_header), Paragraph("<b>Complexity</b>", table_header)],
        [Paragraph("Search stock (e.g. 'TCS')", table_cell_bold), Paragraph("Instant filtered stock card", table_cell), Paragraph("<b>Phase 3:</b> Binary Search on sorted catalog", table_cell), Paragraph("O(log n)", table_cell)],
        [Paragraph("Sort table by Price / Movers", table_cell_bold), Paragraph("Reordered stock cards", table_cell), Paragraph("<b>Phase 3:</b> Merge Sort & Quick Sort", table_cell), Paragraph("O(n log n)", table_cell)],
        [Paragraph("Click 'Buy 10 Shares'", table_cell_bold), Paragraph("Order queued & executed", table_cell), Paragraph("<b>Phase 1:</b> FIFO Queue & Linked List CREATE", table_cell), Paragraph("O(1)", table_cell)],
        [Paragraph("View Holdings & Total P&L", table_cell_bold), Paragraph("Table of shares & total wealth", table_cell), Paragraph("<b>Phase 1:</b> Singly Linked List Traversal", table_cell), Paragraph("O(n)", table_cell)],
        [Paragraph("Click 'Undo Last Action'", table_cell_bold), Paragraph("Trade cancelled, cash restored", table_cell), Paragraph("<b>Phase 1:</b> LIFO Stack (Pop top action)", table_cell), Paragraph("O(1)", table_cell)],
        [Paragraph("Select Stock from Directory", table_cell_bold), Paragraph("Company metrics loaded", table_cell), Paragraph("<b>Phase 2:</b> Binary Search Tree (BST) Lookup", table_cell), Paragraph("O(log n)", table_cell)],
        [Paragraph("Filter by Market Sectors", table_cell_bold), Paragraph("Related industry stocks", table_cell), Paragraph("<b>Phase 2:</b> Adjacency List Graph (BFS/DFS)", table_cell), Paragraph("O(V + E)", table_cell)],
        [Paragraph("View Chart Buy/Sell Signals", table_cell_bold), Paragraph("Green ▲ Buy & Red ▼ Sell flags", table_cell), Paragraph("<b>Phase 4:</b> Greedy Peak-Valley Strategy", table_cell), Paragraph("O(n) time, O(1) space", table_cell)]
    ]

    t_map = Table(table_data, colWidths=[usable_width*0.25, usable_width*0.25, usable_width*0.35, usable_width*0.15])
    t_map.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), NAVY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 3.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3.5),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_CARD])
    ]))
    story.append(t_map)

    # =========================================================================
    # SECTION 4: THE 2-MINUTE VIVA SPEECH SCRIPT
    # =========================================================================
    story.append(Spacer(1, 6))
    story.append(Paragraph("4. The 2-Minute Viva Speech (Verbatim Script)", h1_style))
    story.append(Paragraph(
        "If your examiner asks: <i>'How does your user interface connect to Data Structures and Algorithms?'</i>, recite this exact script:",
        body_style
    ))
    speech_text = (
        '"Respected Examiner, MarketDSA is engineered with two distinct layers:<br/>'
        'On the outside, the customer gets a clean, modern retail trading experience like Groww with zero textbook jargon.<br/>'
        'But on the inside, <b>every single customer interaction directly executes one of our 4 syllabus phases</b>:<br/>'
        '&nbsp;&nbsp;1. When the user buys a stock, it queues into our <b>Phase 1 FIFO Queue</b> and inserts a node into our <b>Singly Linked List</b> in O(1) time.<br/>'
        '&nbsp;&nbsp;2. When the user views their portfolio, it traverses the <b>Linked List</b>, and the Undo button pops our <b>Phase 1 LIFO Stack</b>.<br/>'
        '&nbsp;&nbsp;3. When the user opens a stock profile, it searches our <b>Phase 2 Binary Search Tree</b> in O(log n) time, and sector relationships are modeled via our <b>Adjacency List Graph</b>.<br/>'
        '&nbsp;&nbsp;4. When the user searches or sorts stocks, our <b>Phase 3 Binary Search and Merge Sort</b> run under the hood.<br/>'
        '&nbsp;&nbsp;5. When the user views the price chart, our <b>Phase 4 Greedy Peak-Valley Algorithm</b> scans the price wave in O(n) time and O(1) space to flag optimal Buy and Sell signals.<br/>'
        'And finally, every executed trade is committed to <b>MySQL 8.0</b> so no user data is ever lost."'
    )
    story.append(speech_card(speech_text))

    doc.build(story, canvasmaker=CustomerNumberedCanvas)
    print(f"[SUCCESS] Customer Perspective PDF generated at: {pdf_filename}")
    return pdf_filename

if __name__ == "__main__":
    build_pdf()

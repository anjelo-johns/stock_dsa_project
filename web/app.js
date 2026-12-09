/**
 * MarketDSA - Role-Based Stock Market & Quantitative Platform Frontend
 * - Mandatory Login / Registration Gate
 * - Customer Portal ('user'): Market Watch, My Portfolio & Orders, Stock Analysis
 * - Admin Console ('admin'): User & Stock Database Maintenance, Audit Logs & Full DSA Lab
 */

let currentUser = null;
let authMode = "login";
let marketStocks = [];
let allAdminUsers = [];
let pollTimer = null;
let currentCustSymbol = "AAPL";
let currentAdminGreedySymbol = "AAPL";
let selectedDsaUserId = null;
let treeViewMode = "bst"; // "bst" or "bt"
let cachedTreeData = null;

// ============================================================================
// SAFE API HELPER (handles 401 session expiry cleanly)
// ============================================================================
async function apiFetch(url, options = {}) {
  const res = await fetch(url, options);
  if (res.status === 401 && !url.startsWith("/api/auth/")) {
    showLoginGate();
    throw new Error("Session expired. Please sign in again.");
  }
  const ct = (res.headers.get("content-type") || "").toLowerCase();
  if (!ct.includes("application/json")) {
    throw new Error(
      "Backend returned HTML instead of JSON (HTTP " +
        res.status +
        "). Make sure you closed any old server window and launched the updated app via .\\run.bat."
    );
  }
  return res.json();
}

function fmtMoney(n) {
  const num = Number(n || 0);
  return num.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

const VALIDATORS = {
  username: (u) => {
    const s = (u || "").trim();
    if (!/^[A-Za-z0-9_.-]{3,32}$/.test(s)) {
      return "Username must be 3–32 characters (letters, numbers, _, ., - only; no spaces).";
    }
    return null;
  },
  password: (pw) => {
    if (!pw || pw.length < 6 || pw.length > 64) {
      return "Password must be between 6 and 64 characters.";
    }
    if (!/[A-Za-z]/.test(pw) || !/[0-9]/.test(pw)) {
      return "Password must include at least one letter and one number.";
    }
    return null;
  },
  fullName: (fn, required = false) => {
    const s = (fn || "").trim();
    if (!s) return required ? "Full name is required." : null;
    if (!/^[A-Za-z0-9 .,'-]{2,80}$/.test(s)) {
      return "Full name must be 2–80 valid characters.";
    }
    return null;
  },
  email: (em, required = false) => {
    const s = (em || "").trim();
    if (!s) return required ? "Email address is required." : null;
    if (s.length > 160 || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(s)) {
      return "Please enter a valid email address (e.g. name@example.com).";
    }
    return null;
  },
  qty: (raw) => {
    const s = String(raw ?? "").trim();
    if (!/^\d+$/.test(s)) return "Quantity must be a positive whole number.";
    const n = parseInt(s, 10);
    if (n < 1 || n > 100000) return "Quantity must be between 1 and 100,000 shares.";
    return null;
  },
  symbol: (sym) => {
    const s = (sym || "").trim().toUpperCase();
    if (!/^[A-Z0-9.-]{1,10}$/.test(s)) {
      return "Ticker symbol must be 1–10 letters/numbers (e.g. AAPL, META).";
    }
    return null;
  },
  price: (raw) => {
    const p = Number(raw);
    if (!Number.isFinite(p) || p < 0.01 || p > 1000000) {
      return "Stock price must be between $0.01 and $1,000,000.00.";
    }
    return null;
  },
  balance: (raw) => {
    const b = Number(raw);
    if (!Number.isFinite(b) || b < 0 || b > 100000000) {
      return "Cash balance must be between $0.00 and $100,000,000.00.";
    }
    return null;
  },
};

function showPill(elId, text, isSuccess = true) {
  const el = document.getElementById(elId);
  if (!el) return;
  el.style.display = "block";
  el.style.background = isSuccess ? "var(--bull-green-bg)" : "var(--bear-red-bg)";
  el.style.color = isSuccess ? "var(--bull-green)" : "var(--bear-red)";
  el.textContent = text;
}

// ============================================================================
// BOOT & AUTHENTICATION GATE
// ============================================================================
document.addEventListener("DOMContentLoaded", () => {
  setupAuthScreen();
  setupNavigationTabs();
  setupQuickTradeModal();
  setupCustomerHandlers();
  setupAdminHandlers();
  checkSession();
});

async function checkSession() {
  try {
    const data = await apiFetch("/api/auth/me");
    const dbEl = document.getElementById("login-db-name");
    if (dbEl && data.database) dbEl.textContent = data.database;
    if (data.authenticated && data.user) {
      enterApp(data.user, data);
    } else {
      showLoginGate();
    }
  } catch (err) {
    showLoginGate();
  }
}

function showLoginGate() {
  currentUser = null;
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
  document.body.classList.remove("role-admin", "role-user");
  document.getElementById("app-shell").classList.add("hidden");
  document.getElementById("auth-screen").classList.remove("hidden");
}

function enterApp(user, meta = {}) {
  currentUser = user;
  const isAdmin = user.role === "admin";

  document.body.classList.remove("role-admin", "role-user");
  document.body.classList.add(isAdmin ? "role-admin" : "role-user");

  document.getElementById("auth-screen").classList.add("hidden");
  document.getElementById("app-shell").classList.remove("hidden");

  // Header Identity & Badges
  document.getElementById("username-label").textContent = user.full_name || user.username;
  document.getElementById("user-avatar-initials").textContent = (user.username || "U").slice(0, 2).toUpperCase();
  document.getElementById("user-role-badge").textContent = isAdmin ? "ADMINISTRATOR" : "CUSTOMER";
  document.getElementById("navbar-subtitle").textContent = isAdmin
    ? "Admin Console · Maintenance & DSA Engine"
    : "Live Stock Trading & Market Analysis";

  const modeBadge = document.getElementById("market-mode-badge");
  if (meta.live) {
    modeBadge.className = "badge badge-live";
    modeBadge.textContent = "LIVE YAHOO FEED";
  } else {
    modeBadge.className = "badge badge-sim";
    modeBadge.textContent = "SIMULATED FEED";
  }

  document.getElementById("footer-status-text").textContent =
    `Connected · MySQL Database (${meta.database || "marketdsa_db"})`;
  document.getElementById("footer-role-text").textContent = isAdmin
    ? "MarketDSA · Administrator & Data Structures Console"
    : "MarketDSA · Customer Trading & Analysis Portal";

  updateCashUI(user.balance);

  // Activate default tab for this role
  if (isAdmin) {
    switchTab("tab-admin-dashboard");
    loadAdminInitialData(meta.stream);
  } else {
    switchTab("tab-customer-market");
    loadCustomerInitialData();
  }

  // Start gentle live polling for quotes & portfolio valuation
  if (pollTimer) clearInterval(pollTimer);
  pollTimer = setInterval(() => {
    if (!currentUser) return;
    fetchMarket(false);
    if (currentUser.role === "user") {
      fetchCustomerPortfolio(false);
    }
  }, 3500);
}

function updateCashUI(balance) {
  const txt = `$${fmtMoney(balance)}`;
  const h = document.getElementById("header-cash-val");
  if (h) h.textContent = txt;
  const c = document.getElementById("cust-stat-cash");
  if (c) c.textContent = txt;
}

function setupAuthScreen() {
  const btnLogin = document.getElementById("btn-toggle-login");
  const btnReg = document.getElementById("btn-toggle-reg");
  const extraFields = document.getElementById("register-extra-fields");
  const confirmWrap = document.getElementById("register-confirm-wrap");
  const titleEl = document.getElementById("auth-screen-title");
  const subEl = document.getElementById("auth-screen-sub");
  const submitBtn = document.getElementById("btn-auth-submit");
  const errEl = document.getElementById("auth-error-msg");
  const form = document.getElementById("auth-form");

  btnLogin.addEventListener("click", () => {
    authMode = "login";
    btnLogin.classList.add("active");
    btnReg.classList.remove("active");
    extraFields.style.display = "none";
    confirmWrap.style.display = "none";
    titleEl.textContent = "Sign In to MarketDSA";
    subEl.textContent = "Enter your credentials to launch your workspace.";
    submitBtn.textContent = "Sign In to Workspace";
    errEl.style.display = "none";
  });

  btnReg.addEventListener("click", () => {
    authMode = "register";
    btnReg.classList.add("active");
    btnLogin.classList.remove("active");
    extraFields.style.display = "block";
    confirmWrap.style.display = "block";
    titleEl.textContent = "Create Customer Account";
    subEl.textContent = "Register for a free trading account stored in MySQL ($100,000 cash wallet).";
    submitBtn.textContent = "Register & Start Trading";
    errEl.style.display = "none";
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errEl.style.display = "none";
    const username = document.getElementById("auth-username").value.trim();
    const password = document.getElementById("auth-password").value;
    const confirmPassword = document.getElementById("auth-confirm-password").value;
    const full_name = document.getElementById("auth-fullname").value.trim();
    const email = document.getElementById("auth-email").value.trim();

    if (authMode === "login") {
      if (!username || !password) {
        errEl.textContent = "Please enter both username and password.";
        errEl.style.display = "block";
        return;
      }
    } else {
      const fnErr = VALIDATORS.fullName(full_name, true);
      if (fnErr) { errEl.textContent = fnErr; errEl.style.display = "block"; return; }
      const emErr = VALIDATORS.email(email, true);
      if (emErr) { errEl.textContent = emErr; errEl.style.display = "block"; return; }
      const unErr = VALIDATORS.username(username);
      if (unErr) { errEl.textContent = unErr; errEl.style.display = "block"; return; }
      const pwErr = VALIDATORS.password(password);
      if (pwErr) { errEl.textContent = pwErr; errEl.style.display = "block"; return; }
      if (password !== confirmPassword) {
        errEl.textContent = "Passwords do not match. Please re-enter carefully.";
        errEl.style.display = "block";
        return;
      }
    }

    const endpoint = authMode === "login" ? "/api/auth/login" : "/api/auth/register";
    const payload = authMode === "login"
      ? { username, password }
      : { username, password, confirm_password: confirmPassword, full_name, email };

    try {
      const res = await apiFetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (res.success && res.user && typeof res.user === "object") {
        form.reset();
        enterApp(res.user, res);
      } else if (res.success && typeof res.user === "string") {
        errEl.textContent = "An older server instance is still running on this port. Please close the old terminal window and restart .\\run.bat.";
        errEl.style.display = "block";
      } else {
        errEl.textContent = res.error || "Authentication failed.";
        errEl.style.display = "block";
      }
    } catch (err) {
      errEl.textContent = "Server error: " + err.message;
      errEl.style.display = "block";
    }
  });

  document.getElementById("btn-logout").addEventListener("click", async () => {
    try {
      await fetch("/api/auth/logout", { method: "POST" });
    } catch (_) {}
    showLoginGate();
  });
}

// ============================================================================
// NAVIGATION TABS
// ============================================================================
function switchTab(tabId) {
  const roleNav = currentUser && currentUser.role === "admin"
    ? "#admin-nav-tabs"
    : "#customer-nav-tabs";

  document.querySelectorAll(`${roleNav} .tab-btn`).forEach((b) => {
    b.classList.toggle("active", b.getAttribute("data-tab") === tabId);
  });

  document.querySelectorAll(".tab-content").forEach((c) => {
    c.classList.toggle("active", c.id === tabId);
  });

  // Tab-specific live refreshes
  if (tabId === "tab-customer-analysis") {
    setTimeout(() => fetchCustomerAnalysis(currentCustSymbol), 50);
  } else if (tabId === "tab-customer-portfolio") {
    fetchCustomerPortfolio(true);
    fetchCustomerOrders();
  } else if (tabId === "tab-admin-dashboard") {
    loadAdminOverviewAndTables();
  } else if (tabId === "tab-admin-linear") {
    loadAdminLinearDSA();
  } else if (tabId === "tab-admin-trees") {
    fetchBST();
    fetchGraph();
  } else if (tabId === "tab-admin-benchmarks") {
    renderAdminStockCards(marketStocks);
  } else if (tabId === "tab-admin-greedy") {
    setTimeout(() => fetchAdminGreedy(currentAdminGreedySymbol), 50);
  }
}

function setupNavigationTabs() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      switchTab(btn.getAttribute("data-tab"));
    });
  });
}

// ============================================================================
// SHARED MARKET DATA & TICKER TAPE
// ============================================================================
async function fetchMarket(updateDropdowns = true) {
  try {
    const data = await apiFetch("/api/market");
    const list = Array.isArray(data.stocks) ? data.stocks : [];
    marketStocks = list;

    renderTickerTape(list);
    if (updateDropdowns) populateAllSymbolDropdowns(list);

    if (currentUser && currentUser.role === "user") {
      renderCustomerStockCards();
    } else if (currentUser && currentUser.role === "admin") {
      renderAdminStockCards(list);
      renderAdminStocksTable(list);
    }
  } catch (err) {
    console.warn("Market fetch failed:", err);
  }
}

function renderTickerTape(stocks) {
  const track = document.getElementById("live-ticker-track");
  if (!track || !stocks.length) return;
  track.innerHTML = stocks
    .map((s) => {
      const cls = s.change >= 0 ? "up" : "down";
      const sign = s.change >= 0 ? "+" : "";
      return `<div class="tape-item">
        <span class="sym">${s.symbol}</span>
        <span class="val">$${s.price.toFixed(2)}</span>
        <span class="chg ${cls}">${sign}${s.change.toFixed(2)}%</span>
      </div>`;
    })
    .join("");
}

function populateAllSymbolDropdowns(stocks) {
  const symbols = stocks.map((s) => s.symbol);
  const ids = [
    "cust-trade-symbol",
    "cust-analysis-symbol",
    "dsa-ll-symbol",
    "greedy-symbol-select",
    "graph-start-node",
  ];
  ids.forEach((id) => {
    const sel = document.getElementById(id);
    if (!sel) return;
    const prev = sel.value;
    sel.innerHTML = "";
    symbols.forEach((sym) => {
      const opt = document.createElement("option");
      opt.value = sym;
      opt.textContent = sym;
      sel.appendChild(opt);
    });
    if (prev && symbols.includes(prev)) {
      sel.value = prev;
    } else if (symbols.length) {
      sel.value = symbols[0];
    }
  });
  if (symbols.length && !symbols.includes(currentCustSymbol)) currentCustSymbol = symbols[0];
  if (symbols.length && !symbols.includes(currentAdminGreedySymbol)) currentAdminGreedySymbol = symbols[0];
}

function generateSparkline(history, isUp) {
  if (!history || history.length < 2) {
    return `<div style="height:32px; display:flex; align-items:center; color:var(--text-muted); font-size:0.7rem;">Loading trend...</div>`;
  }
  const min = Math.min(...history);
  const max = Math.max(...history);
  const range = max - min || 1;
  const w = 260;
  const h = 38;
  const strokeColor = isUp ? "#10b981" : "#f43f5e";
  const fillColor = isUp ? "rgba(16, 185, 129, 0.12)" : "rgba(244, 63, 94, 0.12)";

  const points = history.map((val, idx) => {
    const x = (idx / (history.length - 1)) * w;
    const y = h - ((val - min) / range) * (h - 8) - 4;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });

  const polyline = points.join(" ");
  const areaPoints = `0,${h} ${polyline} ${w},${h}`;

  return `
    <svg class="sparkline-svg" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none">
      <polygon points="${areaPoints}" fill="${fillColor}" />
      <polyline points="${polyline}" fill="none" stroke="${strokeColor}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
    </svg>
  `;
}

// ============================================================================
// CUSTOMER PORTAL: MARKET WATCH, PORTFOLIO, ORDERS & ANALYSIS
// ============================================================================
async function loadCustomerInitialData() {
  await fetchMarket(true);
  fetchCustomerPortfolio(true);
  fetchCustomerOrders();
  fetchCustomerAnalysis(currentCustSymbol);
}

function setupCustomerHandlers() {
  const searchEl = document.getElementById("cust-market-search");
  const sectorEl = document.getElementById("cust-market-sector");
  const sortEl = document.getElementById("cust-market-sort");

  if (searchEl) searchEl.addEventListener("input", () => renderCustomerStockCards());
  if (sectorEl) sectorEl.addEventListener("change", () => renderCustomerStockCards());
  if (sortEl) sortEl.addEventListener("change", () => renderCustomerStockCards());

  // Instant Trade Form
  const tradeForm = document.getElementById("cust-trade-form");
  if (tradeForm) {
    tradeForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const symbol = document.getElementById("cust-trade-symbol").value;
      const side = document.getElementById("cust-trade-side").value;
      const rawQty = document.getElementById("cust-trade-qty").value;
      const qErr = VALIDATORS.qty(rawQty);
      if (qErr) {
        showPill("cust-trade-msg", qErr, false);
        return;
      }
      await executeCustomerTrade(symbol, side, parseInt(rawQty, 10), "cust-trade-msg");
    });
  }

  // Queue Order button
  const btnQueue = document.getElementById("btn-cust-queue-order");
  if (btnQueue) {
    btnQueue.addEventListener("click", async () => {
      const symbol = document.getElementById("cust-trade-symbol").value;
      const side = document.getElementById("cust-trade-side").value;
      const rawQty = document.getElementById("cust-trade-qty").value;
      const qErr = VALIDATORS.qty(rawQty);
      if (qErr) {
        showPill("cust-trade-msg", qErr, false);
        return;
      }
      const qty = parseInt(rawQty, 10);
      const res = await apiFetch("/api/orders/add", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ symbol, side, qty }),
      });
      if (res.success) {
        showPill("cust-trade-msg", `Saved pending order: ${side} ${qty} ${symbol} (#${res.order_id})`, true);
        fetchCustomerOrders();
      } else {
        showPill("cust-trade-msg", res.error || "Could not save order.", false);
      }
    });
  }

  // Execute Next Pending Order
  const btnExecNext = document.getElementById("btn-cust-exec-next");
  if (btnExecNext) {
    btnExecNext.addEventListener("click", async () => {
      const res = await apiFetch("/api/orders/execute", { method: "POST" });
      if (res.success) {
        const ex = res.executed;
        showPill("cust-trade-msg", `Filled ${ex.side} ${ex.qty} ${ex.symbol} @ $${ex.price.toFixed(2)} (Total $${fmtMoney(ex.total)})`, true);
        fetchCustomerPortfolio(true);
        fetchCustomerOrders();
      } else {
        showPill("cust-trade-msg", res.error || "No pending orders to execute.", false);
      }
    });
  }

  // Stock Charts & Insights controls (Groww-style direct Buy/Sell)
  const anSel = document.getElementById("cust-analysis-symbol");
  if (anSel) {
    anSel.addEventListener("change", (e) => {
      currentCustSymbol = e.target.value;
      fetchCustomerAnalysis(currentCustSymbol);
    });
  }
  document.getElementById("btn-cust-refresh-analysis")?.addEventListener("click", () => fetchCustomerAnalysis(currentCustSymbol));
  document.getElementById("btn-cust-chart-buy")?.addEventListener("click", () => openQuickTrade(currentCustSymbol, "BUY"));
  document.getElementById("btn-cust-chart-sell")?.addEventListener("click", () => openQuickTrade(currentCustSymbol, "SELL"));
}

function renderCustomerMovers() {
  const strip = document.getElementById("cust-movers-strip");
  if (!strip || !marketStocks.length) return;
  const sorted = [...marketStocks].sort((a, b) => b.change - a.change);
  const topGainer = sorted[0];
  const topLoser = sorted[sorted.length - 1];
  const highestPrice = [...marketStocks].sort((a, b) => b.price - a.price)[0];

  const items = [
    { tag: "TOP GAINER", stock: topGainer },
    { tag: "TOP LOSER", stock: topLoser },
    { tag: "HIGHEST PRICE", stock: highestPrice },
  ].filter((x) => x.stock);

  strip.innerHTML = items
    .map(({ tag, stock }) => {
      const up = stock.change >= 0;
      return `
        <div class="mover-chip-card" onclick="openCustomerAnalysis('${escapeHtml(stock.symbol)}')">
          <div>
            <div class="mover-tag">${tag}</div>
            <div style="font-weight:800; color:#fff; margin-top:0.15rem;">${escapeHtml(stock.symbol)} <span style="font-weight:500; font-size:0.76rem; color:var(--text-muted);">${escapeHtml(stock.name)}</span></div>
          </div>
          <div style="text-align:right; font-family:var(--font-mono);">
            <div style="font-weight:800; color:#fff;">$${stock.price.toFixed(2)}</div>
            <div style="font-size:0.74rem; font-weight:700; color:${up ? "var(--bull-green)" : "var(--bear-red)"};">${up ? "▲" : "▼"} ${Math.abs(stock.change).toFixed(2)}%</div>
          </div>
        </div>
      `;
    })
    .join("");
}

function renderCustomerStockCards() {
  renderCustomerMovers();
  const container = document.getElementById("cust-stock-cards");
  if (!container) return;

  const q = (document.getElementById("cust-market-search")?.value || "").trim().toLowerCase();
  const sector = document.getElementById("cust-market-sector")?.value || "ALL";
  const sortBy = document.getElementById("cust-market-sort")?.value || "change";

  let filtered = marketStocks.filter((s) => {
    const matchQ = !q || s.symbol.toLowerCase().includes(q) || s.name.toLowerCase().includes(q);
    const matchSec = sector === "ALL" || s.sector === sector;
    return matchQ && matchSec;
  });

  if (sortBy === "change") filtered.sort((a, b) => b.change - a.change);
  else if (sortBy === "price") filtered.sort((a, b) => b.price - a.price);
  else filtered.sort((a, b) => a.symbol.localeCompare(b.symbol));

  if (!filtered.length) {
    container.innerHTML = `<div style="grid-column:1/-1; text-align:center; padding:3rem; color:var(--text-muted);">No matching stocks found.</div>`;
    return;
  }

  container.innerHTML = filtered
    .map((s) => {
      const isUp = s.change >= 0;
      const arrow = isUp ? "▲" : "▼";
      const initials = s.symbol.slice(0, 2);
      return `
        <div class="stock-card">
          <div class="stock-card-top">
            <div class="stock-identity">
              <div class="company-avatar avatar-${s.sector}">${initials}</div>
              <div class="stock-sym-group">
                <span class="stock-symbol">${s.symbol}</span>
                <span class="stock-name">${s.name}</span>
              </div>
            </div>
            <span class="sector-tag sector-${s.sector}">${s.sector}</span>
          </div>
          <div class="stock-price-block">
            <div class="stock-price">$${s.price.toFixed(2)}</div>
            <div class="stock-change-pill ${isUp ? "up" : "down"}">${arrow} ${Math.abs(s.change).toFixed(2)}%</div>
          </div>
          <div class="sparkline-wrap">${generateSparkline(s.history || [s.price], isUp)}</div>
          <div class="stock-metrics-row">
            <span>High: <strong>$${(s.high || s.price).toFixed(2)}</strong></span>
            <span>Low: <strong>$${(s.low || s.price).toFixed(2)}</strong></span>
            <span>Vol: <strong>${s.volume || "32.1M"}</strong></span>
          </div>
          <div class="stock-card-actions">
            <button class="btn btn-primary btn-sm" onclick="openQuickTrade('${escapeHtml(s.symbol)}', 'BUY')">Buy</button>
            <button class="btn btn-danger btn-sm" onclick="openQuickTrade('${escapeHtml(s.symbol)}', 'SELL')">Sell</button>
            <button class="btn btn-secondary btn-sm" onclick="openCustomerAnalysis('${escapeHtml(s.symbol)}')">Chart</button>
          </div>
        </div>
      `;
    })
    .join("");
}

function setupQuickTradeModal() {
  const modal = document.getElementById("quick-trade-modal");
  const closeBtn = document.getElementById("qt-close");
  const qtyInput = document.getElementById("qt-qty");
  const sideSel = document.getElementById("qt-side");
  const form = document.getElementById("qt-form");

  const updateEstimate = () => {
    const sym = document.getElementById("qt-symbol").value;
    const stock = marketStocks.find((s) => s.symbol === sym);
    const qty = parseInt(qtyInput.value, 10) || 0;
    const price = stock ? stock.price : 0;
    const side = sideSel.value;
    document.getElementById("qt-est-total").textContent =
      `Estimated ${side === "BUY" ? "Cost" : "Proceeds"}: $${fmtMoney(price * qty)}`;
  };

  if (closeBtn) closeBtn.addEventListener("click", () => modal.classList.remove("active"));
  if (qtyInput) qtyInput.addEventListener("input", updateEstimate);
  if (sideSel) sideSel.addEventListener("change", updateEstimate);

  if (form) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const sym = document.getElementById("qt-symbol").value;
      const side = sideSel.value;
      const rawQty = qtyInput.value;
      const errEl = document.getElementById("qt-error");
      errEl.style.display = "none";

      const qErr = VALIDATORS.qty(rawQty);
      if (qErr) {
        errEl.textContent = qErr;
        errEl.style.display = "block";
        return;
      }
      const qty = parseInt(rawQty, 10);

      const endpoint = side === "BUY" ? "/api/portfolio/buy" : "/api/portfolio/sell";
      const res = await apiFetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ symbol: sym, qty }),
      });

      if (res.success) {
        modal.classList.remove("active");
        fetchCustomerPortfolio(true);
        fetchCustomerOrders();
        showPill("cust-trade-msg", `${side} executed: ${qty} ${sym} @ $${res.trade.price.toFixed(2)}`, true);
      } else {
        errEl.textContent = res.error || "Trade failed.";
        errEl.style.display = "block";
      }
    });
  }
}

window.openQuickTrade = function (symbol, side = "BUY") {
  const stock = marketStocks.find((s) => s.symbol === symbol);
  if (!stock) return;
  document.getElementById("qt-symbol").value = symbol;
  document.getElementById("qt-side").value = side;
  document.getElementById("qt-title").textContent = `${side === "BUY" ? "Buy" : "Sell"} ${symbol} (${stock.name})`;
  document.getElementById("qt-price-display").value = `$${stock.price.toFixed(2)}`;
  document.getElementById("qt-qty").value = 5;
  document.getElementById("qt-est-total").textContent =
    `Estimated ${side === "BUY" ? "Cost" : "Proceeds"}: $${fmtMoney(stock.price * 5)}`;
  document.getElementById("qt-error").style.display = "none";
  document.getElementById("quick-trade-modal").classList.add("active");
};

window.openCustomerAnalysis = function (symbol) {
  currentCustSymbol = symbol;
  const sel = document.getElementById("cust-analysis-symbol");
  if (sel) sel.value = symbol;
  switchTab("tab-customer-analysis");
};

async function executeCustomerTrade(symbol, side, qty, pillId) {
  const endpoint = side === "BUY" ? "/api/portfolio/buy" : "/api/portfolio/sell";
  const res = await apiFetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symbol, qty }),
  });
  if (res.success) {
    const t = res.trade;
    showPill(pillId, `${t.side} confirmed: ${t.qty} ${t.symbol} @ $${t.price.toFixed(2)} (Total $${fmtMoney(t.total)})`, true);
    updateCashUI(t.balance);
    fetchCustomerPortfolio(true);
    fetchCustomerOrders();
  } else {
    showPill(pillId, res.error || "Trade failed.", false);
  }
}

async function fetchCustomerPortfolio() {
  try {
    const data = await apiFetch("/api/portfolio");
    updateCashUI(data.balance);
    document.getElementById("cust-stat-current").textContent = `$${fmtMoney(data.total_current)}`;
    document.getElementById("cust-stat-invested").textContent = `$${fmtMoney(data.total_invested)}`;

    const plEl = document.getElementById("cust-stat-pl");
    const isUp = data.total_pl >= 0;
    plEl.textContent = `${isUp ? "+" : ""}$${fmtMoney(data.total_pl)}`;
    plEl.style.color = isUp ? "var(--bull-green)" : "var(--bear-red)";

    const pct = data.total_invested > 0 ? (data.total_pl / data.total_invested) * 100 : 0;
    const pctEl = document.getElementById("cust-stat-pl-pct");
    pctEl.textContent = `${pct >= 0 ? "+" : ""}${pct.toFixed(2)}% Return`;
    pctEl.style.color = pct >= 0 ? "var(--bull-green)" : "var(--bear-red)";

    const badge = document.getElementById("cust-positions-badge");
    if (badge) badge.textContent = `${data.size} Stock${data.size === 1 ? "" : "s"} Held`;

    const tbody = document.getElementById("cust-holdings-body");
    if (!tbody) return;
    if (!data.holdings.length) {
      tbody.innerHTML = `<tr><td colspan="8" style="text-align:center; color:var(--text-muted); padding:2rem;">Your portfolio is empty. Buy stocks from Market Watch or the trade bar above.</td></tr>`;
      return;
    }

    tbody.innerHTML = data.holdings
      .map((h) => {
        const up = h.pl >= 0;
        return `
          <tr>
            <td><strong>${h.symbol}</strong><div style="font-size:0.75rem; color:var(--text-muted);">${h.name}</div></td>
            <td><span class="sector-tag sector-${h.sector}">${h.sector}</span></td>
            <td class="text-right" style="font-family:var(--font-mono); font-weight:700;">${h.qty}</td>
            <td class="text-right" style="font-family:var(--font-mono);">$${h.buy.toFixed(2)}</td>
            <td class="text-right" style="font-family:var(--font-mono);">$${h.current.toFixed(2)}</td>
            <td class="text-right" style="font-family:var(--font-mono); font-weight:700;">$${fmtMoney(h.market_value)}</td>
            <td class="text-right" style="font-family:var(--font-mono); font-weight:700; color:${up ? "var(--bull-green)" : "var(--bear-red)"};">
              ${up ? "+" : ""}$${fmtMoney(h.pl)} (${h.pl_percent.toFixed(2)}%)
            </td>
            <td class="text-center">
              <div class="action-btn-group">
                <button class="btn btn-primary btn-sm" onclick="openQuickTrade('${h.symbol}', 'BUY')">Buy</button>
                <button class="btn btn-secondary btn-sm" onclick="openQuickTrade('${h.symbol}', 'SELL')">Sell</button>
                <button class="btn btn-danger btn-sm" onclick="sellAllHolding('${h.symbol}')">Sell All</button>
              </div>
            </td>
          </tr>
        `;
      })
      .join("");
  } catch (err) {
    console.warn("Portfolio fetch error:", err);
  }
}

window.sellAllHolding = async function (symbol) {
  if (!confirm(`Sell your entire ${symbol} position at live market price?`)) return;
  const res = await apiFetch("/api/portfolio/delete", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symbol }),
  });
  if (res.success) {
    showPill("cust-trade-msg", `Closed ${symbol} position for $${fmtMoney(res.trade.total)}`, true);
    fetchCustomerPortfolio(true);
    fetchCustomerOrders();
  }
};

async function fetchCustomerOrders() {
  try {
    const data = await apiFetch("/api/orders");
    const pendingBody = document.getElementById("cust-pending-orders-body");
    if (pendingBody) {
      if (!data.orders.length) {
        pendingBody.innerHTML = `<tr><td colspan="5" style="text-align:center; color:var(--text-muted); padding:1.5rem;">No pending orders.</td></tr>`;
      } else {
        pendingBody.innerHTML = data.orders
          .map(
            (o) => `
            <tr>
              <td style="font-family:var(--font-mono);">#${o.id}</td>
              <td><span class="badge ${o.side === "BUY" ? "badge-live" : "badge-disabled"}">${o.side}</span></td>
              <td><strong>${o.symbol}</strong></td>
              <td class="text-right" style="font-family:var(--font-mono);">${o.qty}</td>
              <td class="text-center">
                <button class="btn btn-danger btn-sm" onclick="cancelCustomerOrder(${o.id})">Cancel</button>
              </td>
            </tr>`
          )
          .join("");
      }
    }

    const histBody = document.getElementById("cust-history-body");
    if (histBody) {
      if (!data.history.length) {
        histBody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:var(--text-muted); padding:1.5rem;">No trade history yet.</td></tr>`;
      } else {
        histBody.innerHTML = data.history
          .map(
            (o) => `
            <tr>
              <td style="font-size:0.75rem; color:var(--text-muted); font-family:var(--font-mono);">${(o.executed_at || o.created_at || "").slice(5, 16)}</td>
              <td><span style="font-weight:700; color:${o.side === "BUY" ? "var(--bull-green)" : "var(--bear-red)"};">${o.side}</span></td>
              <td><strong>${o.symbol}</strong></td>
              <td class="text-right" style="font-family:var(--font-mono);">${o.qty}</td>
              <td class="text-right" style="font-family:var(--font-mono);">$${Number(o.price || 0).toFixed(2)}</td>
              <td class="text-right"><span class="badge ${o.status === "EXECUTED" ? "badge-live" : o.status === "PENDING" ? "badge-sim" : "badge-disabled"}">${o.status}</span></td>
            </tr>`
          )
          .join("");
      }
    }
  } catch (err) {
    console.warn("Orders fetch error:", err);
  }
}

window.cancelCustomerOrder = async function (orderId) {
  await apiFetch("/api/orders/cancel", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ order_id: orderId }),
  });
  fetchCustomerOrders();
};

async function fetchCustomerAnalysis(symbol) {
  if (!symbol) return;
  try {
    const data = await apiFetch(`/api/analysis/signals?symbol=${encodeURIComponent(symbol)}`);
    if (data.error) return;
    document.getElementById("an-cur-price").textContent = `$${data.current_price.toFixed(2)}`;
    document.getElementById("an-sector-lbl").textContent = `${data.name} · ${data.sector}`;
    document.getElementById("an-high-low").textContent = `$${data.high_price.toFixed(2)} / $${data.low_price.toFixed(2)}`;
    document.getElementById("an-avg-price").textContent = `Period Average: $${data.avg_price.toFixed(2)}`;
    document.getElementById("an-swing-profit").textContent = `+$${data.max_profit.toFixed(2)}`;
    document.getElementById("an-signals-count").textContent = `${data.trades.length}`;
    document.getElementById("cust-chart-title").textContent = `${data.symbol} (${data.name}) — Price Trend & Signals`;

    drawSignalsChart("cust-analysis-canvas", data.prices, data.trades);

    const tbody = document.getElementById("cust-signals-body");
    if (!data.trades.length) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:var(--text-muted); padding:1rem;">No swing opportunities in current window.</td></tr>`;
    } else {
      tbody.innerHTML = data.trades
        .map(
          (t, i) => `
          <tr>
            <td>#${i + 1}</td>
            <td style="font-family:var(--font-mono);">Point ${t.buy_idx}</td>
            <td class="text-right" style="font-family:var(--font-mono);">$${t.buy_price.toFixed(2)}</td>
            <td style="font-family:var(--font-mono);">Point ${t.sell_idx}</td>
            <td class="text-right" style="font-family:var(--font-mono);">$${t.sell_price.toFixed(2)}</td>
            <td class="text-right" style="color:var(--bull-green); font-family:var(--font-mono); font-weight:800;">+$${t.profit.toFixed(2)}</td>
          </tr>`
        )
        .join("");
    }
  } catch (err) {
    console.warn("Analysis error:", err);
  }
}

async function runFormulaCalc(inputId, outputId) {
  const expr = document.getElementById(inputId).value.trim();
  const box = document.getElementById(outputId);
  box.style.display = "block";
  if (!expr) {
    box.innerHTML = `<span style="color:var(--bear-red)">Please enter a formula expression (e.g. (AAPL + MSFT) / 2).</span>`;
    return;
  }
  const res = await apiFetch("/api/calculator/evaluate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ expression: expr }),
  });
  if (res.success) {
    const vars = Object.entries(res.variables || {})
      .map(([k, v]) => `${escapeHtml(k)} = $${Number(v).toFixed(2)}`)
      .join(" · ");
    box.innerHTML = `
      <div style="font-size:0.8rem; color:var(--text-muted);">Formula: <code>${escapeHtml(res.expression)}</code></div>
      <div style="font-size:0.75rem; color:var(--text-secondary); margin:0.25rem 0;">Live Prices Used: ${vars || "Constants only"}</div>
      <div style="font-size:1.15rem; color:var(--bull-green); font-weight:800; font-family:var(--font-mono);">Result = ${res.result}</div>
    `;
  } else {
    box.innerHTML = `<span style="color:var(--bear-red)">${escapeHtml(res.error || "Invalid formula.")}</span>`;
  }
}

// ============================================================================
// ADMIN CONSOLE: MAINTENANCE, MYSQL USERS/STOCKS/LOGS & ALL DSA LABS
// ============================================================================
async function loadAdminInitialData(streamCfg) {
  if (streamCfg) {
    const sel = document.getElementById("auto-tick-select");
    if (sel) sel.value = streamCfg.enabled ? String(streamCfg.interval_sec) : "0";
  }
  await fetchMarket(true);
  await loadAdminOverviewAndTables();
  loadAdminLinearDSA();
  fetchBST();
  fetchGraph();
  fetchAdminGreedy(currentAdminGreedySymbol);
}

function setupAdminHandlers() {
  // Manual Tick & Stream Control
  const btnTick = document.getElementById("btn-tick");
  if (btnTick) {
    btnTick.addEventListener("click", async () => {
      const res = await apiFetch("/api/market/tick", { method: "POST" });
      if (res.stocks) {
        marketStocks = res.stocks;
        renderTickerTape(res.stocks);
        renderAdminStockCards(res.stocks);
        renderAdminStocksTable(res.stocks);
        fetchBST();
        if (document.getElementById("tab-admin-greedy").classList.contains("active")) {
          fetchAdminGreedy(currentAdminGreedySymbol);
        }
      }
    });
  }

  const autoSel = document.getElementById("auto-tick-select");
  if (autoSel) {
    autoSel.addEventListener("change", async (e) => {
      const v = parseFloat(e.target.value);
      await apiFetch("/api/admin/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled: v > 0, interval_sec: v > 0 ? v : 3.0 }),
      });
    });
  }

  // Admin Create User Form
  const createUserForm = document.getElementById("adm-create-user-form");
  if (createUserForm) {
    createUserForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const username = document.getElementById("adm-new-username").value.trim();
      const full_name = document.getElementById("adm-new-fullname").value.trim();
      const email = document.getElementById("adm-new-email").value.trim();
      const password = document.getElementById("adm-new-password").value;
      const role = document.getElementById("adm-new-role").value;
      const balanceRaw = document.getElementById("adm-new-balance").value || "100000";

      const vErr =
        VALIDATORS.username(username) ||
        VALIDATORS.fullName(full_name, false) ||
        VALIDATORS.email(email, false) ||
        VALIDATORS.password(password) ||
        VALIDATORS.balance(balanceRaw);
      if (vErr) {
        showPill("adm-user-msg", vErr, false);
        return;
      }

      const payload = {
        username,
        full_name,
        email,
        password,
        role,
        balance: parseFloat(balanceRaw),
      };
      const res = await apiFetch("/api/admin/users/create", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (res.success) {
        createUserForm.reset();
        document.getElementById("adm-new-balance").value = "100000";
        showPill("adm-user-msg", `Created ${res.user.role.toUpperCase()} account '${res.user.username}' in MySQL.`, true);
        loadAdminOverviewAndTables();
      } else {
        showPill("adm-user-msg", res.error || "Could not create user.", false);
      }
    });
  }

  // Admin Stock Save Form
  const stockForm = document.getElementById("adm-stock-form");
  if (stockForm) {
    stockForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const symbol = document.getElementById("adm-stk-sym").value.trim().toUpperCase();
      const name = document.getElementById("adm-stk-name").value.trim();
      const sector = document.getElementById("adm-stk-sector").value;
      const priceRaw = document.getElementById("adm-stk-price").value;

      const sErr =
        VALIDATORS.symbol(symbol) ||
        (name.length < 2 || name.length > 80 ? "Company name must be 2–80 characters." : null) ||
        VALIDATORS.price(priceRaw);
      if (sErr) {
        showPill("adm-stock-msg", sErr, false);
        return;
      }

      const payload = { symbol, name, sector, price: parseFloat(priceRaw) };
      const res = await apiFetch("/api/admin/stocks/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (res.success) {
        stockForm.reset();
        showPill("adm-stock-msg", `Saved ${payload.symbol} to MySQL & rebuilt BST / Sector Graph.`, true);
        await fetchMarket(true);
        loadAdminOverviewAndTables();
        fetchBST();
        fetchGraph();
      } else {
        showPill("adm-stock-msg", res.error || "Failed to save stock.", false);
      }
    });
  }

  document.getElementById("btn-adm-refresh-users")?.addEventListener("click", () => loadAdminOverviewAndTables());
  document.getElementById("btn-adm-refresh-logs")?.addEventListener("click", () => fetchAdminLogs());

  // Linear DSA Lab handlers (Phase 1 Full CRUD + Queue + Stack)
  document.getElementById("dsa-inspect-user")?.addEventListener("change", (e) => {
    selectedDsaUserId = parseInt(e.target.value, 10);
    loadAdminLinearDSA();
  });
  document.getElementById("btn-dsa-refresh-linear")?.addEventListener("click", () => loadAdminLinearDSA());

  document.getElementById("dsa-ll-create-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const symbol = document.getElementById("dsa-ll-symbol").value;
    const rawQty = document.getElementById("dsa-ll-qty").value;
    const qErr = VALIDATORS.qty(rawQty);
    if (qErr) {
      showPill("dsa-ll-crud-msg", qErr, false);
      return;
    }
    const res = await apiFetch("/api/admin/portfolio/create", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: selectedDsaUserId, symbol, qty: parseInt(rawQty, 10) }),
    });
    if (res.success) {
      showPill("dsa-ll-crud-msg", `Linked List CREATE: Inserted ${rawQty} ${symbol} @ $${res.trade.price.toFixed(2)}`, true);
      loadAdminLinearDSA();
      loadAdminOverviewAndTables();
    } else {
      showPill("dsa-ll-crud-msg", res.error || "Insert failed.", false);
    }
  });

  document.getElementById("btn-pf-search")?.addEventListener("click", async () => {
    const symbol = document.getElementById("pf-search-symbol").value.trim().toUpperCase();
    const box = document.getElementById("pf-search-result");
    const symErr = VALIDATORS.symbol(symbol);
    if (symErr) {
      box.style.display = "block";
      box.innerHTML = `<span style="color:var(--bear-red)">${escapeHtml(symErr)}</span>`;
      return;
    }
    const res = await apiFetch("/api/portfolio/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbol, user_id: selectedDsaUserId }),
    });
    box.style.display = "block";
    if (res.error) {
      box.innerHTML = `<span style="color:var(--bear-red)">${escapeHtml(res.error)}</span>`;
    } else if (res.found) {
      box.innerHTML = `<strong>Binary Search O(log n):</strong> Found <strong>${escapeHtml(res.item.symbol)}</strong> (${res.item.qty} shs @ $${res.item.buy.toFixed(2)}) at sorted index ${res.index} of ${res.sorted_count} nodes.`;
    } else {
      box.innerHTML = `<strong>Binary Search O(log n):</strong> <strong>${escapeHtml(symbol)}</strong> not found in this user's Linked List (${res.sorted_count} nodes).`;
    }
  });

  document.getElementById("btn-execute-order")?.addEventListener("click", async () => {
    const res = await apiFetch("/api/orders/execute", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: selectedDsaUserId }),
    });
    if (res.success) {
      const ex = res.executed;
      showPill("order-exec-msg", `Dequeued & Filled: ${ex.side} ${ex.qty} ${ex.symbol} @ $${ex.price.toFixed(2)}`, true);
      loadAdminLinearDSA();
      loadAdminOverviewAndTables();
    } else {
      showPill("order-exec-msg", res.error || "Queue empty.", false);
    }
  });

  document.getElementById("btn-undo")?.addEventListener("click", async () => {
    const res = await apiFetch("/api/undo", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: selectedDsaUserId }),
    });
    if (res.success) {
      showPill("undo-msg", `LIFO Popped & Rolled Back: ${res.undone.op} ${res.undone.qty} ${res.undone.symbol}`, true);
      loadAdminLinearDSA();
      loadAdminOverviewAndTables();
    } else {
      showPill("undo-msg", res.error || "LIFO Stack empty.", false);
    }
  });

  document.getElementById("btn-eval-expr")?.addEventListener("click", () => runFormulaCalc("calc-expr", "calc-result"));
  document.querySelectorAll(".admin-calc-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.getElementById("calc-expr").value = chip.getAttribute("data-expr");
      runFormulaCalc("calc-expr", "calc-result");
    });
  });

  // Phase 2: Binary Tree vs BST toggle + BST Search + Graph BFS/DFS
  document.getElementById("btn-toggle-tree-mode")?.addEventListener("click", () => {
    treeViewMode = treeViewMode === "bst" ? "bt" : "bst";
    renderActiveTreeMode();
  });

  document.getElementById("btn-bst-search")?.addEventListener("click", async () => {
    const symbol = document.getElementById("bst-search-input").value.trim().toUpperCase();
    const info = document.getElementById("bst-search-info");
    const symErr = VALIDATORS.symbol(symbol);
    if (symErr) {
      info.style.display = "block";
      info.innerHTML = `<span style="color:var(--bear-red)">${escapeHtml(symErr)}</span>`;
      return;
    }
    const res = await apiFetch("/api/bst/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbol }),
    });
    info.style.display = "block";
    if (res.error) {
      info.innerHTML = `<span style="color:var(--bear-red)">${escapeHtml(res.error)}</span>`;
    } else if (res.found) {
      info.innerHTML = `Verified <strong>${escapeHtml(res.symbol)}</strong> ($${res.data.price}) in BST! Path: <code>${res.steps.map(escapeHtml).join(" ➔ ")}</code> (${res.comparisons} comparisons · O(log n))`;
    } else {
      info.innerHTML = `<strong>${escapeHtml(res.symbol)}</strong> not found in BST. Traversed: <code>${res.steps.map(escapeHtml).join(" ➔ ")}</code>`;
    }
  });

  document.getElementById("btn-run-bfs")?.addEventListener("click", () => runGraphTraversal("bfs"));
  document.getElementById("btn-run-dfs")?.addEventListener("click", () => runGraphTraversal("dfs"));

  // Phase 3: Benchmarks & Live Search Comparison
  document.getElementById("btn-run-benchmark")?.addEventListener("click", () => runBenchmark());
  document.getElementById("btn-p3-compare-search")?.addEventListener("click", () => runLiveSearchCompare());

  // Phase 4: Greedy Lab & Final Verification Suite
  document.getElementById("greedy-symbol-select")?.addEventListener("change", (e) => {
    currentAdminGreedySymbol = e.target.value;
    fetchAdminGreedy(currentAdminGreedySymbol);
  });
  document.getElementById("btn-refresh-greedy")?.addEventListener("click", () => fetchAdminGreedy(currentAdminGreedySymbol));
  document.getElementById("btn-run-selftest")?.addEventListener("click", () => runAllPhasesSelfTest());

  // Admin Market Screener Sort
  document.getElementById("btn-apply-sort")?.addEventListener("click", async () => {
    const by = document.getElementById("market-sort-by").value;
    const algorithm = document.getElementById("market-sort-algo").value;
    const descending = by === "change" || by === "price";
    const res = await apiFetch("/api/market/sort", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ by, algorithm, descending }),
    });
    if (res.stocks) {
      renderAdminStockCards(res.stocks);
      document.getElementById("sort-benchmark-info").textContent =
        `Sorted in ${res.elapsed_ms} ms via ${res.algorithm.toUpperCase()} SORT`;
    }
  });
}

async function loadAdminOverviewAndTables() {
  try {
    const [ov, usersRes] = await Promise.all([
      apiFetch("/api/admin/overview"),
      apiFetch("/api/admin/users"),
    ]);

    document.getElementById("admin-db-label").textContent = `${ov.database} @ ${ov.host}`;
    document.getElementById("adm-kpi-users").textContent = ov.total_users;
    document.getElementById("adm-kpi-users-sub").textContent = `${ov.customers_count} Customers · ${ov.admins_count} Admins`;
    document.getElementById("adm-kpi-stocks").textContent = ov.stocks_count;
    document.getElementById("adm-kpi-trades").textContent = ov.total_trades;
    document.getElementById("adm-kpi-pending").textContent = `${ov.pending_orders} Pending Orders`;
    document.getElementById("adm-kpi-volume").textContent = `$${fmtMoney(ov.total_volume)}`;

    allAdminUsers = usersRes.users || [];
    renderAdminUsersTable(allAdminUsers);
    populateDsaUserSelector(allAdminUsers);
    renderAdminStocksTable(marketStocks);
    fetchAdminLogs();
  } catch (err) {
    console.warn("Admin load error:", err);
  }
}

function renderAdminUsersTable(users) {
  const tbody = document.getElementById("adm-users-body");
  if (!tbody) return;
  tbody.innerHTML = users
    .map((u) => {
      const isSelf = currentUser && u.id === currentUser.id;
      const roleCls = u.role === "admin" ? "badge-role-admin" : "badge-role-user";
      const statusCls = u.status === "active" ? "badge-live" : "badge-disabled";
      const safeUname = escapeHtml(u.username);
      const safeFull = escapeHtml(u.full_name || "");
      const safeEmail = escapeHtml(u.email || "-");
      const jsUname = u.username.replace(/\\/g, "\\\\").replace(/'/g, "\\'");
      return `
        <tr>
          <td style="font-family:var(--font-mono); color:var(--text-muted);">#${u.id}</td>
          <td><strong>${safeUname}</strong><div style="font-size:0.73rem; color:var(--text-muted);">${safeFull}</div></td>
          <td style="font-size:0.8rem; color:var(--text-secondary);">${safeEmail}</td>
          <td><span class="badge ${roleCls}">${escapeHtml(u.role.toUpperCase())}</span></td>
          <td><span class="badge ${statusCls}">${escapeHtml(u.status.toUpperCase())}</span></td>
          <td class="text-right" style="font-family:var(--font-mono);">$${fmtMoney(u.balance)}</td>
          <td class="text-right" style="font-family:var(--font-mono);">$${fmtMoney(u.portfolio_value)}</td>
          <td class="text-right" style="font-family:var(--font-mono);">${u.trades_count}</td>
          <td style="font-size:0.74rem; color:var(--text-muted); font-family:var(--font-mono);">${escapeHtml(u.last_login || "Never")}</td>
          <td class="text-center">
            <div class="action-btn-group">
              <button class="btn btn-secondary btn-sm" onclick="inspectUserInDSA(${u.id})" title="Inspect Linked List & Queue">DSA</button>
              <button class="btn btn-secondary btn-sm" onclick="adminEditCash(${u.id}, '${jsUname}', ${u.balance})">Cash</button>
              ${
                isSelf
                  ? `<span style="font-size:0.7rem; color:var(--text-muted); padding:0.2rem 0.4rem;">(You)</span>`
                  : `<button class="btn btn-secondary btn-sm" onclick="adminToggleStatus(${u.id}, '${u.status}')">${u.status === "active" ? "Disable" : "Enable"}</button>
                     <button class="btn btn-secondary btn-sm" onclick="adminToggleRole(${u.id}, '${u.role}')">${u.role === "admin" ? "Make User" : "Make Admin"}</button>
                     <button class="btn btn-danger btn-sm" onclick="adminDeleteUser(${u.id}, '${jsUname}')">Del</button>`
              }
            </div>
          </td>
        </tr>
      `;
    })
    .join("");
}

function populateDsaUserSelector(users) {
  const sel = document.getElementById("dsa-inspect-user");
  if (!sel) return;
  const prev = selectedDsaUserId;
  sel.innerHTML = users
    .map((u) => `<option value="${u.id}">${u.username} (${u.role.toUpperCase()} · ${u.positions_count} holdings)</option>`)
    .join("");
  if (prev && users.some((u) => u.id === prev)) {
    sel.value = String(prev);
  } else if (users.length) {
    const firstCustomer = users.find((u) => u.role === "user") || users[0];
    selectedDsaUserId = firstCustomer.id;
    sel.value = String(selectedDsaUserId);
  }
}

window.inspectUserInDSA = function (userId) {
  selectedDsaUserId = userId;
  const sel = document.getElementById("dsa-inspect-user");
  if (sel) sel.value = String(userId);
  switchTab("tab-admin-linear");
};

window.adminEditCash = async function (userId, username, currentBalance) {
  const input = prompt(`Set new cash balance ($0 - $100,000,000) for ${username}:`, currentBalance);
  if (input === null) return;
  const bErr = VALIDATORS.balance(input);
  if (bErr) {
    alert(bErr);
    return;
  }
  const bal = parseFloat(input);
  const res = await apiFetch("/api/admin/users/update", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: userId, balance: bal }),
  });
  if (res.success) loadAdminOverviewAndTables();
  else alert(res.error || "Could not update balance.");
};

window.adminToggleStatus = async function (userId, currentStatus) {
  const next = currentStatus === "active" ? "disabled" : "active";
  const res = await apiFetch("/api/admin/users/update", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: userId, status: next }),
  });
  if (res.success) loadAdminOverviewAndTables();
  else alert(res.error || "Update failed.");
};

window.adminToggleRole = async function (userId, currentRole) {
  const next = currentRole === "admin" ? "user" : "admin";
  if (!confirm(`Change this user's role to ${next.toUpperCase()}?`)) return;
  const res = await apiFetch("/api/admin/users/update", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: userId, role: next }),
  });
  if (res.success) loadAdminOverviewAndTables();
  else alert(res.error || "Update failed.");
};

window.adminDeleteUser = async function (userId, username) {
  if (!confirm(`Permanently delete user '${username}' and all their portfolio/order records from MySQL?`)) return;
  const res = await apiFetch("/api/admin/users/delete", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: userId }),
  });
  if (res.success) loadAdminOverviewAndTables();
  else alert(res.error || "Delete failed.");
};

function renderAdminStocksTable(stocks) {
  const tbody = document.getElementById("adm-stocks-body");
  if (!tbody) return;
  tbody.innerHTML = stocks
    .map(
      (s) => `
      <tr>
        <td><strong>${escapeHtml(s.symbol)}</strong></td>
        <td>${escapeHtml(s.name)}</td>
        <td><span class="sector-tag sector-${escapeHtml(s.sector)}">${escapeHtml(s.sector)}</span></td>
        <td class="text-right" style="font-family:var(--font-mono);">$${s.price.toFixed(2)}</td>
        <td class="text-center">
          <div class="action-btn-group">
            <button class="btn btn-secondary btn-sm" onclick="prefillAdminStock('${escapeHtml(s.symbol)}', '${s.name.replace(/\\/g, "\\\\").replace(/'/g, "\\'")}', '${escapeHtml(s.sector)}', ${s.price})">Edit</button>
            <button class="btn btn-danger btn-sm" onclick="adminDeleteStock('${escapeHtml(s.symbol)}')">Delist</button>
          </div>
        </td>
      </tr>`
    )
    .join("");
}

window.prefillAdminStock = function (sym, name, sector, price) {
  document.getElementById("adm-stk-sym").value = sym;
  document.getElementById("adm-stk-name").value = name;
  document.getElementById("adm-stk-sector").value = sector;
  document.getElementById("adm-stk-price").value = price;
};

window.adminDeleteStock = async function (sym) {
  if (!confirm(`Delist ${sym} from MySQL stocks catalog?`)) return;
  const res = await apiFetch("/api/admin/stocks/delete", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symbol: sym }),
  });
  if (res.success) {
    await fetchMarket(true);
    loadAdminOverviewAndTables();
    fetchBST();
    fetchGraph();
  } else {
    showPill("adm-stock-msg", res.error || "Could not delist stock.", false);
  }
};

async function fetchAdminLogs() {
  try {
    const data = await apiFetch("/api/admin/logs?limit=60");
    const tbody = document.getElementById("adm-logs-body");
    if (!tbody) return;
    if (!data.logs.length) {
      tbody.innerHTML = `<tr><td colspan="4" style="text-align:center; color:var(--text-muted); padding:1.5rem;">No audit logs yet.</td></tr>`;
      return;
    }
    tbody.innerHTML = data.logs
      .map(
        (l) => `
        <tr>
          <td style="font-family:var(--font-mono); font-size:0.73rem; color:var(--text-muted);">${escapeHtml((l.created_at || "").slice(5, 19))}</td>
          <td><strong>${escapeHtml(l.username)}</strong> <span style="font-size:0.68rem; color:var(--text-muted);">(${escapeHtml(l.role)})</span></td>
          <td><span class="badge badge-sim">${escapeHtml(l.action)}</span></td>
          <td style="font-size:0.78rem; color:var(--text-secondary);">${escapeHtml(l.details || "")}</td>
        </tr>`
      )
      .join("");
  } catch (err) {
    console.warn("Logs fetch failed:", err);
  }
}

// ============================================================================
// ADMIN LINEAR DSA LAB (LINKED LIST, FIFO QUEUE, LIFO STACK)
// ============================================================================
async function loadAdminLinearDSA() {
  if (!selectedDsaUserId && currentUser) selectedDsaUserId = currentUser.id;
  try {
    const data = await apiFetch(`/api/admin/users/portfolio?user_id=${selectedDsaUserId}`);
    document.getElementById("dsa-ll-owner").textContent = `${data.username} (Cash: $${fmtMoney(data.balance)})`;
    document.getElementById("dsa-ll-meta").textContent = `${data.size} Singly Linked List Node${data.size === 1 ? "" : "s"}`;

    // Render Linked List Node Chain
    const track = document.getElementById("ll-nodes-container");
    track.innerHTML = "";
    if (!data.holdings.length) {
      track.innerHTML = `<div style="color:var(--text-muted); font-size:0.78rem;">(Empty Linked List · HEAD -> NULL)</div>`;
    } else {
      data.holdings.forEach((h) => {
        const node = document.createElement("div");
        node.className = "chain-node-box";
        node.innerHTML = `
          <div class="chain-node-sym">${h.symbol}</div>
          <div class="chain-node-meta">${h.qty} shs · $${h.current.toFixed(2)}</div>
        `;
        track.appendChild(node);
        const arrow = document.createElement("div");
        arrow.className = "chain-node-arrow";
        arrow.textContent = "➔";
        track.appendChild(arrow);
      });
    }

    // Holdings node table (with Phase 1 UPDATE & DELETE CRUD actions)
    const tbody = document.getElementById("dsa-ll-table-body");
    if (!data.holdings.length) {
      tbody.innerHTML = `<tr><td colspan="8" style="text-align:center; color:var(--text-muted); padding:1.25rem;">This user currently holds 0 positions. Use "Linked List CREATE" above to insert a node.</td></tr>`;
    } else {
      tbody.innerHTML = data.holdings
        .map(
          (h, idx) => `
          <tr>
            <td style="font-family:var(--font-mono); color:var(--accent-cyan);">Node[${idx}]</td>
            <td><strong>${escapeHtml(h.symbol)}</strong> (${escapeHtml(h.name)})</td>
            <td><span class="sector-tag sector-${escapeHtml(h.sector)}">${escapeHtml(h.sector)}</span></td>
            <td class="text-right" style="font-family:var(--font-mono);">${h.qty}</td>
            <td class="text-right" style="font-family:var(--font-mono);">$${h.buy.toFixed(2)}</td>
            <td class="text-right" style="font-family:var(--font-mono);">$${h.current.toFixed(2)}</td>
            <td class="text-right" style="font-family:var(--font-mono); color:${h.pl >= 0 ? "var(--bull-green)" : "var(--bear-red)"};">
              ${h.pl >= 0 ? "+" : ""}$${fmtMoney(h.pl)}
            </td>
            <td class="text-center">
              <div class="action-btn-group">
                <button class="btn btn-secondary btn-sm" onclick="adminLLUpdateQty('${escapeHtml(h.symbol)}', ${h.qty})">Update</button>
                <button class="btn btn-danger btn-sm" onclick="adminLLDeleteNode('${escapeHtml(h.symbol)}')">Delete</button>
              </div>
            </td>
          </tr>`
        )
        .join("");
    }

    // FIFO Queue
    const pending = data.pending_orders || [];
    document.getElementById("order-count-badge").textContent = `${pending.length} Pending`;
    const qVisual = document.getElementById("queue-visual");
    qVisual.innerHTML = "";
    if (!pending.length) {
      qVisual.innerHTML = `<div class="queue-empty-msg">No pending orders in this user's FIFO queue.</div>`;
    } else {
      pending.forEach((o, idx) => {
        const slot = document.createElement("div");
        slot.className = "queue-slot";
        slot.innerHTML = `
          <div style="font-size:0.65rem; color:var(--text-muted);">${idx === 0 ? "FRONT (NEXT)" : `PIPE #${idx + 1}`}</div>
          <div class="${o.side === "BUY" ? "side-buy" : "side-sell"}">${o.side}</div>
          <div style="font-weight:800; font-family:var(--font-mono);">${o.qty} ${o.symbol}</div>
        `;
        qVisual.appendChild(slot);
      });
    }

    // LIFO Undo Stack
    const stContainer = document.getElementById("undo-stack-visual");
    stContainer.innerHTML = `<div class="stack-slot stack-bottom">Stack Base</div>`;
    if (!data.undo_empty && data.undo_top) {
      const topSlot = document.createElement("div");
      topSlot.className = "stack-slot";
      topSlot.innerHTML = `<strong>TOP ENTRY:</strong> <code>${data.undo_top.op}</code> ${data.undo_top.qty} <code>${data.undo_top.symbol}</code>`;
      stContainer.appendChild(topSlot);
    }
  } catch (err) {
    console.warn("Linear DSA load failed:", err);
  }
}

window.adminLLUpdateQty = async function (symbol, currentQty) {
  const raw = prompt(`Linked List UPDATE — Enter new share quantity for ${symbol}:`, currentQty);
  if (raw === null) return;
  const qErr = VALIDATORS.qty(raw);
  if (qErr) {
    showPill("dsa-ll-crud-msg", qErr, false);
    return;
  }
  const res = await apiFetch("/api/admin/portfolio/update", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: selectedDsaUserId, symbol, qty: parseInt(raw, 10) }),
  });
  if (res.success) {
    showPill("dsa-ll-crud-msg", `Linked List UPDATE: Set ${symbol} quantity to ${raw}.`, true);
    loadAdminLinearDSA();
    loadAdminOverviewAndTables();
  } else {
    showPill("dsa-ll-crud-msg", res.error || "Update failed.", false);
  }
};

window.adminLLDeleteNode = async function (symbol) {
  if (!confirm(`Linked List DELETE — Remove ${symbol} node from this user's portfolio?`)) return;
  const res = await apiFetch("/api/admin/portfolio/delete", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: selectedDsaUserId, symbol }),
  });
  if (res.success) {
    showPill("dsa-ll-crud-msg", `Linked List DELETE: Removed node ${symbol}.`, true);
    loadAdminLinearDSA();
    loadAdminOverviewAndTables();
  } else {
    showPill("dsa-ll-crud-msg", res.error || "Delete failed.", false);
  }
};

// ============================================================================
// ADMIN PHASE 2: BINARY TREE, BST & SECTOR GRAPH
// ============================================================================
async function fetchBST() {
  try {
    cachedTreeData = await apiFetch("/api/bst");
    renderActiveTreeMode();
  } catch (err) {
    console.warn("Tree fetch failed:", err);
  }
}

function renderActiveTreeMode() {
  if (!cachedTreeData) return;
  const isBST = treeViewMode === "bst";
  const btn = document.getElementById("btn-toggle-tree-mode");
  const titleEl = document.getElementById("tree-view-title");
  const subEl = document.getElementById("tree-view-sub");

  if (btn) btn.textContent = isBST ? "Show Plain Binary Tree" : "Show Binary Search Tree (BST)";
  if (titleEl) titleEl.textContent = isBST ? "Binary Search Tree (BST) Index" : "Plain Binary Tree (Level-Order Storage)";
  if (subEl) {
    subEl.textContent = isBST
      ? "Ordered by ticker symbol for O(log n) lookup (In-Order is sorted alphabetically)"
      : "Unordered level-by-level Binary Tree for structured hierarchical storage";
  }

  const rootKey = isBST ? cachedTreeData.root_key : cachedTreeData.bt_root_key;
  const inorder = isBST ? cachedTreeData.inorder : cachedTreeData.bt_inorder;
  const preorder = isBST ? cachedTreeData.preorder : cachedTreeData.bt_preorder;
  const postorder = isBST ? cachedTreeData.postorder : cachedTreeData.bt_postorder;
  const treeObj = isBST ? cachedTreeData.tree : cachedTreeData.bt_tree;

  const rootEl = document.getElementById("bst-root-key");
  if (rootEl) rootEl.textContent = rootKey || "--";
  document.getElementById("bst-inorder").textContent = (inorder || []).join(", ");
  document.getElementById("bst-preorder").textContent = (preorder || []).join(", ");
  document.getElementById("bst-postorder").textContent = (postorder || []).join(", ");
  renderBSTVisual(treeObj);
}

function renderBSTVisual(root) {
  const svg = document.getElementById("bst-svg");
  if (!svg || !root) return;
  svg.innerHTML = "";
  const width = svg.clientWidth || 550;

  function drawNode(node, x, y, dx) {
    if (!node) return;
    if (node.left) {
      const lx = x - dx;
      const ly = y + 52;
      const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
      line.setAttribute("x1", x); line.setAttribute("y1", y);
      line.setAttribute("x2", lx); line.setAttribute("y2", ly);
      line.setAttribute("stroke", "#1f304f"); line.setAttribute("stroke-width", "2");
      svg.appendChild(line);
      drawNode(node.left, lx, ly, Math.max(24, dx / 1.85));
    }
    if (node.right) {
      const rx = x + dx;
      const ry = y + 52;
      const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
      line.setAttribute("x1", x); line.setAttribute("y1", y);
      line.setAttribute("x2", rx); line.setAttribute("y2", ry);
      line.setAttribute("stroke", "#1f304f"); line.setAttribute("stroke-width", "2");
      svg.appendChild(line);
      drawNode(node.right, rx, ry, Math.max(24, dx / 1.85));
    }

    const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    circle.setAttribute("cx", x); circle.setAttribute("cy", y); circle.setAttribute("r", "16");
    circle.setAttribute("fill", "#0c1220"); circle.setAttribute("stroke", "#3b82f6"); circle.setAttribute("stroke-width", "2");
    svg.appendChild(circle);

    const text = document.createElementNS("http://www.w3.org/2000/svg", "text");
    text.setAttribute("x", x); text.setAttribute("y", y + 4);
    text.setAttribute("text-anchor", "middle"); text.setAttribute("fill", "#fff");
    text.setAttribute("font-size", "9.5px"); text.setAttribute("font-weight", "800");
    text.textContent = node.key;
    svg.appendChild(text);
  }
  drawNode(root, width / 2, 30, Math.min(140, width / 4));
}

async function fetchGraph() {
  try {
    const data = await apiFetch("/api/graph");
    renderGraphVisual(data);
    renderGraphAdjacencyList(data.adjacency_list || {});
  } catch (err) {
    console.warn("Graph fetch failed:", err);
  }
}

function renderGraphAdjacencyList(adj) {
  const tbody = document.getElementById("graph-adj-body");
  if (!tbody) return;
  const entries = Object.entries(adj).sort((a, b) => a[0].localeCompare(b[0]));
  if (!entries.length) {
    tbody.innerHTML = `<tr><td colspan="3" style="text-align:center; color:var(--text-muted); padding:1rem;">No graph vertices loaded.</td></tr>`;
    return;
  }
  tbody.innerHTML = entries
    .map(
      ([vertex, neighbors]) => `
      <tr>
        <td><strong style="font-family:var(--font-mono); color:#60a5fa;">${escapeHtml(vertex)}</strong></td>
        <td style="font-family:var(--font-mono); font-size:0.82rem; color:var(--text-secondary);">[ ${neighbors.map(escapeHtml).join(", ")} ]</td>
        <td class="text-right" style="font-family:var(--font-mono);">${neighbors.length}</td>
      </tr>`
    )
    .join("");
}

function renderGraphVisual(data) {
  const svg = document.getElementById("graph-svg");
  if (!svg || !data.nodes) return;
  svg.innerHTML = "";
  const width = svg.clientWidth || 550;
  const height = 310;

  // Dynamic radial sector layout so newly added stocks also render cleanly
  const sectorCenters = {
    Tech: { x: width * 0.25, y: height * 0.3 },
    Finance: { x: width * 0.76, y: height * 0.28 },
    Energy: { x: width * 0.76, y: height * 0.75 },
    Auto: { x: width * 0.27, y: height * 0.76 },
  };
  const sectorColors = { Tech: "#3b82f6", Finance: "#10b981", Energy: "#f59e0b", Auto: "#a855f7" };

  const grouped = {};
  data.nodes.forEach((n) => {
    grouped[n.sector] = grouped[n.sector] || [];
    grouped[n.sector].push(n);
  });

  const positions = {};
  Object.entries(grouped).forEach(([sec, list]) => {
    const c = sectorCenters[sec] || { x: width * 0.5, y: height * 0.5 };
    const radius = list.length <= 2 ? 42 : 58;
    list.forEach((n, idx) => {
      const angle = (idx / Math.max(1, list.length)) * Math.PI * 2 - Math.PI / 4;
      positions[n.id] = {
        x: Math.max(26, Math.min(width - 26, c.x + Math.cos(angle) * radius)),
        y: Math.max(26, Math.min(height - 26, c.y + Math.sin(angle) * radius)),
      };
    });
  });

  (data.edges || []).forEach((e) => {
    const p1 = positions[e.source];
    const p2 = positions[e.target];
    if (!p1 || !p2) return;
    const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
    line.setAttribute("x1", p1.x); line.setAttribute("y1", p1.y);
    line.setAttribute("x2", p2.x); line.setAttribute("y2", p2.y);
    line.setAttribute("stroke", "#1e2e4a"); line.setAttribute("stroke-width", "1.5");
    svg.appendChild(line);
  });

  data.nodes.forEach((n) => {
    const p = positions[n.id];
    if (!p) return;
    const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
    g.style.cursor = "pointer";
    g.addEventListener("click", () => {
      document.getElementById("graph-start-node").value = n.id;
      runGraphTraversal("bfs");
    });

    const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    circle.setAttribute("cx", p.x); circle.setAttribute("cy", p.y); circle.setAttribute("r", "17");
    circle.setAttribute("fill", "#0c1220");
    circle.setAttribute("stroke", sectorColors[n.sector] || "#94a3b8");
    circle.setAttribute("stroke-width", "2");

    const text = document.createElementNS("http://www.w3.org/2000/svg", "text");
    text.setAttribute("x", p.x); text.setAttribute("y", p.y + 4);
    text.setAttribute("text-anchor", "middle"); text.setAttribute("fill", "#fff");
    text.setAttribute("font-size", "9.5px"); text.setAttribute("font-weight", "800");
    text.textContent = n.id;

    g.appendChild(circle);
    g.appendChild(text);
    svg.appendChild(g);
  });
}

async function runGraphTraversal(algo) {
  const symbol = document.getElementById("graph-start-node").value;
  if (!symbol) return;
  const res = await apiFetch("/api/graph/traverse", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symbol, algorithm: algo }),
  });
  const info = document.getElementById("graph-traversal-info");
  info.style.display = "block";
  info.innerHTML = `
    <strong>${res.algorithm} from ${res.start}:</strong>
    <span style="color:#60a5fa; font-family:var(--font-mono); margin-left:0.4rem;">${(res.path || []).join(" ➔ ")}</span>
  `;
}

async function runLiveSearchCompare() {
  const symbol = (document.getElementById("p3-search-symbol")?.value || "").trim().toUpperCase();
  const box = document.getElementById("p3-search-compare-box");
  if (!box) return;
  const err = VALIDATORS.symbol(symbol);
  if (err) {
    box.innerHTML = `<span style="color:var(--bear-red)">${escapeHtml(err)}</span>`;
    return;
  }
  const res = await apiFetch("/api/search/compare", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symbol }),
  });
  if (!res.success) {
    box.innerHTML = `<span style="color:var(--bear-red)">${escapeHtml(res.error || "Search failed.")}</span>`;
    return;
  }
  const statusTxt = res.found
    ? `<span style="color:var(--bull-green); font-weight:700;">FOUND ${escapeHtml(res.stock.symbol)} ($${res.stock.price.toFixed(2)}) at sorted index ${res.binary.index}</span>`
    : `<span style="color:var(--bear-red); font-weight:700;">NOT FOUND in ${res.total} stocks</span>`;
  box.innerHTML = `
    <div style="margin-bottom:0.45rem;">Result for <strong>${escapeHtml(res.symbol)}</strong>: ${statusTxt}</div>
    <div style="font-size:0.82rem; margin-bottom:0.3rem;">
      <strong>Linear Search O(n):</strong> ${res.linear.comparisons} comparison(s) · Path: <code>${res.linear.steps.map(escapeHtml).join(" ➔ ")}</code>
    </div>
    <div style="font-size:0.82rem; color:var(--bull-green);">
      <strong>Binary Search O(log n):</strong> ${res.binary.comparisons} comparison(s) · Path: <code>${res.binary.steps.map(escapeHtml).join(" ➔ ")}</code>
    </div>
  `;
}

async function runAllPhasesSelfTest() {
  const btn = document.getElementById("btn-run-selftest");
  const badge = document.getElementById("selftest-summary-badge");
  const tbody = document.getElementById("selftest-results-body");
  if (btn) { btn.disabled = true; btn.textContent = "Running Verification..."; }
  try {
    const res = await apiFetch("/api/admin/selftest");
    if (badge) {
      badge.className = `badge ${res.all_passed ? "badge-live" : "badge-disabled"}`;
      badge.textContent = `${res.passed_count} / ${res.total} Phases Passed`;
    }
    if (tbody) {
      tbody.innerHTML = (res.checks || [])
        .map(
          (c) => `
          <tr>
            <td><strong>${escapeHtml(c.phase)}</strong></td>
            <td>${escapeHtml(c.name)}</td>
            <td style="font-family:var(--font-mono); font-size:0.78rem; color:var(--text-secondary);">${escapeHtml(c.detail)}</td>
            <td class="text-right" style="font-family:var(--font-mono);">${c.time_ms} ms</td>
            <td class="text-center"><span class="badge ${c.passed ? "badge-live" : "badge-disabled"}">${c.passed ? "PASSED" : "FAILED"}</span></td>
          </tr>`
        )
        .join("");
    }
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = "✅ Run All 4 Phases Verification"; }
  }
}

// ============================================================================
// ADMIN BENCHMARKS, GREEDY LAB & MARKET SCREENER
// ============================================================================
async function runBenchmark() {
  const n = document.getElementById("benchmark-n").value;
  const btn = document.getElementById("btn-run-benchmark");
  btn.textContent = "Profiling...";
  btn.disabled = true;
  try {
    const res = await apiFetch("/api/benchmark", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ n }),
    });
    document.getElementById("bench-insertion-time").textContent = `${res.sorting["Insertion Sort"].time_ms} ms`;
    document.getElementById("bench-merge-time").textContent = `${res.sorting["Merge Sort"].time_ms} ms`;
    document.getElementById("bench-quick-time").textContent = `${res.sorting["Quick Sort"].time_ms} ms`;
    document.getElementById("bench-linear-time").textContent = `${res.searching.linear_ms} ms`;
    document.getElementById("bench-binary-time").textContent = `${res.searching.binary_ms} ms`;
    document.getElementById("bench-speedup-banner").innerHTML =
      `⚡ Binary Search O(log n) was <strong>${res.searching.speedup}x FASTER</strong> than Linear Scan on ${res.n} sorted items!`;
  } finally {
    btn.textContent = "⚡ Run Latency Benchmark";
    btn.disabled = false;
  }
}

async function fetchAdminGreedy(symbol) {
  if (!symbol) return;
  try {
    const data = await apiFetch(`/api/greedy?symbol=${encodeURIComponent(symbol)}`);
    if (data.error) return;
    document.getElementById("greedy-chart-title").textContent = `${data.symbol} (${data.name}) — Greedy O(n) Momentum`;
    document.getElementById("greedy-total-profit").textContent = `Max Profit: +$${data.max_profit.toFixed(2)} / Share`;
    drawSignalsChart("greedy-canvas", data.prices, data.trades);

    const tbody = document.getElementById("greedy-trades-body");
    if (!data.trades.length) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:var(--text-muted); padding:1rem;">No profitable trades in current window.</td></tr>`;
    } else {
      tbody.innerHTML = data.trades
        .map(
          (t, i) => `
          <tr>
            <td>#${i + 1}</td>
            <td style="font-family:var(--font-mono);">Tick ${t.buy_idx}</td>
            <td class="text-right" style="font-family:var(--font-mono);">$${t.buy_price.toFixed(2)}</td>
            <td style="font-family:var(--font-mono);">Tick ${t.sell_idx}</td>
            <td class="text-right" style="font-family:var(--font-mono);">$${t.sell_price.toFixed(2)}</td>
            <td class="text-right" style="color:var(--bull-green); font-family:var(--font-mono); font-weight:800;">+$${t.profit.toFixed(2)}</td>
          </tr>`
        )
        .join("");
    }
  } catch (err) {
    console.warn("Greedy fetch failed:", err);
  }
}

function renderAdminStockCards(stocks) {
  const container = document.getElementById("admin-stock-cards");
  if (!container) return;
  container.innerHTML = stocks
    .map((s) => {
      const isUp = s.change >= 0;
      const arrow = isUp ? "▲" : "▼";
      return `
        <div class="stock-card">
          <div class="stock-card-top">
            <div class="stock-identity">
              <div class="company-avatar avatar-${s.sector}">${s.symbol.slice(0, 2)}</div>
              <div class="stock-sym-group">
                <span class="stock-symbol">${s.symbol}</span>
                <span class="stock-name">${s.name}</span>
              </div>
            </div>
            <span class="sector-tag sector-${s.sector}">${s.sector}</span>
          </div>
          <div class="stock-price-block">
            <div class="stock-price">$${s.price.toFixed(2)}</div>
            <div class="stock-change-pill ${isUp ? "up" : "down"}">${arrow} ${Math.abs(s.change).toFixed(2)}%</div>
          </div>
          <div class="sparkline-wrap">${generateSparkline(s.history || [s.price], isUp)}</div>
          <div class="stock-metrics-row">
            <span>High: <strong>$${(s.high || s.price).toFixed(2)}</strong></span>
            <span>Low: <strong>$${(s.low || s.price).toFixed(2)}</strong></span>
            <span>Vol: <strong>${s.volume || "32.1M"}</strong></span>
          </div>
        </div>
      `;
    })
    .join("");
}

// ============================================================================
// SHARED CANVAS CHART RENDERER (Customer Analysis & Admin Greedy Lab)
// ============================================================================
function drawSignalsChart(canvasId, prices, trades) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !prices || prices.length < 2) return;
  const ctx = canvas.getContext("2d");

  const rect = canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  const w = rect.width || 750;
  const h = rect.height || 320;
  canvas.width = w * dpr;
  canvas.height = h * dpr;
  ctx.scale(dpr, dpr);

  const pad = { top: 35, right: 35, bottom: 45, left: 65 };
  ctx.clearRect(0, 0, w, h);

  const minP = Math.min(...prices) * 0.985;
  const maxP = Math.max(...prices) * 1.015;
  const rangeP = maxP - minP || 1;

  const getX = (idx) => pad.left + (idx / (prices.length - 1)) * (w - pad.left - pad.right);
  const getY = (val) => pad.top + (1 - (val - minP) / rangeP) * (h - pad.top - pad.bottom);

  // Grid lines
  ctx.strokeStyle = "rgba(255, 255, 255, 0.05)";
  ctx.lineWidth = 1;
  ctx.setLineDash([4, 4]);
  for (let i = 0; i <= 5; i++) {
    const val = minP + (i / 5) * rangeP;
    const y = getY(val);
    ctx.beginPath();
    ctx.moveTo(pad.left, y);
    ctx.lineTo(w - pad.right, y);
    ctx.stroke();

    ctx.fillStyle = "#64748b";
    ctx.font = "10px 'JetBrains Mono', monospace";
    ctx.textAlign = "right";
    ctx.fillText(`$${val.toFixed(2)}`, pad.left - 10, y + 3.5);
  }
  ctx.setLineDash([]); // Reset dash

  // Gradient fill under curve
  const grad = ctx.createLinearGradient(0, pad.top, 0, h - pad.bottom);
  grad.addColorStop(0, "rgba(56, 189, 248, 0.32)");
  grad.addColorStop(0.5, "rgba(37, 99, 235, 0.15)");
  grad.addColorStop(1, "rgba(15, 23, 42, 0.0)");

  ctx.beginPath();
  prices.forEach((p, i) => {
    const x = getX(i);
    const y = getY(p);
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.lineTo(getX(prices.length - 1), h - pad.bottom);
  ctx.lineTo(getX(0), h - pad.bottom);
  ctx.closePath();
  ctx.fillStyle = grad;
  ctx.fill();

  // Price stroke with glow
  ctx.save();
  ctx.shadowColor = "rgba(56, 189, 248, 0.6)";
  ctx.shadowBlur = 10;
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  prices.forEach((p, i) => {
    const x = getX(i);
    const y = getY(p);
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();
  ctx.restore();

  // Current Price Latest Marker
  if (prices.length > 0) {
    const lastIdx = prices.length - 1;
    const lastP = prices[lastIdx];
    const lx = getX(lastIdx);
    const ly = getY(lastP);

    // Latest price horizontal dotted reference line
    ctx.save();
    ctx.strokeStyle = "rgba(56, 189, 248, 0.4)";
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 3]);
    ctx.beginPath();
    ctx.moveTo(pad.left, ly);
    ctx.lineTo(w - pad.right, ly);
    ctx.stroke();
    ctx.restore();

    // Glowing dot at latest price
    ctx.save();
    ctx.fillStyle = "rgba(56, 189, 248, 0.25)";
    ctx.beginPath();
    ctx.arc(lx, ly, 10, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "#38bdf8";
    ctx.beginPath();
    ctx.arc(lx, ly, 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  // Helper function to draw rounded pill badges for Buy/Sell
  function drawSignalBadge(x, y, text, isBuy) {
    const bw = 50;
    const bh = 18;
    const rx = x - bw / 2;
    const ry = isBuy ? y + 8 : y - 26;
    const radius = 9;

    ctx.save();
    ctx.fillStyle = isBuy ? "rgba(16, 185, 129, 0.95)" : "rgba(244, 63, 94, 0.95)";
    ctx.shadowColor = isBuy ? "rgba(16, 185, 129, 0.6)" : "rgba(244, 63, 94, 0.6)";
    ctx.shadowBlur = 8;

    // Draw rounded rect
    ctx.beginPath();
    ctx.moveTo(rx + radius, ry);
    ctx.lineTo(rx + bw - radius, ry);
    ctx.quadraticCurveTo(rx + bw, ry, rx + bw, ry + radius);
    ctx.lineTo(rx + bw, ry + bh - radius);
    ctx.quadraticCurveTo(rx + bw, ry + bh, rx + bw - radius, ry + bh);
    ctx.lineTo(rx + radius, ry + bh);
    ctx.quadraticCurveTo(rx, ry + bh, rx, ry + bh - radius);
    ctx.lineTo(rx, ry + radius);
    ctx.quadraticCurveTo(rx, ry, rx + radius, ry);
    ctx.closePath();
    ctx.fill();

    // Draw text
    ctx.fillStyle = "#ffffff";
    ctx.font = "bold 9px 'Inter', sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText((isBuy ? "▲ " : "▼ ") + text, x, ry + bh / 2);
    ctx.restore();
  }

  (trades || []).forEach((t) => {
    const bx = getX(t.buy_idx);
    const by = getY(t.buy_price);
    drawSignalBadge(bx, by, "BUY", true);

    const sx = getX(t.sell_idx);
    const sy = getY(t.sell_price);
    drawSignalBadge(sx, sy, "SELL", false);
  });
}

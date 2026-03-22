/* ========================================================
   Lakshmi Chits — Main Application Logic
   ======================================================== */

// --- State ---
let currentPage = 'dashboard';
let currentSector = 'Technology';
let currentWatchlistId = null;
let watchlists = [];
let sectorsLoaded = {};

// --- Initialization ---
document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initSearch();
    loadDashboard();
});

// ========================
// NAVIGATION
// ========================
function initNavigation() {
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const page = item.dataset.page;
            navigateTo(page);
        });
    });

    const toggle = document.getElementById('menu-toggle');
    toggle.addEventListener('click', () => {
        document.getElementById('sidebar').classList.toggle('open');
    });
}

function navigateTo(page) {
    currentPage = page;

    // Update nav
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    document.querySelector(`[data-page="${page}"]`).classList.add('active');

    // Update page visibility
    document.querySelectorAll('.page').forEach(p => p.classList.add('hidden'));
    document.getElementById(`page-${page}`).classList.remove('hidden');

    // Update title
    const titles = {
        dashboard: 'Dashboard',
        scanner: 'Sector Scanner',
        watchlists: 'Watchlists',
        news: 'News Feed',
        settings: 'Settings',
    };
    document.getElementById('page-title').textContent = titles[page] || 'Dashboard';

    // Load page data
    if (page === 'dashboard') loadDashboard();
    else if (page === 'scanner') loadScanner();
    else if (page === 'watchlists') loadWatchlists();
    else if (page === 'news') loadNewsFeed();
    else if (page === 'settings') loadSettings();

    // Close mobile sidebar
    document.getElementById('sidebar').classList.remove('open');
}

// ========================
// SEARCH
// ========================
function initSearch() {
    const input = document.getElementById('global-search');
    const results = document.getElementById('search-results');

    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            const val = input.value.trim().toUpperCase();
            if (val) {
                openStockDetail(val);
                input.value = '';
                results.classList.add('hidden');
            }
        }
    });

    input.addEventListener('input', () => {
        const val = input.value.trim().toUpperCase();
        if (val.length >= 1) {
            results.innerHTML = `
                <div class="search-result-item" onclick="openStockDetail('${val}'); document.getElementById('global-search').value=''; document.getElementById('search-results').classList.add('hidden');">
                    <span>🔍 Search <strong>${val}</strong></span>
                    <span style="color:var(--text-muted);font-size:11px;">Press Enter</span>
                </div>`;
            results.classList.remove('hidden');
        } else {
            results.classList.add('hidden');
        }
    });

    document.addEventListener('click', (e) => {
        if (!e.target.closest('.search-wrapper')) results.classList.add('hidden');
    });
}

// ========================
// DASHBOARD
// ========================
async function loadDashboard() {
    try {
        const data = await api.getDashboardSummary();

        document.getElementById('total-buy').textContent = data.total_buy || 0;
        document.getElementById('total-sell').textContent = data.total_sell || 0;
        document.getElementById('total-tracked').textContent = data.total_tracked || 0;

        // Market indices
        const indicesHtml = (data.market_indices || []).map(idx => `
            <div class="index-card">
                <div class="index-name">${idx.name}</div>
                <div class="index-price">${formatNumber(idx.price)}</div>
                <div class="index-change ${idx.change >= 0 ? 'text-green' : 'text-red'}">
                    ${idx.change >= 0 ? '▲' : '▼'} ${Math.abs(idx.change).toFixed(2)}%
                </div>
            </div>`).join('');
        document.getElementById('market-indices').innerHTML = indicesHtml || '<div class="text-muted">Loading market data...</div>';

        // Top BUY signals
        const buyHtml = (data.top_buy || []).map(s => signalRow(s)).join('');
        document.getElementById('top-buy-list').innerHTML = buyHtml || '<div class="text-muted">No BUY signals found</div>';

        // Top SELL signals
        const sellHtml = (data.top_sell || []).map(s => signalRow(s)).join('');
        document.getElementById('top-sell-list').innerHTML = sellHtml || '<div class="text-muted">No SELL signals found</div>';
    } catch (e) {
        document.getElementById('top-buy-list').innerHTML = '<div class="text-muted">Error loading data. Backend may be starting up...</div>';
    }
}

function signalRow(s) {
    return `
        <div class="signal-row" onclick="openStockDetail('${s.ticker}')">
            <span class="signal-ticker">${s.ticker}</span>
            <span class="signal-name">${s.company_name || ''}</span>
            <span class="signal-price ${s.price_change >= 0 ? 'text-green' : 'text-red'}">$${(s.current_price || 0).toFixed(2)}</span>
            <span class="zone-badge zone-${(s.zone || 'watch').toLowerCase()}">${s.zone}</span>
        </div>`;
}

// ========================
// SCANNER
// ========================
const ALL_SECTORS = [
    'Technology', 'Healthcare', 'Financials', 'Consumer Discretionary',
    'Consumer Staples', 'Industrials', 'Energy', 'Utilities',
    'Real Estate', 'Materials', 'Communication Services'
];

async function loadScanner() {
    // Render sector tabs
    const tabsHtml = ALL_SECTORS.map(s => `
        <button class="sector-tab ${s === currentSector ? 'active' : ''}" onclick="selectSector('${s}')">${s}</button>
    `).join('');
    document.getElementById('sector-tabs').innerHTML = tabsHtml;

    loadSectorData(currentSector);
}

function selectSector(sector) {
    currentSector = sector;
    document.querySelectorAll('.sector-tab').forEach(t => t.classList.remove('active'));
    document.querySelector(`.sector-tab[onclick="selectSector('${sector}')"]`).classList.add('active');
    loadSectorData(sector);
}

async function loadSectorData(sector) {
    const tbody = document.getElementById('scanner-tbody');
    tbody.innerHTML = '<tr><td colspan="12" class="loading-shimmer">Loading sector data...</td></tr>';

    try {
        const data = await api.scanSector(sector);
        const stocks = data.stocks || [];

        if (stocks.length === 0) {
            tbody.innerHTML = '<tr><td colspan="12" class="text-muted">No data available</td></tr>';
            return;
        }

        tbody.innerHTML = stocks.map(s => `
            <tr class="row-${(s.zone || 'watch').toLowerCase()}" onclick="openStockDetail('${s.ticker}')">
                <td class="ticker-cell">${s.ticker}</td>
                <td>${truncate(s.company_name, 20)}</td>
                <td>$${(s.current_price || 0).toFixed(2)}</td>
                <td>${formatMetric(s.pe_trailing, 1)}</td>
                <td>${formatMetric(s.eps_trailing, 2)}</td>
                <td>${formatPercent(s.roe)}</td>
                <td>${formatMetric(s.debt_to_equity, 0)}</td>
                <td>${formatCompact(s.free_cash_flow)}</td>
                <td class="${rsiColor(s.rsi)}">${s.rsi != null ? s.rsi.toFixed(1) : '—'}</td>
                <td><span class="zone-badge zone-${s.macd_signal === 'bullish' ? 'buy' : s.macd_signal === 'bearish' ? 'sell' : 'watch'}">${s.macd_signal || '—'}</span></td>
                <td>${s.analyst_consensus || '—'}</td>
                <td><span class="zone-badge zone-${(s.zone || 'watch').toLowerCase()}">${s.zone}</span></td>
            </tr>`).join('');
    } catch (e) {
        tbody.innerHTML = '<tr><td colspan="12" class="text-muted">Error loading data</td></tr>';
    }
}

async function refreshAllSectors() {
    const btn = document.getElementById('refresh-all-btn');
    btn.textContent = '⏳ Refreshing...';
    btn.disabled = true;
    try {
        await api.refreshAll();
        toast('All sectors refreshed!', 'success');
        loadSectorData(currentSector);
    } catch (e) {
        toast('Refresh failed', 'error');
    }
    btn.textContent = '🔄 Refresh All';
    btn.disabled = false;
}

// ========================
// WATCHLISTS
// ========================
async function loadWatchlists() {
    try {
        watchlists = await api.getWatchlists();

        const tabsHtml = watchlists.map(wl => `
            <button class="watchlist-tab ${wl.id === currentWatchlistId ? 'active' : ''}"
                    onclick="selectWatchlist(${wl.id})">${wl.name} (${wl.stock_count})</button>
        `).join('');
        document.getElementById('watchlist-tabs').innerHTML = tabsHtml;

        if (watchlists.length > 0 && !currentWatchlistId) {
            selectWatchlist(watchlists[0].id);
        } else if (currentWatchlistId) {
            loadWatchlistStocks(currentWatchlistId);
        }
    } catch (e) {
        document.getElementById('watchlist-tabs').innerHTML = '<span class="text-muted">Error loading watchlists</span>';
    }
}

function selectWatchlist(id) {
    currentWatchlistId = id;
    document.querySelectorAll('.watchlist-tab').forEach(t => t.classList.remove('active'));
    const tabs = document.querySelectorAll('.watchlist-tab');
    tabs.forEach(t => {
        if (t.getAttribute('onclick') === `selectWatchlist(${id})`) t.classList.add('active');
    });
    loadWatchlistStocks(id);
}

async function loadWatchlistStocks(id) {
    const tbody = document.getElementById('watchlist-tbody');
    tbody.innerHTML = '<tr><td colspan="10" class="loading-shimmer">Loading watchlist...</td></tr>';

    try {
        const stocks = await api.getWatchlistStocks(id);
        if (stocks.length === 0) {
            tbody.innerHTML = '<tr><td colspan="10" class="text-muted">No stocks in this watchlist. Add tickers above.</td></tr>';
            return;
        }

        tbody.innerHTML = stocks.map(s => `
            <tr class="row-${(s.zone || 'watch').toLowerCase()}" onclick="openStockDetail('${s.ticker}')">
                <td class="ticker-cell">${s.ticker}</td>
                <td>${truncate(s.company_name, 20)}</td>
                <td>$${(s.current_price || 0).toFixed(2)}</td>
                <td class="${(s.price_change || 0) >= 0 ? 'text-green' : 'text-red'}">${(s.price_change || 0).toFixed(2)}%</td>
                <td>${formatMetric(s.pe_trailing, 1)}</td>
                <td class="${rsiColor(s.rsi)}">${s.rsi != null ? s.rsi.toFixed(1) : '—'}</td>
                <td>${s.analyst_consensus || '—'}</td>
                <td><span class="zone-badge zone-${(s.zone || 'watch').toLowerCase()}">${s.zone}</span></td>
                <td style="font-size:11px;color:var(--text-muted)">${formatDate(s.added_at)}</td>
                <td><button class="btn btn-sm btn-danger" onclick="event.stopPropagation(); removeFromWatchlist(${id}, '${s.ticker}')">✕</button></td>
            </tr>`).join('');
    } catch (e) {
        tbody.innerHTML = '<tr><td colspan="10" class="text-muted">Error loading stocks</td></tr>';
    }
}

async function addTickerToWatchlist() {
    const input = document.getElementById('add-ticker-input');
    const ticker = input.value.trim().toUpperCase();
    if (!ticker || !currentWatchlistId) return;

    try {
        await api.addStockToWatchlist(currentWatchlistId, ticker);
        toast(`${ticker} added to watchlist!`, 'success');
        input.value = '';
        loadWatchlistStocks(currentWatchlistId);
        loadWatchlists(); // refresh counts
    } catch (e) {
        toast('Failed to add stock. It may already be in the watchlist.', 'error');
    }
}

async function removeFromWatchlist(wlId, ticker) {
    try {
        await api.removeStockFromWatchlist(wlId, ticker);
        toast(`${ticker} removed`, 'info');
        loadWatchlistStocks(wlId);
        loadWatchlists();
    } catch (e) {
        toast('Failed to remove stock', 'error');
    }
}

function showCreateWatchlistModal() {
    const body = document.getElementById('generic-modal-body');
    body.innerHTML = `
        <div class="confirm-dialog">
            <h3>Create New Watchlist</h3>
            <div class="form-group">
                <input type="text" id="new-wl-name" placeholder="Watchlist name" style="width:100%;padding:10px;background:var(--bg-input);border:1px solid var(--border);border-radius:6px;color:var(--text-primary);font-size:14px;">
            </div>
            <div class="confirm-actions" style="margin-top:16px;">
                <button class="btn btn-gold" onclick="createWatchlistSubmit()">Create</button>
                <button class="btn btn-outline" onclick="closeGenericModal()">Cancel</button>
            </div>
        </div>`;
    document.getElementById('generic-modal').classList.remove('hidden');
    setTimeout(() => document.getElementById('new-wl-name').focus(), 100);
}

async function createWatchlistSubmit() {
    const name = document.getElementById('new-wl-name').value.trim();
    if (!name) return;
    try {
        await api.createWatchlist(name);
        toast(`"${name}" created!`, 'success');
        closeGenericModal();
        loadWatchlists();
    } catch (e) {
        toast('Failed to create watchlist', 'error');
    }
}

function showDeleteWatchlistConfirm() {
    if (!currentWatchlistId) return;
    const wl = watchlists.find(w => w.id === currentWatchlistId);
    const body = document.getElementById('generic-modal-body');
    body.innerHTML = `
        <div class="confirm-dialog">
            <h3>Delete Watchlist</h3>
            <p>Are you sure you want to delete "<strong>${wl ? wl.name : ''}</strong>"? This cannot be undone.</p>
            <div class="confirm-actions">
                <button class="btn btn-danger" onclick="deleteWatchlistConfirmed()">Delete</button>
                <button class="btn btn-outline" onclick="closeGenericModal()">Cancel</button>
            </div>
        </div>`;
    document.getElementById('generic-modal').classList.remove('hidden');
}

async function deleteWatchlistConfirmed() {
    try {
        await api.deleteWatchlist(currentWatchlistId);
        toast('Watchlist deleted', 'info');
        currentWatchlistId = null;
        closeGenericModal();
        loadWatchlists();
    } catch (e) {
        toast('Failed to delete watchlist', 'error');
    }
}

function closeGenericModal() {
    document.getElementById('generic-modal').classList.add('hidden');
}

// ========================
// NEWS FEED
// ========================
async function loadNewsFeed() {
    const container = document.getElementById('news-feed');
    container.innerHTML = '<div class="loading-shimmer">Loading news from all tracked stocks...</div>';

    try {
        const allNews = [];
        // Fetch news for first few stocks of each sector to aggregate
        const sectors = ALL_SECTORS.slice(0, 3); // Limit to avoid too many requests
        for (const sector of sectors) {
            const data = await api.scanSector(sector);
            for (const stock of (data.stocks || []).slice(0, 3)) {
                try {
                    const detail = await api.getStock(stock.ticker);
                    const news = detail.news || [];
                    news.forEach(n => allNews.push({ ...n, ticker: stock.ticker }));
                } catch (e) { /* skip */ }
            }
        }

        // Sort by recency (simple heuristic)
        allNews.sort((a, b) => {
            const aMin = parseTimeAgo(a.time_ago);
            const bMin = parseTimeAgo(b.time_ago);
            return aMin - bMin;
        });

        if (allNews.length === 0) {
            container.innerHTML = '<div class="text-muted">No news available. Try refreshing data first.</div>';
            return;
        }

        container.innerHTML = allNews.slice(0, 30).map(n => `
            <div class="news-item">
                <div class="news-ticker">${n.ticker}</div>
                <div class="news-title"><a href="${n.link}" target="_blank" rel="noopener">${n.title}</a></div>
                <div class="news-meta">
                    <span>${n.source || 'Unknown'}</span>
                    <span>${n.time_ago || ''}</span>
                </div>
            </div>`).join('');
    } catch (e) {
        container.innerHTML = '<div class="text-muted">Error loading news feed</div>';
    }
}

function parseTimeAgo(str) {
    if (!str) return 999999;
    const match = str.match(/(\d+)([mhd])/);
    if (!match) return 999999;
    const val = parseInt(match[1]);
    const unit = match[2];
    if (unit === 'm') return val;
    if (unit === 'h') return val * 60;
    if (unit === 'd') return val * 1440;
    return 999999;
}

// ========================
// SETTINGS
// ========================
async function loadSettings() {
    try {
        const settings = await api.getSettings();
        document.getElementById('setting-alert-enabled').value = settings.alert_enabled || 'true';
        document.getElementById('setting-alert-email').value = settings.alert_to_email || '';
        document.getElementById('setting-morning-time').value = settings.alert_morning_time || '09:00';
        document.getElementById('setting-afternoon-time').value = settings.alert_afternoon_time || '15:00';
        document.getElementById('setting-default-sector').value = settings.default_sector || 'Technology';
        document.getElementById('setting-chart-timeframe').value = settings.default_chart_timeframe || '1D';
    } catch (e) {
        toast('Failed to load settings', 'error');
    }
}

async function saveSettings() {
    try {
        await api.updateSettings({
            alert_enabled: document.getElementById('setting-alert-enabled').value,
            alert_to_email: document.getElementById('setting-alert-email').value,
            alert_morning_time: document.getElementById('setting-morning-time').value,
            alert_afternoon_time: document.getElementById('setting-afternoon-time').value,
            default_sector: document.getElementById('setting-default-sector').value,
            default_chart_timeframe: document.getElementById('setting-chart-timeframe').value,
        });
        toast('Settings saved!', 'success');
    } catch (e) {
        toast('Failed to save settings', 'error');
    }
}

async function clearCache() {
    try {
        await api.clearCache();
        toast('Cache cleared! Data will refresh on next load.', 'success');
    } catch (e) {
        toast('Failed to clear cache', 'error');
    }
}

async function sendTestAlert() {
    try {
        toast('Sending alert...', 'info');
        const result = await api.sendAlert();
        toast(`Alert ${result.status}. BUY: ${result.buy_count}, SELL: ${result.sell_count}`, 'success');
    } catch (e) {
        toast('Failed to send alert', 'error');
    }
}

// ========================
// STOCK DETAIL MODAL
// ========================
async function openStockDetail(ticker) {
    ticker = ticker.toUpperCase();
    const modal = document.getElementById('stock-detail-modal');
    const content = document.getElementById('stock-detail-content');

    modal.classList.remove('hidden');
    content.innerHTML = '<div class="loading-shimmer" style="height:400px;display:flex;align-items:center;justify-content:center;font-size:16px;">Loading data for ' + ticker + '...</div>';

    try {
        const data = await api.getStock(ticker);
        content.innerHTML = buildStockDetailHTML(data, ticker);
    } catch (e) {
        content.innerHTML = `<div style="padding:40px;text-align:center;"><h3>Could not load data for ${ticker}</h3><p class="text-muted">The ticker may be invalid or data is unavailable.</p></div>`;
    }
}

function closeStockDetail() {
    document.getElementById('stock-detail-modal').classList.add('hidden');
}

function buildStockDetailHTML(data, ticker) {
    const info = data.info || {};
    const tech = data.technicals || {};
    const analyst = data.analyst || {};
    const news = data.news || [];
    const fundamentals = data.fundamentals || {};
    const tvSymbol = data.tradingview_symbol || ticker;
    const lastUpdated = data.last_updated || {};

    const priceChange = info.price_change || 0;
    const changeClass = priceChange >= 0 ? 'text-green' : 'text-red';
    const changeIcon = priceChange >= 0 ? '▲' : '▼';

    let html = `
    <!-- Header -->
    <div class="detail-header">
        <div class="detail-header-top">
            <div>
                <div class="detail-ticker">${ticker}</div>
                <div class="detail-company">${info.company_name || ticker}</div>
            </div>
            <div>
                <div class="detail-price">$${(info.current_price || 0).toFixed(2)}</div>
                <div class="detail-change ${changeClass}">${changeIcon} ${Math.abs(priceChange).toFixed(2)}% today</div>
            </div>
        </div>
        <div class="detail-meta">
            <div class="detail-meta-item">Sector: <span>${info.sector || 'N/A'}</span></div>
            <div class="detail-meta-item">Mkt Cap: <span>${formatCompact(info.market_cap)}</span></div>
            <div class="detail-meta-item">52W H/L: <span>$${(info.fifty_two_week_high || 0).toFixed(2)} / $${(info.fifty_two_week_low || 0).toFixed(2)}</span></div>
            <div class="detail-meta-item">Beta: <span>${(info.beta || 0).toFixed(2)}</span></div>
            <div class="detail-meta-item" style="margin-left:auto;font-size:10px;color:var(--text-muted)">Updated: ${lastUpdated.info || 'N/A'}</div>
        </div>
    </div>

    <div class="detail-body">
        <!-- Add to Watchlist -->
        <div class="add-watchlist-bar">
            <span style="font-size:13px;font-weight:600;color:var(--text-secondary);white-space:nowrap;">Add to Watchlist:</span>
            <select id="detail-wl-select">
                ${watchlists.map(wl => `<option value="${wl.id}">${wl.name}</option>`).join('')}
            </select>
            <button class="btn btn-sm btn-gold" onclick="addToWatchlistFromDetail('${ticker}')">⭐ Add</button>
            <button class="btn btn-sm btn-outline" onclick="refreshStockDetail('${ticker}')">🔄 Refresh</button>
        </div>

        <!-- TradingView Chart -->
        <div class="detail-chart-wrapper">
            <iframe src="https://s.tradingview.com/widgetembed/?symbol=${tvSymbol}&interval=D&hidesidetoolbar=1&symboledit=1&saveimage=0&toolbarbg=0a0e1a&theme=dark&style=1&timezone=exchange&withdateranges=1&hide_top_toolbar=0&hide_legend=0&allow_symbol_change=1&locale=en&colorTheme=dark&width=100%25&height=100%25" allowtransparency="true" frameborder="0" allowfullscreen></iframe>
        </div>

        <!-- Key Metrics Cards -->
        <h3 style="color:var(--text-gold);margin-bottom:12px;font-size:14px;">Key Metrics</h3>
        <div class="metrics-grid">
            ${metricCard('EPS (TTM)', info.eps_trailing, v => v > 0 ? 'good' : v < 0 ? 'bad' : 'neutral', 2)}
            ${metricCard('Forward EPS', info.eps_forward, v => v > 0 ? 'good' : 'neutral', 2)}
            ${metricCard('P/E (TTM)', info.pe_trailing, v => v > 0 && v < 30 ? 'good' : v >= 30 ? 'bad' : 'neutral', 1)}
            ${metricCard('Forward P/E', info.pe_forward, v => v > 0 && v < 25 ? 'good' : 'neutral', 1)}
            ${metricCard('ROE', info.roe, v => v > 0.15 ? 'good' : v < 0.05 ? 'bad' : 'neutral', null, v => (v * 100).toFixed(1) + '%')}
            ${metricCard('D/E Ratio', info.debt_to_equity, v => v < 100 ? 'good' : v > 200 ? 'bad' : 'neutral', 0)}
            ${metricCard('FCF', info.free_cash_flow, v => v > 0 ? 'good' : 'bad', null, v => formatCompact(v))}
            ${metricCard('Beta', info.beta, v => v >= 0.8 && v <= 1.2 ? 'good' : 'neutral', 2)}
        </div>

        <!-- Technical Indicators -->
        <h3 style="color:var(--text-gold);margin-bottom:12px;font-size:14px;">Technical Indicators</h3>
        <div class="tech-grid">
            <!-- RSI Gauge -->
            <div class="rsi-gauge">
                <div class="rsi-label">RSI (14)</div>
                <div class="rsi-value ${rsiColor(tech.rsi?.current)}">${tech.rsi?.current != null ? tech.rsi.current.toFixed(1) : '—'}</div>
                <div style="font-size:12px;font-weight:600;color:${tech.ob_os_flag === 'overbought' ? 'var(--red)' : tech.ob_os_flag === 'oversold' ? 'var(--green)' : 'var(--text-muted)'}">${(tech.ob_os_flag || 'neutral').toUpperCase()}</div>
                <div class="rsi-bar">
                    <div class="rsi-marker" style="left:${Math.min(100, Math.max(0, tech.rsi?.current || 50))}%"></div>
                </div>
                <div style="display:flex;justify-content:space-between;font-size:10px;color:var(--text-muted);margin-top:4px;">
                    <span>Oversold (30)</span><span>Overbought (70)</span>
                </div>
            </div>

            <!-- MACD -->
            <div style="background:var(--bg-card);border-radius:var(--radius);border:1px solid var(--border);padding:14px;">
                <div style="font-size:11px;font-weight:700;text-transform:uppercase;color:var(--text-muted);margin-bottom:8px;">MACD (12/26/9)</div>
                <div style="display:flex;gap:16px;margin-bottom:8px;">
                    <div><span style="color:var(--text-muted);font-size:11px;">MACD:</span> <span style="font-weight:700;">${tech.macd?.current_macd != null ? tech.macd.current_macd.toFixed(4) : '—'}</span></div>
                    <div><span style="color:var(--text-muted);font-size:11px;">Signal:</span> <span style="font-weight:700;">${tech.macd?.current_signal != null ? tech.macd.current_signal.toFixed(4) : '—'}</span></div>
                </div>
                <div style="display:flex;gap:16px;margin-bottom:8px;">
                    <div><span style="color:var(--text-muted);font-size:11px;">Histogram:</span> <span style="font-weight:700;">${tech.macd?.current_histogram != null ? tech.macd.current_histogram.toFixed(4) : '—'}</span></div>
                    <div><span style="color:var(--text-muted);font-size:11px;">Signal:</span> <span class="zone-badge zone-${tech.macd?.signal === 'bullish' ? 'buy' : 'sell'}">${(tech.macd?.signal || 'neutral').toUpperCase()}</span></div>
                </div>
            </div>
        </div>

        <!-- Support/Resistance & Fibonacci -->
        <div class="tech-grid">
            <div class="sr-levels">
                <div style="font-size:11px;font-weight:700;text-transform:uppercase;color:var(--text-muted);margin-bottom:10px;">Support & Resistance</div>
                ${levelRow('R2', tech.support_resistance?.r2, 'text-red')}
                ${levelRow('R1', tech.support_resistance?.r1, 'text-red')}
                ${levelRow('Pivot', tech.support_resistance?.pivot, 'text-gold')}
                ${levelRow('S1', tech.support_resistance?.s1, 'text-green')}
                ${levelRow('S2', tech.support_resistance?.s2, 'text-green')}
            </div>
            <div class="fib-levels">
                <div style="font-size:11px;font-weight:700;text-transform:uppercase;color:var(--text-muted);margin-bottom:10px;">Fibonacci Retracement</div>
                ${Object.entries(tech.fibonacci?.levels || {}).map(([k, v]) => levelRow(k, v, 'text-gold')).join('')}
            </div>
        </div>

        <!-- Volume -->
        <div class="volume-comparison">
            <div class="volume-item">
                <div class="volume-label">Today's Volume</div>
                <div class="volume-value">${formatCompact(tech.volume_profile?.today_volume)}</div>
            </div>
            <div class="volume-item">
                <div class="volume-label">30D Avg Volume</div>
                <div class="volume-value">${formatCompact(tech.volume_profile?.avg_30_volume)}</div>
            </div>
            <div class="volume-item">
                <div class="volume-label">Relative Volume</div>
                <div class="volume-value ${(tech.volume_profile?.relative_volume || 0) > 1.5 ? 'text-green' : ''}">${(tech.volume_profile?.relative_volume || 0).toFixed(2)}x</div>
            </div>
        </div>

        <!-- Analyst Panel -->
        <div class="analyst-panel">
            <div style="font-size:11px;font-weight:700;text-transform:uppercase;color:var(--text-muted);margin-bottom:12px;">Analyst Ratings</div>
            <div class="analyst-consensus">
                <span class="consensus-badge zone-badge zone-${consensusClass(analyst.consensus)}">${analyst.consensus || 'N/A'}</span>
                <div style="margin-top:8px;font-size:12px;color:var(--text-muted)">${analyst.num_analysts || 0} analysts covering</div>
            </div>
            ${buildTargetBar(analyst, info.current_price)}
        </div>

        <!-- Fundamentals Tabs -->
        <h3 style="color:var(--text-gold);margin-bottom:12px;font-size:14px;">Fundamentals</h3>
        <div class="detail-tabs">
            <div class="detail-tab active" onclick="showFundTab('income', this)">Income Statement</div>
            <div class="detail-tab" onclick="showFundTab('balance', this)">Balance Sheet</div>
            <div class="detail-tab" onclick="showFundTab('cashflow', this)">Cash Flow</div>
        </div>
        <div id="fund-tab-income">${buildFundTable(fundamentals.income_statement)}</div>
        <div id="fund-tab-balance" class="hidden">${buildFundTable(fundamentals.balance_sheet)}</div>
        <div id="fund-tab-cashflow" class="hidden">${buildFundTable(fundamentals.cash_flow)}</div>

        <!-- News -->
        <h3 style="color:var(--text-gold);margin:20px 0 12px;font-size:14px;">Latest News</h3>
        <div class="news-feed">
            ${news.length > 0 ? news.map(n => `
                <div class="news-item">
                    <div class="news-title"><a href="${n.link}" target="_blank" rel="noopener">${n.title}</a></div>
                    <div class="news-meta">
                        <span>${n.source || 'Unknown'}</span>
                        <span>${n.time_ago || ''}</span>
                    </div>
                </div>`).join('') : '<div class="text-muted">No news available</div>'}
        </div>
    </div>`;

    return html;
}

function showFundTab(tab, el) {
    document.querySelectorAll('[id^="fund-tab-"]').forEach(t => t.classList.add('hidden'));
    document.getElementById(`fund-tab-${tab}`).classList.remove('hidden');
    el.parentElement.querySelectorAll('.detail-tab').forEach(t => t.classList.remove('active'));
    el.classList.add('active');
}

async function addToWatchlistFromDetail(ticker) {
    const select = document.getElementById('detail-wl-select');
    if (!select) return;
    const wlId = select.value;
    try {
        await api.addStockToWatchlist(wlId, ticker);
        const wlName = watchlists.find(w => String(w.id) === String(wlId))?.name || 'watchlist';
        toast(`${ticker} added to "${wlName}"!`, 'success');
    } catch (e) {
        toast('Already in watchlist or error occurred', 'error');
    }
}

async function refreshStockDetail(ticker) {
    try {
        toast('Refreshing...', 'info');
        await api.refreshStock(ticker);
        openStockDetail(ticker);
        toast('Data refreshed!', 'success');
    } catch (e) {
        toast('Refresh failed', 'error');
    }
}

// ========================
// HELPERS
// ========================
function metricCard(label, value, sentiment, decimals, formatter) {
    let displayVal = '—';
    let cls = 'metric-neutral';

    if (value != null && !isNaN(value)) {
        displayVal = formatter ? formatter(value) : (decimals != null ? Number(value).toFixed(decimals) : value);
        const s = sentiment(value);
        cls = s === 'good' ? 'metric-good' : s === 'bad' ? 'metric-bad' : 'metric-neutral';
    }

    return `
        <div class="metric-card">
            <div class="metric-label">${label}</div>
            <div class="metric-value ${cls}">${displayVal}</div>
        </div>`;
}

function levelRow(label, value, colorClass) {
    return `<div class="level-row">
        <span class="level-label">${label}</span>
        <span class="level-value ${colorClass || ''}">$${(value || 0).toFixed(2)}</span>
    </div>`;
}

function buildTargetBar(analyst, currentPrice) {
    const low = analyst.target_low;
    const mean = analyst.target_mean;
    const high = analyst.target_high;
    if (!low || !high || !currentPrice) return '';

    const range = high - low;
    if (range <= 0) return '';

    const currentPos = Math.min(100, Math.max(0, ((currentPrice - low) / range) * 100));
    const meanPos = Math.min(100, Math.max(0, ((mean - low) / range) * 100));

    return `
        <div class="target-bar-container">
            <div style="text-align:center;font-size:12px;color:var(--text-secondary);margin-bottom:6px;">Price Target Range</div>
            <div class="target-bar">
                <div class="target-marker" style="left:${currentPos}%;background:white;"></div>
                <div class="target-marker" style="left:${meanPos}%;background:var(--gold);width:3px;height:30px;top:-3px;"></div>
            </div>
            <div class="target-labels">
                <span>Low: $${low.toFixed(2)}</span>
                <span style="color:var(--gold)">Mean: $${mean.toFixed(2)}</span>
                <span>High: $${high.toFixed(2)}</span>
            </div>
            <div style="text-align:center;margin-top:4px;font-size:11px;color:var(--text-muted);">Current: $${currentPrice.toFixed(2)} (white marker)</div>
        </div>`;
}

function buildFundTable(data) {
    if (!data || data.length === 0) return '<div class="text-muted" style="padding:12px;">No data available</div>';

    const allKeys = new Set();
    data.forEach(q => { Object.keys(q).forEach(k => { if (k !== 'period') allKeys.add(k); }); });

    let html = '<table class="fundamentals-table"><thead><tr><th>Metric</th>';
    data.forEach(q => { html += `<th>${q.period || '—'}</th>`; });
    html += '</tr></thead><tbody>';

    allKeys.forEach(key => {
        html += `<tr><td>${key}</td>`;
        data.forEach(q => {
            const val = q[key];
            html += `<td>${val != null ? formatCompact(val) : '—'}</td>`;
        });
        html += '</tr>';
    });

    html += '</tbody></table>';
    return html;
}

function consensusClass(consensus) {
    if (!consensus) return 'watch';
    const c = consensus.toLowerCase();
    if (c.includes('buy')) return 'buy';
    if (c.includes('sell')) return 'sell';
    return 'watch';
}

function formatNumber(n) {
    if (n == null || isNaN(n)) return '—';
    return Number(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function formatMetric(v, dec) {
    if (v == null || isNaN(v)) return '—';
    return Number(v).toFixed(dec);
}

function formatPercent(v) {
    if (v == null || isNaN(v)) return '—';
    return (v * 100).toFixed(1) + '%';
}

function formatCompact(n) {
    if (n == null || isNaN(n)) return '—';
    n = Number(n);
    const abs = Math.abs(n);
    if (abs >= 1e12) return (n / 1e12).toFixed(1) + 'T';
    if (abs >= 1e9) return (n / 1e9).toFixed(1) + 'B';
    if (abs >= 1e6) return (n / 1e6).toFixed(1) + 'M';
    if (abs >= 1e3) return (n / 1e3).toFixed(1) + 'K';
    return n.toFixed(0);
}

function formatDate(dateStr) {
    if (!dateStr) return '—';
    try {
        const d = new Date(dateStr);
        return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    } catch {
        return dateStr;
    }
}

function truncate(str, max) {
    if (!str) return '';
    return str.length > max ? str.substring(0, max) + '…' : str;
}

function rsiColor(rsi) {
    if (rsi == null) return '';
    if (rsi > 70) return 'text-red';
    if (rsi < 30) return 'text-green';
    return '';
}

function toast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const el = document.createElement('div');
    el.className = `toast toast-${type}`;
    el.textContent = message;
    container.appendChild(el);
    setTimeout(() => el.remove(), 3000);
}

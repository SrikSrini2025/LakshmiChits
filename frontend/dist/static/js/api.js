/* ========================================================
   Lakshmi Chits — API Client
   ======================================================== */

const API_BASE = '/api';

const api = {
    async get(path) {
        try {
            const res = await fetch(`${API_BASE}${path}`);
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            return await res.json();
        } catch (e) {
            console.error(`GET ${path} failed:`, e);
            throw e;
        }
    },

    async post(path, body = {}) {
        try {
            const res = await fetch(`${API_BASE}${path}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
            });
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            return await res.json();
        } catch (e) {
            console.error(`POST ${path} failed:`, e);
            throw e;
        }
    },

    async put(path, body = {}) {
        try {
            const res = await fetch(`${API_BASE}${path}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
            });
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            return await res.json();
        } catch (e) {
            console.error(`PUT ${path} failed:`, e);
            throw e;
        }
    },

    async del(path) {
        try {
            const res = await fetch(`${API_BASE}${path}`, { method: 'DELETE' });
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            return await res.json();
        } catch (e) {
            console.error(`DELETE ${path} failed:`, e);
            throw e;
        }
    },

    // --- Stocks ---
    getStock(ticker) { return this.get(`/stocks/${ticker}`); },
    refreshStock(ticker) { return this.post(`/stocks/${ticker}/refresh`); },

    // --- Scanner ---
    getSectors() { return this.get('/scanner/sectors'); },
    scanSector(sector, refresh = false) { return this.get(`/scanner/sector/${encodeURIComponent(sector)}?refresh=${refresh}`); },
    refreshAll() { return this.post('/scanner/refresh-all'); },
    getDashboardSummary() { return this.get('/scanner/summary'); },

    // --- Watchlists ---
    getWatchlists() { return this.get('/watchlists'); },
    createWatchlist(name) { return this.post('/watchlists', { name }); },
    deleteWatchlist(id) { return this.del(`/watchlists/${id}`); },
    getWatchlistStocks(id) { return this.get(`/watchlists/${id}/stocks`); },
    addStockToWatchlist(id, ticker) { return this.post(`/watchlists/${id}/stocks`, { ticker }); },
    removeStockFromWatchlist(id, ticker) { return this.del(`/watchlists/${id}/stocks/${ticker}`); },

    // --- Alerts ---
    sendAlert() { return this.post('/alerts/send-now'); },

    // --- Settings ---
    getSettings() { return this.get('/settings'); },
    updateSettings(data) { return this.put('/settings', data); },
    clearCache() { return this.post('/settings/clear-cache'); },
};

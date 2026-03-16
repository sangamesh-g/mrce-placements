(function () {
    const LOCAL_DEFAULT = 'http://127.0.0.1:8000';
    const KEY = 'mrce_auth_tokens';

    const form = document.getElementById('login-form');
    const role = document.getElementById('role');
    const email = document.getElementById('email');
    const password = document.getElementById('password');
    const deployedInput = document.getElementById('deployed-url');
    const statusEl = document.getElementById('status');
    const outputEl = document.getElementById('output');
    const btnProfile = document.getElementById('btn-profile');
    const btnRefresh = document.getElementById('btn-refresh');
    const btnLogout = document.getElementById('btn-logout');

    function setStatus(message) {
        statusEl.textContent = message;
    }

    function log(data) {
        outputEl.textContent = typeof data === 'string' ? data : JSON.stringify(data, null, 2);
    }

    function saveTokens(payload) {
        localStorage.setItem(KEY, JSON.stringify(payload));
    }

    function loadTokens() {
        try {
            return JSON.parse(localStorage.getItem(KEY) || 'null');
        } catch (e) {
            return null;
        }
    }

    function clearTokens() {
        localStorage.removeItem(KEY);
    }

    async function ping(baseUrl) {
        if (!baseUrl) return false;
        const controller = new AbortController();
        const timeout = setTimeout(function () { controller.abort(); }, 2500);
        try {
            const r = await fetch(baseUrl.replace(/\/$/, '') + '/api/schema/', {
                method: 'GET',
                cache: 'no-store',
                signal: controller.signal,
            });
            return r.ok;
        } catch (e) {
            return false;
        } finally {
            clearTimeout(timeout);
        }
    }

    async function chooseApiBase() {
        const fallbackDeployed = (deployedInput.value || localStorage.getItem('mrce_deployed_url') || '').trim().replace(/\/$/, '');
        const local = LOCAL_DEFAULT;

        if (await ping(local)) return local;
        if (fallbackDeployed && await ping(fallbackDeployed)) return fallbackDeployed;
        return local;
    }

    async function refreshAccessToken(session) {
        const url = session.baseUrl + '/api/token/refresh/';
        const res = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refresh: session.refresh }),
        });

        if (!res.ok) {
            throw new Error('Refresh token expired or invalid');
        }

        const payload = await res.json();
        const updated = Object.assign({}, session, { access: payload.access });
        saveTokens(updated);
        return updated;
    }

    async function authFetch(path, options) {
        let session = loadTokens();
        if (!session) throw new Error('Not logged in');

        const headers = Object.assign({}, options && options.headers ? options.headers : {}, {
            Authorization: 'Bearer ' + session.access,
        });

        let response = await fetch(session.baseUrl + path, Object.assign({}, options, { headers }));
        if (response.status !== 401) {
            return response;
        }

        session = await refreshAccessToken(session);
        const retryHeaders = Object.assign({}, options && options.headers ? options.headers : {}, {
            Authorization: 'Bearer ' + session.access,
        });
        response = await fetch(session.baseUrl + path, Object.assign({}, options, { headers: retryHeaders }));
        return response;
    }

    async function doLogin(ev) {
        ev.preventDefault();
        const deployedVal = (deployedInput.value || '').trim();
        if (deployedVal) {
            localStorage.setItem('mrce_deployed_url', deployedVal);
        }

        const baseUrl = await chooseApiBase();
        setStatus('Authenticating using ' + baseUrl + ' ...');

        const res = await fetch(baseUrl + '/api/auth/login/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                email: email.value.trim().toLowerCase(),
                password: password.value,
            }),
        });

        const payload = await res.json();
        if (!res.ok) {
            setStatus('Login failed');
            log(payload);
            return;
        }

        const session = {
            role: role.value,
            baseUrl,
            access: payload.tokens.access,
            refresh: payload.tokens.refresh,
            user: payload.user,
        };

        saveTokens(session);
        setStatus('Logged in as ' + payload.user.mrce_email + ' (' + payload.user.role + ')');
        log(payload);
    }

    async function loadProfile() {
        try {
            const response = await authFetch('/api/auth/profile/', { method: 'GET' });
            const payload = await response.json();
            if (!response.ok) {
                throw new Error(payload.error || 'Profile request failed');
            }
            setStatus('Profile loaded successfully');
            log(payload);
        } catch (err) {
            clearTokens();
            setStatus('Session expired. Please login again.');
            log({ error: String(err.message || err) });
        }
    }

    async function forceRefresh() {
        try {
            const updated = await refreshAccessToken(loadTokens());
            setStatus('Access token refreshed');
            log({ access: updated.access.slice(0, 32) + '...' });
        } catch (err) {
            clearTokens();
            setStatus('Refresh failed. Login again.');
            log({ error: String(err.message || err) });
        }
    }

    function logout() {
        clearTokens();
        setStatus('Logged out');
        log('Session cleared');
    }

    form.addEventListener('submit', function (ev) {
        doLogin(ev).catch(function (err) {
            setStatus('Login error');
            log({ error: String(err.message || err) });
        });
    });

    btnProfile.addEventListener('click', function () {
        loadProfile();
    });

    btnRefresh.addEventListener('click', function () {
        forceRefresh();
    });

    btnLogout.addEventListener('click', logout);

    const existing = loadTokens();
    if (existing) {
        setStatus('Existing session found for ' + existing.user.mrce_email);
        log(existing.user);
    }

    const qp = new URLSearchParams(window.location.search);
    const roleParam = qp.get('role');
    if (roleParam) {
        role.value = roleParam;
    }
})();

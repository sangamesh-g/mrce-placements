(function () {
    'use strict';

    var LOCAL  = 'http://127.0.0.1:8000';
    var REMOTE = 'https://mrce-placements.onrender.com';

    /* ─── Token helpers ─────────────────────────────────── */
    function getToken()      { return localStorage.getItem('mrce_access') || ''; }
    function clearSession()  { localStorage.removeItem('mrce_access'); localStorage.removeItem('mrce_refresh'); }

    /* ─── API fetch ─────────────────────────────────────── */
    function apiFetch(path, options) {
        options = options || {};
        var token = getToken();
        var headers = Object.assign({ 'Content-Type': 'application/json' }, options.headers || {});
        if (token) { headers['Authorization'] = 'Bearer ' + token; }
        var opts = Object.assign({}, options, { headers: headers });
        return fetch(LOCAL + path, opts).catch(function (err) {
            if (err instanceof TypeError) { return fetch(REMOTE + path, opts); }
            throw err;
        });
    }

    /* ─── Toast ─────────────────────────────────────────── */
    function toast(msg, kind) {
        var el = document.createElement('div');
        el.className = 'dash-toast ' + (kind || 'success');
        el.textContent = msg;
        document.body.appendChild(el);
        setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 3500);
    }

    /* ─── Escape HTML ───────────────────────────────────── */
    function esc(str) {
        return String(str == null ? '—' : str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
    }

    /* ─── Status badge ──────────────────────────────────── */
    function statusBadge(user) {
        if (!user) return '<span class="badge badge-pending">Unknown</span>';
        if (user.is_active)   return '<span class="badge badge-active">Active</span>';
        if (user.is_verified) return '<span class="badge badge-verified">Verified</span>';
        return '<span class="badge badge-pending">Pending</span>';
    }

    /* ─── Table builder ─────────────────────────────────── */
    function buildTable(columns, rows, emptyMsg) {
        if (!rows || !rows.length) {
            return '<div class="state-empty">' + esc(emptyMsg || 'No records found.') + '</div>';
        }
        var thead = columns.map(function (c) { return '<th>' + c.label + '</th>'; }).join('');
        var tbody = rows.map(function (row) {
            var cells = columns.map(function (c) {
                if (c.render) return '<td>' + c.render(row) + '</td>';
                return '<td>' + esc(row[c.key]) + '</td>';
            }).join('');
            return '<tr>' + cells + '</tr>';
        }).join('');
        return '<div class="dash-table-wrap"><table class="dash-table">' +
               '<thead><tr>' + thead + '</tr></thead>' +
               '<tbody>' + tbody + '</tbody>' +
               '</table></div>';
    }

    /* ─── Section management ────────────────────────────── */
    var activeSectionId = '';
    var loaderRegistry  = {};

    function registerLoader(id, fn) { loaderRegistry[id] = fn; }

    function loadSection(id) {
        var sec = document.getElementById('section-' + id);
        if (!sec) return;
        var fn = loaderRegistry[id];
        if (!fn) return;
        sec.innerHTML = '<h2 class="dash-section-title">' + sec.dataset.title + '</h2>' +
                        '<div class="dash-card"><div class="state-loading">Loading…</div></div>';
        fn(sec.querySelector('.dash-card'));
    }

    function showSection(id) {
        document.querySelectorAll('.dash-section').forEach(function (s) { s.classList.remove('active'); });
        document.querySelectorAll('.dash-nav-tab').forEach(function (t) { t.classList.remove('active'); });
        var sec = document.getElementById('section-' + id);
        if (sec) sec.classList.add('active');
        var tab = document.querySelector('.dash-nav-tab[data-section="' + id + '"]');
        if (tab) tab.classList.add('active');
        if (activeSectionId !== id) { activeSectionId = id; loadSection(id); }
    }

    /* ─── Create section element ────────────────────────── */
    function createSection(id, title) {
        var sec = document.createElement('section');
        sec.className = 'dash-section';
        sec.id = 'section-' + id;
        sec.dataset.title = title;
        sec.innerHTML = '<h2 class="dash-section-title">' + title + '</h2>' +
                        '<div class="dash-card"><div class="state-loading">Loading…</div></div>';
        return sec;
    }

    /* ─── Build nav tabs ────────────────────────────────── */
    function buildNav(tabs) {
        var container = document.getElementById('dash-nav-tabs');
        container.innerHTML = '';
        tabs.forEach(function (tab) {
            var btn = document.createElement('button');
            btn.className = 'dash-nav-tab';
            btn.dataset.section = tab.id;
            btn.textContent = tab.label;
            btn.addEventListener('click', function () { showSection(tab.id); });
            container.appendChild(btn);
        });
    }

    /* ─── Action map ────────────────────────────────────── */
    /*
     * entityType  → endpoints and payload key names
     *   'faculty-student' : faculty verifies own-dept student
     *   'board-student'   : HOD/TPO/Principal verifies student
     *   'board-faculty'   : HOD/TPO/Principal verifies faculty
     *   'board-member'    : TPO/Principal verifies board member
     */
    var ACTION_CFG = {
        'faculty-student': {
            endpoint: '/api/faculty/manage-students/',
            idKey: 'student_id',
        },
        'board-student': {
            endpoint: '/api/board/manage-students/',
            idKey: 'student_id',
        },
        'board-faculty': {
            endpoint: '/api/board/manage-faculty/',
            idKey: 'faculty_id',
        },
        'board-member': {
            endpoint: '/api/board/manage-board-members/',
            idKey: 'board_member_id',
        },
        'board-visitor': {
            endpoint: '/api/board/manage-visitors/',
            idKey: 'visitor_id',
        },
    };

    /* ─── Global action handler (called from inline onclick) */
    window.dashAction = function (entityType, action, userId, btn) {
        btn.disabled = true;
        var cfg = ACTION_CFG[entityType];
        if (!cfg) { toast('Unknown entity type.', 'error'); btn.disabled = false; return; }

        var isActivation = (action === 'activate' || action === 'deactivate');
        var body = {};
        body[cfg.idKey] = userId;
        if (isActivation) {
            body.operation = 'activate';
            body.active = (action === 'activate');
        } else {
            body.operation = 'verify';
            body.action = action;
        }

        apiFetch(cfg.endpoint, { method: 'POST', body: JSON.stringify(body) })
            .then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { toast(data.error || 'Action failed.', 'error'); btn.disabled = false; return; }
                    toast(data.message || 'Done.');
                    loadSection(activeSectionId);
                });
            })
            .catch(function (err) { toast('Request error: ' + err.message, 'error'); btn.disabled = false; });
    };

    /* ─── Action buttons HTML helpers ───────────────────── */
    function verifyButtons(entityType, userId) {
        return '<button class="btn-action btn-verify"' +
               ' onclick="dashAction(\'' + entityType + '\',\'verify\',' + userId + ',this)">Verify</button>' +
               '<button class="btn-action btn-reject"' +
               ' onclick="dashAction(\'' + entityType + '\',\'reject\',' + userId + ',this)">Reject</button>';
    }

    function activateButtons(entityType, userId, isActive) {
        if (isActive) {
            return '<button class="btn-action btn-deactivate"' +
                   ' onclick="dashAction(\'' + entityType + '\',\'deactivate\',' + userId + ',this)">Deactivate</button>';
        }
        return '<button class="btn-action btn-activate"' +
               ' onclick="dashAction(\'' + entityType + '\',\'activate\',' + userId + ',this)">Activate</button>';
    }

    function profileRowsFromObject(data) {
        return Object.keys(data || {}).filter(function (key) {
            return data[key] !== null && typeof data[key] !== 'object' && key !== 'created_at' && key !== 'updated_at';
        }).map(function (key) {
            return { key: key, value: data[key] };
        });
    }

    function buildProfileSection(main, sectionId, title, endpoint) {
        var sec = createSection(sectionId, title);
        main.appendChild(sec);
        registerLoader(sectionId, function (card) {
            apiFetch(endpoint).then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) {
                        card.innerHTML = '<div class="state-error">Failed to load profile.</div>';
                        return;
                    }
                    var rows = profileRowsFromObject(data);
                    if (!rows.length) {
                        card.innerHTML = '<div class="state-empty">No profile data available.</div>';
                        return;
                    }
                    card.innerHTML = buildTable([
                        { label: 'Field', render: function (row) { return esc(row.key.replace(/_/g, ' ')); } },
                        { label: 'Value', render: function (row) { return esc(row.value); } },
                    ], rows, 'No profile data available.');
                });
            });
        });
        return sectionId;
    }

    /* ─── Faculty: verify students ──────────────────────── */
    function buildFacultyDashboard(main) {
        buildProfileSection(main, 'faculty-profile', 'My Profile', '/api/faculty/profile/');
        var sec = createSection('my-students', 'My Department — Students');
        main.appendChild(sec);
        registerLoader('my-students', function (card) {
            apiFetch('/api/faculty/manage-students/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load students.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Name',       key: 'full_name' },
                        { label: 'Email',      render: function (r) { return esc(r.user && r.user.mrce_email); } },
                        { label: 'Department', key: 'department' },
                        { label: 'Status',     render: function (r) { return statusBadge(r.user); } },
                        { label: 'Actions',    render: function (r) {
                            if (!r.user) return '—';
                            return verifyButtons('faculty-student', r.user.id);
                        }},
                    ], rows, 'No students found in your department.');
                });
            });
        });
        return ['faculty-profile', 'my-students'];
    }

    /* ─── HOD: verify students + verify faculty ─────────── */
    function buildHODDashboard(main) {
        buildProfileSection(main, 'board-profile', 'My Profile', '/api/board/profile/');
        var secS = createSection('dept-students', 'Department Students');
        var secF = createSection('dept-faculty',  'Department Faculty');
        main.appendChild(secS);
        main.appendChild(secF);

        registerLoader('dept-students', function (card) {
            apiFetch('/api/board/manage-students/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load students.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Name',       key: 'full_name' },
                        { label: 'Email',      render: function (r) { return esc(r.user && r.user.mrce_email); } },
                        { label: 'Department', key: 'department' },
                        { label: 'Status',     render: function (r) { return statusBadge(r.user); } },
                        { label: 'Actions',    render: function (r) {
                            if (!r.user) return '—';
                            return verifyButtons('board-student', r.user.id);
                        }},
                    ], rows, 'No students found in your department.');
                });
            });
        });

        registerLoader('dept-faculty', function (card) {
            apiFetch('/api/board/manage-faculty/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load faculty.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Name',        key: 'full_name' },
                        { label: 'Email',       render: function (r) { return esc(r.user && r.user.mrce_email); } },
                        { label: 'Designation', key: 'designation' },
                        { label: 'Department',  key: 'department' },
                        { label: 'Status',      render: function (r) { return statusBadge(r.user); } },
                        { label: 'Actions',     render: function (r) {
                            if (!r.user) return '—';
                            return verifyButtons('board-faculty', r.user.id);
                        }},
                    ], rows, 'No faculty found in your department.');
                });
            });
        });

        return ['board-profile', 'dept-students', 'dept-faculty'];
    }

    /* ─── TPO / Principal ───────────────────────────────── */
    function buildTPODashboard(main) {
        buildProfileSection(main, 'board-profile', 'My Profile', '/api/board/profile/');
        var secS  = createSection('all-students',   'All Students');
        var secF  = createSection('all-faculty',    'All Faculty');
        var secBM = createSection('board-members',  'Board Members');
        var secV  = createSection('visitors',       'Visitors');
        var secD  = createSection('departments',    'Departments');
        [secS, secF, secBM, secV, secD].forEach(function (s) { main.appendChild(s); });

        /* students */
        registerLoader('all-students', function (card) {
            apiFetch('/api/board/manage-students/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Name',       key: 'full_name' },
                        { label: 'Email',      render: function (r) { return esc(r.user && r.user.mrce_email); } },
                        { label: 'Department', key: 'department' },
                        { label: 'Status',     render: function (r) { return statusBadge(r.user); } },
                        { label: 'Actions',    render: function (r) {
                            if (!r.user) return '—';
                            var u = r.user; var id = u.id; var btns = '';
                            if (!u.is_verified) { btns += verifyButtons('board-student', id); }
                            if (u.is_verified)  { btns += activateButtons('board-student', id, u.is_active); }
                            return btns || '—';
                        }},
                    ], rows, 'No students registered.');
                });
            });
        });

        /* faculty */
        registerLoader('all-faculty', function (card) {
            apiFetch('/api/board/manage-faculty/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Name',        key: 'full_name' },
                        { label: 'Email',       render: function (r) { return esc(r.user && r.user.mrce_email); } },
                        { label: 'Designation', key: 'designation' },
                        { label: 'Department',  key: 'department' },
                        { label: 'Status',      render: function (r) { return statusBadge(r.user); } },
                        { label: 'Actions',     render: function (r) {
                            if (!r.user) return '—';
                            var u = r.user; var id = u.id; var btns = '';
                            if (!u.is_verified) { btns += verifyButtons('board-faculty', id); }
                            if (u.is_verified)  { btns += activateButtons('board-faculty', id, u.is_active); }
                            return btns || '—';
                        }},
                    ], rows, 'No faculty registered.');
                });
            });
        });

        /* board members */
        registerLoader('board-members', function (card) {
            apiFetch('/api/board/manage-board-members/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Name',        key: 'full_name' },
                        { label: 'Email',       render: function (r) { return esc(r.user && r.user.mrce_email); } },
                        { label: 'Designation', key: 'designation' },
                        { label: 'Status',      render: function (r) { return statusBadge(r.user); } },
                        { label: 'Actions',     render: function (r) {
                            if (!r.user) return '—';
                            var u = r.user; var id = u.id; var btns = '';
                            if (!u.is_verified) { btns += verifyButtons('board-member', id); }
                            if (u.is_verified)  { btns += activateButtons('board-member', id, u.is_active); }
                            return btns || '—';
                        }},
                    ], rows, 'No board members registered.');
                });
            });
        });

        /* visitors */
        registerLoader('visitors', function (card) {
            apiFetch('/api/board/manage-visitors/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Email', render: function (r) { return esc(r.mrce_email); } },
                        { label: 'Role', render: function (r) { return esc(r.role); } },
                        { label: 'Status', render: function (r) { return statusBadge(r); } },
                        { label: 'Actions', render: function (r) {
                            var id = r.id; var btns = '';
                            if (!r.is_verified) { btns += verifyButtons('board-visitor', id); }
                            if (r.is_verified) { btns += activateButtons('board-visitor', id, r.is_active); }
                            return btns || '—';
                        }},
                    ], rows, 'No visitors registered.');
                });
            });
        });

        /* departments */
        registerLoader('departments', function (card) {
            apiFetch('/api/board/departments/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Code', key: 'code' },
                        { label: 'Name', key: 'name' },
                        { label: 'Created By', render: function (r) { return esc(r.created_by && r.created_by.mrce_email); } },
                    ], rows, 'No departments created yet.');
                });
            });
        });

        return ['board-profile', 'all-students', 'all-faculty', 'board-members', 'visitors', 'departments'];
    }

    /* ─── Student ───────────────────────────────────────── */
    function buildStudentDashboard(main) {
        buildProfileSection(main, 'my-profile', 'My Profile', '/api/student/profile/');
        return ['my-profile'];
    }

    /* ─── Visitor ───────────────────────────────────────── */
    function buildVisitorDashboard(main) {
        buildProfileSection(main, 'visitor-profile', 'My Profile', '/api/visitor/profile/');
        var sec = createSection('browse-students', 'Placed Students');
        main.appendChild(sec);
        registerLoader('browse-students', function (card) {
            apiFetch('/api/visitor/students/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Name',       key: 'full_name' },
                        { label: 'Email',      render: function (r) { return esc(r.user && r.user.mrce_email); } },
                        { label: 'Department', key: 'department' },
                        { label: 'CGPA',       key: 'cgpa' },
                    ], rows, 'No placement records available.');
                });
            });
        });
        return ['visitor-profile', 'browse-students'];
    }

    /* ─── Assemble dashboard by role ────────────────────── */
    function buildDashboard(user) {
        var role        = user.role || '';
        var designation = user.designation || '';
        var main        = document.getElementById('dash-main');
        main.innerHTML  = '';

        /* Update navbar user info */
        var nameEl = document.getElementById('dash-user-name');
        var roleEl = document.getElementById('dash-role-badge');
        if (nameEl) nameEl.textContent = user.mrce_email || 'User';
        if (roleEl) {
            var label = role.replace(/_/g, ' ');
            if (designation) label += ' · ' + designation;
            roleEl.textContent = label;
        }

        var tabs;
        var sections;

        if (role === 'faculty') {
            tabs = [{ id: 'faculty-profile', label: 'Profile' }, { id: 'my-students', label: 'Students' }];
            sections = buildFacultyDashboard(main);

        } else if (role === 'board_member' && designation === 'hod') {
            tabs = [
                { id: 'board-profile', label: 'Profile' },
                { id: 'dept-students', label: 'Students' },
                { id: 'dept-faculty',  label: 'Faculty' },
            ];
            sections = buildHODDashboard(main);

        } else if (role === 'board_member' && (designation === 'tpo' || designation === 'principal')) {
            tabs = [
                { id: 'board-profile', label: 'Profile' },
                { id: 'all-students',  label: 'Students' },
                { id: 'all-faculty',   label: 'Faculty' },
                { id: 'board-members', label: 'Board Members' },
                { id: 'visitors',      label: 'Visitors' },
                { id: 'departments',   label: 'Departments' },
            ];
            sections = buildTPODashboard(main);

        } else if (role === 'student') {
            tabs = [{ id: 'my-profile', label: 'My Profile' }];
            sections = buildStudentDashboard(main);

        } else if (role === 'visitor') {
            tabs = [{ id: 'visitor-profile', label: 'Profile' }, { id: 'browse-students', label: 'Browse Students' }];
            sections = buildVisitorDashboard(main);

        } else {
            /* Fallback for any other board_member without specific designation */
            main.innerHTML = '<div style="padding:3rem;text-align:center;color:#5b6474">' +
                             'Your account is pending setup. Please contact the administrator.</div>';
            return;
        }

        buildNav(tabs);
        if (sections && sections.length) {
            showSection(sections[0]);
        }
    }

    /* ─── Logout ────────────────────────────────────────── */
    document.getElementById('dash-logout-btn').addEventListener('click', function () {
        clearSession();
        window.location.href = './login.html';
    });

    /* ─── Init ──────────────────────────────────────────── */
    (function init() {
        var token = getToken();
        if (!token) { window.location.href = './login.html'; return; }

        apiFetch('/api/auth/profile/')
            .then(function (res) {
                if (!res.ok) { clearSession(); window.location.href = './login.html'; return null; }
                return res.json();
            })
            .then(function (user) { if (user) buildDashboard(user); })
            .catch(function () { clearSession(); window.location.href = './login.html'; });
    })();

})();

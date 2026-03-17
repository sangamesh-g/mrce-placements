(function () {
    'use strict';

    function apiFetch(path, options) {
        return window.MRCEAppShell.apiFetch(path, options);
    }

    function esc(value) {
        return String(value == null ? '—' : value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
    }

    function showMessage(text, kind) {
        var container = document.getElementById('dept-layout');
        var existing = document.getElementById('dept-message');
        if (!existing) {
            existing = document.createElement('div');
            existing.id = 'dept-message';
            existing.className = 'page-message hidden';
            container.parentNode.insertBefore(existing, container);
        }
        existing.className = 'page-message ' + (kind || 'success');
        existing.textContent = text;
    }

    function departmentCard(department, hodLookup) {
        var hod = hodLookup[String(department.id)] || null;
        return [
            '<article class="department-card">',
            '<div class="department-card-head">',
            '<div><h3>' + esc(department.name) + '</h3></div>',
            '<a class="profile-link-btn" href="./department-profile.html?id=' + esc(department.id) + '">Open Profile</a>',
            '<span class="department-code">' + esc(department.code) + '</span>',
            '</div>',
            '<div class="department-meta">',
            '<div class="meta-block"><small>Created By</small><strong>' + esc(department.created_by_email) + '</strong></div>',
            '<div class="meta-block"><small>HOD</small><span>' + esc(hod ? hod.board_member_name : 'Not assigned') + '</span></div>',
            '<div class="meta-block"><small>Assigned By</small><span>' + esc(hod ? hod.assigned_by_email : '—') + '</span></div>',
            '<div class="meta-block"><small>Updated</small><span>' + esc((department.updated_at || '').slice(0, 10)) + '</span></div>',
            '</div>',
            '</article>'
        ].join('');
    }

    function setMetrics(departments, hods, boardMembers) {
        var cards = document.querySelectorAll('#dept-metrics .metric-card');
        if (cards[0]) { cards[0].querySelector('.metric-value').textContent = String(departments.length); }
        if (cards[1]) { cards[1].querySelector('.metric-value').textContent = String(hods.length); }
        if (cards[2]) { cards[2].querySelector('.metric-value').textContent = String(boardMembers.length); }
    }

    function fillSelect(select, items, valueKey, labelFn, placeholder) {
        select.innerHTML = '';
        var first = document.createElement('option');
        first.value = '';
        first.textContent = placeholder;
        select.appendChild(first);
        items.forEach(function (item) {
            var option = document.createElement('option');
            option.value = item[valueKey];
            option.textContent = labelFn(item);
            select.appendChild(option);
        });
    }

    function fetchJson(path) {
        return apiFetch(path).then(function (response) {
            return response.json().then(function (data) {
                if (!response.ok) {
                    throw new Error(data.error || 'Request failed');
                }
                return data;
            });
        });
    }

    function loadDepartmentData(user) {
        if (!(user.role === 'board_member' && (user.designation === 'tpo' || user.designation === 'principal'))) {
            document.getElementById('dept-hero-text').textContent = 'This page is restricted to TPO and Principal accounts.';
            document.getElementById('dept-layout').innerHTML = '<article class="panel-card"><div class="department-list error">You do not have permission to access department administration.</div></article>';
            return;
        }

        Promise.all([
            fetchJson('/api/board/departments/'),
            fetchJson('/api/board/manage-board-members/')
        ]).then(function (results) {
            var departments = Array.isArray(results[0]) ? results[0] : [];
            var boardMembers = Array.isArray(results[1]) ? results[1] : [];
            var hodCandidates = boardMembers.filter(function (member) {
                return !member.designation || member.designation !== 'tpo' && member.designation !== 'principal';
            });

            var hodLookup = {};
            boardMembers.forEach(function (member) {
                if (member.designation === 'hod' && member.department) {
                    hodLookup[String(member.department)] = {
                        board_member_name: member.full_name,
                        assigned_by_email: member.user && member.user.mrce_email ? member.user.mrce_email : '—'
                    };
                }
            });

            var list = document.getElementById('department-list');
            if (!departments.length) {
                list.className = 'department-list empty';
                list.textContent = 'No departments created yet.';
            } else {
                list.className = 'department-list';
                list.innerHTML = departments.map(function (department) {
                    return departmentCard(department, hodLookup);
                }).join('');
            }

            fillSelect(document.getElementById('hod-department'), departments, 'id', function (department) {
                return department.code + ' — ' + department.name;
            }, 'Choose a department');

            fillSelect(document.getElementById('hod-board-member'), hodCandidates, 'id', function (member) {
                return (member.full_name || (member.user && member.user.mrce_email) || 'Board Member') + ' — ' + (member.designation || 'member');
            }, 'Choose a board member');

            setMetrics(departments, Object.keys(hodLookup), boardMembers);
        }).catch(function (error) {
            var list = document.getElementById('department-list');
            list.className = 'department-list error';
            list.textContent = error.message || 'Unable to load departments.';
        });
    }

    function bindForms(user) {
        var createForm = document.getElementById('department-create-form');
        var hodForm = document.getElementById('department-hod-form');

        createForm.addEventListener('submit', function (event) {
            event.preventDefault();
            var payload = {
                name: document.getElementById('department-name').value.trim(),
                code: document.getElementById('department-code').value.trim()
            };
            apiFetch('/api/board/departments/', {
                method: 'POST',
                body: JSON.stringify(payload)
            }).then(function (response) {
                return response.json().then(function (data) {
                    if (!response.ok) {
                        showMessage(data.error || JSON.stringify(data) || 'Failed to create department.', 'error');
                        return;
                    }
                    createForm.reset();
                    showMessage('Department created successfully.', 'success');
                    loadDepartmentData(user);
                });
            }).catch(function () {
                showMessage('Unable to create department right now.', 'error');
            });
        });

        hodForm.addEventListener('submit', function (event) {
            event.preventDefault();
            var payload = {
                department_id: Number(document.getElementById('hod-department').value),
                board_member_id: Number(document.getElementById('hod-board-member').value)
            };
            apiFetch('/api/board/assign-hod/', {
                method: 'POST',
                body: JSON.stringify(payload)
            }).then(function (response) {
                return response.json().then(function (data) {
                    if (!response.ok) {
                        showMessage(data.error || JSON.stringify(data) || 'Failed to assign HOD.', 'error');
                        return;
                    }
                    showMessage('HOD assigned successfully.', 'success');
                    loadDepartmentData(user);
                });
            }).catch(function () {
                showMessage('Unable to assign HOD right now.', 'error');
            });
        });
    }

    document.addEventListener('mrce:shell-ready', function (event) {
        bindForms(event.detail.user);
        loadDepartmentData(event.detail.user);
    }, { once: true });

    if (window.MRCEAppShell && window.MRCEAppShell.getCurrentUser()) {
        bindForms(window.MRCEAppShell.getCurrentUser());
        loadDepartmentData(window.MRCEAppShell.getCurrentUser());
    }
})();

(function () {
    const LOCAL_DEFAULT = 'http://127.0.0.1:8000';
    const REMOTE_FALLBACK = 'https://mrce-placements.onrender.com';
    const REGISTER_ENDPOINTS = {
        student: '/api/auth/register-student/',
        faculty: '/api/auth/register-faculty/',
        board_member: '/api/auth/register-board-member/',
        visitor: '/api/auth/register-visitor/',
    };

    const page = document.body.dataset.authPage;
    const feedbackCard = document.getElementById('auth-feedback');
    const feedbackTitle = document.getElementById('auth-feedback-title');
    const feedbackText = document.getElementById('auth-feedback-text');
    const summaryCard = document.getElementById('auth-summary');

    function normalizeBaseUrl() {
        return LOCAL_DEFAULT;
    }

    function isNetworkFailure(error) {
        return error instanceof TypeError;
    }

    async function requestWithFallback(path, options) {
        const localUrl = normalizeBaseUrl() + path;

        try {
            return await fetch(localUrl, options);
        } catch (error) {
            if (!isNetworkFailure(error)) {
                throw error;
            }

            return fetch(REMOTE_FALLBACK + path, options);
        }
    }

    function flattenMessages(value, label) {
        if (value == null || value === '') {
            return [];
        }

        if (typeof value === 'string') {
            return [label ? label + ': ' + value : value];
        }

        if (Array.isArray(value)) {
            return value.reduce(function (messages, item) {
                return messages.concat(flattenMessages(item, label));
            }, []);
        }

        if (typeof value === 'object') {
            return Object.keys(value).reduce(function (messages, key) {
                return messages.concat(flattenMessages(value[key], key.replace(/_/g, ' ')));
            }, []);
        }

        return [String(value)];
    }

    function showFeedback(kind, title, content) {
        if (!feedbackCard) {
            return;
        }

        const messages = Array.isArray(content) ? content : [content];
        feedbackCard.hidden = false;
        feedbackCard.dataset.kind = kind;
        feedbackTitle.textContent = title;
        feedbackText.textContent = messages.filter(Boolean).join(' ');
    }

    function clearFeedback() {
        if (feedbackCard) {
            feedbackCard.hidden = true;
            feedbackCard.dataset.kind = '';
        }
        if (summaryCard) {
            summaryCard.hidden = true;
            summaryCard.innerHTML = '';
        }
    }

    function setBusy(form, isBusy) {
        const submitButton = form.querySelector('button[type="submit"]');
        if (!submitButton) {
            return;
        }

        if (!submitButton.dataset.defaultLabel) {
            submitButton.dataset.defaultLabel = submitButton.dataset.submitLabel || submitButton.textContent;
        }

        submitButton.disabled = isBusy;
        submitButton.textContent = isBusy ? 'Please wait...' : submitButton.dataset.defaultLabel;
    }

    function renderSummary(title, rows, note) {
        if (!summaryCard) {
            return;
        }

        const items = rows.map(function (row) {
            return '<dt>' + row.label + '</dt><dd>' + row.value + '</dd>';
        }).join('');

        summaryCard.innerHTML = [
            '<h3>' + title + '</h3>',
            '<dl>' + items + '</dl>',
            note ? '<p class="result-meta">' + note + '</p>' : '',
        ].join('');
        summaryCard.hidden = false;
    }

    function redirectToDashboard(user) {
        const params = new URLSearchParams({
            role: user.role || 'student',
            email: user.mrce_email || '',
            verified: String(Boolean(user.is_verified)),
            active: String(Boolean(user.is_active)),
        });

        window.location.href = './dashboard.html?' + params.toString();
    }

    function registerRequiredState(root) {
        root.querySelectorAll('input, select, textarea').forEach(function (control) {
            if (control.required) {
                control.dataset.wasRequired = 'true';
            }
        });
    }

    function setSectionEnabled(section, enabled) {
        section.hidden = !enabled;
        section.querySelectorAll('input, select, textarea').forEach(function (control) {
            control.disabled = !enabled;
            if (control.dataset.wasRequired === 'true') {
                control.required = enabled;
            }
        });
    }

    function setupRoleSections() {
        const registerForm = document.getElementById('register-form');
        const roleSelect = document.getElementById('register-role');
        const boardDesignation = document.getElementById('board_designation');
        const boardDepartment = document.getElementById('board_department');

        if (!registerForm || !roleSelect) {
            return null;
        }

        if (registerForm.dataset.roleSectionsReady === 'true') {
            return {
                sync: function () {
                    roleSelect.dispatchEvent(new Event('change'));
                },
            };
        }

        const sections = Array.prototype.slice.call(registerForm.querySelectorAll('[data-role-section]'));
        sections.forEach(registerRequiredState);

        function syncBoardDepartment() {
            if (!boardDesignation || !boardDepartment || roleSelect.value !== 'board_member') {
                if (boardDepartment) {
                    boardDepartment.required = false;
                }
                return;
            }

            boardDepartment.required = boardDesignation.value === 'hod';
        }

        function syncRoleSections() {
            sections.forEach(function (section) {
                setSectionEnabled(section, section.dataset.roleSection === roleSelect.value);
            });
            syncBoardDepartment();
        }

        roleSelect.addEventListener('change', syncRoleSections);
        if (boardDesignation) {
            boardDesignation.addEventListener('change', syncBoardDepartment);
        }
        syncRoleSections();
        registerForm.dataset.roleSectionsReady = 'true';

        const queryRole = new URLSearchParams(window.location.search).get('role');
        if (queryRole && REGISTER_ENDPOINTS[queryRole]) {
            roleSelect.value = queryRole;
            syncRoleSections();
        }

        return {
            sync: syncRoleSections,
        };
    }

    async function handleLoginSubmit(event) {
        event.preventDefault();
        const form = event.currentTarget;
        const emailValue = document.getElementById('login-email').value.trim().toLowerCase();
        const passwordValue = document.getElementById('login-password').value;

        clearFeedback();
        setBusy(form, true);

        try {
            const response = await requestWithFallback('/api/auth/login/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    email: emailValue,
                    mrce_email: emailValue,
                    password: passwordValue,
                }),
            });

            const payload = await response.json();
            if (!response.ok) {
                showFeedback('error', 'Login failed', flattenMessages(payload, 'error'));
                return;
            }

            showFeedback('success', 'Login successful', payload.message || 'Authentication completed successfully.');
            renderSummary('Account Status', [
                { label: 'Email', value: payload.user.mrce_email },
                { label: 'Role', value: payload.user.role },
                { label: 'Verified', value: payload.user.is_verified ? 'Yes' : 'No' },
                { label: 'Active', value: payload.user.is_active ? 'Yes' : 'No' },
            ], 'The form tries the local backend first and falls back to the Render deployment only if localhost is unreachable.');
            form.reset();
            redirectToDashboard(payload.user);
        } catch (error) {
            showFeedback('error', 'Request error', String(error.message || error));
        } finally {
            setBusy(form, false);
        }
    }

    function buildRegistrationPayload(form, role) {
        const formData = new FormData();

        form.querySelectorAll('input[name], select[name], textarea[name]').forEach(function (control) {
            if (control.disabled || !control.name) {
                return;
            }

            if (control.name === 'role') {
                return;
            }

            if (control.type === 'file') {
                if (control.files && control.files[0]) {
                    formData.append(control.name, control.files[0]);
                }
                return;
            }

            if (control.type === 'checkbox') {
                formData.append(control.name, control.checked ? 'true' : 'false');
                return;
            }

            const value = control.value.trim();
            if (value !== '') {
                formData.append(control.name, value);
            }
        });

        if (role === 'student') {
            const projectLinksInput = document.getElementById('project_links_input');
            if (projectLinksInput) {
                projectLinksInput.value.split(/\r?\n|,/).map(function (item) {
                    return item.trim();
                }).filter(Boolean).forEach(function (link) {
                    formData.append('project_links', link);
                });
            }
        }

        return formData;
    }

    async function handleRegisterSubmit(event) {
        event.preventDefault();
        const form = event.currentTarget;
        const role = document.getElementById('register-role').value;
        const endpoint = REGISTER_ENDPOINTS[role];

        clearFeedback();
        setBusy(form, true);

        try {
            const response = await requestWithFallback(endpoint, {
                method: 'POST',
                body: buildRegistrationPayload(form, role),
            });

            const payload = await response.json();
            if (!response.ok) {
                showFeedback('error', 'Registration failed', flattenMessages(payload, 'error'));
                return;
            }

            showFeedback('success', 'Registration submitted', payload.message || 'The account has been created successfully.');
            renderSummary('Submission Summary', [
                { label: 'Email', value: payload.user.mrce_email },
                { label: 'Role', value: payload.user.role },
                { label: 'Verified', value: payload.user.is_verified ? 'Yes' : 'No' },
                { label: 'Active', value: payload.user.is_active ? 'Yes' : 'No' },
            ], 'Registration tries localhost first and uses the Render deployment only when the local backend is unavailable.');
            form.reset();
            if (registerSectionController) {
                registerSectionController.sync();
            }
        } catch (error) {
            showFeedback('error', 'Request error', String(error.message || error));
        } finally {
            setBusy(form, false);
        }
    }

    function setupLoginRoleQuery() {
        const roleSelect = document.getElementById('login-role');
        if (!roleSelect) {
            return;
        }

        const queryRole = new URLSearchParams(window.location.search).get('role');
        if (queryRole && REGISTER_ENDPOINTS[queryRole]) {
            roleSelect.value = queryRole;
        }
    }

    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    const registerSectionController = page === 'register' ? setupRoleSections() : null;

    if (page === 'login' && loginForm) {
        setupLoginRoleQuery();
        loginForm.addEventListener('submit', handleLoginSubmit);
    }

    if (page === 'register' && registerForm) {
        registerForm.addEventListener('submit', handleRegisterSubmit);
    }
})();

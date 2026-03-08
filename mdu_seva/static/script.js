document.addEventListener('DOMContentLoaded', () => {
    console.log('MDU Seva: System Initialized');

    // Add animation to cards on scroll
    const cards = document.querySelectorAll('.card, .complaint-card');

    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
            }
        });
    }, observerOptions);

    cards.forEach(card => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        card.style.transition = 'all 0.5s ease-out';
        observer.observe(card);
    });

    // Handle form submissions with loading state
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', () => {
            const btn = form.querySelector('button');
            if (btn) {
                btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
                btn.style.opacity = '0.7';
                btn.disabled = true;
            }
        });
    });

    // Login role toggle (Student / Admin) on login page
    const roleToggle = document.querySelector('.login-role-toggle:not(.signup-role-toggle)');
    if (roleToggle) {
        const buttons = roleToggle.querySelectorAll('.role-toggle-btn');
        const roleInput = document.getElementById('role_hint');
        const emailInput = document.getElementById('login-email');

        buttons.forEach(btn => {
            btn.addEventListener('click', () => {
                buttons.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                const role = btn.dataset.role;
                if (roleInput) {
                    roleInput.value = role;
                }
                if (emailInput) {
                    emailInput.placeholder = role === 'admin'
                        ? 'Admin email'
                        : 'Student ID or email';
                }
            });
        });
    }

    // Signup role toggle (visual only, admin signups blocked)
    const signupRoleToggle = document.querySelector('.signup-role-toggle');
    if (signupRoleToggle) {
        const buttons = signupRoleToggle.querySelectorAll('.role-toggle-btn');
        const note = document.getElementById('signup-role-note');
        const submitBtn = document.getElementById('signup-submit-btn');

        buttons.forEach(btn => {
            btn.addEventListener('click', () => {
                buttons.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                const role = btn.dataset.role;

                if (role === 'admin') {
                    if (note) {
                        note.innerHTML = '<p><strong>Admin accounts cannot be created from this page.</strong></p><p>Please contact your system administrator to create or approve admin accounts.</p>';
                    }
                    if (submitBtn) {
                        submitBtn.disabled = true;
                        submitBtn.style.opacity = '0.6';
                    }
                } else {
                    if (note) {
                        note.innerHTML = '<p>This form creates <strong>student</strong> accounts only.</p><p>Admin accounts are created only by approved staff in the system database.</p>';
                    }
                    if (submitBtn) {
                        submitBtn.disabled = false;
                        submitBtn.style.opacity = '1';
                    }
                }
            });
        });
    }
});
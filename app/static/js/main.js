document.addEventListener('DOMContentLoaded', function () {
    initTheme();
    initVoteButtons();
    initReplyToggles();
    initCopyLinks();
    initFlashDismiss();
    initUiMotion();
    initChatTextareas();
    initMobileMenuClose();
    scrollChatSurfaces();
});

function initTheme() {
    const saved = localStorage.getItem('unilink-theme') || 'light';
    document.documentElement.setAttribute('data-theme', saved);
    updateThemeIcon(saved);

    const toggle = document.getElementById('theme-toggle');
    if (toggle) {
        toggle.addEventListener('click', function () {
            const current = document.documentElement.getAttribute('data-theme');
            const next = current === 'dark' ? 'light' : 'dark';
            document.documentElement.setAttribute('data-theme', next);
            localStorage.setItem('unilink-theme', next);
            updateThemeIcon(next);
        });
    }
}

function updateThemeIcon(theme) {
    const icon = document.getElementById('theme-icon');
    const toggle = document.getElementById('theme-toggle');
    if (icon) {
        icon.setAttribute('data-theme-state', theme);
    }
    if (toggle) {
        const label = theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme';
        toggle.setAttribute('aria-label', label);
        toggle.setAttribute('title', label);
    }
}

function initVoteButtons() {
    document.querySelectorAll('.vote-form, .post-like-form').forEach(function (form) {
        form.addEventListener('submit', function (e) {
            if (!window.fetch) return;
            e.preventDefault();
            const formData = new FormData(form);
            fetch(form.action, {
                method: 'POST',
                body: formData,
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
            })
                .then(function (r) { return r.json(); })
                .then(function (data) {
                    const rail = form.closest('.post-vote, .comment-vote');
                    if (rail) {
                        const scoreEl = rail.querySelector('.vote-score');
                        if (scoreEl) scoreEl.textContent = data.score;
                        updateVoteRail(rail, data.user_vote);
                    }
                    updatePostLike(form, data.user_vote);
                })
                .catch(function () { form.submit(); });
        });
    });
}

function updateVoteRail(rail, userVote) {
    if (!rail) return;
    const buttons = rail.querySelectorAll('.vote-btn');
    buttons.forEach(function (button) {
        button.classList.remove('active-up', 'active-down');
    });

    const upvote = rail.querySelector('input[name="vote_type"][value="1"]');
    const downvote = rail.querySelector('input[name="vote_type"][value="-1"]');
    if (userVote === 1 && upvote) {
        upvote.closest('form').querySelector('.vote-btn').classList.add('active-up');
    }
    if (userVote === -1 && downvote) {
        downvote.closest('form').querySelector('.vote-btn').classList.add('active-down');
    }
}

function updatePostLike(form, userVote) {
    const postCard = form.closest('.reddit-post, .reddit-detail');
    if (!postCard) return;

    postCard.querySelectorAll('.post-like-action').forEach(function (button) {
        const isLiked = userVote === 1;
        button.classList.toggle('saved-active', isLiked);
        button.setAttribute('aria-label', isLiked ? 'Liked' : 'Like');
        const hiddenLabel = button.querySelector('.visually-hidden');
        if (hiddenLabel) hiddenLabel.textContent = isLiked ? 'Liked' : 'Like';
    });
}

function initReplyToggles() {
    document.querySelectorAll('[data-reply-target]').forEach(function (button) {
        button.addEventListener('click', function () {
            const targetClass = button.getAttribute('data-reply-target');
            const form = document.querySelector('.' + targetClass);
            if (!form) return;
            form.classList.toggle('d-none');
            if (!form.classList.contains('d-none')) {
                const textarea = form.querySelector('textarea');
                if (textarea) textarea.focus();
            }
        });
    });
}

function initCopyLinks() {
    document.querySelectorAll('[data-copy-link]').forEach(function (button) {
        button.addEventListener('click', function () {
            const link = button.getAttribute('data-copy-link');
            if (!link) return;

            const fallback = function () {
                window.prompt('Copy this link:', link);
            };

            if (!navigator.clipboard || !navigator.clipboard.writeText) {
                fallback();
                return;
            }

            navigator.clipboard.writeText(link)
                .then(function () {
                    const original = button.textContent;
                    button.textContent = 'Copied';
                    setTimeout(function () {
                        button.textContent = original;
                    }, 1600);
                })
                .catch(fallback);
        });
    });
}

function initFlashDismiss() {
    document.querySelectorAll('.alert-dismissible').forEach(function (alert) {
        setTimeout(function () {
            const close = alert.querySelector('.btn-close');
            if (close) close.click();
        }, 5000);
    });
}

function initUiMotion() {
    const targets = document.querySelectorAll('.card-cs, .reddit-post, .utility-card, .product-command, .reddit-feed-header, .reddit-sortbar, .chat-hero, .chat-surface');
    if (!targets.length || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    targets.forEach(function (el) {
        el.classList.add('ui-reveal');
    });

    if (!('IntersectionObserver' in window)) {
        targets.forEach(function (el) { el.classList.add('is-visible'); });
        return;
    }

    const observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (entry.isIntersecting) {
                entry.target.classList.add('is-visible');
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.08 });

    targets.forEach(function (el) { observer.observe(el); });
}

function initChatTextareas() {
    document.querySelectorAll('.chat-textarea').forEach(function (textarea) {
        const resize = function () {
            textarea.style.height = 'auto';
            textarea.style.height = Math.min(textarea.scrollHeight, 132) + 'px';
        };
        textarea.addEventListener('input', resize);
        textarea.addEventListener('keydown', function (e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                textarea.closest('form').requestSubmit();
            }
        });
        resize();
    });
}

function initMobileMenuClose() {
    const menu = document.getElementById('navbarNav');
    if (!menu || !window.bootstrap) return;

    menu.querySelectorAll('a:not(.dropdown-toggle)').forEach(function (link) {
        link.addEventListener('click', function () {
            if (window.innerWidth >= 992) return;
            const collapse = bootstrap.Collapse.getInstance(menu);
            if (collapse) collapse.hide();
        });
    });
}

function scrollChatSurfaces() {
    document.querySelectorAll('[data-scroll-bottom]').forEach(function (el) {
        el.scrollTop = el.scrollHeight;
    });
}

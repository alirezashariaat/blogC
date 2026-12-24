(() => {
    const chat = document.querySelector('.tk-chat');
    const compose = chat?.querySelector('.tk-compose');
    if (!compose || !window.fetch || !window.AbortController) return;

    const field = compose.elements.message;
    const feedback = chat.querySelector('.tk-feedback');
    const thread = chat.querySelector('.tk-thread');
    const scroll = chat.querySelector('.tk-scroll');
    const status = chat.querySelector('.tk-status');
    const close = chat.querySelector('.tk-close');
    const buttons = chat.querySelectorAll('button[type="submit"]');
    let polling = null;
    let sending = false;
    let stopped = false;
    let timer;

    function update(data, sent) {
        if (data.html !== undefined) {
            // موقع خواندن پیام‌های قدیمی، جای کاربر در گفتگو حفظ شود.
            const fromTop = scroll.scrollHeight + scroll.scrollTop;
            const atEnd = Math.abs(scroll.scrollTop) < 40;
            thread.innerHTML = data.html;
            scroll.scrollTop = sent || atEnd ? 0 : fromTop - scroll.scrollHeight;
        }
        chat.dataset.version = data.version;
        status.className = 'tk-status tk-' + data.status;
        status.textContent = data.status_display;
        if (data.closed) {
            stopped = true;
            close.remove();
            chat.querySelector('.tk-closed').hidden = false;
            // پیش‌نویس ارسال‌نشده برای کپی کردن باقی بماند.
            field.readOnly = true;
            compose.hidden = !field.value.trim();
            compose.querySelector('button').hidden = true;
            if (!compose.hidden) feedback.textContent = 'این پیش‌نویس ارسال نشد. می‌توانید متن را کپی کنید.';
        }
    }

    async function sync(form = null) {
        if (stopped || sending || (!form && (document.hidden || polling))) return;
        clearTimeout(timer);
        const controller = new AbortController();
        const url = new URL(form ? form.action : location.href);
        const options = {
            headers: {'X-Requested-With': 'XMLHttpRequest'},
            signal: controller.signal,
            cache: 'no-store'
        };
        if (form) {
            polling?.abort();
            sending = true;
            options.method = 'POST';
            options.body = new FormData(form);
            buttons.forEach(button => button.disabled = true);
            field.readOnly = true;
            feedback.textContent = '';
            compose.querySelectorAll('.errorlist').forEach(el => el.remove());
        } else {
            polling = controller;
            url.searchParams.set('version', chat.dataset.version);
        }
        const timeout = setTimeout(() => controller.abort(), 15000);
        try {
            const response = await fetch(url, options);
            if (response.redirected || [403, 404].includes(response.status)) {
                stopped = true;
                feedback.textContent = 'دسترسی به گفتگو برقرار نیست. صفحه را دوباره باز کنید.';
                return;
            }
            const data = await response.json();
            if (controller.signal.aborted) return;
            if (response.status === 400) {
                feedback.textContent = Object.values(data.errors).flat().join(' ');
                return;
            }
            if (!response.ok && response.status !== 409) throw new Error();
            const sent = form === compose && response.ok;
            if (sent) field.value = '';
            if (feedback.dataset.offline) {
                feedback.textContent = '';
                delete feedback.dataset.offline;
            }
            update(data, sent);
        } catch {
            if (!form && sending) return;
            if (form) {
                delete feedback.dataset.offline;
                feedback.textContent = 'نتیجه درخواست مشخص نیست. قبل از تلاش دوباره، گفتگو را بررسی کنید.';
            } else if (!feedback.textContent) {
                feedback.dataset.offline = '1';
                feedback.textContent = 'ارتباط قطع شده، در حال تلاش دوباره…';
            }
        } finally {
            clearTimeout(timeout);
            if (form) {
                sending = false;
                if (!stopped) {
                    buttons.forEach(button => button.disabled = false);
                    field.readOnly = false;
                    if (form === compose) field.focus({preventScroll: true});
                }
            } else {
                polling = null;
            }
            if (!stopped && !sending && !document.hidden) {
                clearTimeout(timer);
                timer = setTimeout(sync, 5000);
            }
        }
    }

    chat.addEventListener('submit', event => {
        event.preventDefault();
        sync(event.target);
    });
    document.addEventListener('visibilitychange', () => {
        clearTimeout(timer);
        if (!document.hidden) sync();
    });
    timer = setTimeout(sync, 5000);
})();

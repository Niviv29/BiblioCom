document.addEventListener('DOMContentLoaded', () => {
    const root = document.documentElement;
    const clamp01 = (v) => Math.min(Math.max(v, 0), 1);
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    // 1. Confirmação em ações sensíveis
    document.querySelectorAll('[data-confirm]').forEach((el) => {
        el.addEventListener('click', (event) => {
            const msg = el.getAttribute('data-confirm');
            if (msg && !window.confirm(msg)) {
                event.preventDefault();
            }
        });
    });

    // 2. Tema claro / noturno (salvo no navegador)
    const themeBtn = document.getElementById('themeToggle');
    if (themeBtn) {
        themeBtn.addEventListener('click', () => {
            const next = root.getAttribute('data-theme') === 'night' ? 'light' : 'night';
            root.classList.add('theme-fade');
            root.setAttribute('data-theme', next);
            try {
                localStorage.setItem('bibliocom-theme', next);
            } catch (e) {
                /* navegador sem localStorage: segue sem salvar */
            }
            window.setTimeout(() => root.classList.remove('theme-fade'), 850);
        });
    }

    // 3. Menu full-screen
    const drawer = document.getElementById('fullscreenDrawer');
    const menuBtn = document.getElementById('menuOpenBtn');

    const toggleDrawer = (forceState) => {
        if (!drawer || !menuBtn) return;
        const willOpen = typeof forceState === 'boolean'
            ? forceState
            : !drawer.classList.contains('is-open');

        drawer.classList.toggle('is-open', willOpen);
        drawer.setAttribute('aria-hidden', String(!willOpen));
        menuBtn.setAttribute('aria-expanded', String(willOpen));
        document.body.classList.toggle('drawer-open', willOpen);
        document.body.style.overflow = willOpen ? 'hidden' : '';
    };

    if (menuBtn) menuBtn.addEventListener('click', () => toggleDrawer());
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && drawer && drawer.classList.contains('is-open')) {
            toggleDrawer(false);
        }
    });

    // Mosaico: acende o quadro ligado ao link gigante sob o mouse
    const mosaicCards = document.querySelectorAll('[data-mosaic]');
    document.querySelectorAll('[data-mosaic-target]').forEach((link) => {
        link.addEventListener('mouseenter', () => {
            const target = link.getAttribute('data-mosaic-target');
            mosaicCards.forEach((card) => {
                card.classList.toggle('is-lit', card.getAttribute('data-mosaic') === target);
            });
        });
    });

    // 4. Botão voltar ao topo
    const scrollTopBtn = document.getElementById('scrollTopBtn');
    const updateScrollTop = () => {
        if (scrollTopBtn) scrollTopBtn.classList.toggle('is-visible', window.scrollY > 420);
    };
    window.addEventListener('scroll', updateScrollTop, { passive: true });
    updateScrollTop();

    if (scrollTopBtn) {
        scrollTopBtn.addEventListener('click', () => {
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
    }

    // 5. Hero com rolagem: capítulos 01 → 02 → 03 trocam conforme você desce
    const scrolly = document.getElementById('scrollyHero');
    if (scrolly) {
        const sticky = scrolly.querySelector('.scrolly-sticky');
        const slides = Array.from(scrolly.querySelectorAll('.hero-slide'));
        const arches = Array.from(scrolly.querySelectorAll('.arch-slide'));
        const bgLayers = Array.from(scrolly.querySelectorAll('.scrolly-bg-layer'));
        const nums = Array.from(scrolly.querySelectorAll('.hp-num'));
        const fills = Array.from(scrolly.querySelectorAll('.hp-fill'));
        const hint = scrolly.querySelector('.scroll-hint');
        const header = document.getElementById('siteHeader');
        const count = slides.length;
        const HOLD = 1.15; // segura o último capítulo um pouco antes de liberar a página

        let target = 0;
        let current = 0;
        let rafId = null;

        const headerHeight = () => (header ? header.offsetHeight : 0);

        // Converte a posição da rolagem num "índice contínuo" de 0 até (count - 1)
        const measure = () => {
            const rect = scrolly.getBoundingClientRect();
            const total = scrolly.offsetHeight - sticky.offsetHeight;
            const scrolled = headerHeight() - rect.top;
            const progress = total > 0 ? clamp01(scrolled / total) : 0;
            return clamp01(progress * HOLD) * (count - 1);
        };

        // Opacidade com "platô": o capítulo fica nítido perto do seu ponto e some suavemente
        const layerOpacity = (distance) => clamp01(1 - Math.max(0, distance - 0.14) / 0.36);

        const render = (f) => {
            slides.forEach((el, i) => {
                const d = Math.abs(f - i);
                const o = layerOpacity(d);
                el.style.opacity = o;
                el.style.transform = `translate3d(0, ${(i - f) * 46}px, 0)`;
                el.style.filter = `blur(${Math.min(d, 0.6) * 7}px)`;
                el.style.pointerEvents = o > 0.5 ? 'auto' : 'none';
                el.setAttribute('aria-hidden', String(o < 0.5));
            });

            arches.forEach((el, i) => {
                const d = Math.abs(f - i);
                el.style.opacity = layerOpacity(d);
                el.style.transform = `translate3d(0, ${(i - f) * 26}px, 0) scale(${1 - Math.min(d, 0.5) * 0.12})`;
            });

            // Fundo: as cores se misturam continuamente entre capítulos
            bgLayers.forEach((el, i) => {
                if (i === 0) return;
                el.style.opacity = clamp01(f - (i - 1));
            });

            fills.forEach((el, i) => {
                el.style.transform = `scaleX(${clamp01(f - i)})`;
            });

            const active = Math.round(f);
            nums.forEach((btn, i) => btn.classList.toggle('is-active', i === active));

            if (hint) hint.style.opacity = clamp01(1 - f * 1.4);
        };

        // Suavização (lerp): o valor exibido "persegue" a rolagem real, deixando tudo macio
        const tick = () => {
            current += (target - current) * 0.06;
            if (Math.abs(target - current) < 0.0004) current = target;
            render(current);
            rafId = current !== target ? window.requestAnimationFrame(tick) : null;
        };

        const onScroll = () => {
            target = measure();
            if (reduceMotion) {
                current = target;
                render(current);
                return;
            }
            if (!rafId) rafId = window.requestAnimationFrame(tick);
        };

        window.addEventListener('scroll', onScroll, { passive: true });
        window.addEventListener('resize', onScroll);
        current = target = measure();
        render(current);

        // Clicar em 01/02/03 rola suavemente até aquele capítulo
        nums.forEach((btn) => {
            btn.addEventListener('click', () => {
                const index = Number(btn.dataset.goto || 0);
                const total = scrolly.offsetHeight - sticky.offsetHeight;
                const sectionTop = scrolly.getBoundingClientRect().top + window.scrollY - headerHeight();
                const progress = (index / (count - 1)) / HOLD;
                window.scrollTo({ top: sectionTop + progress * total + 2, behavior: 'smooth' });
            });
        });
    }

    // 6. Block-wipe nos títulos ao entrarem na tela
    const wipeTargets = document.querySelectorAll('[data-wipe]');
    if ('IntersectionObserver' in window && wipeTargets.length > 0 && !reduceMotion) {
        wipeTargets.forEach((el) => el.classList.add('wipe-ready'));
        const observer = new IntersectionObserver(
            (entries) => {
                entries.forEach((entry) => {
                    if (entry.isIntersecting) {
                        // pequeno atraso para o olho perceber o bloco antes de ele abrir
                        window.setTimeout(() => entry.target.classList.add('is-revealed'), 180);
                        observer.unobserve(entry.target);
                    }
                });
            },
            { threshold: 0.35 }
        );
        wipeTargets.forEach((el) => observer.observe(el));
    }

    // 7. Acordeões (+ / ×)
    document.querySelectorAll('.accordion-trigger').forEach((trigger) => {
        trigger.addEventListener('click', () => {
            const item = trigger.closest('.accordion-item');
            if (!item) return;
            const expanded = item.classList.toggle('is-open');
            trigger.setAttribute('aria-expanded', String(expanded));
        });
    });
});

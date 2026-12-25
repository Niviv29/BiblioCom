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
                card.classList.toggle('is-lit', target === 'all' || card.getAttribute('data-mosaic') === target);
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

    // 5. Hero automático temporizado: 01 ━━ 02 ━━ 03 (sem linha sobrando depois do 03!)
    const scrolly = document.getElementById('scrollyHero');
    if (scrolly) {
        const slides = Array.from(scrolly.querySelectorAll('.hero-slide'));
        const arches = Array.from(scrolly.querySelectorAll('.arch-slide'));
        const bgLayers = Array.from(scrolly.querySelectorAll('.scrolly-bg-layer'));
        const nums = Array.from(scrolly.querySelectorAll('.hp-num'));
        const rails = Array.from(scrolly.querySelectorAll('.hp-rail'));
        const fills = rails.map((rail) => rail.querySelector('.hp-fill'));
        const count = slides.length;
        const SLIDE_DURATION_MS = 5800;

        let activeIndex = 0;
        let elapsedMs = 0;
        let lastTs = performance.now();

        const paintRails = (progress) => {
            if (fills.length < 2) return;
            if (activeIndex === 0) {
                // Indo do 01 → 02: primeira linha estica e enche da esquerda p/ direita
                rails[0].classList.add('is-active');
                rails[1].classList.remove('is-active');
                fills[0].style.transformOrigin = 'left center';
                fills[0].style.transform = `scaleX(${progress})`;
                fills[1].style.transform = 'scaleX(0)';
            } else if (activeIndex === 1) {
                // Indo do 02 → 03: primeira linha fica cheia, segunda estica e enche rumo ao 03
                rails[0].classList.remove('is-active');
                rails[1].classList.add('is-active');
                fills[0].style.transformOrigin = 'left center';
                fills[0].style.transform = 'scaleX(1)';
                fills[1].style.transformOrigin = 'left center';
                fills[1].style.transform = `scaleX(${progress})`;
            } else {
                // No 03 voltando suavemente para o 01: rebobina da direita p/ esquerda (03 → 02 → 01)
                const firstHalf = progress < 0.5;
                rails[1].classList.toggle('is-active', firstHalf);
                rails[0].classList.toggle('is-active', !firstHalf);
                fills[0].style.transformOrigin = 'left center';
                fills[1].style.transformOrigin = 'left center';
                if (firstHalf) {
                    fills[1].style.transform = `scaleX(${1 - progress * 2})`;
                    fills[0].style.transform = 'scaleX(1)';
                } else {
                    fills[1].style.transform = 'scaleX(0)';
                    fills[0].style.transform = `scaleX(${1 - (progress - 0.5) * 2})`;
                }
            }
        };

        const goToSlide = (nextIndex) => {
            activeIndex = ((nextIndex % count) + count) % count;
            elapsedMs = 0;

            slides.forEach((el, i) => {
                const active = i === activeIndex;
                el.classList.toggle('is-active', active);
                el.setAttribute('aria-hidden', String(!active));
            });

            arches.forEach((el, i) => el.classList.toggle('is-active', i === activeIndex));
            bgLayers.forEach((el, i) => el.classList.toggle('is-active', i === activeIndex));
            nums.forEach((btn, i) => btn.classList.toggle('is-active', i === activeIndex));

            paintRails(0);
        };

        nums.forEach((btn, i) => {
            btn.addEventListener('click', () => {
                goToSlide(i);
                lastTs = performance.now();
            });
        });

        goToSlide(0);

        if (count > 1) {
            const loop = (now) => {
                const dt = now - lastTs;
                lastTs = now;

                if (!document.hidden) {
                    elapsedMs += dt;
                    const progress = clamp01(elapsedMs / SLIDE_DURATION_MS);
                    paintRails(progress);
                    if (elapsedMs >= SLIDE_DURATION_MS) {
                        goToSlide(activeIndex + 1);
                    }
                }
                window.requestAnimationFrame(loop);
            };
            window.requestAnimationFrame(loop);
        }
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

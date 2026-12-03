(function () {
    "use strict";

    function initTechthingsAcademy() {
        if (window.__ttAcademyInitialized) {
            return;
        }
        window.__ttAcademyInitialized = true;

        // 1. Sticky Header Elevation & Scroll-To-Top
        const header = document.querySelector("header#top");
        const scrollTopBtn = document.getElementById("ttScrollTop");

        const onScroll = () => {
            const y = window.scrollY || window.pageYOffset;
            if (header) {
                header.classList.toggle("is-sticky", y > 40);
            }
            if (scrollTopBtn) {
                scrollTopBtn.classList.toggle("show", y > 320);
            }
        };
        window.addEventListener("scroll", onScroll, { passive: true });
        onScroll();

        if (scrollTopBtn) {
            scrollTopBtn.addEventListener("click", () => {
                window.scrollTo({ top: 0, behavior: "smooth" });
            });
        }

        // 2. Course Category Tabs Filtering on Homepage (supports multi-section assignment)
        const tabButtons = document.querySelectorAll(".tt-courses-nav .tt-tab-btn");
        const courseItems = document.querySelectorAll(".tt-course-col");
        if (tabButtons.length && courseItems.length) {
            tabButtons.forEach((btn) => {
                btn.addEventListener("click", () => {
                    tabButtons.forEach((b) => b.classList.remove("active"));
                    btn.classList.add("active");
                    const filter = (btn.dataset.track || "all").trim();
                    courseItems.forEach((col) => {
                        const tracks = (col.dataset.track || "").split(/\s+/).filter(Boolean);
                        if (filter === "all" || tracks.includes(filter)) {
                            col.classList.remove("d-none");
                        } else {
                            col.classList.add("d-none");
                        }
                    });
                });
            });
        }

        // 3. Instructor Profile Switcher Carousel
        const instThumbs = document.querySelectorAll(".tt-inst-thumb");
        const instSlides = document.querySelectorAll(".tt-inst-slide");
        const prevBtn = document.getElementById("ttInstPrev");
        const nextBtn = document.getElementById("ttInstNext");
        let currentInst = 0;

        const showInstructor = (idx) => {
            if (!instSlides.length) return;
            currentInst = (idx + instSlides.length) % instSlides.length;
            instSlides.forEach((s, i) => s.classList.toggle("d-none", i !== currentInst));
            instThumbs.forEach((t, i) => t.classList.toggle("active", i === currentInst));
        };

        if (instSlides.length) {
            instThumbs.forEach((thumb, i) => {
                thumb.addEventListener("click", () => showInstructor(i));
            });
            if (prevBtn) prevBtn.addEventListener("click", () => showInstructor(currentInst - 1));
            if (nextBtn) nextBtn.addEventListener("click", () => showInstructor(currentInst + 1));
            showInstructor(0);
        }

        // 4. Animated Fact Counters on Scroll
        const counters = document.querySelectorAll(".tt-counter-val");
        if (counters.length && "IntersectionObserver" in window) {
            const observer = new IntersectionObserver((entries) => {
                entries.forEach((entry) => {
                    if (!entry.isIntersecting) return;
                    const el = entry.target;
                    if (el.dataset.counted) return;
                    el.dataset.counted = "1";
                    const target = parseInt(el.dataset.target || "0", 10);
                    const suffix = el.dataset.suffix || "";
                    const duration = 1200;
                    const start = performance.now();
                    const tick = (now) => {
                        const progress = Math.min((now - start) / duration, 1);
                        const val = Math.floor(target * progress);
                        el.textContent = `${val}${suffix}`;
                        if (progress < 1) requestAnimationFrame(tick);
                    };
                    requestAnimationFrame(tick);
                });
            }, { threshold: 0.3 });
            counters.forEach((c) => observer.observe(c));
        }

        // 5. Header Live Search & Branded Category Dropdown
        const searchForm = document.getElementById("ttHeaderSearchForm");
        const trackInput = document.getElementById("ttHeaderTrackInput");
        const catDropdown = document.getElementById("ttHeaderCatDropdown");
        const catBtn = document.getElementById("ttHeaderCatBtn");
        const catLabel = document.getElementById("ttHeaderCatLabel");
        const catMenu = document.getElementById("ttHeaderCatMenu");
        const searchInput = document.getElementById("ttHeaderSearchInput");
        const resultsPop = document.getElementById("ttHeaderSearchResults");

        if (searchForm && trackInput && catDropdown && catBtn && catLabel && catMenu && searchInput && resultsPop) {
            let debounceTimer = null;
            let activeAbort = null;

            const setSelectedCategory = (value) => {
                const options = catMenu.querySelectorAll("li[data-value]");
                let matched = null;
                options.forEach((opt) => {
                    const isMatch = opt.dataset.value === value;
                    opt.classList.toggle("active", isMatch);
                    if (isMatch) matched = opt;
                });
                if (matched) {
                    trackInput.value = matched.dataset.value;
                    catLabel.textContent = matched.dataset.label || matched.textContent.trim();
                }
            };

            // Pre-populate state from current URL when on /courses
            const urlParams = new URLSearchParams(window.location.search);
            const initTrack = (urlParams.get("track") || "").toLowerCase();
            const initQ = urlParams.get("q") || "";
            if (initTrack) {
                setSelectedCategory(initTrack);
            }
            if (initQ && window.location.pathname.indexOf("/courses") === 0) {
                searchInput.value = initQ;
            }

            const closeDropdown = () => {
                catDropdown.classList.remove("open");
                catBtn.setAttribute("aria-expanded", "false");
            };

            const closeResults = () => {
                resultsPop.classList.add("d-none");
            };

            const renderResults = (data) => {
                resultsPop.replaceChildren();
                const items = (data && data.results) || [];
                const total = (data && data.count) || 0;

                if (!items.length) {
                    const empty = document.createElement("div");
                    empty.className = "tt-sr-empty";
                    empty.textContent = "No matching Odoo courses or lessons found.";
                    resultsPop.appendChild(empty);
                } else {
                    items.forEach((item) => {
                        const row = document.createElement("a");
                        row.className = "tt-sr-item";
                        row.href = item.url || "/courses";

                        const topRow = document.createElement("div");
                        topRow.className = "tt-sr-top";

                        const badge = document.createElement("span");
                        badge.className = "tt-sr-badge";
                        badge.textContent = item.track_label || "Odoo";

                        const price = document.createElement("span");
                        price.className = "tt-sr-price";
                        price.textContent = item.tuition || "";

                        topRow.appendChild(badge);
                        topRow.appendChild(price);

                        const title = document.createElement("div");
                        title.className = "tt-sr-title";
                        title.textContent = item.title || "";

                        row.appendChild(topRow);
                        row.appendChild(title);

                        if (item.matched_lesson) {
                            const sub = document.createElement("div");
                            sub.className = "tt-sr-lesson";
                            sub.textContent = `Includes: ${item.matched_lesson}`;
                            row.appendChild(sub);
                        }
                        resultsPop.appendChild(row);
                    });

                    const foot = document.createElement("a");
                    foot.className = "tt-sr-all";
                    foot.href = (data && data.view_all_url) || "/courses";
                    foot.textContent = `View all ${total} matching course${total === 1 ? "" : "s"} in catalog →`;
                    resultsPop.appendChild(foot);
                }
                resultsPop.classList.remove("d-none");
            };

            const runLiveSearch = async () => {
                const trackVal = trackInput.value || "all";
                const qVal = (searchInput.value || "").trim();
                if (activeAbort) {
                    activeAbort.abort();
                }
                activeAbort = new AbortController();
                try {
                    const qs = new URLSearchParams({ track: trackVal, q: qVal }).toString();
                    const resp = await fetch(`/academy/search?${qs}`, { signal: activeAbort.signal });
                    if (!resp.ok) return;
                    const data = await resp.json();
                    renderResults(data);
                } catch (err) {
                    if (err && err.name !== "AbortError") {
                        closeResults();
                    }
                }
            };

            catBtn.addEventListener("click", (ev) => {
                ev.preventDefault();
                ev.stopPropagation();
                const isOpen = catDropdown.classList.toggle("open");
                catBtn.setAttribute("aria-expanded", isOpen ? "true" : "false");
                if (isOpen) closeResults();
            });

            catMenu.querySelectorAll("li[data-value]").forEach((opt) => {
                opt.addEventListener("click", (ev) => {
                    ev.stopPropagation();
                    setSelectedCategory(opt.dataset.value);
                    closeDropdown();
                    runLiveSearch();
                    searchInput.focus();
                });
            });

            searchInput.addEventListener("input", () => {
                clearTimeout(debounceTimer);
                const val = (searchInput.value || "").trim();
                if (!val && trackInput.value === "all") {
                    closeResults();
                    return;
                }
                debounceTimer = setTimeout(runLiveSearch, 140);
            });

            searchInput.addEventListener("focus", () => {
                if ((searchInput.value || "").trim() || trackInput.value !== "all") {
                    runLiveSearch();
                }
            });

            document.addEventListener("click", (ev) => {
                if (!searchForm.contains(ev.target)) {
                    closeDropdown();
                    closeResults();
                }
            });

            document.addEventListener("keydown", (ev) => {
                if (ev.key === "Escape") {
                    closeDropdown();
                    closeResults();
                }
            });
        }

        // 6. Custom Branded Select Replacement on /courses & /register (eliminates native wrapped caret & OS blue)
        const selects = document.querySelectorAll(".tt-academy-wrap select.form-select");
        if (selects.length) {
            const closeAllCustomSelects = (except) => {
                document.querySelectorAll(".tt-custom-select.open").forEach((el) => {
                    if (el !== except) {
                        el.classList.remove("open");
                        const b = el.querySelector(".tt-cs-btn");
                        if (b) b.setAttribute("aria-expanded", "false");
                    }
                });
            };

            selects.forEach((select) => {
                if (select.dataset.ttEnhanced) return;
                select.dataset.ttEnhanced = "1";

                const isPill = select.classList.contains("rounded-pill");
                select.classList.add("d-none");

                const wrap = document.createElement("div");
                wrap.className = `tt-custom-select${isPill ? " is-pill" : ""}`;

                const btn = document.createElement("button");
                btn.type = "button";
                btn.className = "tt-cs-btn";
                btn.setAttribute("aria-expanded", "false");
                btn.setAttribute("aria-haspopup", "listbox");

                const labelSpan = document.createElement("span");
                labelSpan.className = "tt-cs-label";
                const initOpt = select.options[select.selectedIndex] || select.options[0];
                labelSpan.textContent = initOpt ? initOpt.textContent.trim() : "";

                const caretSvg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
                caretSvg.setAttribute("class", "tt-cs-caret");
                caretSvg.setAttribute("width", "12");
                caretSvg.setAttribute("height", "12");
                caretSvg.setAttribute("viewBox", "0 0 12 12");
                caretSvg.setAttribute("fill", "none");
                caretSvg.setAttribute("aria-hidden", "true");
                const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
                path.setAttribute("d", "M2.5 4.5L6 8L9.5 4.5");
                path.setAttribute("stroke", "#111315");
                path.setAttribute("stroke-width", "1.9");
                path.setAttribute("stroke-linecap", "round");
                path.setAttribute("stroke-linejoin", "round");
                caretSvg.appendChild(path);

                btn.appendChild(labelSpan);
                btn.appendChild(caretSvg);

                const menu = document.createElement("ul");
                menu.className = "tt-cs-menu";
                menu.setAttribute("role", "listbox");

                Array.from(select.options).forEach((opt, idx) => {
                    const li = document.createElement("li");
                    li.setAttribute("role", "option");
                    li.dataset.value = opt.value;
                    li.textContent = opt.textContent.trim();
                    if (idx === select.selectedIndex) {
                        li.classList.add("active");
                    }
                    li.addEventListener("click", (ev) => {
                        ev.stopPropagation();
                        select.value = li.dataset.value;
                        select.dispatchEvent(new Event("change", { bubbles: true }));
                        labelSpan.textContent = li.textContent;
                        menu.querySelectorAll("li").forEach((m) => m.classList.remove("active"));
                        li.classList.add("active");
                        wrap.classList.remove("open");
                        btn.setAttribute("aria-expanded", "false");
                    });
                    menu.appendChild(li);
                });

                btn.addEventListener("click", (ev) => {
                    ev.preventDefault();
                    ev.stopPropagation();
                    const willOpen = !wrap.classList.contains("open");
                    closeAllCustomSelects(wrap);
                    wrap.classList.toggle("open", willOpen);
                    btn.setAttribute("aria-expanded", willOpen ? "true" : "false");
                });

                if (select.id) {
                    const assocLabel = document.querySelector(`label[for="${select.id}"]`);
                    if (assocLabel) {
                        assocLabel.addEventListener("click", (ev) => {
                            ev.preventDefault();
                            ev.stopPropagation();
                            closeAllCustomSelects(wrap);
                            const willOpen = !wrap.classList.contains("open");
                            wrap.classList.toggle("open", willOpen);
                            btn.setAttribute("aria-expanded", willOpen ? "true" : "false");
                            btn.focus();
                        });
                    }
                }

                wrap.appendChild(btn);
                wrap.appendChild(menu);
                select.insertAdjacentElement("afterend", wrap);
            });

            document.addEventListener("click", (ev) => {
                if (!ev.target.closest(".tt-custom-select")) {
                    closeAllCustomSelects(null);
                }
            });
            document.addEventListener("keydown", (ev) => {
                if (ev.key === "Escape") {
                    closeAllCustomSelects(null);
                }
            });
        }

        // 7. Deterministic .is-selected state on /register Payment Option Cards
        const payRadios = document.querySelectorAll('.tt-pay-option-card input[type="radio"]');
        if (payRadios.length) {
            const syncPayCards = () => {
                document.querySelectorAll(".tt-pay-option-card").forEach((card) => {
                    const r = card.querySelector('input[type="radio"]');
                    card.classList.toggle("is-selected", Boolean(r && r.checked));
                });
            };
            payRadios.forEach((r) => r.addEventListener("change", syncPayCards));
            syncPayCards();
        }

        // 8. Newsletter Ajax Subscription
        const nlForm = document.getElementById("ttNewsletterForm");
        if (nlForm) {
            nlForm.addEventListener("submit", async (ev) => {
                ev.preventDefault();
                const msgBox = document.getElementById("ttNewsletterMsg");
                const fd = new FormData(nlForm);
                try {
                    const resp = await fetch("/academy/newsletter", {
                        method: "POST",
                        body: fd,
                    });
                    const data = await resp.json();
                    if (msgBox) {
                        msgBox.textContent = data.message || "Subscribed!";
                        msgBox.className = data.ok ? "mt-3 text-white fw-semibold" : "mt-3 text-warning fw-semibold";
                    }
                    if (data.ok) nlForm.reset();
                } catch (e) {
                    if (msgBox) {
                        msgBox.textContent = "Thank you! Your subscription has been noted.";
                        msgBox.className = "mt-3 text-white fw-semibold";
                    }
                }
            });
        }

        // 9. Bidirectional Scroll Appear & Disappear Animations
        const animSelectors = [
            ".tg-section-title",
            ".tt-feature-card",
            ".tt-about-img-wrap",
            ".tt-checklist li",
            ".tt-course-card",
            ".tt-work-visual",
            ".tt-wf-box",
            ".tt-fact-banner",
            ".tt-inst-visual",
            ".tt-inst-switcher",
            ".tt-newsletter-area .tt-nl-visual",
            ".tt-newsletter-area h2",
            ".tt-event-card",
            ".tt-blog-card",
            ".tt-dual-card",
            ".tt-step-card",
            ".tt-brochure-card",
            ".tt-contact-card",
            ".tt-form-card",
            ".tt-faq-accordion",
        ].join(", ");

        const prefersReduced =
            window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        const animEls = Array.from(document.querySelectorAll(animSelectors)).filter(
            (el) => !el.closest(".tt-banner-area") && !el.closest(".tt-inner-hero")
        );

        if (animEls.length && "IntersectionObserver" in window && !prefersReduced) {
            // Assign subtle horizontal wave stagger per grid/row
            document.querySelectorAll(".tt-academy-wrap .row, .tt-checklist").forEach((group) => {
                let idx = 0;
                group.querySelectorAll(animSelectors).forEach((child) => {
                    child.style.setProperty("--tt-delay", `${(idx % 4) * 65}ms`);
                    idx += 1;
                });
            });

            const vh = window.innerHeight || document.documentElement.clientHeight;
            animEls.forEach((el) => {
                el.classList.add("tt-scroll-anim");
                const rect = el.getBoundingClientRect();
                if (rect.top < vh - 16 && rect.bottom > 16) {
                    el.classList.add("tt-in-view");
                } else if (rect.bottom <= 16) {
                    el.classList.add("tt-exit-up");
                } else {
                    el.classList.add("tt-exit-down");
                }
            });

            const scrollObserver = new IntersectionObserver(
                (entries) => {
                    const isEditMode = document.body.classList.contains("editor_enable");
                    entries.forEach((entry) => {
                        const el = entry.target;
                        if (isEditMode) {
                            el.classList.add("tt-in-view");
                            el.classList.remove("tt-exit-up", "tt-exit-down");
                            return;
                        }
                        if (entry.isIntersecting && entry.intersectionRatio >= 0.02) {
                            el.classList.add("tt-in-view");
                            el.classList.remove("tt-exit-up", "tt-exit-down");
                        } else if (!entry.isIntersecting) {
                            el.classList.remove("tt-in-view");
                            if (entry.boundingClientRect.top < 0) {
                                el.classList.add("tt-exit-up");
                                el.classList.remove("tt-exit-down");
                            } else {
                                el.classList.add("tt-exit-down");
                                el.classList.remove("tt-exit-up");
                            }
                        }
                    });
                },
                {
                    threshold: [0, 0.02, 0.12],
                    rootMargin: "-16px 0px -16px 0px",
                }
            );

            animEls.forEach((el) => scrollObserver.observe(el));

            // Snap all elements visible immediately if user activates Odoo Website Editor
            if ("MutationObserver" in window) {
                const bodyObs = new MutationObserver(() => {
                    if (document.body.classList.contains("editor_enable")) {
                        animEls.forEach((el) => {
                            el.classList.add("tt-in-view");
                            el.classList.remove("tt-exit-up", "tt-exit-down");
                        });
                    }
                });
                bodyObs.observe(document.body, { attributes: true, attributeFilter: ["class"] });
            }
        }

        // ==========================================================
        // 10. Make Course Header Review Stars Directly Interactive
        // ==========================================================
        document.addEventListener("click", (e) => {
            const starsWrap = e.target.closest(".o_rating_popup_composer .o_rating_popup_composer_stars");
            if (!starsWrap) {
                return;
            }
            const composerRoot = starsWrap.closest(".o_rating_popup_composer");
            if (!composerRoot) {
                return;
            }
            const modalTrigger = composerRoot.querySelector('button[data-bs-target="#ratingpopupcomposer"]');
            if (modalTrigger) {
                modalTrigger.click();
                return;
            }
            const reviewTab = document.getElementById("review-tab");
            if (reviewTab) {
                reviewTab.click();
                const reviewPane = document.getElementById("review");
                if (reviewPane) {
                    reviewPane.scrollIntoView({ behavior: "smooth", block: "start" });
                }
            }
        });

        // ==========================================================
        // 11. Protected Video Vault Completion Listener
        // ==========================================================
        window.addEventListener("message", (event) => {
            if (event.origin !== window.location.origin) {
                return;
            }
            const data = event.data || {};
            if (data.type !== "tt_video_ended" || !data.slideId) {
                return;
            }
            const doneBtn = document.querySelector(
                `.o_wslides_lesson_aside_list a[href*="/slides/slide/"][href$="${data.slideId}"]`
            ) || document.querySelector('.o_wslides_done_button:not(.completed), .o_wslides_fs_sidebar_list_item.active .o_wslides_fs_toggle_completed');
            if (doneBtn && !doneBtn.classList.contains("o_wslides_fs_slide_completed")) {
                // Only click explicit completion toggles for enrolled learners
                if (doneBtn.matches(".o_wslides_done_button, .o_wslides_fs_toggle_completed")) {
                    doneBtn.click();
                }
            }
        });
    }

    if (document.readyState !== "loading") {
        initTechthingsAcademy();
    } else {
        document.addEventListener("DOMContentLoaded", initTechthingsAcademy);
    }
})();

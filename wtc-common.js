/* ============================================================================
 * WTC-COMMON.JS — Unified Tracking, Attribution & Interactive Helpers
 * Used across all Wealth Trend Compass web pages (EN, DA, and future locales)
 * ============================================================================ */
(function () {
    'use strict';

    window.dataLayer = window.dataLayer || [];

    function cleanTag(val, maxLen) {
        return String(val || '').replace(/[^a-zA-Z0-9_.-]/g, '').substring(0, maxLen || 40);
    }

    function getCurrentPageName() {
        var p = window.location.pathname || '/';
        if (p === '/' || p === '') return 'index.html';
        return p.replace(/^\/+/, '');
    }

    function getActiveRef() {
        var params = new URLSearchParams(window.location.search);
        var hasGoogle = Boolean(
            params.get('gclid') || params.get('gad_source') || params.get('gbraid') || params.get('wbraid')
        );
        var hasBing = Boolean(params.get('msclkid'));
        var autoAd = hasGoogle ? 'google_ads' : (hasBing ? 'bing_ads' : null);
        var incoming = params.get('utm_source') || params.get('ref') || params.get('source') || autoAd;

        if (incoming) {
            var cleaned = cleanTag(incoming, 40);
            try { sessionStorage.setItem('wtc_ref_source', cleaned); } catch (e) {}
            return cleaned;
        }
        try {
            return sessionStorage.getItem('wtc_ref_source') || 'direct';
        } catch (e) {
            return 'direct';
        }
    }

    function getForwardableParams() {
        var params = new URLSearchParams(window.location.search);
        var keep = ['lp', 'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'gclid', 'gad_source', 'gbraid', 'wbraid', 'msclkid'];
        var out = {};
        keep.forEach(function (k) {
            var v = params.get(k);
            if (v) out[k] = v;
        });
        return out;
    }

    function decorateLinks() {
        var activeRef = getActiveRef();
        var fwd = getForwardableParams();
        var pageLang = (document.documentElement.lang || 'en').toLowerCase().slice(0, 2);

        // 1. Decorate all Streamlit Cockpit & internal forward links
        document.querySelectorAll('a[href*="wealth-trend-compass.streamlit.app"], a[data-forward-utm="true"]').forEach(function (anchor) {
            try {
                var url = new URL(anchor.href, window.location.origin);
                var btnRef = anchor.getAttribute('data-cta-id') || url.searchParams.get('cta') || url.searchParams.get('ref');

                Object.keys(fwd).forEach(function (k) {
                    if (!url.searchParams.has(k)) {
                        url.searchParams.set(k, fwd[k]);
                    }
                });
                if (btnRef) {
                    url.searchParams.set('cta', cleanTag(btnRef, 40));
                }
                if (activeRef && activeRef !== 'direct') {
                    url.searchParams.set('ref', activeRef);
                    if (!url.searchParams.has('utm_source')) {
                        url.searchParams.set('utm_source', activeRef);
                    }
                }
                if (url.hostname.indexOf('streamlit.app') !== -1 && !url.searchParams.has('lang')) {
                    url.searchParams.set('lang', pageLang);
                }
                anchor.href = url.toString();
            } catch (err) {}
        });

        // 2. Decorate all Stripe Checkout links with client_reference_id
        document.querySelectorAll('a[href*="buy.stripe.com"]').forEach(function (anchor) {
            try {
                var url = new URL(anchor.href);
                var planTag = cleanTag(anchor.getAttribute('data-plan-tag') || 'pro', 24);
                var refId = cleanTag((activeRef || 'direct') + '_' + planTag, 60);
                url.searchParams.set('client_reference_id', refId);
                anchor.href = url.toString();
            } catch (err) {}
        });
    }

    function pushEventAndNavigate(payload, targetUrl, openInNewTab) {
        var navigated = false;
        function go() {
            if (navigated) return;
            navigated = true;
            if (openInNewTab) {
                window.open(targetUrl, '_blank', 'noopener');
            } else {
                window.location.href = targetUrl;
            }
        }
        payload.eventCallback = go;
        payload.eventTimeout = 380;
        window.dataLayer.push(payload);
        setTimeout(go, 400);
    }

    // Track clicks with safe eventCallback for same-tab navigation
    document.addEventListener('click', function (e) {
        var link = e.target.closest('a[href]');
        if (!link) return;
        var href = link.getAttribute('href') || '';
        if (!href || href.charAt(0) === '#') return;

        var isCockpit = href.indexOf('wealth-trend-compass.streamlit.app') !== -1;
        var isStripe = href.indexOf('buy.stripe.com') !== -1;
        if (!isCockpit && !isStripe) return;

        var pageName = getCurrentPageName();
        var activeRef = getActiveRef();
        var ctaId = link.getAttribute('data-cta-id') || pageName;
        var isNewTab = link.getAttribute('target') === '_blank';

        var payload = isCockpit
            ? {
                  event: 'start_trial_click',
                  cta_location: ctaId,
                  source_page: pageName,
                  traffic_source: activeRef
              }
            : {
                  event: 'begin_stripe_checkout',
                  plan_url: link.href,
                  cta_location: ctaId,
                  source_page: pageName,
                  traffic_source: activeRef
              };

        if (!isNewTab && !e.metaKey && !e.ctrlKey && !e.shiftKey) {
            e.preventDefault();
            pushEventAndNavigate(payload, link.href, false);
        } else {
            window.dataLayer.push(payload);
        }
    });

    // Expose global helpers for pages
    window.WTC = {
        getActiveRef: getActiveRef,
        decorateLinks: decorateLinks,
        pushEventAndNavigate: pushEventAndNavigate,
        buildCockpitUrl: function (extraParams) {
            var activeRef = getActiveRef();
            var fwd = getForwardableParams();
            var pageLang = (document.documentElement.lang || 'en').toLowerCase().slice(0, 2);
            var url = new URL('https://wealth-trend-compass.streamlit.app/');
            Object.keys(fwd).forEach(function (k) { url.searchParams.set(k, fwd[k]); });
            if (activeRef && activeRef !== 'direct') {
                url.searchParams.set('ref', activeRef);
                if (!url.searchParams.has('utm_source')) {
                    url.searchParams.set('utm_source', activeRef);
                }
            }
            url.searchParams.set('lang', pageLang);
            if (extraParams) {
                Object.keys(extraParams).forEach(function (k) {
                    if (extraParams[k] !== undefined && extraParams[k] !== null && extraParams[k] !== '') {
                        url.searchParams.set(k, extraParams[k]);
                    }
                });
            }
            return url.toString();
        }
    };

    // Subtle Danish banner on English root page if browser language is Danish
    function maybeShowDanishHint() {
        var hintEl = document.getElementById('wtcLangHintBanner');
        if (!hintEl) return;
        try {
            if (sessionStorage.getItem('wtc_lang_hint_dismissed') === '1') return;
        } catch (e) {}
        var navLang = (navigator.language || '').toLowerCase();
        if (navLang.indexOf('da') === 0) {
            hintEl.classList.remove('hidden');
        }
    }

    window.dismissLangHint = function () {
        var hintEl = document.getElementById('wtcLangHintBanner');
        if (hintEl) hintEl.classList.add('hidden');
        try { sessionStorage.setItem('wtc_lang_hint_dismissed', '1'); } catch (e) {}
    };

    document.addEventListener('DOMContentLoaded', function () {
        decorateLinks();
        maybeShowDanishHint();
    });
})();

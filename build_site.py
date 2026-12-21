# ==============================================================================
# BUILD_SITE.PY — GENERATES MULTILINGUAL STATIC WEBSITE (EN + DA, EXTENSIBLE)
# Outputs:
#   - index.html          (English homepage — preserves PUBLIC_BRIEF block)
#   - screener.html       (English Trend Screener page + 3-tier pricing)
#   - da/index.html       (Danish homepage)
#   - da/screener.html    (Danish Trend Screener page + 3-tier pricing)
#
# Run locally in your wealthtrendcompass-web folder:
#   python build_site.py
# ==============================================================================
import html
import json
import os
import re

COPY_FILE = "site_copy.json"
REPLAY_DATA_JS = "wtc-replay-data.js"
REPLAY_SOURCES = {
    "sp500": "wtc_screener_usd_sp500_replay.json",
    "eur_etf": "wtc_screener_eur_etf_replay.json",
}
COCKPIT_BASE_URL = "https://wealth-trend-compass.streamlit.app/"
GTM_ID = "GTM-T8B94NW4"

# ==============================================================================
# CENTRAL STRIPE LINKS — UPDATE HERE WHEN NEW PRO / FAMILY LINKS ARE CREATED
# Any placeholder starting with "REPLACE_WITH_" automatically falls back to the
# 30-day free Pro trial in the Cockpit so live pages never have dead buttons.
# ==============================================================================
STRIPE_LINKS = {
    "core": {
        "annual": "https://buy.stripe.com/6oU14f8pFfg4gnS7cUaVa01",   # €240/yr (LIVE)
        "monthly": "https://buy.stripe.com/00w7sD49p9VK9Zu9l2aVa02",  # €24/mo  (LIVE)
    },
    "pro": {
        "annual": "https://buy.stripe.com/7sY4gr0XdaZO3B6dBiaVa04",   # €480/yr (LIVE)
        "monthly": "https://buy.stripe.com/fZu14f0Xdc3S3B654MaVa03",  # €48/mo  (LIVE)
    },
    "family": {
        "annual": "https://buy.stripe.com/bJecMX8pF0la7Rm68QaVa05",   # €890/yr (LIVE)
        "monthly": "https://buy.stripe.com/bJecMX8pF0la7Rm68QaVa05",  # €890/yr (annual only, LIVE)
    },
}


def _esc(text: str) -> str:
    return html.escape(str(text or ""), quote=True)


def _is_live_stripe(url: str) -> bool:
    return bool(url) and url.startswith("https://buy.stripe.com/")


def _extract_existing_public_brief(index_path: str = "index.html") -> str:
    """Preserves the auto-synced PUBLIC_BRIEF block from index.html so alert_mailer.py keeps working."""
    if os.path.exists(index_path):
        try:
            with open(index_path, "r", encoding="utf-8") as f:
                content = f.read()
            m = re.search(
                r"(<!-- PUBLIC_BRIEF_START -->.*?<!-- PUBLIC_BRIEF_END -->)",
                content,
                flags=re.DOTALL,
            )
            if m:
                return m.group(1)
        except Exception:
            pass
    return """<!-- PUBLIC_BRIEF_START -->
    <section id="latest-brief" class="py-10 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
        <div class="bg-white rounded-3xl p-8 border-2 border-[#d97706] shadow-md">
            <h2 class="text-2xl font-bold text-[#0f241d] mb-2">Weekly Market Weather Archive (Updated Every Friday 23:00 CET)</h2>
            <p class="text-sm text-slate-600 mb-4">View our 4-week delayed public archive in the full track record or unlock this Friday's live reading inside your 30-day free trial.</p>
            <a href="/insights.html" class="text-sm font-bold text-teal-700 hover:underline">View Verified Regime Track Record &rarr;</a>
        </div>
    </section>
    <!-- PUBLIC_BRIEF_END -->"""


def _render_head(
    lang: str,
    title: str,
    desc: str,
    canonical: str,
    alt_en: str,
    alt_da: str,
    extra_ld_json: str = "",
) -> str:
    return f"""<!DOCTYPE html>
<html lang="{lang}" class="scroll-smooth">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{_esc(title)}</title>
    <meta name="description" content="{_esc(desc)}">
    <meta name="robots" content="index, follow">
    <link rel="canonical" href="{canonical}">
    <link rel="alternate" hreflang="en" href="{alt_en}">
    <link rel="alternate" hreflang="da" href="{alt_da}">
    <link rel="alternate" hreflang="x-default" href="{alt_en}">
    <link rel="icon" type="image/jpeg" href="/WTC_icon_500.jpg">

    <meta property="og:type" content="website">
    <meta property="og:url" content="{canonical}">
    <meta property="og:title" content="{_esc(title)}">
    <meta property="og:description" content="{_esc(desc)}">
    <meta property="og:image" content="https://wealthtrendcompass.com/WTC_logo_final.jpg">
    <meta property="og:site_name" content="Wealth Trend Compass">

    <!-- Google Tag Manager ({GTM_ID}) -->
    <script>
    window.dataLayer = window.dataLayer || [];
    (function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':
    new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],
    j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
    'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
    }})(window,document,'script','dataLayer','{GTM_ID}');
    </script>
    <!-- Unified WTC Attribution, UTM Forwarding & eventCallback Tracking -->
    <script src="/wtc-common.js" defer></script>

    {extra_ld_json}

    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        body {{
            background-color: #faf8f5;
            color: #334155;
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        }}
        h1, h2, h3, .font-heading {{
            font-family: 'Fraunces', Georgia, serif;
        }}
        /* Prevent iOS Safari auto-zoom on form inputs */
        input, select, textarea {{
            font-size: 16px !important;
        }}
    </style>
</head>
<body class="antialiased selection:bg-amber-100 selection:text-[#0f241d]">
    <noscript><iframe src="https://www.googletagmanager.com/ns.html?id={GTM_ID}" height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>
"""


def _render_header(c: dict, active_page: str) -> str:
    nav = c["nav"]
    lang = c["lang"]
    other_href = c["other_lang_home"] if active_page == "home" else c["other_lang_screener"]
    cta_url = f"{COCKPIT_BASE_URL}?lp={active_page}_{lang}&lang={lang}&cta=nav_trial_{lang}"

    hint_html = ""
    if c["lang_hint"]["show"]:
        lh = c["lang_hint"]
        hint_html = f"""
    <div id="wtcLangHintBanner" class="hidden bg-[#0f241d] text-emerald-50 text-xs py-2 px-4 border-b border-[#d97706]/50">
        <div class="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-2">
            <span>{_esc(lh['text'])}</span>
            <div class="flex items-center gap-3">
                <a href="{lh['href']}" class="font-bold text-amber-300 hover:underline">{_esc(lh['cta'])}</a>
                <button type="button" onclick="dismissLangHint()" class="text-slate-400 hover:text-white cursor-pointer" aria-label="Dismiss">&times;</button>
            </div>
        </div>
    </div>"""

    cls_home = "text-[#0f241d] font-bold" if active_page == "home" else "text-slate-600 hover:text-[#0f241d]"
    cls_scr = "text-[#0f241d] font-bold" if active_page == "screener" else "text-slate-600 hover:text-[#0f241d]"

    return f"""{hint_html}
    <header class="sticky top-0 z-40 bg-[#faf8f5]/95 backdrop-blur-md border-b-2 border-[#d97706]/70">
        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between gap-3">
            <a href="{c['home_href']}" class="flex items-center gap-3 group shrink-0">
                <img src="/WTC_icon_500.jpg" alt="Wealth Trend Compass" class="w-10 h-10 sm:w-11 sm:h-11 rounded-full shadow-sm object-cover" />
                <div>
                    <span class="font-heading text-lg sm:text-xl font-bold text-[#0f241d] block leading-tight">WealthTrendCompass</span>
                    <span class="text-[10px] sm:text-[11px] font-bold text-[#d97706] tracking-wider uppercase hidden sm:block">{_esc(nav['brand_sub'])}</span>
                </div>
            </a>

            <nav class="hidden md:flex items-center gap-7 text-sm font-medium">
                <a href="{c['home_href']}" class="{cls_home} transition-colors">{_esc(nav['home'])}</a>
                <a href="{c['screener_href']}" class="{cls_scr} transition-colors">{_esc(nav['screener'])}</a>
                <a href="{c['insights_href']}" class="text-slate-600 hover:text-[#0f241d] transition-colors">{_esc(nav['insights'])}</a>
                <a href="#pricing" class="text-slate-600 hover:text-[#0f241d] transition-colors">{_esc(nav['pricing'])}</a>
            </nav>

            <div class="flex items-center gap-2 sm:gap-3">
                <a href="{other_href}" class="px-2.5 py-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-xs font-bold text-[#0f241d] transition-colors" title="Switch language">
                    {_esc(c['other_lang_label'])}
                </a>
                <button type="button" onclick="openTrialModal('signin')" class="hidden sm:inline-block text-sm font-semibold text-[#0f241d] hover:text-[#d97706] px-2.5 py-2 cursor-pointer">
                    {_esc(nav['signin'])}
                </button>
                <a href="{cta_url}" data-cta-id="nav_trial_{active_page}_{lang}" class="inline-flex items-center gap-1.5 bg-[#0f241d] hover:bg-[#17362c] text-white px-4 py-2.5 rounded-xl font-bold text-xs sm:text-sm border border-[#d97706] shadow-sm transition-all whitespace-nowrap">
                    <span>{_esc(nav['cta'])}</span>
                </a>
            </div>
        </div>
    </header>
"""


def _render_pricing_section(c: dict, page_id: str) -> str:
    p = c["pricing"]
    lang = c["lang"]
    tiers_html = []

    for t in p["tiers"]:
        key = t["key"]
        annual_url = STRIPE_LINKS[key]["annual"]
        monthly_url = STRIPE_LINKS[key]["monthly"]
        annual_live = _is_live_stripe(annual_url)
        monthly_live = _is_live_stripe(monthly_url)
        trial_fallback = f"{COCKPIT_BASE_URL}?lp={page_id}_{lang}&lang={lang}&cta=pricing_{key}_trial_{lang}"

        eff_annual_href = annual_url if annual_live else trial_fallback
        eff_monthly_href = monthly_url if monthly_live else trial_fallback
        eff_annual_lbl = t["cta_annual"] if annual_live else t["trial_cta"]
        eff_monthly_lbl = t["cta_monthly"] if monthly_live else t["trial_cta"]

        card_border = "border-2 border-[#d97706] shadow-xl bg-white relative" if t.get("featured") else "border border-slate-200 shadow-sm bg-white"
        badge_cls = "bg-[#0f241d] text-amber-300" if t.get("featured") else "bg-slate-100 text-slate-700"
        btn_cls = (
            "bg-[#d97706] hover:bg-[#b45309] text-white"
            if t.get("featured")
            else "bg-[#0f241d] hover:bg-[#17362c] text-white border border-[#d97706]/60"
        )

        feats = "".join(
            f'<li class="flex items-start gap-2.5"><span class="text-emerald-700 font-bold mt-0.5">&#10003;</span><span>{_esc(f)}</span></li>'
            for f in t["features"]
        )

        annual_only_attr = "true" if t.get("annual_only") else "false"
        is_stripe_annual = "true" if annual_live else "false"
        is_stripe_monthly = "true" if monthly_live else "false"

        tiers_html.append(f"""
        <div class="rounded-3xl p-7 flex flex-col justify-between {card_border}">
            <div>
                <div class="flex items-center justify-between gap-2 mb-3">
                    <h3 class="font-heading text-2xl font-bold text-[#0f241d]">{_esc(t['name'])}</h3>
                    <span class="px-3 py-1 rounded-full text-[11px] font-bold uppercase tracking-wider {badge_cls}">{_esc(t['badge'])}</span>
                </div>
                <p class="text-xs text-slate-600 mb-5 min-h-[34px]">{_esc(t['tagline'])}</p>

                <div class="mb-5 pb-5 border-b border-slate-100">
                    <div class="flex items-baseline gap-1.5">
                        <span class="text-3xl sm:text-4xl font-bold text-[#0f241d] wtc-tier-price"
                              data-annual="{_esc(t['price_annual_mo'])}"
                              data-monthly="{_esc(t['price_monthly'])}"
                              data-annual-only="{annual_only_attr}">{_esc(t['price_annual_mo'])}</span>
                        <span class="text-xs text-slate-500 wtc-tier-unit"
                              data-annual="/ md."
                              data-monthly="{'/ år' if (lang == 'da' and t.get('annual_only')) else ('/ yr' if t.get('annual_only') else ('/ md.' if lang == 'da' else '/ mo'))}"
                              data-annual-only="{annual_only_attr}">{'/ md.' if lang == 'da' else '/ mo'}</span>
                    </div>
                    <div class="text-xs font-semibold text-amber-800 mt-1.5 wtc-tier-sub"
                         data-annual="{_esc(t['price_annual_total'])}"
                         data-monthly="{_esc(t['price_monthly_sub'])}">{_esc(t['price_annual_total'])}</div>
                </div>

                <ul class="space-y-3 text-xs sm:text-sm text-slate-700 mb-7">
                    {feats}
                </ul>
            </div>

            <div class="space-y-2.5">
                <a href="{eff_annual_href}"
                   data-cta-id="pricing_{key}_{page_id}_{lang}"
                   data-plan-tag="{key}_annual"
                   data-annual-href="{eff_annual_href}"
                   data-monthly-href="{eff_monthly_href}"
                   data-annual-label="{_esc(eff_annual_lbl)}"
                   data-monthly-label="{_esc(eff_monthly_lbl)}"
                   data-stripe-annual="{is_stripe_annual}"
                   data-stripe-monthly="{is_stripe_monthly}"
                   class="wtc-tier-cta block text-center w-full py-3.5 px-4 rounded-xl font-bold text-sm shadow-sm transition-all {btn_cls}">
                    {_esc(eff_annual_lbl)}
                </a>
            </div>
        </div>""")

    return f"""
    <section id="pricing" class="py-16 bg-[#f1f5f4] border-t border-slate-200">
        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div class="text-center max-w-3xl mx-auto mb-10">
                <span class="text-xs font-bold text-[#d97706] uppercase tracking-wider block mb-2">{_esc(p['kicker'])}</span>
                <h2 class="text-3xl sm:text-4xl font-bold text-[#0f241d] mb-4">{_esc(p['h2'])}</h2>
                <p class="text-sm sm:text-base text-slate-600 leading-relaxed mb-6">{_esc(p['sub'])}</p>

                <div class="inline-flex items-center gap-2 bg-white p-1.5 rounded-2xl border border-slate-200 shadow-sm">
                    <button type="button" id="wtcBillAnnual" onclick="setWtcBilling('annual')" class="px-4 py-2 rounded-xl text-xs font-bold transition-all bg-[#0f241d] text-white cursor-pointer">
                        {_esc(p['toggle_annual'])} <span class="bg-amber-100 text-amber-900 px-2 py-0.5 rounded-full text-[10px] ml-1">{_esc(p['toggle_annual_badge'])}</span>
                    </button>
                    <button type="button" id="wtcBillMonthly" onclick="setWtcBilling('monthly')" class="px-4 py-2 rounded-xl text-xs font-bold transition-all text-slate-600 hover:text-[#0f241d] cursor-pointer">
                        {_esc(p['toggle_monthly'])}
                    </button>
                </div>
            </div>

            <div class="grid grid-cols-1 lg:grid-cols-3 gap-7 mb-8 items-stretch">
                {''.join(tiers_html)}
            </div>

            <div class="max-w-3xl mx-auto space-y-4">
                <label class="flex items-start gap-3 text-xs text-slate-700 bg-white p-4 rounded-2xl border border-slate-200 cursor-pointer shadow-sm">
                    <input type="checkbox" id="wtcPricingConsent" onchange="syncWtcPricingButtons()" class="mt-0.5 w-4 h-4 accent-[#0f241d] cursor-pointer shrink-0" />
                    <span>{p['consent_html']}</span>
                </label>
                <p class="text-center text-xs font-medium text-slate-600">
                    {_esc(p['cfo_note'])}
                </p>
            </div>
        </div>
    </section>
"""


def _render_footer_and_modals(c: dict) -> str:
    ft = c["footer"]
    m = c["modal"]
    lang = c["lang"]
    cfo_link = (
        '<span>|</span><a href="/cfo-eftersyn.html?ref=footer_cfo_memo" data-forward-utm="true" data-cta-id="footer_cfo_memo" class="hover:text-slate-200 underline">CFO&rsquo;ens Formue-Eftersyn</a>'
        if lang == "da"
        else ""
    )
    return f"""
    <footer class="bg-[#0f241d] text-slate-300 py-12 border-t-2 border-[#d97706] text-xs leading-relaxed">
        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div class="flex flex-col md:flex-row items-start md:items-center justify-between gap-6 pb-8 border-b border-white/15">
                <div class="flex items-center gap-3">
                    <img src="/WTC_icon_500.jpg" alt="Wealth Trend Compass" class="w-10 h-10 rounded-full" />
                    <div>
                        <span class="font-heading font-bold text-lg text-white block leading-none">Wealth Trend Compass</span>
                        <span class="text-[11px] text-amber-300 font-medium">{_esc(ft['tagline'])}</span>
                    </div>
                </div>
                <div class="text-xs text-slate-300 md:text-right">
                    <span class="text-slate-400 uppercase font-bold tracking-wider block text-[10px]">{_esc(ft['owner_label'])}</span>
                    <span class="block text-white font-medium">HSO Management ApS / VIP Regnskab ApS (CVR: 10098521 &bull; EU VAT: DK10098521)</span>
                    <span class="block text-slate-300">Skovholmsvej 18, 3300 Frederiksvaerk, Denmark &bull; <a href="mailto:support@wealthtrendcompass.com" class="text-amber-300 hover:underline">support@wealthtrendcompass.com</a></span>
                </div>
            </div>

            <div class="py-7 space-y-2.5 text-[11px] text-slate-300/90">
                <h4 class="text-xs font-bold uppercase tracking-wider text-white">{_esc(ft['legal_title'])}</h4>
                <p>{_esc(ft['legal_p1'])}</p>
                <p>{_esc(ft['legal_p2'])}</p>
                <p>{_esc(ft['legal_p3'])}</p>
            </div>

            <div class="pt-6 border-t border-white/15 flex flex-col sm:flex-row items-center justify-between gap-4 text-[11px] text-slate-400">
                <span>{_esc(ft['copyright'])}</span>
                <div class="flex flex-wrap items-center gap-3">
                    <a href="{c['screener_href']}" class="hover:text-slate-200 underline">{_esc(ft['link_screener'])}</a>
                    <span>|</span>
                    <a href="{c['insights_href']}" class="hover:text-slate-200 underline">{_esc(ft['link_archive'])}</a>
                    {cfo_link}
                    <span>|</span>
                    <button type="button" onclick="openLegalModal('terms')" class="hover:text-slate-200 underline cursor-pointer">{_esc(ft['link_terms'])}</button>
                    <span>|</span>
                    <button type="button" onclick="openLegalModal('privacy')" class="hover:text-slate-200 underline cursor-pointer">{_esc(ft['link_privacy'])}</button>
                    <span>|</span>
                    <button type="button" onclick="openLegalModal('risk')" class="hover:text-slate-200 underline cursor-pointer">{_esc(ft['link_risk'])}</button>
                </div>
            </div>
        </div>
    </footer>

    <!-- TRIAL / SIGN-IN MODAL -->
    <div id="wtcTrialModal" class="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4 hidden">
        <div class="bg-white rounded-3xl max-w-md w-full p-6 sm:p-8 shadow-2xl relative border border-slate-200">
            <button type="button" onclick="closeTrialModal()" class="absolute top-4 right-4 text-slate-400 hover:text-slate-700 text-xl font-bold cursor-pointer">&times;</button>
            <div class="text-center mb-5">
                <img src="/WTC_icon_500.jpg" alt="Wealth Trend Compass" class="w-14 h-14 rounded-full mx-auto mb-3 shadow-sm" />
                <h3 id="wtcModalTitle" class="font-heading text-2xl font-bold text-[#0f241d]">{_esc(m['title'])}</h3>
                <p id="wtcModalSub" class="text-xs text-slate-600 mt-1.5">{_esc(m['sub'])}</p>
            </div>
            <div class="bg-[#faf8f5] p-4 rounded-2xl border border-slate-200 text-xs text-slate-700 space-y-1.5 mb-5">
                <div class="font-bold text-[#0f241d]">{_esc(m['b1'])}</div>
                <div>{_esc(m['b2'])}</div>
                <div>{_esc(m['b3'])}</div>
            </div>
            <button type="button" id="wtcModalSubmitBtn" onclick="submitTrialModal()" class="w-full py-3.5 bg-[#0f241d] hover:bg-[#17362c] text-white font-bold text-sm rounded-xl border border-[#d97706] shadow-md transition-all cursor-pointer">
                {_esc(m['btn'])}
            </button>
            <div id="wtcModalTypoWrap" class="hidden text-center pt-3">
                <button type="button" onclick="retryFreeXrayTypo()" class="text-[11px] text-slate-500 hover:text-[#0f241d] underline cursor-pointer">
                    {_esc(m['typo'])}
                </button>
            </div>
        </div>
    </div>

    <!-- LEGAL MODAL -->
    <div id="wtcLegalModal" class="fixed inset-0 bg-slate-900/70 backdrop-blur-sm z-50 flex items-center justify-center p-4 hidden">
        <div class="bg-white rounded-3xl max-w-2xl w-full max-h-[85vh] flex flex-col shadow-2xl border border-slate-200">
            <div class="p-6 border-b border-slate-100 flex items-center justify-between">
                <h3 id="wtcLegalTitle" class="font-heading text-xl font-bold text-[#0f241d]">Terms</h3>
                <button type="button" onclick="closeLegalModal()" class="text-slate-400 hover:text-slate-700 text-xl font-bold cursor-pointer">&times;</button>
            </div>
            <div id="wtcLegalBody" class="p-6 overflow-y-auto text-xs text-slate-700 space-y-3 leading-relaxed"></div>
            <div class="p-4 border-t border-slate-100 text-right">
                <button type="button" onclick="closeLegalModal()" class="px-5 py-2 rounded-xl bg-[#0f241d] text-white font-bold text-xs cursor-pointer">OK</button>
            </div>
        </div>
    </div>

    <script>
        var WTC_BILLING_MODE = 'annual';
        var WTC_PENDING_XRAY = '';
        var WTC_MODAL_CFG = {json.dumps(m, ensure_ascii=False)};

        function setWtcBilling(mode) {{
            WTC_BILLING_MODE = mode;
            var btnA = document.getElementById('wtcBillAnnual');
            var btnM = document.getElementById('wtcBillMonthly');
            if (btnA && btnM) {{
                btnA.className = (mode === 'annual')
                    ? 'px-4 py-2 rounded-xl text-xs font-bold transition-all bg-[#0f241d] text-white cursor-pointer'
                    : 'px-4 py-2 rounded-xl text-xs font-bold transition-all text-slate-600 hover:text-[#0f241d] cursor-pointer';
                btnM.className = (mode === 'monthly')
                    ? 'px-4 py-2 rounded-xl text-xs font-bold transition-all bg-[#0f241d] text-white cursor-pointer'
                    : 'px-4 py-2 rounded-xl text-xs font-bold transition-all text-slate-600 hover:text-[#0f241d] cursor-pointer';
            }}
            document.querySelectorAll('.wtc-tier-price').forEach(function (el) {{
                el.textContent = (mode === 'annual') ? el.dataset.annual : el.dataset.monthly;
            }});
            document.querySelectorAll('.wtc-tier-unit').forEach(function (el) {{
                el.textContent = (mode === 'annual') ? el.dataset.annual : el.dataset.monthly;
            }});
            document.querySelectorAll('.wtc-tier-sub').forEach(function (el) {{
                el.textContent = (mode === 'annual') ? el.dataset.annual : el.dataset.monthly;
            }});
            syncWtcPricingButtons();
        }}

        function syncWtcPricingButtons() {{
            var consentEl = document.getElementById('wtcPricingConsent');
            var consented = consentEl ? consentEl.checked : false;
            document.querySelectorAll('.wtc-tier-cta').forEach(function (btn) {{
                var isAnnual = (WTC_BILLING_MODE === 'annual');
                var href = isAnnual ? btn.dataset.annualHref : btn.dataset.monthlyHref;
                var label = isAnnual ? btn.dataset.annualLabel : btn.dataset.monthlyLabel;
                var isStripe = (isAnnual ? btn.dataset.stripeAnnual : btn.dataset.stripeMonthly) === 'true';

                btn.href = href;
                btn.textContent = label;
                if (isStripe) {{
                    btn.setAttribute('target', '_blank');
                    btn.setAttribute('rel', 'noopener noreferrer');
                    btn.style.opacity = consented ? '1' : '0.45';
                    btn.style.pointerEvents = consented ? 'auto' : 'none';
                }} else {{
                    btn.removeAttribute('target');
                    btn.style.opacity = '1';
                    btn.style.pointerEvents = 'auto';
                }}
            }});
            if (window.WTC && window.WTC.decorateLinks) {{
                window.WTC.decorateLinks();
            }}
        }}

        function openTrialModal(mode) {{
            var typoWrap = document.getElementById('wtcModalTypoWrap');
            if (mode !== 'xray_gate') {{
                WTC_PENDING_XRAY = '';
                document.getElementById('wtcModalTitle').textContent = WTC_MODAL_CFG.title;
                document.getElementById('wtcModalSub').textContent = WTC_MODAL_CFG.sub;
                if (typoWrap) typoWrap.classList.add('hidden');
            }} else if (typoWrap) {{
                var used = null;
                try {{ used = localStorage.getItem('wtc_free_xray_typo_used'); }} catch (e) {{}}
                typoWrap.classList.toggle('hidden', Boolean(used));
            }}
            document.getElementById('wtcTrialModal').classList.remove('hidden');
        }}

        function closeTrialModal() {{
            document.getElementById('wtcTrialModal').classList.add('hidden');
        }}

        function submitTrialModal() {{
            var btn = document.getElementById('wtcModalSubmitBtn');
            if (btn) btn.disabled = true;
            var extra = {{ cta: WTC_PENDING_XRAY ? 'hero_free_xray_second_lookup' : 'modal_trial' }};
            if (WTC_PENDING_XRAY) extra.pending_xray = WTC_PENDING_XRAY;
            var url = window.WTC ? window.WTC.buildCockpitUrl(extra) : '{COCKPIT_BASE_URL}';
            WTC_PENDING_XRAY = '';
            closeTrialModal();
            if (window.WTC && window.WTC.pushEventAndNavigate) {{
                window.WTC.pushEventAndNavigate({{
                    event: 'start_trial_click',
                    cta_location: extra.cta,
                    traffic_source: window.WTC.getActiveRef()
                }}, url, false);
            }} else {{
                window.location.href = url;
            }}
        }}

        function triggerQuickXray(symbol) {{
            var inp = document.getElementById('freeXrayInput');
            if (inp) {{
                inp.value = symbol;
                handleFreeXrayLookup(new Event('submit'));
            }}
        }}

        function handleFreeXrayLookup(e) {{
            if (e && e.preventDefault) e.preventDefault();
            var inp = document.getElementById('freeXrayInput');
            if (!inp) return;
            var rawVal = inp.value.trim().replace(/[^a-zA-Z0-9.\\-^& ]/g, '').replace(/\\s+/g, ' ').substring(0, 32);
            if (!rawVal) {{ inp.focus(); return; }}
            var cleanQuery = rawVal.indexOf(' ') !== -1 ? rawVal : rawVal.toUpperCase();
            var prevUsed = null;
            try {{ prevUsed = localStorage.getItem('wtc_free_xray_ticker'); }} catch (err) {{}}
            if (prevUsed && prevUsed.toUpperCase() !== cleanQuery.toUpperCase()) {{
                WTC_PENDING_XRAY = cleanQuery;
                document.getElementById('wtcModalTitle').textContent = WTC_MODAL_CFG.xray_gate_title;
                document.getElementById('wtcModalSub').textContent =
                    WTC_MODAL_CFG.xray_gate_sub_prefix + prevUsed + WTC_MODAL_CFG.xray_gate_sub_suffix + cleanQuery + '.';
                openTrialModal('xray_gate');
                return;
            }}
            try {{ localStorage.setItem('wtc_free_xray_ticker', cleanQuery); }} catch (err) {{}}
            var targetUrl = window.WTC
                ? window.WTC.buildCockpitUrl({{ free_xray: cleanQuery, cta: 'hero_free_xray' }})
                : '{COCKPIT_BASE_URL}?free_xray=' + encodeURIComponent(cleanQuery);

            if (window.WTC && window.WTC.pushEventAndNavigate) {{
                window.WTC.pushEventAndNavigate({{
                    event: 'free_xray_lookup_submit',
                    xray_ticker: cleanQuery,
                    traffic_source: window.WTC.getActiveRef()
                }}, targetUrl, false);
            }} else {{
                window.location.href = targetUrl;
            }}
        }}

        function retryFreeXrayTypo() {{
            var corrected = WTC_PENDING_XRAY;
            try {{
                localStorage.setItem('wtc_free_xray_typo_used', '1');
                localStorage.removeItem('wtc_free_xray_ticker');
            }} catch (e) {{}}
            WTC_PENDING_XRAY = '';
            closeTrialModal();
            if (corrected) {{
                var inp = document.getElementById('freeXrayInput');
                if (inp) inp.value = corrected;
                handleFreeXrayLookup(new Event('submit'));
            }}
        }}

        function toggleFaq(idx) {{
            var el = document.getElementById('faq-body-' + idx);
            var ic = document.getElementById('faq-ic-' + idx);
            if (!el) return;
            var hidden = el.classList.contains('hidden');
            el.classList.toggle('hidden', !hidden);
            if (ic) ic.textContent = hidden ? '−' : '+';
        }}

        var WTC_LEGAL = {{
            terms: {{ title: '{_esc(ft["link_terms"])}', body: '<p>Operated by HSO Management ApS / VIP Regnskab ApS (CVR/VAT: DK10098521), Skovholmsvej 18, 3300 Frederiksvaerk, Denmark. Wealth Trend Compass is an automated financial data and software publication exempt under EU Regulation 2017/565, Article 9.</p>' }},
            privacy: {{ title: '{_esc(ft["link_privacy"])}', body: '<p>Data Controller: HSO Management ApS / VIP Regnskab ApS (CVR: 10098521). We process only email, name, and subscription metadata via Stripe and Resend for account delivery and weekly Friday briefings.</p>' }},
            risk: {{ title: '{_esc(ft["link_risk"])}', body: '<p>Investing involves substantial risk of loss. Historical backtests and rolling portfolio simulations do not guarantee future performance.</p>' }}
        }};

        function openLegalModal(k) {{
            document.getElementById('wtcLegalTitle').textContent = WTC_LEGAL[k].title;
            document.getElementById('wtcLegalBody').innerHTML = WTC_LEGAL[k].body;
            document.getElementById('wtcLegalModal').classList.remove('hidden');
        }}
        function closeLegalModal() {{
            document.getElementById('wtcLegalModal').classList.add('hidden');
        }}

        document.addEventListener('DOMContentLoaded', function () {{
            setWtcBilling('annual');
        }});
    </script>
</body>
</html>
"""




def _build_replay_data_js() -> bool:
    """Bundles exported Replay JSON files into a single static JS file (wtc-replay-data.js) for GitHub Pages & offline preview."""
    bundle = {}
    for key, path in REPLAY_SOURCES.items():
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                bundle[key] = json.load(f)
    if not bundle:
        return False
    js_body = (
        "// Auto-generated by build_site.py from simulator Replay JSON exports\n"
        "window.WTC_REPLAY_DATA = "
        + json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
        + ";\n"
    )
    with open(REPLAY_DATA_JS, "w", encoding="utf-8") as f:
        f.write(js_body)
    print(f"Built {REPLAY_DATA_JS:20s} ({len(js_body):,} chars)")
    return True


def _render_replay_section(lang: str) -> str:
    """Renders the interactive 2022-2026 Portfolio Replay Player + Full Searchable Trade Audit Log & CSV Export."""
    er_da = (lang == "da")
    i18n = {
        "kicker": "Dokumenteret Historik • 100 % Gennemsigtighed" if er_da else "Auditable Track Record • 100% Transparency",
        "h2": "Afspil 2022–2026 uge for uge — og gennemgå hver eneste handel" if er_da else "Replay 2022–2026 Week by Week — Inspect Every Single Trade",
        "sub": (
            "Ingen skjulte antagelser eller håndplukkede tal. Afspil alle 259 uger herunder, se præcis hvilke aktier eller ETF'er modellen ejede i enhver uge, "
            "hvornår den gik i kontant under stormvejr — og hent hele handelsloggen som CSV til egen verifikation på TradingView eller Yahoo Finance."
            if er_da
            else "No black-box claims or cherry-picked snapshots. Replay all 259 weeks below, inspect exact holdings and cash shifts during market storms, "
            "and download the complete trade-by-trade CSV to verify Monday Open prices independently on TradingView or Yahoo Finance."
        ),
        "tab_sp500": "🇺🇸 Case B: S&P 500 (USD • +205,5 % • 124 handler)" if er_da else "🇺🇸 Case B: S&P 500 (USD • +205.5% • 124 trades)",
        "tab_eur": "🇪🇺 Case A: EUR UCITS ETF (EUR • +51,4 % • 49 handler)" if er_da else "🇪🇺 Case A: EUR UCITS ETF (EUR • +51.4% • 49 trades)",
        "play": "▶ Afspil 2022–2026" if er_da else "▶ Play 2022–2026",
        "pause": "⏸ Pause" if er_da else "⏸ Pause",
        "reset": "↺ Start" if er_da else "↺ Reset",
        "speed_lbl": "Tempo:" if er_da else "Speed:",
        "jump_lbl": "Hop til:" if er_da else "Jump to:",
        "jumps": (
            [("2022 Storm", 16), ("2024 Optur", 115), ("2025 Forår", 166), ("2026 Slutspurt", 225), ("Slut (Dec 2026)", 258)]
            if er_da
            else [("2022 Storm", 16), ("2024 Rally", 115), ("2025 Storm", 166), ("2026 Surge", 225), ("End (Dec 2026)", 258)]
        ),
        "kpi_week": "Uge & Dato" if er_da else "Week & Date",
        "kpi_wtc": "WTC Konto-Equity" if er_da else "WTC Account Equity",
        "kpi_spy": "SPY Buy & Hold" if er_da else "SPY Buy & Hold",
        "kpi_weather": "Markedsvejr & Eksponering" if er_da else "Market Weather & Exposure",
        "active_title": "Aktive positioner i denne uge" if er_da else "Active Holdings This Week",
        "closed_title": "Senest lukkede handler (op til denne uge)" if er_da else "Latest Closed Trades (Up to This Week)",
        "cash_msg": "🛡️ 100 % i sikker kontant-havn (0 % aktierisiko)" if er_da else "🛡️ 100% in Safe Cash Harbor (0% equity risk)",
        "cash_sub": "Modellen holder kapitalen i ro, indtil markedsvejret og trendfiltrene igen er grønne." if er_da else "Capital parked safely in cash until market weather and trend filters turn constructive.",
        "new_buy": "NYT KØB" if er_da else "NEW BUY",
        "sold_week": "SOLGT DENNE UGE" if er_da else "SOLD THIS WEEK",
        "audit_title": "Komplet handelslog — resultat pr. aktie/ETF (Revisor-tjek)" if er_da else "Complete Trade Audit Log — Per-Asset Results",
        "search_ph": "Søg ticker, selskab eller sektor (f.eks. MPC, HPE, PLTR, VVSM.DE, XLE)..." if er_da else "Search ticker, company, or sector (e.g. MPC, HPE, PLTR, VVSM.DE, XLE)...",
        "flt_all": "Alle" if er_da else "All",
        "flt_win": "Vindere (+)" if er_da else "Winners (+)",
        "flt_loss": "Tabere (-)" if er_da else "Losers (-)",
        "yr_all": "Alle år" if er_da else "All years",
        "csv_btn": "📥 Download komplet handelslog (CSV)" if er_da else "📥 Download Full Audit Log (CSV)",
        "cols": (
            ["Ticker", "Papir", "Sektor", "Købsdato", "Købskurs", "Salgsdato", "Salgskurs", "Uger", "Resultat %", "Salgsårsag"]
            if er_da
            else ["Ticker", "Instrument", "Sector", "Buy Date", "Buy Price", "Sell Date", "Sell Price", "Weeks", "Return %", "Exit Reason"]
        ),
        "weather_map": (
            {3: "🟢 Klar Himmel (3/3)", 2: "🟡 Skiftende Vejr (2/3)", 1: "🟠 Stormvejr (1/3)", 0: "🔴 Orkanvarsel (0/3)"}
            if er_da
            else {3: "🟢 Clear Skies (3/3)", 2: "🟡 Shifting Skies (2/3)", 1: "🟠 Stormy (1/3)", 0: "🔴 Severe Storm (0/3)"}
        ),
        "inv_lbl": "Investeret" if er_da else "Invested",
        "cash_lbl": "Kontant" if er_da else "Cash",
        "chart_wtc": "WTC Trend Ignition",
        "chart_spy": "SPY (Buy & Hold)",
        "chart_exp": "Investeringsgrad % (farvekodet efter Markedsvejr)" if er_da else "Equity Exposure % (Color-coded by Market Weather)",
        "buy_at": "Købt" if er_da else "Bought",
        "no_closed": "Ingen lukkede handler endnu i denne periode." if er_da else "No closed trades yet at this point in the timeline.",
        "showing_tpl": "Viser {n} af {tot} lukkede handler · Win-rate i udvalg: {wr}% · Snit afkast: {avg}%" if er_da else "Showing {n} of {tot} closed trades · Filtered win-rate: {wr}% · Avg return: {avg}%",
        "audit_note": (
            "Alle handler er simuleret ugentligt på bekræftede fredagsluk med eksekvering mandag Open, 0,10 % handelsfriktion pr. handel (0,20 % tur/retur) og 0 % rente på kontant. "
            "Bemærk: S&P 500-universet anvender nuværende indeksmedlemmer (naturlig index-addition bias), mens EUR UCITS ETF-sporet har nul indeks-bias. "
            "Historiske simuleringer er ingen garanti for fremtidige afkast (EU-forordning 2017/565, art. 9)."
            if er_da
            else "All trades are simulated weekly on confirmed Friday closes with Monday Open execution, 0.10% friction per leg (0.20% round-trip), and 0% cash interest. "
            "Note: The S&P 500 track uses current constituents (natural index-addition bias), whereas the EUR UCITS ETF track carries zero index-addition bias. "
            "Simulated historical results do not guarantee future performance (EU Regulation 2017/565, Art. 9)."
        ),
    }

    jumps_html = "".join(
        f'<button type="button" onclick="wtcReplayJump({idx_w})" class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-amber-100 text-[11px] font-bold text-[#0f241d] transition-colors cursor-pointer">{_esc(lbl)}</button>'
        for lbl, idx_w in i18n["jumps"]
    )
    th_html = "".join(f'<th class="py-2.5 px-2.5 font-bold whitespace-nowrap">{_esc(col)}</th>' for col in i18n["cols"])

    return f"""
    <!-- INTERACTIVE 2022-2026 REPLAY & FULL TRADE AUDIT LOG -->
    <section id="audit-replay" class="py-14 bg-[#f1f5f4] border-y border-slate-200">
        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div class="text-center max-w-3xl mx-auto mb-8">
                <span class="text-xs font-bold text-[#d97706] uppercase tracking-wider block mb-2">{_esc(i18n['kicker'])}</span>
                <h2 class="text-3xl sm:text-4xl font-bold text-[#0f241d] mb-3">{_esc(i18n['h2'])}</h2>
                <p class="text-sm sm:text-base text-slate-600 leading-relaxed">{_esc(i18n['sub'])}</p>
            </div>

            <!-- TRACK SWITCHER -->
            <div class="flex flex-wrap items-center justify-center gap-3 mb-6">
                <button type="button" id="wtcReplayTabSp500" onclick="wtcSelectReplayTrack('sp500')" class="px-5 py-3 rounded-2xl text-xs sm:text-sm font-bold transition-all bg-[#0f241d] text-white border-2 border-[#d97706] shadow-md cursor-pointer">
                    {_esc(i18n['tab_sp500'])}
                </button>
                <button type="button" id="wtcReplayTabEur" onclick="wtcSelectReplayTrack('eur_etf')" class="px-5 py-3 rounded-2xl text-xs sm:text-sm font-bold transition-all bg-white text-[#0f241d] border border-slate-300 hover:border-[#0f241d] cursor-pointer">
                    {_esc(i18n['tab_eur'])}
                </button>
            </div>

            <!-- PLAYER CARD -->
            <div class="bg-white rounded-3xl p-5 sm:p-7 border-2 border-[#0f241d]/15 shadow-lg mb-8">
                <!-- CONTROLS BAR -->
                <div class="flex flex-wrap items-center justify-between gap-3 pb-4 mb-5 border-b border-slate-100">
                    <div class="flex flex-wrap items-center gap-2">
                        <button type="button" id="wtcReplayPlayBtn" onclick="wtcToggleReplay()" class="px-5 py-2.5 rounded-xl bg-[#d97706] hover:bg-[#b45309] text-white font-bold text-xs sm:text-sm shadow-sm transition-all cursor-pointer">
                            {_esc(i18n['play'])}
                        </button>
                        <button type="button" onclick="wtcResetReplay()" class="px-3.5 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-[#0f241d] font-bold text-xs cursor-pointer">
                            {_esc(i18n['reset'])}
                        </button>
                        <div class="inline-flex items-center gap-1 bg-slate-100 p-1 rounded-xl ml-1">
                            <span class="text-[11px] font-semibold text-slate-500 px-2">{_esc(i18n['speed_lbl'])}</span>
                            <button type="button" id="wtcSpd1" onclick="wtcSetSpeed(1)" class="px-2.5 py-1 rounded-lg text-[11px] font-bold text-slate-600 cursor-pointer">1x</button>
                            <button type="button" id="wtcSpd2" onclick="wtcSetSpeed(2)" class="px-2.5 py-1 rounded-lg text-[11px] font-bold bg-[#0f241d] text-white cursor-pointer">2x</button>
                            <button type="button" id="wtcSpd5" onclick="wtcSetSpeed(5)" class="px-2.5 py-1 rounded-lg text-[11px] font-bold text-slate-600 cursor-pointer">5x</button>
                        </div>
                    </div>
                    <div class="flex flex-wrap items-center gap-1.5">
                        <span class="text-[11px] font-semibold text-slate-500 mr-1">{_esc(i18n['jump_lbl'])}</span>
                        {jumps_html}
                    </div>
                </div>

                <!-- LIVE KPI HUD -->
                <div class="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-4">
                    <div class="bg-[#faf8f5] rounded-2xl p-3.5 border border-slate-200">
                        <span class="text-[10px] font-bold uppercase text-slate-500 block">{_esc(i18n['kpi_week'])}</span>
                        <div id="wtcHudDate" class="text-lg sm:text-xl font-bold text-[#0f241d] mt-0.5">—</div>
                        <div id="wtcHudWeek" class="text-[11px] font-semibold text-slate-500">—</div>
                    </div>
                    <div class="bg-emerald-50 rounded-2xl p-3.5 border border-emerald-200">
                        <span class="text-[10px] font-bold uppercase text-emerald-900 block">{_esc(i18n['kpi_wtc'])}</span>
                        <div id="wtcHudEquity" class="text-lg sm:text-xl font-bold text-emerald-800 mt-0.5">—</div>
                        <div id="wtcHudEquitySub" class="text-[11px] font-semibold text-emerald-900">—</div>
                    </div>
                    <div class="bg-[#faf8f5] rounded-2xl p-3.5 border border-slate-200">
                        <span class="text-[10px] font-bold uppercase text-slate-500 block">{_esc(i18n['kpi_spy'])}</span>
                        <div id="wtcHudSpy" class="text-lg sm:text-xl font-bold text-slate-800 mt-0.5">—</div>
                        <div id="wtcHudDiff" class="text-[11px] font-semibold text-slate-600">—</div>
                    </div>
                    <div class="bg-[#faf8f5] rounded-2xl p-3.5 border border-slate-200">
                        <span class="text-[10px] font-bold uppercase text-slate-500 block">{_esc(i18n['kpi_weather'])}</span>
                        <div id="wtcHudWeather" class="text-sm sm:text-base font-bold text-[#0f241d] mt-1">—</div>
                        <div id="wtcHudExp" class="text-[11px] font-semibold text-slate-600 mt-0.5">—</div>
                    </div>
                </div>

                <!-- TIMELINE SLIDER -->
                <div class="mb-5">
                    <input type="range" id="wtcReplaySlider" min="0" max="258" value="258" oninput="wtcScrubReplay(this.value)" class="w-full accent-[#d97706] cursor-pointer" />
                    <div class="flex justify-between text-[10px] font-semibold text-slate-400 mt-0.5">
                        <span>Jan 2022</span><span>Jan 2023</span><span>Jan 2024</span><span>Jan 2025</span><span>Jan 2026</span><span>Dec 2026</span>
                    </div>
                </div>

                <!-- CHART + ACTIVE HOLDINGS GRID -->
                <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
                    <div class="lg:col-span-8 bg-[#faf8f5] rounded-2xl p-3 border border-slate-200">
                        <div class="flex flex-wrap items-center justify-between gap-2 text-[11px] font-semibold text-slate-600 px-1 mb-2">
                            <div class="flex items-center gap-4">
                                <span class="inline-flex items-center gap-1.5"><span class="w-3 h-1 rounded bg-emerald-600 inline-block"></span>{_esc(i18n['chart_wtc'])}</span>
                                <span class="inline-flex items-center gap-1.5"><span class="w-3 h-0.5 border-t-2 border-dashed border-slate-500 inline-block"></span>{_esc(i18n['chart_spy'])}</span>
                            </div>
                            <span class="text-[10px] text-slate-500">{_esc(i18n['chart_exp'])}</span>
                        </div>
                        <canvas id="wtcReplayCanvas" class="w-full block rounded-xl bg-white" style="height:360px;"></canvas>
                    </div>

                    <div class="lg:col-span-4 space-y-4">
                        <div class="bg-[#faf8f5] rounded-2xl p-4 border border-slate-200">
                            <div class="flex items-center justify-between mb-3">
                                <h3 class="font-heading text-base font-bold text-[#0f241d]">{_esc(i18n['active_title'])}</h3>
                                <span id="wtcActiveCountBadge" class="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-[#0f241d] text-amber-300">0 / 5</span>
                            </div>
                            <div id="wtcActiveList" class="space-y-2 text-xs"></div>
                        </div>

                        <div class="bg-[#faf8f5] rounded-2xl p-4 border border-slate-200">
                            <h3 class="font-heading text-base font-bold text-[#0f241d] mb-2.5">{_esc(i18n['closed_title'])}</h3>
                            <div id="wtcRecentClosedList" class="space-y-1.5 text-xs max-h-[190px] overflow-y-auto pr-1"></div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- FULL SEARCHABLE TRADE AUDIT LOG -->
            <div class="bg-white rounded-3xl p-5 sm:p-7 border border-slate-200 shadow-sm">
                <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-5">
                    <div>
                        <h3 class="font-heading text-xl font-bold text-[#0f241d]">{_esc(i18n['audit_title'])}</h3>
                        <p id="wtcAuditSummary" class="text-xs text-slate-500 mt-1">—</p>
                    </div>
                    <button type="button" onclick="wtcDownloadAuditCsv()" class="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-[#0f241d] hover:bg-[#17362c] text-white font-bold text-xs sm:text-sm border border-[#d97706] shadow-sm transition-all cursor-pointer shrink-0">
                        {_esc(i18n['csv_btn'])}
                    </button>
                </div>

                <div class="flex flex-col sm:flex-row flex-wrap items-stretch sm:items-center gap-2.5 mb-4">
                    <input type="text" id="wtcAuditSearch" oninput="wtcRenderAuditTable()" placeholder="{_esc(i18n['search_ph'])}" class="flex-1 min-w-[220px] px-4 py-2.5 rounded-xl border border-slate-300 bg-[#faf8f5] text-[#0f241d] text-sm focus:outline-none focus:ring-2 focus:ring-[#0f241d]" />
                    <div class="inline-flex items-center gap-1 bg-slate-100 p-1 rounded-xl">
                        <button type="button" id="wtcFltAll" onclick="wtcSetAuditFilter('all')" class="px-3 py-1.5 rounded-lg text-xs font-bold bg-[#0f241d] text-white cursor-pointer">{_esc(i18n['flt_all'])}</button>
                        <button type="button" id="wtcFltWin" onclick="wtcSetAuditFilter('win')" class="px-3 py-1.5 rounded-lg text-xs font-bold text-slate-600 cursor-pointer">{_esc(i18n['flt_win'])}</button>
                        <button type="button" id="wtcFltLoss" onclick="wtcSetAuditFilter('loss')" class="px-3 py-1.5 rounded-lg text-xs font-bold text-slate-600 cursor-pointer">{_esc(i18n['flt_loss'])}</button>
                    </div>
                    <select id="wtcAuditYear" onchange="wtcRenderAuditTable()" class="px-3.5 py-2.5 rounded-xl border border-slate-300 bg-white text-xs font-bold text-[#0f241d] cursor-pointer">
                        <option value="all">{_esc(i18n['yr_all'])}</option>
                        <option value="2026">2026</option>
                        <option value="2025">2025</option>
                        <option value="2024">2024</option>
                        <option value="2023">2023</option>
                        <option value="2022">2022</option>
                    </select>
                </div>

                <div class="overflow-x-auto max-h-[460px] overflow-y-auto border border-slate-200 rounded-2xl">
                    <table class="w-full text-left border-collapse text-xs">
                        <thead class="sticky top-0 bg-[#faf8f5] border-b border-slate-200 text-[#0f241d] z-10">
                            <tr>{th_html}</tr>
                        </thead>
                        <tbody id="wtcAuditTbody"></tbody>
                    </table>
                </div>
                <p class="text-[11px] text-slate-500 mt-4 leading-relaxed">{_esc(i18n['audit_note'])}</p>
            </div>
        </div>
    </section>

    <script src="/{REPLAY_DATA_JS}"></script>
    <script>
    (function () {{
        var I18N = {json.dumps(i18n, ensure_ascii=False)};
        var LANG = '{lang}';
        var TRACK = 'sp500';
        var WEEK_IDX = 0;
        var TIMER = null;
        var SPEED = 2;
        var AUDIT_FLT = 'all';
        var PLAY_TRACKED = false;

        function getTrack() {{
            if (!window.WTC_REPLAY_DATA) return null;
            return window.WTC_REPLAY_DATA[TRACK] || window.WTC_REPLAY_DATA.sp500 || window.WTC_REPLAY_DATA.eur_etf || null;
        }}

        function fmtNum(val, dec) {{
            var s = Number(val).toFixed(dec);
            return (LANG === 'da') ? s.replace('.', ',') : s;
        }}

        function fmtPct(val) {{
            var n = Number(val);
            var sign = n >= 0 ? '+' : '';
            return sign + fmtNum(n, 1) + (LANG === 'da' ? ' %' : '%');
        }}

        function fmtMoney(idxVal, cur) {{
            var amt = Math.round(Number(idxVal) * 1000);
            var str = amt.toString().replace(/\\B(?=(\\d{{3}})+(?!\\d))/g, LANG === 'da' ? '.' : ',');
            return (cur === 'EUR' ? '€' : '$') + str;
        }}

        function translateReason(r) {{
            var s = String(r || '');
            if (LANG === 'da') return s;
            if (s.indexOf('Gulv brudt') !== -1) return '🔴 Safety Floor Broken';
            if (s.indexOf('Makro-trimning (0/3)') !== -1) return '🟠 Macro Trim (0/3)';
            if (s.indexOf('Makro-trimning (1/3)') !== -1) return '🟠 Macro Trim (1/3)';
            return s.replace('Makro-trimning', 'Macro Trim');
        }}

        function drawChart(data, upToIdx) {{
            var canvas = document.getElementById('wtcReplayCanvas');
            if (!canvas || !data || !data.equity_curve || !data.equity_curve.length) return;
            var dpr = window.devicePixelRatio || 1;
            var rect = canvas.getBoundingClientRect();
            var W = Math.max(300, Math.floor(rect.width));
            var H = 360;
            if (canvas.width !== W * dpr || canvas.height !== H * dpr) {{
                canvas.width = W * dpr;
                canvas.height = H * dpr;
            }}
            var ctx = canvas.getContext('2d');
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            ctx.clearRect(0, 0, W, H);

            var eq = data.equity_curve;
            var N = eq.length;
            var padL = 46, padR = 16, padT = 16, padB = 24;
            var topH = 220;
            var gap = 22;
            var botTop = padT + topH + gap;
            var botH = H - botTop - padB;
            var plotW = W - padL - padR;

            var minY = 999999, maxY = -999999;
            for (var i = 0; i < N; i++) {{
                if (eq[i].wtc_index < minY) minY = eq[i].wtc_index;
                if (eq[i].spy_index < minY) minY = eq[i].spy_index;
                if (eq[i].wtc_index > maxY) maxY = eq[i].wtc_index;
                if (eq[i].spy_index > maxY) maxY = eq[i].spy_index;
            }}
            minY = Math.floor(minY / 10) * 10;
            maxY = Math.ceil(maxY / 10) * 10 + 5;

            function xPos(i) {{ return padL + (i / Math.max(1, N - 1)) * plotW; }}
            function yTop(v) {{ return padT + topH - ((v - minY) / Math.max(1, maxY - minY)) * topH; }}

            // Grid lines top panel
            ctx.strokeStyle = '#e2e8f0';
            ctx.lineWidth = 1;
            ctx.fillStyle = '#64748b';
            ctx.font = '10px Plus Jakarta Sans, sans-serif';
            ctx.textAlign = 'right';
            var steps = 4;
            for (var g = 0; g <= steps; g++) {{
                var v = minY + ((maxY - minY) * g) / steps;
                var y = yTop(v);
                ctx.beginPath();
                ctx.moveTo(padL, y);
                ctx.lineTo(W - padR, y);
                ctx.stroke();
                ctx.fillText(Math.round(v), padL - 6, y + 3);
            }}

            // Faint ghost full curves so scale is clear
            ctx.strokeStyle = 'rgba(148,163,184,0.22)';
            ctx.lineWidth = 1.2;
            ctx.beginPath();
            for (var i = 0; i < N; i++) {{
                var x = xPos(i), y = yTop(eq[i].wtc_index);
                if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
            }}
            ctx.stroke();

            // SPY dashed line up to upToIdx
            ctx.save();
            ctx.strokeStyle = '#64748b';
            ctx.lineWidth = 1.7;
            ctx.setLineDash([4, 4]);
            ctx.beginPath();
            for (var i = 0; i <= upToIdx; i++) {{
                var x = xPos(i), y = yTop(eq[i].spy_index);
                if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
            }}
            ctx.stroke();
            ctx.restore();

            // WTC solid emerald line up to upToIdx
            ctx.strokeStyle = '#059669';
            ctx.lineWidth = 2.6;
            ctx.beginPath();
            for (var i = 0; i <= upToIdx; i++) {{
                var x = xPos(i), y = yTop(eq[i].wtc_index);
                if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
            }}
            ctx.stroke();

            // Current week marker dot
            var cur = eq[upToIdx];
            var cx = xPos(upToIdx), cy = yTop(cur.wtc_index);
            ctx.fillStyle = '#0f241d';
            ctx.beginPath();
            ctx.arc(cx, cy, 4.5, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = '#d97706';
            ctx.lineWidth = 2;
            ctx.stroke();

            // Bottom panel: Exposure bars color-coded by Market Weather
            ctx.strokeStyle = '#e2e8f0';
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(padL, botTop);
            ctx.lineTo(W - padR, botTop);
            ctx.moveTo(padL, botTop + botH);
            ctx.lineTo(W - padR, botTop + botH);
            ctx.stroke();
            ctx.fillStyle = '#64748b';
            ctx.fillText('100%', padL - 6, botTop + 4);
            ctx.fillText('0%', padL - 6, botTop + botH + 3);

            var colorMap = {{ 3: '#10b981', 2: '#eab308', 1: '#f97316', 0: '#ef4444' }};
            var barW = Math.max(1.5, (plotW / N) * 0.85);
            for (var i = 0; i <= upToIdx; i++) {{
                var inv = Number(eq[i].invested_pct || 0);
                var bh = (inv / 100) * botH;
                ctx.fillStyle = colorMap[eq[i].macro_score] || '#94a3b8';
                ctx.fillRect(xPos(i) - barW / 2, botTop + botH - bh, barW, bh);
            }}

            // Year ticks on X axis
            ctx.fillStyle = '#64748b';
            ctx.textAlign = 'center';
            var seenYr = {{}};
            for (var i = 0; i < N; i++) {{
                var yr = eq[i].date.substring(0, 4);
                if (!seenYr[yr]) {{
                    seenYr[yr] = true;
                    ctx.fillText(yr, xPos(i) + 10, H - 6);
                }}
            }}
        }}

        function renderFrame() {{
            var data = getTrack();
            if (!data) return;
            var eq = data.equity_curve;
            if (WEEK_IDX >= eq.length) WEEK_IDX = eq.length - 1;
            if (WEEK_IDX < 0) WEEK_IDX = 0;

            var row = eq[WEEK_IDX];
            var cur = (TRACK === 'eur_etf') ? 'EUR' : 'USD';
            var wtcPct = row.wtc_index - 100;
            var spyPct = row.spy_index - 100;
            var diffPct = wtcPct - spyPct;

            document.getElementById('wtcReplaySlider').max = eq.length - 1;
            document.getElementById('wtcReplaySlider').value = WEEK_IDX;
            document.getElementById('wtcHudDate').textContent = row.date;
            document.getElementById('wtcHudWeek').textContent = (LANG === 'da' ? 'Uge ' : 'Week ') + (WEEK_IDX + 1) + ' / ' + eq.length;
            document.getElementById('wtcHudEquity').textContent = fmtMoney(row.wtc_index, cur) + ' (' + fmtPct(wtcPct) + ')';
            document.getElementById('wtcHudEquitySub').textContent = (LANG === 'da' ? 'Indeks ' : 'Index ') + fmtNum(row.wtc_index, 1) + ' (Start: ' + fmtMoney(100, cur) + ')';
            document.getElementById('wtcHudSpy').textContent = fmtMoney(row.spy_index, cur) + ' (' + fmtPct(spyPct) + ')';
            document.getElementById('wtcHudDiff').textContent = (LANG === 'da' ? 'Forskel vs. SPY: ' : 'vs. SPY: ') + fmtPct(diffPct);
            document.getElementById('wtcHudWeather').textContent = I18N.weather_map[row.macro_score] || '';
            var cashPct = Math.max(0, 100 - Number(row.invested_pct || 0));
            document.getElementById('wtcHudExp').textContent = I18N.inv_lbl + ': ' + Math.round(row.invested_pct) + '% · ' + I18N.cash_lbl + ': ' + Math.round(cashPct) + '%';

            drawChart(data, WEEK_IDX);

            // Active positions at row.date
            var dt = row.date;
            var trades = data.trades || [];
            var active = [];
            var closedSoFar = [];
            for (var i = 0; i < trades.length; i++) {{
                var t = trades[i];
                if (t['Købsdato'] <= dt && t['Salgsdato'] > dt) active.push(t);
                if (t['Salgsdato'] <= dt) closedSoFar.push(t);
            }}

            document.getElementById('wtcActiveCountBadge').textContent = active.length + ' / ' + (data.params.max_positions || 5);
            var activeBox = document.getElementById('wtcActiveList');
            if (!active.length) {{
                activeBox.innerHTML =
                    '<div class="p-3.5 rounded-xl bg-white border border-slate-200 text-center">' +
                    '<div class="font-bold text-[#0f241d]">' + I18N.cash_msg + '</div>' +
                    '<div class="text-[11px] text-slate-500 mt-1">' + I18N.cash_sub + '</div>' +
                    '</div>';
            }} else {{
                activeBox.innerHTML = active.map(function (t) {{
                    var isNew = (t['Købsdato'] === dt);
                    var badge = isNew ? '<span class="px-2 py-0.5 rounded-full bg-amber-100 text-amber-900 text-[10px] font-extrabold">' + I18N.new_buy + '</span>' : '';
                    return '<div class="p-2.5 rounded-xl bg-white border border-slate-200 flex items-center justify-between gap-2">' +
                        '<div class="min-w-0">' +
                        '<div class="flex items-center gap-1.5"><span class="font-extrabold text-[#0f241d]">' + t.Ticker + '</span><span class="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 font-semibold">' + t.Sektor + '</span>' + badge + '</div>' +
                        '<div class="text-[11px] text-slate-600 truncate">' + t.Navn + '</div>' +
                        '</div>' +
                        '<div class="text-right shrink-0">' +
                        '<div class="font-bold text-[#0f241d]">' + fmtNum(t['Købskurs'], 2) + '</div>' +
                        '<div class="text-[10px] text-slate-500">' + I18N.buy_at + ' ' + t['Købsdato'] + '</div>' +
                        '</div></div>';
                }}).join('');
            }}

            // Latest closed trades up to dt (most recent first)
            var closedBox = document.getElementById('wtcRecentClosedList');
            if (!closedSoFar.length) {{
                closedBox.innerHTML = '<div class="text-[11px] text-slate-500 py-2">' + I18N.no_closed + '</div>';
            }} else {{
                var rev = closedSoFar.slice(-8).reverse();
                closedBox.innerHTML = rev.map(function (t) {{
                    var ret = Number(t['Afkast %']);
                    var retCls = ret >= 0 ? 'text-emerald-700' : 'text-rose-700';
                    var hi = (t['Salgsdato'] === dt) ? 'border-amber-400 bg-amber-50/50' : 'border-slate-200 bg-white';
                    return '<div class="px-2.5 py-2 rounded-xl border ' + hi + ' flex items-center justify-between gap-2">' +
                        '<div class="min-w-0">' +
                        '<span class="font-extrabold text-[#0f241d]">' + t.Ticker + '</span> ' +
                        '<span class="text-[10px] text-slate-500">' + t['Salgsdato'] + ' · ' + translateReason(t['Årsag']) + '</span>' +
                        '</div>' +
                        '<span class="font-extrabold shrink-0 ' + retCls + '">' + fmtPct(ret) + '</span>' +
                        '</div>';
                }}).join('');
            }}
        }}

        function stopTimer() {{
            if (TIMER) {{
                clearInterval(TIMER);
                TIMER = null;
            }}
            var btn = document.getElementById('wtcReplayPlayBtn');
            if (btn) btn.textContent = I18N.play;
        }}

        window.wtcToggleReplay = function () {{
            var data = getTrack();
            if (!data) return;
            if (TIMER) {{
                stopTimer();
                return;
            }}
            if (WEEK_IDX >= data.equity_curve.length - 1) WEEK_IDX = 0;
            if (!PLAY_TRACKED && window.dataLayer) {{
                PLAY_TRACKED = true;
                window.dataLayer.push({{
                    event: 'replay_play_click',
                    track_id: TRACK,
                    cta_location: 'screener_replay_' + LANG,
                    traffic_source: (window.WTC && window.WTC.getActiveRef) ? window.WTC.getActiveRef() : 'direct'
                }});
            }}
            var btn = document.getElementById('wtcReplayPlayBtn');
            if (btn) btn.textContent = I18N.pause;
            var ms = SPEED === 5 ? 45 : (SPEED === 2 ? 110 : 240);
            TIMER = setInterval(function () {{
                WEEK_IDX += 1;
                if (WEEK_IDX >= data.equity_curve.length - 1) {{
                    WEEK_IDX = data.equity_curve.length - 1;
                    renderFrame();
                    stopTimer();
                }} else {{
                    renderFrame();
                }}
            }}, ms);
        }};

        window.wtcResetReplay = function () {{
            stopTimer();
            WEEK_IDX = 0;
            renderFrame();
        }};

        window.wtcScrubReplay = function (val) {{
            stopTimer();
            WEEK_IDX = parseInt(val, 10) || 0;
            renderFrame();
        }};

        window.wtcReplayJump = function (idx) {{
            stopTimer();
            WEEK_IDX = idx;
            renderFrame();
        }};

        window.wtcSetSpeed = function (spd) {{
            SPEED = spd;
            [1, 2, 5].forEach(function (s) {{
                var b = document.getElementById('wtcSpd' + s);
                if (b) {{
                    b.className = (s === spd)
                        ? 'px-2.5 py-1 rounded-lg text-[11px] font-bold bg-[#0f241d] text-white cursor-pointer'
                        : 'px-2.5 py-1 rounded-lg text-[11px] font-bold text-slate-600 cursor-pointer';
                }}
            }});
            if (TIMER) {{
                stopTimer();
                window.wtcToggleReplay();
            }}
        }};

        window.wtcSelectReplayTrack = function (tKey) {{
            stopTimer();
            TRACK = tKey;
            var bSp = document.getElementById('wtcReplayTabSp500');
            var bEu = document.getElementById('wtcReplayTabEur');
            if (bSp && bEu) {{
                var activeCls = 'px-5 py-3 rounded-2xl text-xs sm:text-sm font-bold transition-all bg-[#0f241d] text-white border-2 border-[#d97706] shadow-md cursor-pointer';
                var idleCls = 'px-5 py-3 rounded-2xl text-xs sm:text-sm font-bold transition-all bg-white text-[#0f241d] border border-slate-300 hover:border-[#0f241d] cursor-pointer';
                bSp.className = (tKey === 'sp500') ? activeCls : idleCls;
                bEu.className = (tKey === 'eur_etf') ? activeCls : idleCls;
            }}
            var data = getTrack();
            WEEK_IDX = data ? data.equity_curve.length - 1 : 0;
            renderFrame();
            wtcRenderAuditTable();
        }};

        window.wtcSetAuditFilter = function (flt) {{
            AUDIT_FLT = flt;
            var map = {{ all: 'wtcFltAll', win: 'wtcFltWin', loss: 'wtcFltLoss' }};
            Object.keys(map).forEach(function (k) {{
                var el = document.getElementById(map[k]);
                if (el) {{
                    el.className = (k === flt)
                        ? 'px-3 py-1.5 rounded-lg text-xs font-bold bg-[#0f241d] text-white cursor-pointer'
                        : 'px-3 py-1.5 rounded-lg text-xs font-bold text-slate-600 cursor-pointer';
                }}
            }});
            wtcRenderAuditTable();
        }};

        window.wtcRenderAuditTable = function () {{
            var data = getTrack();
            if (!data) return;
            var q = (document.getElementById('wtcAuditSearch').value || '').trim().toLowerCase();
            var yr = document.getElementById('wtcAuditYear').value || 'all';
            var allTrades = data.trades || [];
            var filtered = allTrades.filter(function (t) {{
                var ret = Number(t['Afkast %']);
                if (AUDIT_FLT === 'win' && ret <= 0) return false;
                if (AUDIT_FLT === 'loss' && ret > 0) return false;
                if (yr !== 'all' && String(t['Salgsdato']).substring(0, 4) !== yr && String(t['Købsdato']).substring(0, 4) !== yr) return false;
                if (q) {{
                    var hay = (t.Ticker + ' ' + t.Navn + ' ' + t.Sektor).toLowerCase();
                    if (hay.indexOf(q) === -1) return false;
                }}
                return true;
            }}).slice().reverse();

            var wins = filtered.filter(function (t) {{ return Number(t['Afkast %']) > 0; }}).length;
            var wr = filtered.length ? Math.round((wins / filtered.length) * 100) : 0;
            var avg = filtered.length ? (filtered.reduce(function (acc, t) {{ return acc + Number(t['Afkast %']); }}, 0) / filtered.length) : 0;
            document.getElementById('wtcAuditSummary').textContent = I18N.showing_tpl
                .replace('{{n}}', filtered.length)
                .replace('{{tot}}', allTrades.length)
                .replace('{{wr}}', wr)
                .replace('{{avg}}', (avg >= 0 ? '+' : '') + fmtNum(avg, 1));

            var tbody = document.getElementById('wtcAuditTbody');
            tbody.innerHTML = filtered.map(function (t) {{
                var ret = Number(t['Afkast %']);
                var retCls = ret >= 0 ? 'text-emerald-700 font-bold' : 'text-rose-700 font-bold';
                return '<tr class="border-b border-slate-100 hover:bg-amber-50/40">' +
                    '<td class="py-2.5 px-2.5 font-extrabold text-[#0f241d] whitespace-nowrap">' + t.Ticker + '</td>' +
                    '<td class="py-2.5 px-2.5 text-slate-700">' + t.Navn + '</td>' +
                    '<td class="py-2.5 px-2.5 text-slate-500 whitespace-nowrap">' + t.Sektor + '</td>' +
                    '<td class="py-2.5 px-2.5 text-slate-600 whitespace-nowrap">' + t['Købsdato'] + '</td>' +
                    '<td class="py-2.5 px-2.5 text-slate-700 whitespace-nowrap">' + fmtNum(t['Købskurs'], 2) + '</td>' +
                    '<td class="py-2.5 px-2.5 text-slate-600 whitespace-nowrap">' + t['Salgsdato'] + '</td>' +
                    '<td class="py-2.5 px-2.5 text-slate-700 whitespace-nowrap">' + fmtNum(t['Salgskurs'], 2) + '</td>' +
                    '<td class="py-2.5 px-2.5 text-slate-600 whitespace-nowrap">' + t.Uger + '</td>' +
                    '<td class="py-2.5 px-2.5 whitespace-nowrap ' + retCls + '">' + fmtPct(ret) + '</td>' +
                    '<td class="py-2.5 px-2.5 text-slate-600 whitespace-nowrap">' + translateReason(t['Årsag']) + '</td>' +
                    '</tr>';
            }}).join('');
        }};

        window.wtcDownloadAuditCsv = function () {{
            var data = getTrack();
            if (!data) return;
            if (window.dataLayer) {{
                window.dataLayer.push({{
                    event: 'audit_csv_download',
                    track_id: TRACK,
                    cta_location: 'screener_audit_csv_' + LANG,
                    traffic_source: (window.WTC && window.WTC.getActiveRef) ? window.WTC.getActiveRef() : 'direct'
                }});
            }}
            var cols = I18N.cols;
            var lines = [cols.join(',')];
            (data.trades || []).forEach(function (t) {{
                var row = [
                    t.Ticker,
                    '"' + String(t.Navn || '').replace(/"/g, '""') + '"',
                    t.Sektor,
                    t['Købsdato'],
                    t['Købskurs'],
                    t['Salgsdato'],
                    t['Salgskurs'],
                    t.Uger,
                    t['Afkast %'],
                    '"' + translateReason(t['Årsag']).replace(/"/g, '""') + '"'
                ];
                lines.push(row.join(','));
            }});
            var blob = new Blob(['\\uFEFF' + lines.join('\\r\\n')], {{ type: 'text/csv;charset=utf-8;' }});
            var a = document.createElement('a');
            a.href = URL.createObjectURL(blob);
            a.download = 'wtc_audit_' + TRACK + '_2022_2026.csv';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
        }};

        window.addEventListener('resize', function () {{
            var data = getTrack();
            if (data) drawChart(data, WEEK_IDX);
        }});

        document.addEventListener('DOMContentLoaded', function () {{
            var data = getTrack();
            if (data) {{
                WEEK_IDX = data.equity_curve.length - 1;
                renderFrame();
                wtcRenderAuditTable();
            }}
        }});
    }})();
    </script>
"""


def build_home_page(c: dict, public_brief_html: str) -> str:
    h = c["home"]
    lang = c["lang"]
    trial_hero_url = f"{COCKPIT_BASE_URL}?lp=home_{lang}&lang={lang}&cta=hero_trial_{lang}"
    bt_trial_url = f"{COCKPIT_BASE_URL}?lp=home_{lang}&lang={lang}&cta=backtest_trial_{lang}"

    ld_json = json.dumps({
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": "Wealth Trend Compass",
        "url": h["canonical"],
        "applicationCategory": "BusinessApplication",
        "operatingSystem": "Web",
        "description": h["meta_desc"],
        "offers": {"@type": "Offer", "price": "0.00", "priceCurrency": "EUR"},
    }, ensure_ascii=False)

    head = _render_head(
        lang=lang,
        title=h["meta_title"],
        desc=h["meta_desc"],
        canonical=h["canonical"],
        alt_en="https://wealthtrendcompass.com/",
        alt_da="https://wealthtrendcompass.com/da/",
        extra_ld_json=f'<script type="application/ld+json">{ld_json}</script>',
    )
    header = _render_header(c, active_page="home")

    p1_bullets = "".join(f'<li class="flex items-start gap-2.5"><span class="text-emerald-700 font-bold">&#10003;</span><span>{_esc(b)}</span></li>' for b in h["pillar_1_bullets"])
    p2_bullets = "".join(f'<li class="flex items-start gap-2.5"><span class="text-[#d97706] font-bold">&#10003;</span><span>{_esc(b)}</span></li>' for b in h["pillar_2_bullets"])
    ml_bullets = "".join(f'<li class="flex items-start gap-2.5"><span class="text-rose-600 font-bold">&#10005;</span><span>{_esc(b)}</span></li>' for b in h["mandate_left_bullets"])
    mr_bullets = "".join(f'<li class="flex items-start gap-2.5"><span class="text-emerald-700 font-bold">&#10003;</span><span>{_esc(b)}</span></li>' for b in h["mandate_right_bullets"])

    cfo_callout = ""
    if h.get("cfo_memo_show"):
        cfo_callout = f"""
    <section id="cfo-eftersyn-callout" class="py-4 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
        <aside class="bg-white rounded-3xl p-6 sm:p-8 border-2 border-[#0f241d] border-l-[6px] border-l-[#d97706] shadow-md">
            <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
                <div class="space-y-2 max-w-4xl">
                    <div class="flex flex-wrap items-center gap-2">
                        <span class="text-[11px] font-extrabold uppercase tracking-wider px-3 py-1 rounded-full bg-amber-100 text-amber-900 border border-amber-300">{_esc(h['cfo_memo_badge'])}</span>
                        <span class="text-xs font-semibold text-slate-500">{_esc(h['cfo_memo_meta'])}</span>
                    </div>
                    <h2 class="text-xl sm:text-2xl font-bold text-[#0f241d] leading-snug">{_esc(h['cfo_memo_h2'])}</h2>
                    <p class="text-sm text-slate-600 leading-relaxed">{_esc(h['cfo_memo_body'])}</p>
                </div>
                <a href="/cfo-eftersyn.html?ref=da_home_cfo_memo" data-forward-utm="true" data-cta-id="da_home_cfo_memo" class="shrink-0 inline-flex items-center justify-center bg-[#0f241d] hover:bg-[#17362c] text-white px-6 py-3.5 rounded-xl font-bold text-sm border border-[#d97706] shadow-sm whitespace-nowrap">
                    {_esc(h['cfo_memo_cta'])}
                </a>
            </div>
        </aside>
    </section>"""

    # Public brief block kept on EN homepage so alert_mailer.py auto-sync keeps working
    brief_block = public_brief_html if lang == "en" else ""

    faqs_html = "".join(
        f"""
        <div class="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
            <button type="button" onclick="toggleFaq({i})" class="w-full p-5 text-left flex justify-between items-center font-bold text-[#0f241d] text-sm sm:text-base cursor-pointer">
                <span>{_esc(item['q'])}</span>
                <span id="faq-ic-{i}" class="text-[#d97706] text-xl font-bold ml-4">+</span>
            </button>
            <div id="faq-body-{i}" class="hidden px-5 pb-5 text-xs sm:text-sm text-slate-600 leading-relaxed border-t border-slate-100 pt-3">
                {_esc(item['a'])}
            </div>
        </div>"""
        for i, item in enumerate(h["faqs"], 1)
    )

    body = f"""
    <!-- HERO -->
    <section class="py-10 sm:py-14 lg:py-16 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
        <div class="text-center max-w-4xl mx-auto">
            <span class="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-amber-100 text-amber-900 text-xs font-bold uppercase tracking-wider mb-5 border border-amber-300/70">
                {_esc(h['hero_badge'])}
            </span>
            <h1 class="text-3xl sm:text-4xl lg:text-5xl font-bold text-[#0f241d] leading-tight mb-5">
                {_esc(h['hero_h1'])}
            </h1>
            <p class="text-base sm:text-lg text-slate-600 leading-relaxed max-w-3xl mx-auto mb-7">
                {_esc(h['hero_sub'])}
            </p>

            <div class="flex flex-col sm:flex-row items-center justify-center gap-3.5 mb-3">
                <a href="{trial_hero_url}" data-cta-id="hero_trial_{lang}" class="w-full sm:w-auto inline-flex items-center justify-center bg-[#d97706] hover:bg-[#b45309] text-white px-7 py-4 rounded-2xl font-bold text-base shadow-lg transition-all">
                    {_esc(h['hero_cta_primary'])}
                </a>
                <a href="{c['screener_href']}" class="w-full sm:w-auto inline-flex items-center justify-center px-6 py-4 rounded-2xl border-2 border-[#0f241d] bg-white hover:bg-slate-50 text-[#0f241d] font-bold text-sm transition-colors">
                    {_esc(h['hero_cta_secondary'])}
                </a>
            </div>
            <p class="text-xs text-slate-500 font-medium">{_esc(h['hero_trust'])}</p>

            <!-- 1 FREE INSTANT X-RAY WIDGET -->
            <div class="mt-8 max-w-2xl mx-auto bg-white rounded-2xl p-4 sm:p-5 border-2 border-[#d97706]/80 shadow-md text-left">
                <div class="flex flex-wrap items-center justify-between gap-2 mb-2.5">
                    <span class="text-xs font-extrabold uppercase tracking-wider text-[#0f241d] flex items-center gap-1.5">
                        <span class="w-2 h-2 rounded-full bg-emerald-500"></span>
                        {_esc(h['xray_badge'])}
                    </span>
                    <span class="text-[11px] font-semibold text-amber-900 bg-amber-50 px-2.5 py-0.5 rounded-full border border-amber-200">
                        {_esc(h['xray_sub_badge'])}
                    </span>
                </div>
                <form onsubmit="handleFreeXrayLookup(event)" class="flex flex-col sm:flex-row gap-2.5">
                    <input type="text" id="freeXrayInput" maxlength="32" placeholder="{_esc(h['xray_placeholder'])}" class="flex-1 px-4 py-3 rounded-xl border border-slate-300 bg-[#faf8f5] text-[#0f241d] font-semibold focus:outline-none focus:ring-2 focus:ring-[#0f241d]" required />
                    <button type="submit" class="px-6 py-3 rounded-xl bg-[#0f241d] hover:bg-[#17362c] text-white font-bold text-sm border border-[#d97706] shrink-0 cursor-pointer">
                        {_esc(h['xray_btn'])}
                    </button>
                </form>
                <div class="mt-2.5 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-500">
                    <span class="font-semibold text-slate-600 mr-1">{_esc(h['xray_try'])}</span>
                    <button type="button" onclick="triggerQuickXray('SXR8.DE')" class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-amber-50 font-semibold text-slate-700 cursor-pointer">SXR8.DE</button>
                    <button type="button" onclick="triggerQuickXray('NVDA')" class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-amber-50 font-semibold text-slate-700 cursor-pointer">NVDA</button>
                    <button type="button" onclick="triggerQuickXray('NOVO-B.CO')" class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-amber-50 font-semibold text-slate-700 cursor-pointer">NOVO-B.CO</button>
                    <button type="button" onclick="triggerQuickXray('IE00B5BMR087')" class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-amber-50 font-semibold text-slate-700 cursor-pointer">IE00B5BMR087</button>
                </div>
            </div>
        </div>
    </section>

    <!-- TWO-ENGINE ARCHITECTURE (DEFENSE + TREND SCREENER) -->
    <section id="two-engines" class="py-12 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
        <div class="text-center max-w-3xl mx-auto mb-10">
            <span class="text-xs font-bold text-[#d97706] uppercase tracking-wider block mb-2">{_esc(h['pillars_kicker'])}</span>
            <h2 class="text-3xl sm:text-4xl font-bold text-[#0f241d] mb-3">{_esc(h['pillars_h2'])}</h2>
            <p class="text-sm sm:text-base text-slate-600">{_esc(h['pillars_sub'])}</p>
        </div>
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-7">
            <div class="bg-white rounded-3xl p-8 border border-slate-200 shadow-sm flex flex-col justify-between">
                <div>
                    <span class="inline-block text-[11px] font-extrabold uppercase tracking-wider px-3 py-1 rounded-full bg-emerald-50 text-emerald-900 border border-emerald-200 mb-4">{_esc(h['pillar_1_tag'])}</span>
                    <h3 class="font-heading text-2xl font-bold text-[#0f241d] mb-3">{_esc(h['pillar_1_title'])}</h3>
                    <p class="text-sm text-slate-600 leading-relaxed mb-5">{_esc(h['pillar_1_body'])}</p>
                    <ul class="space-y-2.5 text-sm text-slate-700 mb-6">{p1_bullets}</ul>
                </div>
                <a href="{h['pillar_1_link_href']}" class="text-sm font-bold text-[#0f241d] hover:text-[#d97706] transition-colors">{_esc(h['pillar_1_link_text'])}</a>
            </div>
            <div class="bg-white rounded-3xl p-8 border-2 border-[#d97706] shadow-md flex flex-col justify-between">
                <div>
                    <span class="inline-block text-[11px] font-extrabold uppercase tracking-wider px-3 py-1 rounded-full bg-amber-100 text-amber-900 border border-amber-300 mb-4">{_esc(h['pillar_2_tag'])}</span>
                    <h3 class="font-heading text-2xl font-bold text-[#0f241d] mb-3">{_esc(h['pillar_2_title'])}</h3>
                    <p class="text-sm text-slate-600 leading-relaxed mb-5">{_esc(h['pillar_2_body'])}</p>
                    <ul class="space-y-2.5 text-sm text-slate-700 mb-6">{p2_bullets}</ul>
                </div>
                <a href="{h['pillar_2_link_href']}" class="text-sm font-bold text-[#d97706] hover:text-[#b45309] transition-colors">{_esc(h['pillar_2_link_text'])}</a>
            </div>
        </div>
    </section>

    {cfo_callout}
    {brief_block}

    <!-- 19-YEAR BACKTEST PROOF -->
    <section id="backtest-teaser" class="py-12 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
        <div class="bg-white rounded-3xl p-7 lg:p-10 border border-slate-200 shadow-md">
            <div class="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
                <div class="lg:col-span-6 space-y-4">
                    <span class="inline-block px-3 py-1 rounded-full bg-emerald-50 text-emerald-900 text-xs font-bold uppercase tracking-wider border border-emerald-200">{_esc(h['backtest_badge'])}</span>
                    <h2 class="text-2xl sm:text-3xl font-bold text-[#0f241d] leading-snug">{_esc(h['backtest_h2'])}</h2>
                    <p class="text-sm sm:text-base text-slate-600 leading-relaxed">{_esc(h['backtest_p1'])}</p>
                    <p class="text-xs sm:text-sm text-slate-500 leading-relaxed">{_esc(h['backtest_p2'])}</p>
                    <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-1">
                        <div class="bg-emerald-50 p-3.5 rounded-2xl border border-emerald-200">
                            <span class="text-[10px] font-bold uppercase text-emerald-900 block">WTC Model</span>
                            <div class="text-lg font-bold text-emerald-800 mt-1">+258.0%</div>
                            <div class="text-[11px] font-semibold text-emerald-900">DD: -23.7%</div>
                        </div>
                        <div class="bg-[#faf8f5] p-3.5 rounded-2xl border border-slate-200">
                            <span class="text-[10px] font-bold uppercase text-slate-500 block">Static 60/40</span>
                            <div class="text-lg font-bold text-slate-800 mt-1">+143.2%</div>
                            <div class="text-[11px] font-semibold text-rose-700">DD: -36.1%</div>
                        </div>
                        <div class="bg-[#faf8f5] p-3.5 rounded-2xl border border-slate-200">
                            <span class="text-[10px] font-bold uppercase text-slate-500 block">Static 50/50</span>
                            <div class="text-lg font-bold text-slate-800 mt-1">+119.0%</div>
                            <div class="text-[11px] font-semibold text-rose-700">DD: -29.9%</div>
                        </div>
                        <div class="bg-[#faf8f5] p-3.5 rounded-2xl border border-slate-200">
                            <span class="text-[10px] font-bold uppercase text-slate-500 block">100% Equity</span>
                            <div class="text-lg font-bold text-slate-800 mt-1">+241.6%</div>
                            <div class="text-[11px] font-semibold text-rose-700">DD: -57.4%</div>
                        </div>
                    </div>
                    <div class="flex flex-col sm:flex-row gap-3 pt-2">
                        <a href="{bt_trial_url}" data-cta-id="backtest_trial_{lang}" class="inline-flex items-center justify-center bg-[#0f241d] hover:bg-[#17362c] text-white px-6 py-3.5 rounded-xl font-bold text-sm border border-[#d97706]">
                            {_esc(h['backtest_cta_primary'])}
                        </a>
                        <a href="/insights.html#backtest-track-record" class="inline-flex items-center justify-center px-5 py-3.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-[#0f241d] font-bold text-xs sm:text-sm">
                            {_esc(h['backtest_cta_secondary'])}
                        </a>
                    </div>
                </div>
                <div class="lg:col-span-6">
                    <div class="bg-[#faf8f5] rounded-2xl p-3 border border-slate-200">
                        <img src="/wtc_7_portfolio_2007_2026.png" alt="Wealth Trend Compass 2007-2026 Backtest" class="w-full h-auto rounded-xl object-contain" />
                        <p class="text-[11px] text-slate-500 mt-2.5 px-1">{_esc(h['backtest_caption'])}</p>
                    </div>
                </div>
            </div>
        </div>
    </section>

    <!-- MANDATE TRAP -->
    <section id="mandate-trap" class="py-14 bg-[#f1f5f4] border-y border-slate-200">
        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div class="text-center max-w-3xl mx-auto mb-10">
                <span class="text-xs font-bold text-rose-700 uppercase tracking-wider block mb-2">{_esc(h['mandate_kicker'])}</span>
                <h2 class="text-3xl sm:text-4xl font-bold text-[#0f241d] mb-3">{_esc(h['mandate_h2'])}</h2>
                <p class="text-sm sm:text-base text-slate-600">{_esc(h['mandate_sub'])}</p>
            </div>
            <div class="grid grid-cols-1 lg:grid-cols-2 gap-7">
                <div class="bg-white rounded-3xl p-8 border border-slate-200 shadow-sm relative">
                    <span class="inline-block text-[11px] font-bold uppercase px-3 py-1 rounded-full bg-rose-50 text-rose-800 border border-rose-200 mb-4">{_esc(h['mandate_left_badge'])}</span>
                    <h3 class="font-heading text-2xl font-bold text-[#0f241d] mb-3">{_esc(h['mandate_left_title'])}</h3>
                    <p class="text-sm text-slate-600 mb-5">{_esc(h['mandate_left_body'])}</p>
                    <ul class="space-y-2.5 text-sm text-slate-700">{ml_bullets}</ul>
                </div>
                <div class="bg-white rounded-3xl p-8 border-2 border-[#0f241d] shadow-md relative">
                    <span class="inline-block text-[11px] font-bold uppercase px-3 py-1 rounded-full bg-emerald-50 text-emerald-900 border border-emerald-200 mb-4">{_esc(h['mandate_right_badge'])}</span>
                    <h3 class="font-heading text-2xl font-bold text-[#0f241d] mb-3">{_esc(h['mandate_right_title'])}</h3>
                    <p class="text-sm text-slate-600 mb-5">{_esc(h['mandate_right_body'])}</p>
                    <ul class="space-y-2.5 text-sm text-slate-700">{mr_bullets}</ul>
                </div>
            </div>
        </div>
    </section>

    <!-- FOUNDER NOTE -->
    <section id="founder" class="py-14 px-4 sm:px-6 lg:px-8 max-w-5xl mx-auto">
        <div class="bg-[#0f241d] text-white rounded-3xl border-2 border-[#d97706] shadow-xl p-7 sm:p-10">
            <div class="grid grid-cols-1 md:grid-cols-12 gap-8 items-center">
                <div class="md:col-span-3 flex flex-col items-center text-center">
                    <div class="w-32 h-32 rounded-full p-1 bg-gradient-to-br from-amber-200 via-[#d97706] to-amber-900 shadow-lg">
                        <img src="/henrik-founder.jpg" alt="Henrik Stæhr-Olsen" class="w-full h-full rounded-full object-cover" />
                    </div>
                    <div class="mt-3">
                        <div class="font-heading font-bold text-base text-white">Henrik Stæhr-Olsen</div>
                        <div class="text-[11px] font-semibold text-amber-200">{_esc(h['founder_role'])}</div>
                    </div>
                </div>
                <div class="md:col-span-9 space-y-3 text-sm sm:text-[15px] text-emerald-50/95 leading-relaxed">
                    <span class="inline-block text-[11px] font-extrabold uppercase tracking-wider bg-white/10 text-amber-200 px-3 py-1 rounded-full border border-[#d97706]/50">{_esc(h['founder_badge'])}</span>
                    <p>{_esc(h['founder_p1'])}</p>
                    <p>{_esc(h['founder_p2'])}</p>
                    <p>{_esc(h['founder_p3'])}</p>
                    <div class="pt-2.5 border-t border-white/15 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-[11px] text-emerald-200/80">
                        <span class="font-semibold text-white">{_esc(h['founder_sig'])}</span>
                        <span>{_esc(h['founder_note'])}</span>
                    </div>
                </div>
            </div>
        </div>
    </section>

    {_render_pricing_section(c, page_id="home")}

    <!-- FAQ -->
    <section id="faq" class="py-14 max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="text-center mb-10">
            <span class="text-xs font-bold text-[#d97706] uppercase tracking-wider block mb-2">{_esc(h['faq_kicker'])}</span>
            <h2 class="text-3xl font-bold text-[#0f241d]">{_esc(h['faq_h2'])}</h2>
        </div>
        <div class="space-y-3.5">{faqs_html}</div>
    </section>
"""
    return head + header + body + _render_footer_and_modals(c)


def build_screener_page(c: dict) -> str:
    s = c["screener"]
    lang = c["lang"]
    trial_url = f"{COCKPIT_BASE_URL}?lp=screener_{lang}&lang={lang}&cta=screener_hero_{lang}"

    head = _render_head(
        lang=lang,
        title=s["meta_title"],
        desc=s["meta_desc"],
        canonical=s["canonical"],
        alt_en="https://wealthtrendcompass.com/screener.html",
        alt_da="https://wealthtrendcompass.com/da/screener.html",
    )
    header = _render_header(c, active_page="screener")

    univ_cards_html = "".join(
        f"""
        <div class="bg-white rounded-3xl p-7 border border-slate-200 shadow-sm">
            <span class="inline-block text-[11px] font-extrabold uppercase tracking-wider px-3 py-1 rounded-full bg-amber-100 text-amber-900 border border-amber-200 mb-3">{_esc(u['tag'])}</span>
            <h3 class="font-heading text-xl font-bold text-[#0f241d] mb-2">{_esc(u['title'])}</h3>
            <p class="text-sm text-slate-600 leading-relaxed">{_esc(u['body'])}</p>
        </div>"""
        for u in s["univ_cards"]
    )

    def _render_case_card(case_obj: dict, highlight_border: str, chart_filename: str = "") -> str:
        kpis = "".join(
            f"""
            <div class="bg-[#faf8f5] p-3.5 rounded-2xl border border-slate-200">
                <span class="text-[10px] font-bold uppercase text-slate-500 block">{_esc(k['label'])}</span>
                <div class="text-xl font-bold text-[#0f241d] mt-1">{_esc(k['val'])}</div>
                <div class="text-[11px] font-semibold text-emerald-800 mt-0.5">{_esc(k['sub'])}</div>
            </div>"""
            for k in case_obj["kpis"]
        )
        chart_html = ""
        if chart_filename:
            chart_html = f"""
                <div class="bg-[#faf8f5] rounded-2xl p-2.5 border border-slate-200 mb-5">
                    <img src="/{_esc(chart_filename)}" alt="{_esc(case_obj['title'])}" class="w-full h-auto rounded-xl object-contain" loading="lazy" />
                </div>"""
        return f"""
        <div class="bg-white rounded-3xl p-7 sm:p-8 {highlight_border} flex flex-col justify-between">
            <div>
                <span class="inline-block text-[11px] font-extrabold uppercase tracking-wider px-3 py-1 rounded-full bg-[#0f241d] text-amber-300 mb-4">{_esc(case_obj['badge'])}</span>
                <h3 class="font-heading text-2xl font-bold text-[#0f241d] mb-2.5">{_esc(case_obj['title'])}</h3>
                <p class="text-sm text-slate-600 leading-relaxed mb-5">{_esc(case_obj['desc'])}</p>
                {chart_html}
                <div class="grid grid-cols-2 gap-3 mb-5">{kpis}</div>
            </div>
            <p class="text-xs text-slate-500 pt-3 border-t border-slate-100 leading-relaxed">{_esc(case_obj['note'])}</p>
        </div>"""

    comp_headers = "".join(f'<th class="py-3 px-3 font-bold">{_esc(col)}</th>' for col in s["compare_headers"])
    comp_rows = ""
    for idx_r, r in enumerate(s["compare_rows"]):
        row_bg = "bg-emerald-50/50 font-semibold" if idx_r in (0, 1) else ""
        tds = "".join(f'<td class="py-3 px-3">{_esc(cell)}</td>' for cell in r)
        comp_rows += f'<tr class="border-b border-slate-100 {row_bg}">{tds}</tr>'

    exclude_cards = "".join(
        f"""
        <div class="bg-white rounded-3xl p-7 border border-slate-200 shadow-sm">
            <h3 class="font-heading text-xl font-bold text-[#0f241d] mb-2.5">{_esc(ex['title'])}</h3>
            <p class="text-sm text-slate-600 leading-relaxed">{_esc(ex['body'])}</p>
        </div>"""
        for ex in s["exclude_items"]
    )

    body = f"""
    <!-- HERO -->
    <section class="py-12 sm:py-16 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
        <div class="text-center max-w-4xl mx-auto">
            <span class="inline-flex items-center px-3.5 py-1 rounded-full bg-amber-100 text-amber-900 text-xs font-bold uppercase tracking-wider mb-5 border border-amber-300/70">
                {_esc(s['hero_badge'])}
            </span>
            <h1 class="text-3xl sm:text-4xl lg:text-5xl font-bold text-[#0f241d] leading-tight mb-5">
                {_esc(s['hero_h1'])}
            </h1>
            <p class="text-base sm:text-lg text-slate-600 leading-relaxed max-w-3xl mx-auto mb-7">
                {_esc(s['hero_sub'])}
            </p>
            <div class="flex flex-col sm:flex-row items-center justify-center gap-3.5 mb-3">
                <a href="{trial_url}" data-cta-id="screener_hero_{lang}" class="w-full sm:w-auto inline-flex items-center justify-center bg-[#d97706] hover:bg-[#b45309] text-white px-7 py-4 rounded-2xl font-bold text-base shadow-lg transition-all">
                    {_esc(s['hero_cta_primary'])}
                </a>
                <a href="#reference-cases" class="w-full sm:w-auto inline-flex items-center justify-center px-6 py-4 rounded-2xl border-2 border-[#0f241d] bg-white hover:bg-slate-50 text-[#0f241d] font-bold text-sm">
                    {_esc(s['hero_cta_secondary'])}
                </a>
            </div>
            <p class="text-xs text-slate-500 font-medium">{_esc(s['hero_trust'])}</p>
        </div>
    </section>

    <!-- UNIVERSE (~560 INSTRUMENTS) -->
    <section class="py-12 bg-[#f1f5f4] border-y border-slate-200">
        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div class="text-center max-w-3xl mx-auto mb-10">
                <span class="text-xs font-bold text-[#d97706] uppercase tracking-wider block mb-2">{_esc(s['univ_kicker'])}</span>
                <h2 class="text-3xl font-bold text-[#0f241d] mb-3">{_esc(s['univ_h2'])}</h2>
                <p class="text-sm sm:text-base text-slate-600">{_esc(s['univ_sub'])}</p>
            </div>
            <div class="grid grid-cols-1 md:grid-cols-3 gap-6">{univ_cards_html}</div>
        </div>
    </section>

    <!-- REFERENCE CASES (2022-2026) -->
    <section id="reference-cases" class="py-14 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
        <div class="text-center max-w-3xl mx-auto mb-10">
            <span class="text-xs font-bold text-[#d97706] uppercase tracking-wider block mb-2">{_esc(s['cases_kicker'])}</span>
            <h2 class="text-3xl sm:text-4xl font-bold text-[#0f241d] mb-3">{_esc(s['cases_h2'])}</h2>
            <p class="text-sm sm:text-base text-slate-600">{_esc(s['cases_sub'])}</p>
        </div>

        <div class="grid grid-cols-1 lg:grid-cols-2 gap-7 mb-10">
            {_render_case_card(s['case_a'], 'border-2 border-[#0f241d] shadow-md', f'wtc_screener_eur_etf_{lang}.png')}
            {_render_case_card(s['case_b'], 'border-2 border-[#d97706] shadow-md', f'wtc_screener_usd_sp500_{lang}.png')}
        </div>

        <div class="bg-white rounded-3xl p-6 sm:p-8 border border-slate-200 shadow-sm">
            <h3 class="font-heading text-xl font-bold text-[#0f241d] mb-4">{_esc(s['compare_title'])}</h3>
            <div class="overflow-x-auto">
                <table class="w-full text-left border-collapse text-xs sm:text-sm">
                    <thead>
                        <tr class="border-b-2 border-slate-200 text-[#0f241d]">{comp_headers}</tr>
                    </thead>
                    <tbody>{comp_rows}</tbody>
                </table>
            </div>
            <p class="text-[11px] text-slate-500 mt-4 leading-relaxed">{_esc(s['compare_disclaimer'])}</p>
        </div>
    </section>

    {_render_replay_section(lang)}

    <!-- WHAT WE EXCLUDE -->
    <section class="py-12 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
        <div class="text-center max-w-3xl mx-auto mb-10">
            <span class="text-xs font-bold text-[#d97706] uppercase tracking-wider block mb-2">{_esc(s['exclude_kicker'])}</span>
            <h2 class="text-3xl font-bold text-[#0f241d]">{_esc(s['exclude_h2'])}</h2>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-6">{exclude_cards}</div>
    </section>

    {_render_pricing_section(c, page_id="screener")}
"""
    return head + header + body + _render_footer_and_modals(c)


def main():
    with open(COPY_FILE, "r", encoding="utf-8") as f:
        all_copy = json.load(f)

    public_brief = _extract_existing_public_brief("index.html")
    _build_replay_data_js()
    os.makedirs("da", exist_ok=True)

    outputs = {
        "index.html": build_home_page(all_copy["en"], public_brief),
        "screener.html": build_screener_page(all_copy["en"]),
        os.path.join("da", "index.html"): build_home_page(all_copy["da"], ""),
        os.path.join("da", "screener.html"): build_screener_page(all_copy["da"]),
    }

    for path, content in outputs.items():
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Built {path:20s} ({len(content):,} chars)")

    # Friendly reminder if any Stripe placeholders are still active
    pending = [
        f"{k}.{b}"
        for k, v in STRIPE_LINKS.items()
        for b, url in v.items()
        if not _is_live_stripe(url)
    ]
    if pending:
        print(f"Note: Stripe placeholders active (falling back to 30-day free trial): {', '.join(pending)}")


if __name__ == "__main__":
    main()

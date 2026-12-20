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
        "annual": "REPLACE_WITH_STRIPE_PRO_ANNUAL_480",               # €480/yr
        "monthly": "REPLACE_WITH_STRIPE_PRO_MONTHLY_48",              # €48/mo
    },
    "family": {
        "annual": "REPLACE_WITH_STRIPE_FAMILY_ANNUAL_890",            # €890/yr
        "monthly": "REPLACE_WITH_STRIPE_FAMILY_ANNUAL_890",           # €890/yr (annual only)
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
        if chart_filename and os.path.exists(chart_filename):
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

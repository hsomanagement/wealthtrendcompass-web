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
import datetime
import math
import re

COPY_FILE = "site_copy.json"
REPLAY_DATA_JS = "wtc-replay-data.js"
REPLAY_SOURCES = {
    "sp500_5": ["wtc_replay_sp500_5.json"],
    "sp500_8": ["wtc_replay_sp500_8.json"],
    "sp500_10": ["wtc_replay_sp500_10.json"],
    "eur_etf_3": [
        "wtc_screener_eur_etf_3p_fri_replay.json",
        "wtc_replay_eur_etf_3.json",
        "wtc_replay_eur_etf_5.json",
    ],
}
# ==============================================================================
# WTC COPY & TONE CONSTITUTION (PERMANENT EDITORIAL STANDARD)
# ==============================================================================
# 1. Maalgruppe: Begge parter ved spisebordet (intelligent medbeslutter uden
#    finansbaggrund). Rolig, voksen, faktuel tone — aldrig "lyseroed" eller
#    haesblaesende trading-energi.
# 2. Tryghed foerst: "Pengene bliver altid i din/jeres egen bank og eget depot."
#    Naevn ALDRIG specifikke bank-/maeglernavne (Nordnet, Saxo osv.).
# 3. De to livliner (kerneforklaringen):
#    - Barometret: Hvornaar skal vi aendre paa risikoen? (ogsaa til pension og
#      bankpuljer med hoej, mellem eller lav risiko).
#    - Sikkerhedsgulvet: Hvornaar er en aktie/ETF loebet toer for damp?
# 4. Fast raekkefoelge i WTC Core: 1) Barometret, 2) Individuelt sikkerhedsgulv,
#    3) SKATs Positivliste / Skatte-Kompas (+ gratis medlaeser-mail til partner).
# 5. Forbudte jargon- og trading-ord paa overfladen:
#    telemetry, Pro Captain, Nordnet, Saxo, OBV (skriv: institutionel interesse
#    / akkumulering), finansjargon, speedbaad/speedboat, to-motor/two-engine,
#    angreb/offense.
# ==============================================================================
FORBIDDEN_COPY_TERMS = (
    "telemetry",
    "pro captain",
    "nordnet",
    "saxo",
    "obv",
    "finansjargon",
    "speedbåd",
    "speedboat",
    "to-motor",
    "two-engine",
    "angreb",
    "offense",
)


def _validate_copy_tone(all_copy: dict) -> list:
    """Scanner site_copy.json for forbudte jargon- og trading-ord ved hvert build."""
    warnings = []
    def _walk(obj, path=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                _walk(v, f"{path}.{k}" if path else k)
        elif isinstance(obj, list):
            for idx, v in enumerate(obj):
                _walk(v, f"{path}[{idx}]")
        elif isinstance(obj, str):
            low = obj.lower()
            for term in FORBIDDEN_COPY_TERMS:
                if re.search(rf"(?<!\w){re.escape(term)}(?!\w)", low):
                    warnings.append(f"  [TONE WARNING] '{term}' fundet i {path}")
    _walk(all_copy)
    return warnings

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

    if active_page == "home":
        nav_links_html = f"""
                <button type="button" onclick="wtcSwitchHomeTab('overview');window.scrollTo({{top:0,behavior:'smooth'}})" class="text-[#0f241d] font-bold hover:text-[#d97706] transition-colors cursor-pointer">{'Overblik' if lang == 'da' else 'Overview'}</button>
                <button type="button" onclick="wtcSwitchHomeTab('weather');window.scrollTo({{top:0,behavior:'smooth'}})" class="text-slate-600 hover:text-[#0f241d] transition-colors cursor-pointer">{_esc(nav['home'])}</button>
                <button type="button" onclick="wtcSwitchHomeTab('screener');window.scrollTo({{top:0,behavior:'smooth'}})" class="text-slate-600 hover:text-[#0f241d] transition-colors cursor-pointer">{_esc(nav['screener'])}</button>
                <a href="#pricing" class="text-slate-600 hover:text-[#0f241d] transition-colors">{_esc(nav['pricing'])}</a>"""
    else:
        nav_links_html = f"""
                <a href="{c['home_href']}" class="{cls_home} transition-colors">{_esc(nav['home'])}</a>
                <a href="{c['screener_href']}" class="{cls_scr} transition-colors">{_esc(nav['screener'])}</a>
                <a href="{c['insights_href']}" class="text-slate-600 hover:text-[#0f241d] transition-colors">{_esc(nav['insights'])}</a>
                <a href="#pricing" class="text-slate-600 hover:text-[#0f241d] transition-colors">{_esc(nav['pricing'])}</a>"""

    return f"""{hint_html}
    <header class="sticky top-0 z-40 bg-[#faf8f5]/95 backdrop-blur-md border-b-2 border-[#d97706]/70">
        <div class="max-w-7xl mx-auto px-3 sm:px-6 lg:px-8 h-16 sm:h-20 flex items-center justify-between gap-2 sm:gap-3">
            <a href="{c['home_href']}" class="flex items-center gap-2 sm:gap-3 group min-w-0">
                <img src="/WTC_icon_500.jpg" alt="Wealth Trend Compass" class="w-8 h-8 sm:w-11 sm:h-11 rounded-full shadow-sm object-cover shrink-0" />
                <div class="min-w-0">
                    <span class="font-heading text-base sm:text-xl font-bold text-[#0f241d] block leading-tight truncate">WealthTrendCompass</span>
                    <span class="text-[10px] sm:text-[11px] font-bold text-[#d97706] tracking-wider uppercase hidden sm:block">{_esc(nav['brand_sub'])}</span>
                </div>
            </a>

            <nav class="hidden md:flex items-center gap-7 text-sm font-medium">{nav_links_html}
            </nav>

            <div class="flex items-center gap-1.5 sm:gap-3 shrink-0">
                <a href="{other_href}" class="px-2 sm:px-2.5 py-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-[11px] sm:text-xs font-bold text-[#0f241d] transition-colors whitespace-nowrap" title="Switch language">
                    {_esc(c['other_lang_label'])}
                </a>
                <button type="button" onclick="openTrialModal('signin')" class="hidden sm:inline-block text-sm font-semibold text-[#0f241d] hover:text-[#d97706] px-2.5 py-2 cursor-pointer">
                    {_esc(nav['signin'])}
                </button>
                <a href="{cta_url}" data-cta-id="nav_trial_{active_page}_{lang}" class="inline-flex items-center gap-1 bg-[#0f241d] hover:bg-[#17362c] text-white px-3 sm:px-4 py-2 sm:py-2.5 rounded-xl font-bold text-xs sm:text-sm border border-[#d97706] shadow-sm transition-all whitespace-nowrap">
                    <span class="sm:hidden">{'Prøv gratis' if lang == 'da' else '30d Free'}</span>
                    <span class="hidden sm:inline">{_esc(nav['cta'])}</span>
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
                              data-annual="{'/ md.' if lang == 'da' else '/ mo'}"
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


def _render_footer_and_modals(c: dict, is_home: bool = False) -> str:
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
                    {'' if is_home else f'<a href="{c["screener_href"]}" class="hover:text-slate-200 underline">{_esc(ft["link_screener"])}</a><span>|</span><a href="{c["insights_href"]}" class="hover:text-slate-200 underline">{_esc(ft["link_archive"])}</a>{cfo_link}<span>|</span>'}
                    <a href="/terms.html?lang={lang}" class="hover:text-slate-200 underline">{_esc(ft['link_terms'])}</a>
                    <span>|</span>
                    <a href="/terms.html?lang={lang}#privacy" class="hover:text-slate-200 underline">{_esc(ft['link_privacy'])}</a>
                    <span>|</span>
                    <a href="/terms.html?lang={lang}#risk" class="hover:text-slate-200 underline">{_esc(ft['link_risk'])}</a>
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




def _compute_audit_metrics(eq: list, trades: list, is_benchmark: bool = False) -> dict:
    """Computes institutional risk & trade metrics in pure Python (no numpy/pandas required)."""
    if not eq or len(eq) < 3:
        return {}
    key_col = "spy_index" if is_benchmark else "wtc_index"
    dates = [datetime.date.fromisoformat(r["date"]) for r in eq]
    vals = [float(r[key_col]) for r in eq]
    spy_vals = [float(r["spy_index"]) for r in eq]
    years = max(0.01, (dates[-1] - dates[0]).days / 365.25)

    wtc_r = [(vals[i] / vals[i - 1]) - 1.0 for i in range(1, len(vals))]
    spy_r = [(spy_vals[i] / spy_vals[i - 1]) - 1.0 for i in range(1, len(spy_vals))]
    n = len(wtc_r)

    total_pct = ((vals[-1] / vals[0]) - 1.0) * 100.0
    cagr = ((vals[-1] / vals[0]) ** (1.0 / years)) - 1.0

    mean_w = sum(wtc_r) / n
    var_w = sum((x - mean_w) ** 2 for x in wtc_r) / max(1, n - 1)
    std_w = math.sqrt(var_w)
    ann_vol = std_w * math.sqrt(52.0)

    sharpe_0 = (mean_w * 52.0) / ann_vol if ann_vol > 0 else 0.0
    sharpe_3 = ((mean_w - (0.03 / 52.0)) * 52.0) / ann_vol if ann_vol > 0 else 0.0
    down_sq = sum((min(x, 0.0) ** 2) for x in wtc_r) / n
    down_vol = math.sqrt(down_sq) * math.sqrt(52.0)
    sortino_0 = (mean_w * 52.0) / down_vol if down_vol > 0 else 0.0

    peak = vals[0]
    max_dd = 0.0
    uw = 0
    max_uw = 0
    for v in vals:
        if v > peak:
            peak = v
        dd = (v / peak) - 1.0
        if dd < max_dd:
            max_dd = dd
        if dd < 0:
            uw += 1
            if uw > max_uw:
                max_uw = uw
        else:
            uw = 0
    calmar = cagr / abs(max_dd) if max_dd < 0 else 0.0

    mean_spy = sum(spy_r) / n
    var_spy = sum((x - mean_spy) ** 2 for x in spy_r) / max(1, n - 1)
    cov = sum((wtc_r[i] - mean_w) * (spy_r[i] - mean_spy) for i in range(n)) / max(1, n - 1)
    beta = cov / var_spy if var_spy > 0 else 0.0
    alpha_ann = (mean_w - beta * mean_spy) * 52.0

    up_wtc = [wtc_r[i] for i in range(n) if spy_r[i] > 0]
    up_spy = [spy_r[i] for i in range(n) if spy_r[i] > 0]
    dn_wtc = [wtc_r[i] for i in range(n) if spy_r[i] < 0]
    dn_spy = [spy_r[i] for i in range(n) if spy_r[i] < 0]
    up_cap = ((sum(up_wtc) / len(up_wtc)) / (sum(up_spy) / len(up_spy))) * 100.0 if up_spy else 0.0
    dn_cap = ((sum(dn_wtc) / len(dn_wtc)) / (sum(dn_spy) / len(dn_spy))) * 100.0 if dn_spy else 0.0

    avg_inv = 100.0 if is_benchmark else (sum(float(r.get("invested_pct", 0.0)) for r in eq) / len(eq))

    out = {
        "total_pct": round(total_pct, 1),
        "cagr_pct": round(cagr * 100.0, 1),
        "max_dd_pct": round(max_dd * 100.0, 1),
        "ann_vol_pct": round(ann_vol * 100.0, 1),
        "sharpe_0": round(sharpe_0, 2),
        "sharpe_3": round(sharpe_3, 2),
        "sortino_0": round(sortino_0, 2),
        "calmar": round(calmar, 2),
        "beta": round(beta, 2),
        "alpha_pct": round(alpha_ann * 100.0, 1),
        "up_capture_pct": round(up_cap, 1),
        "down_capture_pct": round(dn_cap, 1),
        "max_uw_weeks": int(max_uw),
        "avg_invested_pct": round(avg_inv, 1),
    }

    if not is_benchmark and trades:
        rets = [float(t.get("Afkast %", 0.0)) for t in trades]
        wins = [x for x in rets if x > 0]
        losses = [x for x in rets if x <= 0]
        win_rate = (len(wins) / len(rets)) * 100.0 if rets else 0.0
        avg_win = (sum(wins) / len(wins)) if wins else 0.0
        avg_loss = (sum(losses) / len(losses)) if losses else 0.0
        payoff = abs(avg_win / avg_loss) if avg_loss != 0 else 0.0
        pf = (sum(wins) / abs(sum(losses))) if losses and sum(losses) != 0 else 0.0
        cur_l, max_l = 0, 0
        for x in rets:
            if x <= 0:
                cur_l += 1
                if cur_l > max_l:
                    max_l = cur_l
            else:
                cur_l = 0
        out.update({
            "closed_trades": len(rets),
            "trades_per_year": round(len(rets) / years, 1),
            "win_rate_pct": round(win_rate, 1),
            "payoff_ratio": round(payoff, 2),
            "profit_factor": round(pf, 2),
            "max_consec_losses": int(max_l),
            "best_trade_pct": round(max(rets), 1),
            "worst_trade_pct": round(min(rets), 1),
        })
    return out


def _build_replay_data_js() -> bool:
    """Bundles all 4 exported Replay JSON files + precomputed institutional metrics into wtc-replay-data.js."""
    bundle = {}
    benchmark = None
    for key, paths in REPLAY_SOURCES.items():
        cand_list = [paths] if isinstance(paths, str) else list(paths)
        chosen_path = next((p for p in cand_list if os.path.exists(p)), None)
        if chosen_path:
            with open(chosen_path, "r", encoding="utf-8") as f:
                obj = json.load(f)
            am = _compute_audit_metrics(obj.get("equity_curve", []), obj.get("trades", []), is_benchmark=False)
            am["max_per_sector"] = obj.get("params", {}).get("max_per_sector", 2)
            obj["audit_metrics"] = am
            bundle[key] = obj
            if benchmark is None and key.startswith("sp500"):
                benchmark = _compute_audit_metrics(obj.get("equity_curve", []), [], is_benchmark=True)
    if benchmark is None and bundle:
        first_obj = next(iter(bundle.values()))
        benchmark = _compute_audit_metrics(first_obj.get("equity_curve", []), [], is_benchmark=True)
    if not bundle:
        return False
    js_body = (
        "// Auto-generated by build_site.py from simulator Replay JSON exports\n"
        "window.WTC_REPLAY_DATA = "
        + json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
        + ";\n"
        "window.WTC_REPLAY_BENCHMARK = "
        + json.dumps(benchmark or {}, ensure_ascii=False, separators=(",", ":"))
        + ";\n"
    )
    with open(REPLAY_DATA_JS, "w", encoding="utf-8") as f:
        f.write(js_body)
    print(f"Built {REPLAY_DATA_JS:20s} ({len(js_body):,} chars)")
    return True


def _render_replay_section(lang: str) -> str:
    """Renders the 4-track 2022-2026 Replay Player, dedicated Shareable Fact Sheet / Metrics block below it, and Searchable Audit Log (zero emojis)."""
    er_da = (lang == "da")
    i18n = {
        "kicker": "Dokumenteret Historik • 100 % Gennemsigtighed" if er_da else "Auditable Track Record • 100% Transparency",
        "h2": "Afspil 2022–2026 uge for uge — og gennemgå hver eneste handel" if er_da else "Replay 2022–2026 Week by Week — Inspect Every Single Trade",
        "sub": (
            "Ingen skjulte antagelser eller håndplukkede tal. Skift mellem alle 4 dokumenterede scenarier herunder, afspil samtlige 259 uger, "
            "se hvilke papirer modellen ejede i enhver uge, og hent hele handelsloggen som CSV til egen verifikation på TradingView eller Yahoo Finance."
            if er_da
            else "No black-box claims or cherry-picked snapshots. Switch between all 4 documented scenarios below, replay all 259 weeks, "
            "inspect exact holdings and cash shifts during market storms, and download the complete trade-by-trade CSV for independent verification."
        ),
        "tracks": (
            [
                {"key": "sp500_5", "label": "S&P 500 • 5 pladser (≤2/sek.)", "sub": "+205,5 % · 124 handler"},
                {"key": "sp500_8", "label": "S&P 500 • 8 pladser (≤3/sek.)", "sub": "+116,8 % · 197 handler"},
                {"key": "sp500_10", "label": "S&P 500 • 10 pladser (≤4/sek.)", "sub": "+91,2 % · 238 handler"},
                {"key": "eur_etf_3", "label": "EUR UCITS ETF • 3 pladser (Dual Mom.)", "sub": "+77,4 % · 69 handler"},
            ]
            if er_da
            else [
                {"key": "sp500_5", "label": "S&P 500 • 5 Slots (≤2/sec)", "sub": "+205.5% · 124 trades"},
                {"key": "sp500_8", "label": "S&P 500 • 8 Slots (≤3/sec)", "sub": "+116.8% · 197 trades"},
                {"key": "sp500_10", "label": "S&P 500 • 10 Slots (≤4/sec)", "sub": "+91.2% · 238 trades"},
                {"key": "eur_etf_3", "label": "EUR UCITS ETF • 3 Slots (Dual Mom.)", "sub": "+77.4% · 69 trades"},
            ]
        ),
        "play": "Afspil 2022–2026" if er_da else "Play 2022–2026",
        "pause": "Pause" if er_da else "Pause",
        "reset": "Nulstil" if er_da else "Reset",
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
        "cash_msg": "100 % i sikker kontant-havn (0 % aktierisiko)" if er_da else "100% in Safe Cash Harbor (0% equity risk)",
        "cash_sub": "Modellen holder kapitalen i ro, indtil markedsvejret og trendfiltrene igen er grønne." if er_da else "Capital parked safely in cash until market weather and trend filters turn constructive.",
        "new_buy": "NYT KØB" if er_da else "NEW BUY",
        "fs_kicker": "Sammenligning & Delbart Resultat-ark (2022–2026)" if er_da else "Comparison & Shareable Fact Sheet (2022–2026)",
        "fs_title": "Risiko- og nøgletalsrapport for alle 4 scenarier" if er_da else "Institutional Risk & Performance Fact Sheet (All 4 Scenarios)",
        "fs_sub": (
            "Alle nøgletal er beregnet direkte på de 258 ugentlige afkast (jan. 2022 – dec. 2026) med 0,10 % handelsfriktion pr. handel, 0 % kontantrente og Hybrid makro-forsvar (EUR UCITS ETF kører 3 pladser Dual Momentum +3,0 ATR mod MSCI ACWI EUR)."
            if er_da
            else "All metrics are calculated directly from the 258 weekly returns (Jan 2022 – Dec 2026) with 0.10% friction per leg, 0% cash yield, and Hybrid macro defense (EUR UCITS ETF runs 3-slot Dual Momentum +3.0 ATR vs. MSCI ACWI EUR)."
        ),
        "fs_copy_btn": "Kopiér delingslink til valgt spor" if er_da else "Copy Direct Link to Selected Track",
        "fs_copied": "Link kopieret" if er_da else "Link Copied",
        "fs_print_btn": "Udskriv / Gem Resultat-ark (PDF)" if er_da else "Print / Save Fact Sheet (PDF)",
        "fs_toggle_show": "Vis fuld nøgletals- og risikorapport (alle 4 scenarier + år-for-år)" if er_da else "Show Full Risk & Performance Metrics (All 4 Scenarios + Yearly)",
        "fs_toggle_hide": "Skjul fuld nøgletals- og risikorapport" if er_da else "Hide Full Risk & Performance Metrics",
        "fs_yearly_title": "År-for-år afkast for valgt spor" if er_da else "Calendar-Year Returns for Selected Track",
        "fs_metric_hdr": "Nøgletal (2022–2026)" if er_da else "Metric (2022–2026)",
        "fs_yr_cols": (
            ["År", "WTC Afkast", "SPY Afkast", "Forskel", "Snit Investeret"]
            if er_da
            else ["Year", "WTC Return", "SPY Return", "Spread", "Avg. Invested"]
        ),
        "fs_rows": (
            [
                ("Maks. positioner pr. sektor", "max_per_sector", "int"),
                ("Samlet afkast", "total_pct", "pct"),
                ("Årligt afkast (CAGR)", "cagr_pct", "pct"),
                ("Max Drawdown", "max_dd_pct", "pct_plain"),
                ("Årlig volatilitet", "ann_vol_pct", "pct_abs"),
                ("Sharpe Ratio (Rf = 0 %)", "sharpe_0", "num2"),
                ("Sharpe Ratio (Rf = 3 %)", "sharpe_3", "num2"),
                ("Sortino Ratio (Rf = 0 %)", "sortino_0", "num2"),
                ("Calmar Ratio", "calmar", "num2"),
                ("Down-Capture (fald-uger)", "down_capture_pct", "pct_abs"),
                ("Up-Capture (stignings-uger)", "up_capture_pct", "pct_abs"),
                ("Beta mod SPY", "beta", "num2"),
                ("Årlig Alpha (Rf = 0 %)", "alpha_pct", "pct"),
                ("Længste tid under top (uger)", "max_uw_weeks", "int"),
                ("Snit investeringsgrad", "avg_invested_pct", "pct_abs"),
                ("Lukkede handler (pr. år)", "trades_combo", "combo_trades"),
                ("Win-rate", "win_rate_pct", "pct_abs"),
                ("Payoff Ratio (Vinder / Taber)", "payoff_ratio", "x2"),
                ("Profit Factor", "profit_factor", "num2"),
                ("Maks. tabshandler i træk", "max_consec_losses", "int"),
            ]
            if er_da
            else [
                ("Max Positions per Sector", "max_per_sector", "int"),
                ("Total Return", "total_pct", "pct"),
                ("Annualized Return (CAGR)", "cagr_pct", "pct"),
                ("Max Drawdown", "max_dd_pct", "pct_plain"),
                ("Annualized Volatility", "ann_vol_pct", "pct_abs"),
                ("Sharpe Ratio (Rf = 0%)", "sharpe_0", "num2"),
                ("Sharpe Ratio (Rf = 3%)", "sharpe_3", "num2"),
                ("Sortino Ratio (Rf = 0%)", "sortino_0", "num2"),
                ("Calmar Ratio", "calmar", "num2"),
                ("Down-Capture (Down Weeks)", "down_capture_pct", "pct_abs"),
                ("Up-Capture (Up Weeks)", "up_capture_pct", "pct_abs"),
                ("Beta vs. SPY", "beta", "num2"),
                ("Annualized Alpha (Rf = 0%)", "alpha_pct", "pct"),
                ("Longest Underwater Streak (Weeks)", "max_uw_weeks", "int"),
                ("Avg. Equity Exposure", "avg_invested_pct", "pct_abs"),
                ("Closed Trades (Per Year)", "trades_combo", "combo_trades"),
                ("Win-Rate", "win_rate_pct", "pct_abs"),
                ("Payoff Ratio (Avg Win / Loss)", "payoff_ratio", "x2"),
                ("Profit Factor", "profit_factor", "num2"),
                ("Max Consecutive Losing Trades", "max_consec_losses", "int"),
            ]
        ),
        "audit_title": "Komplet handelslog — resultat pr. aktie/ETF (Revisor-tjek)" if er_da else "Complete Trade Audit Log — Per-Asset Results",
        "search_ph": "Søg ticker, selskab eller sektor (f.eks. MPC, HPE, PLTR, VVSM.DE, XLE)..." if er_da else "Search ticker, company, or sector (e.g. MPC, HPE, PLTR, VVSM.DE, XLE)...",
        "flt_all": "Alle" if er_da else "All",
        "flt_win": "Vindere (+)" if er_da else "Winners (+)",
        "flt_loss": "Tabere (-)" if er_da else "Losers (-)",
        "yr_all": "Alle år" if er_da else "All years",
        "csv_btn": "Download komplet handelslog (CSV)" if er_da else "Download Full Audit Log (CSV)",
        "cols": (
            ["Ticker", "Papir", "Sektor", "Købsdato", "Købskurs", "Salgsdato", "Salgskurs", "Uger", "Resultat %", "Investeret", "Provenu", "Resultat", "Salgsårsag"]
            if er_da
            else ["Ticker", "Instrument", "Sector", "Buy Date", "Buy Price", "Sell Date", "Sell Price", "Weeks", "Return %", "Invested", "Proceeds", "PnL", "Exit Reason"]
        ),
        "weather_map": (
            {3: "Klar Himmel (3/3)", 2: "Skiftende Vejr (2/3)", 1: "Stormvejr (1/3)", 0: "Orkanvarsel (0/3)"}
            if er_da
            else {3: "Clear Skies (3/3)", 2: "Shifting Skies (2/3)", 1: "Stormy (1/3)", 0: "Severe Storm (0/3)"}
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
            "Alle handler er simuleret ugentligt på bekræftede fredagsluk med eksekvering mandag Open, 0,10 % handelsfriktion pr. handel (0,20 % tur/retur), 0 % rente på kontant og spor-specifikt sektorloft (maks. 2 pr. sektor ved 5 pladser, maks. 3 ved 8 pladser og maks. 4 ved 10 pladser). "
            "Bemærk: S&P 500-sporene anvender nuværende indeksmedlemmer (naturlig index-addition bias), mens EUR UCITS ETF-sporet (3 pladser · Dual Momentum +3,0 ATR over alle 30 akkumulerende VSO-ETF'er mod MSCI ACWI EUR) har nul indeks-bias. "
            "Historiske simuleringer er ingen garanti for fremtidige afkast (EU-forordning 2017/565, art. 9)."
            if er_da
            else "All trades are simulated weekly on confirmed Friday closes with Monday Open execution, 0.10% friction per leg (0.20% round-trip), 0% cash interest, and per-track sector caps (max 2 per sector for 5 slots, max 3 for 8 slots, and max 4 for 10 slots). "
            "Note: The S&P 500 tracks use current constituents (natural index-addition bias), whereas the EUR UCITS ETF track (3 slots · Dual Momentum +3.0 ATR across all 30 accumulating UCITS ETFs vs. MSCI ACWI EUR) carries zero index-addition bias. "
            "Simulated historical results do not guarantee future performance (EU Regulation 2017/565, Art. 9)."
        ),
    }

    tabs_html = "".join(
        f"""<button type="button" id="wtcReplayTab_{t['key']}" onclick="wtcSelectReplayTrack('{t['key']}')" class="px-4 py-2.5 rounded-2xl text-left transition-all border cursor-pointer">
            <div class="text-xs sm:text-sm font-bold leading-tight">{_esc(t['label'])}</div>
            <div class="text-[11px] opacity-80 mt-0.5">{_esc(t['sub'])}</div>
        </button>"""
        for t in i18n["tracks"]
    )
    jumps_html = "".join(
        f'<button type="button" onclick="wtcReplayJump({idx_w})" class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-amber-100 text-[11px] font-bold text-[#0f241d] transition-colors cursor-pointer">{_esc(lbl)}</button>'
        for lbl, idx_w in i18n["jumps"]
    )
    th_html = "".join(f'<th class="py-2.5 px-2.5 font-bold whitespace-nowrap">{_esc(col)}</th>' for col in i18n["cols"])
    yr_th_html = "".join(f'<th class="py-2 px-3 font-bold whitespace-nowrap">{_esc(col)}</th>' for col in i18n["fs_yr_cols"])

    return f"""
    <!-- INTERACTIVE 2022-2026 REPLAY (4 SCENARIOS) + SHAREABLE FACT SHEET BLOCK + FULL TRADE AUDIT LOG -->
    <section id="audit-replay" class="py-14 bg-[#f1f5f4] border-y border-slate-200">
        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div class="text-center max-w-3xl mx-auto mb-8">
                <span class="text-xs font-bold text-[#d97706] uppercase tracking-wider block mb-2">{_esc(i18n['kicker'])}</span>
                <h2 class="text-3xl sm:text-4xl font-bold text-[#0f241d] mb-3">{_esc(i18n['h2'])}</h2>
                <p class="text-sm sm:text-base text-slate-600 leading-relaxed">{_esc(i18n['sub'])}</p>
            </div>

            <!-- 4-SCENARIO TRACK SWITCHER -->
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 mb-6">
                {tabs_html}
            </div>

            <!-- BLOCK 1: INTERACTIVE REPLAY PLAYER -->
            <div class="bg-white rounded-3xl p-5 sm:p-7 border-2 border-[#0f241d]/15 shadow-lg mb-7">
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
                        <span id="wtcHudBmLbl" class="text-[10px] font-bold uppercase text-slate-500 block">{_esc(i18n['kpi_spy'])}</span>
                        <div id="wtcHudSpy" class="text-lg sm:text-xl font-bold text-slate-800 mt-0.5">—</div>
                        <div id="wtcHudDiff" class="text-[11px] font-semibold text-slate-600">—</div>
                    </div>
                    <div class="bg-[#faf8f5] rounded-2xl p-3.5 border border-slate-200">
                        <span class="text-[10px] font-bold uppercase text-slate-500 block">{_esc(i18n['kpi_weather'])}</span>
                        <div class="flex items-center gap-2 mt-1">
                            <span id="wtcHudWeatherDot" class="w-2.5 h-2.5 rounded-full bg-emerald-600 shrink-0 inline-block"></span>
                            <span id="wtcHudWeather" class="text-sm sm:text-base font-bold text-[#0f241d]">—</span>
                        </div>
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
                                <span class="inline-flex items-center gap-1.5"><span id="wtcChartBmLine" class="w-3 h-0.5 border-t-2 border-dashed border-slate-500 inline-block"></span><span id="wtcChartBmLbl">{_esc(i18n['chart_spy'])}</span></span>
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
                            <div id="wtcActiveList" class="space-y-2 text-xs max-h-[260px] overflow-y-auto pr-1"></div>
                        </div>

                        <div class="bg-[#faf8f5] rounded-2xl p-4 border border-slate-200">
                            <h3 class="font-heading text-base font-bold text-[#0f241d] mb-2.5">{_esc(i18n['closed_title'])}</h3>
                            <div id="wtcRecentClosedList" class="space-y-1.5 text-xs max-h-[190px] overflow-y-auto pr-1"></div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- BLOCK 2 (DIRECTLY BELOW REPLAY): SHAREABLE FACT SHEET & FULL INSTITUTIONAL METRICS -->
            <div id="audit-factsheet" class="bg-white rounded-3xl p-5 sm:p-7 border border-slate-200 shadow-sm mb-7">
                <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-5 border-b border-slate-100">
                    <div>
                        <span class="text-[11px] font-bold text-[#d97706] uppercase tracking-wider block mb-1">{_esc(i18n['fs_kicker'])}</span>
                        <h3 class="font-heading text-xl sm:text-2xl font-bold text-[#0f241d]">{_esc(i18n['fs_title'])}</h3>
                        <p class="text-xs text-slate-500 mt-1">{_esc(i18n['fs_sub'])}</p>
                    </div>
                    <div class="flex flex-wrap items-center gap-2.5 shrink-0">
                        <button type="button" id="wtcCopyTrackBtn" onclick="wtcCopyTrackLink()" class="px-4 py-2.5 rounded-xl bg-[#faf8f5] hover:bg-slate-100 text-[#0f241d] font-bold text-xs border border-slate-300 transition-colors cursor-pointer">
                            {_esc(i18n['fs_copy_btn'])}
                        </button>
                        <button type="button" onclick="wtcOpenFactSheetPrint()" class="px-4 py-2.5 rounded-xl bg-[#0f241d] hover:bg-[#17362c] text-white font-bold text-xs border border-[#d97706] shadow-sm transition-colors cursor-pointer">
                            {_esc(i18n['fs_print_btn'])}
                        </button>
                    </div>
                </div>

                <!-- FOLD-OUT TRIGGER -->
                <div class="pt-4">
                    <button type="button" id="wtcFsToggleBtn" onclick="wtcToggleFactSheet()" class="w-full flex items-center justify-between px-4 py-3 rounded-2xl bg-[#faf8f5] hover:bg-amber-50/60 border border-slate-200 text-left text-xs sm:text-sm font-bold text-[#0f241d] transition-colors cursor-pointer">
                        <span id="wtcFsToggleText">{_esc(i18n['fs_toggle_show'])}</span>
                        <span id="wtcFsToggleSign" class="text-[#d97706] text-lg font-bold ml-4">+</span>
                    </button>

                    <div id="wtcFsBody" class="hidden pt-5 space-y-6">
                        <div class="overflow-x-auto border border-slate-200 rounded-2xl">
                            <table class="w-full text-left border-collapse text-xs">
                                <thead class="bg-[#faf8f5] border-b border-slate-200 text-[#0f241d]">
                                    <tr>
                                        <th class="py-2.5 px-3 font-bold">{_esc(i18n['fs_metric_hdr'])}</th>
                                        <th class="py-2.5 px-3 font-bold text-right">EUR ETF (3 · Dual Mom.)</th>
                                        <th class="py-2.5 px-3 font-bold text-right">S&amp;P 500 (5 · ≤2)</th>
                                        <th class="py-2.5 px-3 font-bold text-right">S&amp;P 500 (8 · ≤3)</th>
                                        <th class="py-2.5 px-3 font-bold text-right">S&amp;P 500 (10 · ≤4)</th>
                                        <th class="py-2.5 px-3 font-bold text-right text-slate-500">SPY</th>
                                    </tr>
                                </thead>
                                <tbody id="wtcFsMetricsTbody"></tbody>
                            </table>
                        </div>

                        <div>
                            <h4 class="font-heading text-base font-bold text-[#0f241d] mb-2.5">
                                {_esc(i18n['fs_yearly_title'])}: <span id="wtcFsSelectedTrackName" class="text-[#d97706]">—</span>
                            </h4>
                            <div class="overflow-x-auto border border-slate-200 rounded-2xl">
                                <table class="w-full text-left border-collapse text-xs">
                                    <thead class="bg-[#faf8f5] border-b border-slate-200 text-[#0f241d]">
                                        <tr id="wtcFsYearlyTheadRow">{yr_th_html}</tr>
                                    </thead>
                                    <tbody id="wtcFsYearlyTbody"></tbody>
                                </table>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- BLOCK 3: FULL SEARCHABLE TRADE AUDIT LOG -->
            <div class="bg-white rounded-3xl p-5 sm:p-7 border border-slate-200 shadow-sm">
                <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-5">
                    <div>
                        <h3 class="font-heading text-xl font-bold text-[#0f241d]">{_esc(i18n['audit_title'])}</h3>
                        <p id="wtcAuditSummary" class="text-xs text-slate-500 mt-1">—</p>
                    </div>
                    <button type="button" onclick="wtcDownloadAuditCsv()" class="inline-flex items-center justify-center px-5 py-3 rounded-xl bg-[#0f241d] hover:bg-[#17362c] text-white font-bold text-xs sm:text-sm border border-[#d97706] shadow-sm transition-all cursor-pointer shrink-0">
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

    <script src="/{REPLAY_DATA_JS}?v=7"></script>
    <script>
    (function () {{
        var I18N = {json.dumps(i18n, ensure_ascii=False)};
        var LANG = '{lang}';
        var TRACK_KEYS = ['sp500_5', 'sp500_8', 'sp500_10', 'eur_etf_3'];
        var TRACK = 'sp500_5';
        var WEEK_IDX = 0;
        var TIMER = null;
        var SPEED = 2;
        var AUDIT_FLT = 'all';
        var PLAY_TRACKED = false;

        function getTrack(keyOpt) {{
            if (!window.WTC_REPLAY_DATA) return null;
            var k = keyOpt || TRACK;
            return window.WTC_REPLAY_DATA[k] || window.WTC_REPLAY_DATA.sp500_5 || window.WTC_REPLAY_DATA.eur_etf_3 || null;
        }}

        function getTrackMeta(keyOpt) {{
            var k = keyOpt || TRACK;
            for (var i = 0; i < I18N.tracks.length; i++) {{
                if (I18N.tracks[i].key === k) return I18N.tracks[i];
            }}
            return I18N.tracks[0];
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

        function fmtPctPlain(val) {{
            return fmtNum(Number(val), 1) + (LANG === 'da' ? ' %' : '%');
        }}

        function fmtMoney(idxVal, cur) {{
            var amt = Math.round(Number(idxVal) * 1000);
            var str = amt.toString().replace(/\\B(?=(\\d{{3}})+(?!\\d))/g, LANG === 'da' ? '.' : ',');
            return (cur === 'EUR' ? '€' : '$') + str;
        }}

        function cleanReason(r) {{
            var s = String(r || '').replace(/[\\u{{1F300}}-\\u{{1FAFF}}\\u2600-\\u27BF]/gu, '').trim();
            if (LANG === 'da') {{
                if (s.indexOf('Gulv brudt') !== -1) return 'Sikkerhedsgrænse brudt';
                return s;
            }}
            if (s.indexOf('Gulv brudt') !== -1) return 'Safety Floor Broken';
            if (s.indexOf('Makro-trimning (0/3)') !== -1) return 'Macro Trim (0/3)';
            if (s.indexOf('Makro-trimning (1/3)') !== -1) return 'Macro Trim (1/3)';
            return s.replace('Makro-trimning', 'Macro Trim');
        }}

        function fmtMetricCell(obj, key, kind) {{
            if (!obj) return '—';
            if (kind === 'combo_trades') {{
                if (obj.closed_trades === undefined) return '—';
                return obj.closed_trades + ' (' + fmtNum(obj.trades_per_year, 1) + (LANG === 'da' ? '/år)' : '/yr)');
            }}
            var v = obj[key];
            if (key === 'max_per_sector' && (v === null || v === undefined)) return (LANG === 'da') ? 'Fri' : 'Free';
            if (v === undefined || v === null) return '—';
            if (kind === 'pct') return fmtPct(v);
            if (kind === 'pct_plain') return fmtPctPlain(v);
            if (kind === 'pct_abs') return fmtNum(v, 1) + (LANG === 'da' ? ' %' : '%');
            if (kind === 'num2') return fmtNum(v, 2);
            if (kind === 'x2') return fmtNum(v, 2) + 'x';
            if (kind === 'int') return String(Math.round(Number(v)));
            return String(v);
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

            var useBm = Boolean(data.params && data.params.bm_mode === 'EUR' && eq[0] && eq[0].bm_index !== undefined);
            function bmVal(pt) {{ return useBm ? Number(pt.bm_index) : Number(pt.spy_index); }}
            var minY = 999999, maxY = -999999;
            for (var i = 0; i < N; i++) {{
                var bv = bmVal(eq[i]);
                if (eq[i].wtc_index < minY) minY = eq[i].wtc_index;
                if (bv < minY) minY = bv;
                if (eq[i].wtc_index > maxY) maxY = eq[i].wtc_index;
                if (bv > maxY) maxY = bv;
            }}
            minY = Math.floor(minY / 10) * 10;
            maxY = Math.ceil(maxY / 10) * 10 + 5;

            function xPos(i) {{ return padL + (i / Math.max(1, N - 1)) * plotW; }}
            function yTop(v) {{ return padT + topH - ((v - minY) / Math.max(1, maxY - minY)) * topH; }}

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

            ctx.strokeStyle = 'rgba(148,163,184,0.22)';
            ctx.lineWidth = 1.2;
            ctx.beginPath();
            for (var i = 0; i < N; i++) {{
                var x = xPos(i), y = yTop(eq[i].wtc_index);
                if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
            }}
            ctx.stroke();

            ctx.save();
            ctx.strokeStyle = useBm ? '#d97706' : '#64748b';
            ctx.lineWidth = useBm ? 2.0 : 1.7;
            ctx.setLineDash([4, 4]);
            ctx.beginPath();
            for (var i = 0; i <= upToIdx; i++) {{
                var x = xPos(i), y = yTop(bmVal(eq[i]));
                if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
            }}
            ctx.stroke();
            ctx.restore();

            ctx.strokeStyle = '#059669';
            ctx.lineWidth = 2.6;
            ctx.beginPath();
            for (var i = 0; i <= upToIdx; i++) {{
                var x = xPos(i), y = yTop(eq[i].wtc_index);
                if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
            }}
            ctx.stroke();

            var cur = eq[upToIdx];
            var cx = xPos(upToIdx), cy = yTop(cur.wtc_index);
            ctx.fillStyle = '#0f241d';
            ctx.beginPath();
            ctx.arc(cx, cy, 4.5, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = '#d97706';
            ctx.lineWidth = 2;
            ctx.stroke();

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
            var cur = (TRACK === 'eur_etf_3') ? 'EUR' : 'USD';
            var useBm = Boolean(data.params && data.params.bm_mode === 'EUR' && row.bm_index !== undefined);
            var bmIdx = useBm ? Number(row.bm_index) : Number(row.spy_index);
            var bmNameShort = useBm ? 'MSCI ACWI (IUSQ.DE)' : 'SPY';
            var bmFullLbl = useBm ? 'IUSQ.DE (MSCI ACWI EUR)' : I18N.kpi_spy;
            var wtcPct = row.wtc_index - 100;
            var bmPct = bmIdx - 100;
            var diffPct = wtcPct - bmPct;

            var bmLblEl = document.getElementById('wtcHudBmLbl');
            if (bmLblEl) bmLblEl.textContent = bmFullLbl;
            var chBmLbl = document.getElementById('wtcChartBmLbl');
            if (chBmLbl) chBmLbl.textContent = useBm ? 'IUSQ.DE (MSCI ACWI EUR)' : I18N.chart_spy;
            var chBmLine = document.getElementById('wtcChartBmLine');
            if (chBmLine) chBmLine.className = 'w-3 h-0.5 border-t-2 border-dashed inline-block ' + (useBm ? 'border-amber-600' : 'border-slate-500');

            document.getElementById('wtcReplaySlider').max = eq.length - 1;
            document.getElementById('wtcReplaySlider').value = WEEK_IDX;
            document.getElementById('wtcHudDate').textContent = row.date;
            document.getElementById('wtcHudWeek').textContent = (LANG === 'da' ? 'Uge ' : 'Week ') + (WEEK_IDX + 1) + ' / ' + eq.length;
            document.getElementById('wtcHudEquity').textContent = fmtMoney(row.wtc_index, cur) + ' (' + fmtPct(wtcPct) + ')';
            document.getElementById('wtcHudEquitySub').textContent = (LANG === 'da' ? 'Indeks ' : 'Index ') + fmtNum(row.wtc_index, 1) + ' (Start: ' + fmtMoney(100, cur) + ')';
            document.getElementById('wtcHudSpy').textContent = fmtMoney(bmIdx, cur) + ' (' + fmtPct(bmPct) + ')';
            document.getElementById('wtcHudDiff').textContent = (LANG === 'da' ? 'Forskel vs. ' + bmNameShort + ': ' : 'vs. ' + bmNameShort + ': ') + fmtPct(diffPct);

            var dotColors = {{ 3: 'bg-emerald-600', 2: 'bg-amber-400', 1: 'bg-orange-500', 0: 'bg-rose-600' }};
            var dotEl = document.getElementById('wtcHudWeatherDot');
            if (dotEl) dotEl.className = 'w-2.5 h-2.5 rounded-full shrink-0 inline-block ' + (dotColors[row.macro_score] || 'bg-slate-400');
            document.getElementById('wtcHudWeather').textContent = I18N.weather_map[row.macro_score] || '';

            var cashPct = Math.max(0, 100 - Number(row.invested_pct || 0));
            document.getElementById('wtcHudExp').textContent = I18N.inv_lbl + ': ' + Math.round(row.invested_pct) + '% · ' + I18N.cash_lbl + ': ' + Math.round(cashPct) + '%';

            drawChart(data, WEEK_IDX);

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
                        '<span class="text-[10px] text-slate-500">' + t['Salgsdato'] + ' · ' + cleanReason(t['Årsag']) + '</span>' +
                        '</div>' +
                        '<span class="font-extrabold shrink-0 ' + retCls + '">' + fmtPct(ret) + '</span>' +
                        '</div>';
                }}).join('');
            }}
        }}

        function renderFactSheetTables() {{
            if (!window.WTC_REPLAY_DATA) return;
            var dEur = getTrack('eur_etf_3');
            var d5 = getTrack('sp500_5');
            var d8 = getTrack('sp500_8');
            var d10 = getTrack('sp500_10');
            var bm = window.WTC_REPLAY_BENCHMARK || {{}};

            var tbody = document.getElementById('wtcFsMetricsTbody');
            if (tbody) {{
                var colOrder = [
                    {{ k: 'eur_etf_3', m: dEur ? dEur.audit_metrics : null }},
                    {{ k: 'sp500_5', m: d5 ? d5.audit_metrics : null }},
                    {{ k: 'sp500_8', m: d8 ? d8.audit_metrics : null }},
                    {{ k: 'sp500_10', m: d10 ? d10.audit_metrics : null }},
                    {{ k: 'spy', m: bm }}
                ];
                tbody.innerHTML = I18N.fs_rows.map(function (r) {{
                    var label = r[0], field = r[1], kind = r[2];
                    var tds = colOrder.map(function (c) {{
                        var hi = (c.k === TRACK) ? 'bg-amber-50/70 font-bold text-[#0f241d]' : (c.k === 'spy' ? 'text-slate-500' : 'text-slate-700');
                        return '<td class="py-2 px-3 text-right whitespace-nowrap ' + hi + '">' + fmtMetricCell(c.m, field, kind) + '</td>';
                    }}).join('');
                    return '<tr class="border-b border-slate-100 hover:bg-slate-50/70"><td class="py-2 px-3 font-semibold text-[#0f241d]">' + label + '</td>' + tds + '</tr>';
                }}).join('');
            }}

            var sel = getTrack();
            var meta = getTrackMeta();
            var nameEl = document.getElementById('wtcFsSelectedTrackName');
            if (nameEl && meta) nameEl.textContent = meta.label;

            var useBmYr = Boolean(sel && sel.params && sel.params.bm_mode === 'EUR');
            var yrHdrRow = document.getElementById('wtcFsYearlyTheadRow');
            if (yrHdrRow) {{
                var ths = yrHdrRow.querySelectorAll('th');
                if (ths && ths.length >= 3) {{
                    ths[2].textContent = useBmYr ? 'IUSQ.DE (MSCI ACWI)' : I18N.fs_yr_cols[2];
                }}
            }}
            var yrBody = document.getElementById('wtcFsYearlyTbody');
            if (yrBody && sel && sel.yearly_returns) {{
                yrBody.innerHTML = sel.yearly_returns.map(function (yr) {{
                    var wtcR = Number(yr['WTC %']);
                    var bmKey = useBmYr && yr['IUSQ.DE (MSCI ACWI EUR) %'] !== undefined ? 'IUSQ.DE (MSCI ACWI EUR) %' : 'SPY %';
                    var spyR = Number(yr[bmKey]);
                    var diffR = (yr['Forskel vs. Lokalt %'] !== undefined && useBmYr) ? Number(yr['Forskel vs. Lokalt %']) : (yr['Forskel %'] !== undefined ? Number(yr['Forskel %']) : (wtcR - spyR));
                    var invR = Number(yr['Snit Investeret %']);
                    var wCls = wtcR >= 0 ? 'text-emerald-700 font-bold' : 'text-rose-700 font-bold';
                    var dCls = diffR >= 0 ? 'text-emerald-700 font-semibold' : 'text-slate-600';
                    return '<tr class="border-b border-slate-100">' +
                        '<td class="py-2 px-3 font-bold text-[#0f241d]">' + yr['År'] + '</td>' +
                        '<td class="py-2 px-3 ' + wCls + '">' + fmtPct(wtcR) + '</td>' +
                        '<td class="py-2 px-3 text-slate-600">' + fmtPct(spyR) + '</td>' +
                        '<td class="py-2 px-3 ' + dCls + '">' + fmtPct(diffR) + '</td>' +
                        '<td class="py-2 px-3 text-slate-600">' + Math.round(invR) + '%</td>' +
                        '</tr>';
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
            if (TRACK_KEYS.indexOf(tKey) === -1) tKey = 'sp500_5';
            TRACK = tKey;
            var activeCls = 'px-4 py-2.5 rounded-2xl text-left transition-all bg-[#0f241d] text-white border-2 border-[#d97706] shadow-md cursor-pointer';
            var idleCls = 'px-4 py-2.5 rounded-2xl text-left transition-all bg-white text-[#0f241d] border border-slate-300 hover:border-[#0f241d] cursor-pointer';
            TRACK_KEYS.forEach(function (k) {{
                var el = document.getElementById('wtcReplayTab_' + k);
                if (el) el.className = (k === tKey) ? activeCls : idleCls;
            }});
            var data = getTrack();
            WEEK_IDX = data ? data.equity_curve.length - 1 : 0;
            renderFrame();
            renderFactSheetTables();
            wtcRenderAuditTable();
        }};

        window.wtcToggleFactSheet = function () {{
            var body = document.getElementById('wtcFsBody');
            var txt = document.getElementById('wtcFsToggleText');
            var sign = document.getElementById('wtcFsToggleSign');
            if (!body) return;
            var isHidden = body.classList.contains('hidden');
            body.classList.toggle('hidden', !isHidden);
            if (txt) txt.textContent = isHidden ? I18N.fs_toggle_hide : I18N.fs_toggle_show;
            if (sign) sign.textContent = isHidden ? '−' : '+';
        }};

        window.wtcCopyTrackLink = function () {{
            var base = window.location.origin + window.location.pathname;
            var url = base + '?track=' + encodeURIComponent(TRACK) + '#audit-replay';
            var btn = document.getElementById('wtcCopyTrackBtn');
            if (navigator.clipboard && navigator.clipboard.writeText) {{
                navigator.clipboard.writeText(url).then(function () {{
                    if (btn) {{
                        btn.textContent = I18N.fs_copied;
                        setTimeout(function () {{ btn.textContent = I18N.fs_copy_btn; }}, 2200);
                    }}
                }});
            }} else {{
                window.prompt(I18N.fs_copy_btn, url);
            }}
        }};

        window.wtcOpenFactSheetPrint = function () {{
            var sel = getTrack();
            var meta = getTrackMeta();
            if (!sel || !window.WTC_REPLAY_DATA) return;
            if (window.dataLayer) {{
                window.dataLayer.push({{
                    event: 'factsheet_print_click',
                    track_id: TRACK,
                    cta_location: 'screener_factsheet_' + LANG,
                    traffic_source: (window.WTC && window.WTC.getActiveRef) ? window.WTC.getActiveRef() : 'direct'
                }});
            }}
            renderFactSheetTables();
            var mRows = document.getElementById('wtcFsMetricsTbody').innerHTML;
            var yRows = document.getElementById('wtcFsYearlyTbody').innerHTML;
            var win = window.open('', '_blank', 'width=960,height=780');
            if (!win) return;
            var docTitle = 'Wealth Trend Compass — ' + (LANG === 'da' ? 'Resultat-ark 2022–2026' : 'Performance Fact Sheet 2022–2026');
            var yrHeaders = I18N.fs_yr_cols.map(function (c) {{ return '<th>' + c + '</th>'; }}).join('');
            win.document.write(
                '<!DOCTYPE html><html lang="' + LANG + '"><head><meta charset="UTF-8"><title>' + docTitle + '</title>' +
                '<style>' +
                '@page{{size:A4 portrait;margin:0;}}' +
                '*{{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact;}}' +
                'body{{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;color:#1e293b;margin:24px auto;max-width:820px;font-size:10.5px;line-height:1.3;}}' +
                '.hdr{{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:2.5px solid #d97706;padding-bottom:8px;margin-bottom:10px;}}' +
                '.brand{{font-size:18px;font-weight:800;color:#0f241d;letter-spacing:-0.2px;}} .sub{{font-size:10px;color:#64748b;margin-top:2px;}}' +
                'h2{{font-size:12px;color:#0f241d;margin:10px 0 4px 0;font-weight:700;}} table{{width:100%;border-collapse:collapse;margin-bottom:8px;font-size:10px;}}' +
                'th,td{{border-bottom:1px solid #e2e8f0;padding:3.5px 6px;text-align:right;white-space:nowrap;}} th:first-child,td:first-child{{text-align:left;white-space:normal;}}' +
                'th{{background:#faf8f5;color:#0f241d;font-weight:700;}} .note{{font-size:8.8px;line-height:1.35;color:#64748b;margin-top:8px;border-top:1px solid #e2e8f0;padding-top:6px;}}' +
                '.no-print{{margin-bottom:12px;}} @media print{{.no-print{{display:none;}} body{{margin:0;max-width:none;padding:11mm 13mm;}}}}' +
                '</style></head><body>' +
                '<div class="no-print"><button onclick="window.print()" style="background:#0f241d;color:#fff;border:1px solid #d97706;padding:8px 16px;border-radius:8px;font-weight:700;cursor:pointer;">' + I18N.fs_print_btn + '</button></div>' +
                '<div class="hdr"><div><div class="brand">Wealth Trend Compass</div><div class="sub">' + I18N.fs_title + '</div></div><div class="sub">wealthtrendcompass.com · 2022–2026</div></div>' +
                '<h2>' + I18N.fs_kicker + '</h2>' +
                '<table><thead><tr><th>' + I18N.fs_metric_hdr + '</th><th>EUR ETF (3 · Dual Mom.)</th><th>S&amp;P 500 (5 · ≤2)</th><th>S&amp;P 500 (8 · ≤3)</th><th>S&amp;P 500 (10 · ≤4)</th><th>SPY</th></tr></thead><tbody>' + mRows + '</tbody></table>' +
                '<h2>' + I18N.fs_yearly_title + ': ' + meta.label + '</h2>' +
                '<table><thead><tr>' + yrHeaders + '</tr></thead><tbody>' + yRows + '</tbody></table>' +
                '<div class="note">' + I18N.audit_note + '</div>' +
                '</body></html>'
            );
            win.document.close();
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
                var invStr = (t['Investeret'] !== undefined) ? fmtNum(t['Investeret'], 2) : '—';
                var procStr = (t['Provenu'] !== undefined) ? fmtNum(t['Provenu'], 2) : '—';
                var pnlVal = (t['Resultat'] !== undefined) ? Number(t['Resultat']) : null;
                var pnlStr = (pnlVal !== null) ? ((pnlVal >= 0 ? '+' : '') + fmtNum(pnlVal, 2)) : '—';
                var pnlCls = (pnlVal !== null && pnlVal < 0) ? 'text-rose-700 font-semibold' : 'text-emerald-700 font-semibold';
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
                    '<td class="py-2.5 px-2.5 text-slate-700 whitespace-nowrap text-right">' + invStr + '</td>' +
                    '<td class="py-2.5 px-2.5 text-slate-700 whitespace-nowrap text-right">' + procStr + '</td>' +
                    '<td class="py-2.5 px-2.5 whitespace-nowrap text-right ' + pnlCls + '">' + pnlStr + '</td>' +
                    '<td class="py-2.5 px-2.5 text-slate-600 whitespace-nowrap">' + cleanReason(t['Årsag']) + '</td>' +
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
            var sep = (LANG === 'da') ? ';' : ',';
            function csvNum(val, dec) {{
                if (val === undefined || val === null || val === '') return '';
                var s = Number(val).toFixed(dec);
                return (LANG === 'da') ? s.replace('.', ',') : s;
            }}
            var tradesList = data.trades || [];
            var cur = (TRACK === 'eur_etf_3') ? 'EUR' : 'USD';
            var cols = I18N.cols.map(function (c) {{
                if (c === 'Investeret' || c === 'Provenu' || c === 'Resultat' || c === 'Invested' || c === 'Proceeds' || c === 'PnL') {{
                    return c + ' (' + cur + ')';
                }}
                return c;
            }});
            var lines = [cols.join(sep)];
            tradesList.forEach(function (t) {{
                var row = [
                    t.Ticker,
                    '"' + String(t.Navn || '').replace(/"/g, '""') + '"',
                    t.Sektor,
                    t['Købsdato'],
                    csvNum(t['Købskurs'], 2),
                    t['Salgsdato'],
                    csvNum(t['Salgskurs'], 2),
                    t.Uger,
                    csvNum(t['Afkast %'], 2),
                    csvNum(t['Investeret'], 2),
                    csvNum(t['Provenu'], 2),
                    csvNum(t['Resultat'], 2),
                    '"' + cleanReason(t['Årsag']).replace(/"/g, '""') + '"'
                ];
                lines.push(row.join(sep));
            }});
            var blob = new Blob(['\\uFEFF' + lines.join('\\r\\n')], {{ type: 'text/csv;charset=utf-8;' }});
            var a = document.createElement('a');
            a.href = URL.createObjectURL(blob);
            a.download = 'wtc_audit_' + TRACK + '_2022_2026' + (LANG === 'da' ? '_dk' : '_en') + '.csv';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
        }};

        window.addEventListener('resize', function () {{
            var data = getTrack();
            if (data) drawChart(data, WEEK_IDX);
        }});

        document.addEventListener('DOMContentLoaded', function () {{
            var initialTrack = 'sp500_5';
            try {{
                var params = new URLSearchParams(window.location.search);
                var qTrack = params.get('track');
                if (qTrack === 'eur_etf_5') qTrack = 'eur_etf_3';
                if (qTrack && TRACK_KEYS.indexOf(qTrack) !== -1) initialTrack = qTrack;
            }} catch (e) {{}}
            window.wtcSelectReplayTrack(initialTrack);
        }});
    }})();
    </script>
"""


def _load_live_homepage_snapshot() -> dict:
    """
    Loads latest Friday Market Weather & Top 5 Trend Screener stats from weekly_insights_archive.json
    and weekly_screener.json (never exposes raw macro sensor tickers, ratios, or unmasked screener tickers).
    """
    snap = {
        "as_of_date": "2026-12-25",
        "score": 3,
        "kredit_ok": True,
        "bredde_ok": True,
        "vix_ok": True,
        "vix_storm": False,
        "over_nu": 9,
        "total_sek": 14,
        "passed_count": 92,
        "scanned_count": 535,
        "locked": False,
        "recent_weeks": [
            {"date": "2026-12-25", "score": 3},
            {"date": "2026-12-18", "score": 1},
            {"date": "2026-12-11", "score": 0},
        ],
        "top5_masked": [
            {"rank": 1, "universe": "USA (S&P 500)", "currency": "USD", "sector": "XLRE", "ret_4w": 10.5, "ret_12w": 25.9, "dist_floor_pct": 20.7},
            {"rank": 2, "universe": "USA (S&P 500)", "currency": "USD", "sector": "XLRE", "ret_4w": 10.5, "ret_12w": 40.0, "dist_floor_pct": 23.1},
            {"rank": 3, "universe": "USA (S&P 500)", "currency": "USD", "sector": "XLU", "ret_4w": 11.8, "ret_12w": 12.5, "dist_floor_pct": 21.7},
            {"rank": 4, "universe": "USA (S&P 500)", "currency": "USD", "sector": "XLY", "ret_4w": 15.1, "ret_12w": 26.5, "dist_floor_pct": 33.1},
            {"rank": 5, "universe": "USA (S&P 500)", "currency": "USD", "sector": "XLE", "ret_4w": 12.8, "ret_12w": 12.8, "dist_floor_pct": 20.2},
        ],
        "sectors_up": ["XLF", "XLV", "XLY", "XLP", "XLE", "XLU", "XLRE", "XLC"],
        "sectors_down": ["XLK", "XLI", "XLB"],
    }

    for cand_path in ("weekly_insights_archive.json", os.path.join("..", "weekly_insights_archive.json")):
        if os.path.exists(cand_path):
            try:
                with open(cand_path, "r", encoding="utf-8") as f:
                    wia = json.load(f)
                if isinstance(wia, list) and wia:
                    snap["as_of_date"] = str(wia[0].get("date", snap["as_of_date"]))
                    snap["score"] = int(wia[0].get("score", snap["score"]))
                    snap["recent_weeks"] = [
                        {"date": str(x.get("date", "")), "score": int(x.get("score", 0))}
                        for x in wia[:3]
                    ]
                    break
            except Exception:
                pass

    for cand_path in ("weekly_screener.json", os.path.join("..", "weekly_screener.json")):
        if os.path.exists(cand_path):
            try:
                with open(cand_path, "r", encoding="utf-8") as f:
                    ws = json.load(f)
                if isinstance(ws, dict):
                    snap["as_of_date"] = str(ws.get("as_of_date", snap["as_of_date"]))
                    snap["passed_count"] = int(ws.get("passed_count", snap["passed_count"]))
                    snap["scanned_count"] = int(ws.get("scanned_count", snap["scanned_count"]))
                    m = ws.get("macro") or {}
                    if "score" in m:
                        snap["score"] = int(m["score"])
                    snap["kredit_ok"] = bool(m.get("kredit_ok", True))
                    snap["vix_ok"] = bool(m.get("vix_ok", True))
                    snap["vix_storm"] = bool(m.get("vix_storm", False))
                    snap["over_nu"] = int(m.get("over_nu", snap["over_nu"]))
                    snap["total_sek"] = int(m.get("total_sek", snap["total_sek"]))
                    snap["bredde_ok"] = bool(float(m.get("bredde_pct", 60.0)) >= 55.0)
                    snap["locked"] = bool(m.get("locked", False))

                    sec_map = m.get("sectors") or {}
                    if sec_map:
                        gics = ["XLK", "XLF", "XLV", "XLI", "XLY", "XLP", "XLE", "XLU", "XLB", "XLRE", "XLC"]
                        snap["sectors_up"] = [s for s in gics if (sec_map.get(s) or {}).get("in_uptrend")]
                        snap["sectors_down"] = [s for s in gics if s in sec_map and not (sec_map.get(s) or {}).get("in_uptrend")]

                    cands = [x for x in (ws.get("candidates") or []) if x.get("sector_up") and not x.get("founder_beta") and x.get("universe") != "Norden"]
                    top5 = []
                    sec_cnt = {}
                    for x in cands:
                        sec = str(x.get("sector", ""))
                        if sec_cnt.get(sec, 0) >= 2:
                            continue
                        sec_cnt[sec] = sec_cnt.get(sec, 0) + 1
                        top5.append({
                            "rank": len(top5) + 1,
                            "universe": str(x.get("universe", "USA (S&P 500)")),
                            "currency": str(x.get("currency", "USD")),
                            "sector": sec,
                            "ret_4w": float(x.get("ret_4w", 0.0)),
                            "ret_12w": float(x.get("ret_12w", 0.0)),
                            "dist_floor_pct": float(x.get("dist_floor_pct", 0.0)),
                        })
                        if len(top5) == 5:
                            break
                    if top5:
                        snap["top5_masked"] = top5
                    break
            except Exception:
                pass

    return snap


def build_home_page(c: dict, public_brief_html: str) -> str:
    h = c["home"]
    lang = c["lang"]
    er_da = (lang == "da")
    snap = _load_live_homepage_snapshot()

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

    # Plain-language Market Weather copy
    score = snap["score"]
    if score == 3:
        w_cls = "bg-emerald-50 border-emerald-300 text-emerald-950"
        w_dot = "bg-emerald-500"
        w_title = "KLAR HIMMEL — 3 af 3 sikkerhedstjek grønne" if er_da else "CLEAR SKIES — 3 of 3 safety checks green"
        w_posture = "Modelreference: 100 % aktier / normal vækst" if er_da else "Model reference: 100% equities / normal growth"
        w_pen = "Høj risiko / 100 % globale aktier" if er_da else "High Growth / 100% Global Stocks"
        w_pool = "Vækst / Højeste risikoprofil" if er_da else "Aggressive / Growth Risk Tier"
        w_etf = "100 % brede globale aktie-ETF'er" if er_da else "100% Broad Global Stock ETFs"
    elif score == 2:
        w_cls = "bg-amber-50 border-amber-300 text-amber-950"
        w_dot = "bg-amber-500"
        w_title = "SKIFTENDE VEJR — 2 af 3 sikkerhedstjek grønne" if er_da else "SHIFTING SKIES — 2 of 3 safety checks green"
        w_posture = "Modelreference: 70 % aktier / 30 % kontant buffer" if er_da else "Model reference: 70% equities / 30% defensive buffer"
        w_pen = "Mellem risiko / Balanceret profil" if er_da else "Balanced / Moderate Risk Profile"
        w_pool = "Moderat / Balanceret pulje (70/30)" if er_da else "Moderate / Balanced Tier (70/30)"
        w_etf = "70 % kerne-ETF'er + 30 % kontant buffer" if er_da else "70% Core Stock ETFs + 30% Cash Buffer"
    elif score == 1:
        w_cls = "bg-orange-50 border-orange-300 text-orange-950"
        w_dot = "bg-orange-500"
        w_title = "STORMVEJR — Kun 1 af 3 sikkerhedstjek grønne" if er_da else "STORMY WEATHER — 1 of 3 safety checks green"
        w_posture = "Modelreference: 30 % stærke aktier / 70 % kontant læ" if er_da else "Model reference: 30% defensive equities / 70% cash"
        w_pen = "Lav risiko / Kapitalbevarende profil" if er_da else "Low Risk / Capital Preservation"
        w_pool = "Forsigtig / Defensiv pulje" if er_da else "Conservative / Defensive Tier"
        w_etf = "70 % kontant læ + 30 % stærke aktier/ETF'er" if er_da else "70% Cash Safe Harbor + 30% Defensive"
    else:
        w_cls = "bg-rose-50 border-rose-300 text-rose-950"
        w_dot = "bg-rose-600"
        w_title = "ORKANVARSEL — Fuld sikker havn (0 af 3 grønne)" if er_da else "SEVERE STORM — Full Safe Harbor (0 of 3 green)"
        w_posture = "Modelreference: 100 % kontant / sikker havn" if er_da else "Model reference: 100% cash / safe harbor"
        w_pen = "100 % kontant / kort pengemarkedspulje" if er_da else "100% Money Market / Cash Preservation"
        w_pool = "Meget forsigtig / Kontant bevaring" if er_da else "Ultra-Conservative / Cash Preservation"
        w_etf = "100 % kontant i egen valuta (0 % aktierisiko)" if er_da else "100% Home Currency Cash (0% Stock Risk)"

    k_ok = snap["kredit_ok"]
    b_ok = snap["bredde_ok"]
    v_ok = snap["vix_ok"] and not snap["vix_storm"]

    chk1_lbl = ("Stabilt" if k_ok else "Advarsel") if er_da else ("Healthy" if k_ok else "Caution")
    chk2_lbl = ("Bred & sund" if b_ok else "Smal / svag") if er_da else ("Broad & healthy" if b_ok else "Narrow / weak")
    chk3_lbl = ("Rolig" if v_ok else ("Alarm" if snap["vix_storm"] else "Hold øje")) if er_da else ("Calm" if v_ok else ("Alert" if snap["vix_storm"] else "Watch"))

    chk1_cls = "bg-emerald-100 text-emerald-900" if k_ok else "bg-amber-100 text-amber-900"
    chk2_cls = "bg-emerald-100 text-emerald-900" if b_ok else "bg-amber-100 text-amber-900"
    chk3_cls = "bg-emerald-100 text-emerald-900" if v_ok else ("bg-rose-100 text-rose-900" if snap["vix_storm"] else "bg-amber-100 text-amber-900")

    w_summary_line = (
        f"Kreditmarkedet {chk1_lbl.lower()} · Markedsbredde {chk2_lbl.lower()} · Krak-forsikring {chk3_lbl.lower()}"
        if er_da
        else f"Corporate debt {chk1_lbl.lower()} · Market breadth {chk2_lbl.lower()} · Crash insurance {chk3_lbl.lower()}"
    )

    def _fmt_pct_ui(v: float) -> str:
        s_v = f"{v:+.1f}"
        return (s_v.replace(".", ",") + " %") if er_da else (s_v + "%")

    # Masked Top 5 Trend Screener rows (real performance numbers, masked ticker/name in DOM)
    mask_tickers = ["████", "███", "█████████", "████", "████"]
    mask_names = ["██████████████", "████████████", "██████████", "███████", "███████████████"]
    scr_rows_html = []
    for idx_c, item in enumerate(snap["top5_masked"]):
        mt = mask_tickers[idx_c % len(mask_tickers)]
        mn = mask_names[idx_c % len(mask_names)]
        buf_s = f"+{item['dist_floor_pct']:.1f}".replace(".", ",") + " %" if er_da else f"+{item['dist_floor_pct']:.1f}%"
        scr_rows_html.append(f"""
            <tr class="border-b border-slate-100">
                <td class="py-2.5 px-2.5 font-extrabold text-slate-400">#{item['rank']}</td>
                <td class="py-2.5 px-2.5"><span class="inline-block px-2 py-0.5 rounded bg-slate-200 text-slate-500 font-mono text-xs select-none" style="filter:blur(4px);">{mt}</span></td>
                <td class="py-2.5 px-2.5"><span class="inline-block text-slate-500 text-xs select-none" style="filter:blur(4px);">{mn}</span></td>
                <td class="py-2.5 px-2.5 text-xs text-slate-600 whitespace-nowrap">{_esc(item['universe'])}</td>
                <td class="py-2.5 px-2.5 text-xs font-semibold text-slate-700">{_esc(item['currency'])}</td>
                <td class="py-2.5 px-2.5 text-xs font-semibold text-emerald-800 whitespace-nowrap"><span class="inline-block w-2 h-2 rounded-full bg-emerald-500 mr-1"></span>{_esc(item['sector'])}</td>
                <td class="py-2.5 px-2.5 text-xs font-semibold text-slate-700 text-right whitespace-nowrap">{buf_s}</td>
                <td class="py-2.5 px-2.5 text-xs font-bold text-emerald-700 text-right whitespace-nowrap">{_fmt_pct_ui(item['ret_4w'])}</td>
                <td class="py-2.5 px-2.5 text-xs font-bold text-emerald-800 text-right whitespace-nowrap">{_fmt_pct_ui(item['ret_12w'])}</td>
            </tr>""")
    scr_table_rows = "".join(scr_rows_html)

    recent_cards = []
    for idx_w, rw in enumerate(snap["recent_weeks"][:3]):
        sc = int(rw.get("score", 0))
        lbl_t = (
            ("Seneste fredag" if idx_w == 0 else (f"For {idx_w} uge siden" if idx_w == 1 else f"For {idx_w} uger siden"))
            if er_da
            else ("Latest Friday" if idx_w == 0 else (f"{idx_w} week ago" if idx_w == 1 else f"{idx_w} weeks ago"))
        )
        if sc == 3:
            b_txt, b_c = ("Klar Himmel (3/3)" if er_da else "Clear Skies (3/3)"), "bg-emerald-100 text-emerald-900"
        elif sc == 2:
            b_txt, b_c = ("Skiftende Vejr (2/3)" if er_da else "Shifting Skies (2/3)"), "bg-amber-100 text-amber-900"
        elif sc == 1:
            b_txt, b_c = ("Stormvejr (1/3)" if er_da else "Stormy (1/3)"), "bg-orange-100 text-orange-900"
        else:
            b_txt, b_c = ("Orkanvarsel (0/3)" if er_da else "Severe Storm (0/3)"), "bg-rose-100 text-rose-900"
        recent_cards.append(f"""
            <div class="bg-[#faf8f5] rounded-2xl p-3.5 border border-slate-200 flex items-center justify-between gap-2">
                <div>
                    <div class="text-[11px] font-bold text-slate-500 uppercase">{_esc(lbl_t)}</div>
                    <div class="text-xs font-semibold text-[#0f241d] mt-0.5">{_esc(rw.get('date', ''))}</div>
                </div>
                <span class="px-2.5 py-1 rounded-full text-[11px] font-bold {b_c} whitespace-nowrap">{_esc(b_txt)}</span>
            </div>""")

    if er_da:
        tab5_nav_lbl = "Dansk Skatte-Kompas"
        tab5_badge = "6.181 ISIN"
        tab5_html = """
            <div class="space-y-4">
                <div>
                    <span class="inline-block text-[11px] font-extrabold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-900 border border-amber-200 mb-1">Dansk Skatte-Kompas 2026</span>
                    <h2 class="font-heading text-xl sm:text-2xl font-bold text-[#0f241d]">SKATs Positivliste 2026, VSO &amp; Holding ApS</h2>
                    <p class="text-xs sm:text-sm text-slate-600 mt-1">Filtrér 36 kuraterede kerne-ETF'er efter kontotype, eller slå op i alle 6.181 ISIN-koder (inkl. de 777 fonde, der faldt ud af Positivlisten i 2026).</p>
                </div>
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
                    <div class="bg-[#faf8f5] rounded-2xl p-4 border border-slate-200">
                        <div class="text-xs font-bold text-[#0f241d]">1. VSO &amp; Holding ApS</div>
                        <p class="text-xs text-slate-600 mt-1">Kun 100 % akkumulerende UCITS ETF'er + lovlig EUR-kontanthavn uden privat hævning.</p>
                    </div>
                    <div class="bg-[#faf8f5] rounded-2xl p-4 border border-slate-200">
                        <div class="text-xs font-bold text-[#0f241d]">2. ASK &amp; Positivlisten</div>
                        <p class="text-xs text-slate-600 mt-1">Direkte advarsel hvis din fond er blandt de 777 udgåede fonde i 2026.</p>
                    </div>
                    <div class="bg-[#faf8f5] rounded-2xl p-4 border border-slate-200">
                        <div class="text-xs font-bold text-[#0f241d]">3. Frie Midler &amp; Frikort</div>
                        <p class="text-xs text-slate-600 mt-1">Akkumulerende ETF'er uden for Positivlisten til modregning i personfradrag (54.100 kr.).</p>
                    </div>
                </div>
                <div class="relative border border-slate-200 rounded-2xl overflow-hidden bg-white">
                    <table class="w-full text-left border-collapse text-xs">
                        <thead class="bg-[#faf8f5] border-b border-slate-200 text-[#0f241d]">
                            <tr>
                                <th class="py-2.5 px-3 font-bold">Ticker</th>
                                <th class="py-2.5 px-3 font-bold">UCITS ETF</th>
                                <th class="py-2.5 px-3 font-bold">ÅOP</th>
                                <th class="py-2.5 px-3 font-bold">Dansk Skat 2026</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr class="border-b border-slate-100">
                                <td class="py-2.5 px-3 font-bold text-[#0f241d]">SXR8.DE</td>
                                <td class="py-2.5 px-3 text-slate-700">iShares Core S&amp;P 500 UCITS ETF (Acc)</td>
                                <td class="py-2.5 px-3 text-slate-600">0,07 %</td>
                                <td class="py-2.5 px-3"><span class="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-900 font-semibold text-[11px]">Godkendt ASK · VSO &amp; Holding</span></td>
                            </tr>
                            <tr class="border-b border-slate-100">
                                <td class="py-2.5 px-3 font-bold text-[#0f241d]">EUNL.DE</td>
                                <td class="py-2.5 px-3 text-slate-700">iShares Core MSCI World UCITS ETF (Acc)</td>
                                <td class="py-2.5 px-3 text-slate-600">0,20 %</td>
                                <td class="py-2.5 px-3"><span class="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-900 font-semibold text-[11px]">Godkendt ASK · VSO &amp; Holding</span></td>
                            </tr>
                            <tr class="border-b border-slate-100">
                                <td class="py-2.5 px-3"><span class="text-slate-400 font-mono select-none" style="filter:blur(4px);">IE00██████</span></td>
                                <td class="py-2.5 px-3"><span class="text-slate-400 select-none" style="filter:blur(4px);">██████████████████████ UCITS ETF</span></td>
                                <td class="py-2.5 px-3 text-slate-500">0,15 %</td>
                                <td class="py-2.5 px-3"><span class="px-2 py-0.5 rounded-full bg-rose-100 text-rose-900 font-semibold text-[11px]">Udgået i 2026 (Ej ASK)</span></td>
                            </tr>
                            <tr>
                                <td class="py-2.5 px-3"><span class="text-slate-400 font-mono select-none" style="filter:blur(4px);">LU02██████</span></td>
                                <td class="py-2.5 px-3"><span class="text-slate-400 select-none" style="filter:blur(4px);">████████████████████ Acc</span></td>
                                <td class="py-2.5 px-3 text-slate-500">0,12 %</td>
                                <td class="py-2.5 px-3"><span class="px-2 py-0.5 rounded-full bg-rose-100 text-rose-900 font-semibold text-[11px]">Udgået i 2026 (Ej ASK)</span></td>
                            </tr>
                        </tbody>
                    </table>
                    <div class="p-4 bg-[#faf8f5] border-t border-slate-200 flex flex-wrap items-center justify-between gap-3">
                        <span class="text-xs font-semibold text-slate-700">Søg i alle 6.181 ISIN-koder og 777 udgåede fonde i 2026 gratis i 30 dage.</span>
                        <button type="button" onclick="focusWtcTrialForm('tax_teaser_da')" class="px-4 py-2 rounded-xl bg-[#d97706] hover:bg-[#b45309] text-white font-bold text-xs cursor-pointer">Lås hele Skatte-Kompasset op &rarr;</button>
                    </div>
                </div>
            </div>"""
    else:
        tab5_nav_lbl = "Sector Compass"
        tab5_badge = "11 Sectors"
        up_pills = "".join(f'<span class="px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-900 text-xs font-bold">{_esc(s)}</span>' for s in snap["sectors_up"])
        dn_pills = "".join(f'<span class="px-2.5 py-1 rounded-full bg-rose-100 text-rose-900 text-xs font-bold">{_esc(s)}</span>' for s in snap["sectors_down"])
        tab5_html = f"""
            <div class="space-y-4">
                <div>
                    <span class="inline-block text-[11px] font-extrabold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-900 border border-emerald-200 mb-1">Global Sector Compass • {_esc(snap['as_of_date'])}</span>
                    <h2 class="font-heading text-xl sm:text-2xl font-bold text-[#0f241d]">Weekly Sector Rotation (US &amp; European UCITS)</h2>
                    <p class="text-xs sm:text-sm text-slate-600 mt-1">See which of the 11 major market sectors are in a confirmed weekly uptrend vs. cooling off—complete with matching European UCITS tickers and Weekly Safety Floors.</p>
                </div>
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div class="bg-[#faf8f5] rounded-2xl p-4 border border-emerald-200">
                        <div class="text-xs font-bold text-emerald-900 uppercase mb-2.5">Sectors in Weekly Uptrend ({len(snap['sectors_up'])})</div>
                        <div class="flex flex-wrap gap-1.5">{up_pills}</div>
                    </div>
                    <div class="bg-[#faf8f5] rounded-2xl p-4 border border-rose-200">
                        <div class="text-xs font-bold text-rose-900 uppercase mb-2.5">Sectors Below Core Trend ({len(snap['sectors_down'])})</div>
                        <div class="flex flex-wrap gap-1.5">{dn_pills}</div>
                    </div>
                </div>
                <div class="p-4 bg-[#faf8f5] rounded-2xl border border-slate-200 flex flex-wrap items-center justify-between gap-3">
                    <span class="text-xs font-semibold text-slate-700">Inspect exact Weekly Safety Floors, 4W/12W momentum, and UCITS alternatives inside the Cockpit.</span>
                    <button type="button" onclick="focusWtcTrialForm('sector_teaser_en')" class="px-4 py-2 rounded-xl bg-[#d97706] hover:bg-[#b45309] text-white font-bold text-xs cursor-pointer">Unlock Full Sector Compass &rarr;</button>
                </div>
            </div>"""

    cfo_callout = ""
    if h.get("cfo_memo_show"):
        cfo_callout = f"""
    <section id="cfo-eftersyn-callout" class="py-5 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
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

    ui = {
        "nav_overview": "Overblik & Afkast" if er_da else "Overview & Returns",
        "nav_weather": "Markedsvejr" if er_da else "Market Weather",
        "nav_screener": "Trend Screener",
        "nav_xray": "Aktieanalyse" if er_da else "Stock Analysis",
        "nav_tax": tab5_nav_lbl,
        "nav_watch": "Portefølje-Vagt" if er_da else "Watchlist",
        "hero_kicker": "LIVE REPLAY • 2022–2026",
        "hero_h1": (
            "Find ugens stærkeste trends — med automatisk sikkerhedsgrænse og krak-bremse."
            if er_da
            else "Spot weekly market leaders — with built-in safety floors and crash protection."
        ),
        "hero_sub": (
            "Se hvordan Trend Screeneren (5 pladser · maks. 2 pr. sektor) klarer sig mod S&P 500, og hvordan 19-års makromodellen slår en klassisk 60/40-portefølje med langt lavere fald."
            if er_da
            else "Watch the Weekly Trend Screener (5 slots · max 2/sector) vs. S&P 500, or switch to the 19-year global defense model vs. a classic 60/40 portfolio."
        ),
        "trk_sp500": "US 5 pladser (≤2/sek.) vs. S&P 500" if er_da else "US 5 Slots (≤2/sec) vs. S&P 500",
        "trk_19y": "19 års Makro-model vs. 60/40" if er_da else "19-Year Macro Model vs. 60/40",
        "trk_eur": "EUR UCITS ETF (3 pladser)" if er_da else "EUR UCITS ETF (3 Slots)",
        "btn_pause": "Pause",
        "btn_play": "Afspil" if er_da else "Play",
        "audit_link": "Fuld 2022–2026 handelslog i cockpittet →" if er_da else "Full 2022–2026 trade log inside Cockpit →",
        "right_h": "Prøv hele cockpittet gratis i 30 dage" if er_da else "Try the full cockpit free for 30 days",
        "right_sub": (
            "Indtast din e-mail og få øjeblikkelig adgang til både WTC Core og Pro — uden kreditkort."
            if er_da
            else "Enter your email for instant access to both WTC Core and Pro — no credit card required."
        ),
        "right_b1": (
            "Ugens stærkeste aktier & ETF'er hver fredag kl. 23:00"
            if er_da
            else "Weekly top stocks & UCITS ETFs every Friday 23:00 CET"
        ),
        "right_b2": (
            "Automatisk sikkerhedsgrænse på dine egne papirer"
            if er_da
            else "Trailing Weekly Safety Floor on your own holdings"
        ),
        "right_b3": (
            "3 makrosensorer der bremser nye køb i stormvejr"
            if er_da
            else "3 macro checks that pause new buys in market storms"
        ),
        "right_ph": "navn@eksempel.dk" if er_da else "name@company.com",
        "right_btn": "Start 30 dages gratis prøve →" if er_da else "Start 30-day free trial →",
        "right_trust": (
            "Intet kreditkort · Ingen automatisk binding · Pengene bliver altid i egen bank"
            if er_da
            else "No credit card · Zero auto-billing · Funds always stay in your own bank"
        ),
        "right_signin": "Har du allerede en konto? Log ind →" if er_da else "Already have an account? Sign in →",
        "founder_t": "Henrik Stæhr-Olsen",
        "founder_r": "Stifter · Tidl. CFO i Giga A/S" if er_da else "Founder · Former CFO, Giga A/S",
        "founder_q": (
            "\"Bygget til min egen opsparing efter salget til Intel — for at have en kold, objektiv bremsepedal i stormvejr.\""
            if er_da
            else "\"Built for my own capital after the Intel acquisition — to have a calm, objective exit plan in market storms.\""
        ),
        "weather_btn": "Se alle 3 tjek →" if er_da else "View all 3 checks →",
        "scr_title": f"Fredagens Trend Screener ({snap['as_of_date']})" if er_da else f"Friday Trend Screener ({snap['as_of_date']})",
        "scr_sub": (
            f"{snap['passed_count']} af {snap['scanned_count']} likvide papirer bestod ugens 4 hårde krav. Herunder ses Top 5 (maks. 2 pr. sektor) — tickers og navne låses op med din 30-dages gratis prøve."
            if er_da
            else f"{snap['passed_count']} of {snap['scanned_count']} liquid instruments passed all 4 weekly checks. Below are the Top 5 (max 2 per sector) — tickers and names unlock inside your 30-day free trial."
        ),
        "scr_unlock_btn": "Lås ugens Top 5 op gratis i 30 dage →" if er_da else "Unlock this week's Top 5 free for 30 days →",
        "wl_title": "Min Portefølje-Vagt & Fredags-Overvågning" if er_da else "My Portfolio Watchlist & Friday Safety Floor Alerts",
        "wl_sub": (
            "Gem dine egne aktier og ETF'er i privat depot, pension, ASK, VSO eller Holding ApS — og få automatisk besked fredag kl. 23:00, hvis et papir bryder sin sikkerhedsgrænse."
            if er_da
            else "Track your own stocks and ETFs across personal, pension, tax-advantaged, or company accounts — with automatic Friday 23:00 CET alerts if a holding breaks its safety floor."
        ),
        "wl_btn": "Opret din Portefølje-Vagt gratis i 30 dage →" if er_da else "Create your Watchlist free for 30 days →",
    }

    body = f"""
    <!-- 3-COLUMN LIVE INTERACTIVE PREVIEW SHELL -->
    <section id="cockpit-preview" class="py-5 sm:py-7 px-3 sm:px-6 lg:px-8 max-w-[1400px] mx-auto">
        <!-- Mobile horizontal tab bar -->
        <div class="flex lg:hidden items-center gap-1.5 overflow-x-auto pb-3 mb-3">
            <button type="button" onclick="wtcSwitchHomeTab('overview')" data-htab="overview" class="wtc-htab-btn shrink-0 px-3.5 py-2 rounded-xl text-xs font-bold bg-[#0f241d] text-white cursor-pointer">{_esc(ui['nav_overview'])}</button>
            <button type="button" onclick="wtcSwitchHomeTab('weather')" data-htab="weather" class="wtc-htab-btn shrink-0 px-3.5 py-2 rounded-xl text-xs font-bold bg-white text-slate-700 border border-slate-200 cursor-pointer">{_esc(ui['nav_weather'])}</button>
            <button type="button" onclick="wtcSwitchHomeTab('screener')" data-htab="screener" class="wtc-htab-btn shrink-0 px-3.5 py-2 rounded-xl text-xs font-bold bg-white text-slate-700 border border-slate-200 cursor-pointer">{_esc(ui['nav_screener'])} (Pro)</button>
            <button type="button" onclick="wtcSwitchHomeTab('xray')" data-htab="xray" class="wtc-htab-btn shrink-0 px-3.5 py-2 rounded-xl text-xs font-bold bg-white text-slate-700 border border-slate-200 cursor-pointer">{_esc(ui['nav_xray'])}</button>
            <button type="button" onclick="wtcSwitchHomeTab('tax')" data-htab="tax" class="wtc-htab-btn shrink-0 px-3.5 py-2 rounded-xl text-xs font-bold bg-white text-slate-700 border border-slate-200 cursor-pointer">{_esc(ui['nav_tax'])}</button>
            <button type="button" onclick="wtcSwitchHomeTab('watchlist')" data-htab="watchlist" class="wtc-htab-btn shrink-0 px-3.5 py-2 rounded-xl text-xs font-bold bg-white text-slate-700 border border-slate-200 cursor-pointer">{_esc(ui['nav_watch'])}</button>
        </div>

        <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
            <!-- LEFT COLUMN: VISIBLE COCKPIT TOOLKIT (DESKTOP) -->
            <aside class="hidden lg:block lg:col-span-2 sticky top-24 space-y-1.5">
                <div class="text-[10px] font-extrabold uppercase tracking-wider text-slate-400 px-3 mb-2">
                    {'Cockpit-forhåndsvisning' if er_da else 'Cockpit Preview'}
                </div>
                <button type="button" onclick="wtcSwitchHomeTab('overview')" data-htab="overview" class="wtc-htab-side w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-xs font-bold bg-[#0f241d] text-white shadow-sm transition-all cursor-pointer text-left">
                    <span>{_esc(ui['nav_overview'])}</span>
                    <span class="w-2 h-2 rounded-full bg-emerald-400"></span>
                </button>
                <button type="button" onclick="wtcSwitchHomeTab('weather')" data-htab="weather" class="wtc-htab-side w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-xs font-semibold text-slate-700 hover:bg-white hover:shadow-sm transition-all cursor-pointer text-left">
                    <span>{_esc(ui['nav_weather'])}</span>
                    <span class="px-1.5 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-900">{score}/3</span>
                </button>
                <button type="button" onclick="wtcSwitchHomeTab('screener')" data-htab="screener" class="wtc-htab-side w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-xs font-semibold text-slate-700 hover:bg-white hover:shadow-sm transition-all cursor-pointer text-left">
                    <span>{_esc(ui['nav_screener'])}</span>
                    <span class="px-1.5 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-900">Pro</span>
                </button>
                <button type="button" onclick="wtcSwitchHomeTab('xray')" data-htab="xray" class="wtc-htab-side w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-xs font-semibold text-slate-700 hover:bg-white hover:shadow-sm transition-all cursor-pointer text-left">
                    <span>{_esc(ui['nav_xray'])}</span>
                    <span class="px-1.5 py-0.5 rounded text-[10px] font-bold bg-slate-100 text-slate-600">{'1 gratis' if er_da else '1 free'}</span>
                </button>
                <button type="button" onclick="wtcSwitchHomeTab('tax')" data-htab="tax" class="wtc-htab-side w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-xs font-semibold text-slate-700 hover:bg-white hover:shadow-sm transition-all cursor-pointer text-left">
                    <span>{_esc(ui['nav_tax'])}</span>
                    <span class="px-1.5 py-0.5 rounded text-[10px] font-bold bg-slate-100 text-slate-500">{_esc(tab5_badge)}</span>
                </button>
                <button type="button" onclick="wtcSwitchHomeTab('watchlist')" data-htab="watchlist" class="wtc-htab-side w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-xs font-semibold text-slate-700 hover:bg-white hover:shadow-sm transition-all cursor-pointer text-left">
                    <span>{_esc(ui['nav_watch'])}</span>
                    <span class="text-[11px] text-slate-400 font-bold">{'Låst' if er_da else 'Locked'}</span>
                </button>

                <div class="pt-4 mt-4 border-t border-slate-200 px-3 space-y-2 text-[11px] text-slate-500">
                    <div class="font-bold text-[#0f241d]">{'Opdateres hver fredag' if er_da else 'Updated every Friday'}</div>
                    <div>{'Kl. 23:00 CET efter US børsluk — 5 min. weekendrutine.' if er_da else '23:00 CET after US close — 5-min weekend check.'}</div>
                </div>
            </aside>

            <!-- CENTER COLUMN: LIVE INTERACTIVE STAGE -->
            <main class="lg:col-span-7 order-1 space-y-4">

                <!-- TAB 1: OVERVIEW & LOOPING FOMO CHART -->
                <div id="wtcPanel_overview" class="wtc-hpanel space-y-4">
                    <div class="bg-white rounded-3xl p-5 sm:p-6 border border-slate-200 shadow-sm">
                        <div class="flex flex-wrap items-center justify-between gap-2 mb-2">
                            <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-900 border border-emerald-200 text-[11px] font-extrabold uppercase tracking-wider">
                                <span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
                                {_esc(ui['hero_kicker'])}
                            </span>
                            <button type="button" onclick="focusWtcTrialForm('hero_audit_lock_{lang}')" class="text-xs font-bold text-[#d97706] hover:underline cursor-pointer">{_esc(ui['audit_link'])}</button>
                        </div>
                        <h1 class="font-heading text-2xl sm:text-3xl font-bold text-[#0f241d] leading-tight mb-1.5">
                            {_esc(ui['hero_h1'])}
                        </h1>
                        <p class="text-xs sm:text-sm text-slate-600 leading-relaxed mb-4">
                            {_esc(ui['hero_sub'])}
                        </p>

                        <!-- TRACK SWITCHER -->
                        <div class="flex flex-wrap items-center justify-between gap-2 mb-4">
                            <div class="inline-flex flex-wrap items-center gap-1 bg-slate-100 p-1 rounded-xl">
                                <button type="button" id="wtcFomoBtn_sp500_5" onclick="wtcSelectFomoMode('sp500_5')" class="px-3 py-1.5 rounded-lg text-xs font-bold bg-[#0f241d] text-white cursor-pointer">{_esc(ui['trk_sp500'])}</button>
                                <button type="button" id="wtcFomoBtn_macro_19y" onclick="wtcSelectFomoMode('macro_19y')" class="px-3 py-1.5 rounded-lg text-xs font-bold text-slate-600 hover:text-[#0f241d] cursor-pointer">{_esc(ui['trk_19y'])}</button>
                                <button type="button" id="wtcFomoBtn_eur_etf_3" onclick="wtcSelectFomoMode('eur_etf_3')" class="px-3 py-1.5 rounded-lg text-xs font-bold text-slate-600 hover:text-[#0f241d] cursor-pointer">{_esc(ui['trk_eur'])}</button>
                            </div>
                            <button type="button" id="wtcFomoPlayBtn" onclick="wtcToggleFomoPlay()" class="px-3 py-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-xs font-bold text-[#0f241d] cursor-pointer">
                                {_esc(ui['btn_pause'])}
                            </button>
                        </div>

                        <!-- MODE A & C: LIVE LOOPING CANVAS -->
                        <div id="wtcFomoReplayWrap">
                            <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5 mb-3">
                                <div class="bg-[#faf8f5] rounded-2xl p-3 border border-slate-200">
                                    <div class="text-[10px] font-bold uppercase text-slate-500">{'Periode' if er_da else 'Date'}</div>
                                    <div id="wtcFomoDate" class="text-base sm:text-lg font-bold text-[#0f241d] mt-0.5">2026-12-21</div>
                                    <div id="wtcFomoWeek" class="text-[10px] font-semibold text-slate-500">2022–2026</div>
                                </div>
                                <div class="bg-emerald-50 rounded-2xl p-3 border border-emerald-200">
                                    <div class="text-[10px] font-bold uppercase text-emerald-900">WTC Model</div>
                                    <div id="wtcFomoWtc" class="text-base sm:text-lg font-bold text-emerald-800 mt-0.5">{'+205,4 %' if er_da else '+205.4%'}</div>
                                    <div id="wtcFomoWtcDd" class="text-[10px] font-semibold text-emerald-900">{'Max DD -19,0 %' if er_da else 'Max DD -19.0%'}</div>
                                </div>
                                <div class="bg-[#faf8f5] rounded-2xl p-3 border border-slate-200">
                                    <div id="wtcFomoBmLbl" class="text-[10px] font-bold uppercase text-slate-500">S&amp;P 500 (SPY)</div>
                                    <div id="wtcFomoSpy" class="text-base sm:text-lg font-bold text-slate-800 mt-0.5">{'+67,1 %' if er_da else '+67.1%'}</div>
                                    <div id="wtcFomoSpyDd" class="text-[10px] font-semibold text-slate-500">{'Max DD -22,5 %' if er_da else 'Max DD -22.5%'}</div>
                                </div>
                                <div class="bg-[#faf8f5] rounded-2xl p-3 border border-slate-200">
                                    <div class="text-[10px] font-bold uppercase text-slate-500">{'Markedsvejr' if er_da else 'Market Weather'}</div>
                                    <div id="wtcFomoWeather" class="text-xs sm:text-sm font-bold text-[#0f241d] mt-1">{'Klar Himmel' if er_da else 'Clear Skies'}</div>
                                    <div id="wtcFomoExp" class="text-[10px] font-semibold text-slate-600">{'80 % aktier' if er_da else '80% equities'}</div>
                                </div>
                            </div>

                            <div class="bg-[#faf8f5] rounded-2xl p-2.5 border border-slate-200">
                                <canvas id="wtcFomoCanvas" class="w-full block rounded-xl bg-white" style="height:265px;"></canvas>
                                <div class="flex flex-wrap items-center justify-between gap-2 text-[10px] font-semibold text-slate-500 px-1 pt-2">
                                    <span>{'Markedsvejr & Investeringsgrad (synkroniseret)' if er_da else 'Market Weather & Equity Exposure (synchronized)'}</span>
                                    <div class="flex items-center gap-3">
                                        <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-sm bg-emerald-500 inline-block"></span>100%</span>
                                        <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-sm bg-amber-400 inline-block"></span>70%</span>
                                        <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-sm bg-orange-500 inline-block"></span>30%</span>
                                        <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-sm bg-rose-500 inline-block"></span>{'0% kontant læ' if er_da else '0% cash'}</span>
                                    </div>
                                </div>
                            </div>
                            <p class="text-[11px] text-slate-500 mt-2.5 leading-relaxed">
                                {'Dokumenteret uge-for-uge simulering (2022–2026) inkl. 0,10 % handelsfriktion pr. handel og 0 % kontantrente. Historiske simuleringer er ingen garanti for fremtidige afkast.' if er_da else 'Audited week-by-week simulation (2022–2026) with 0.10% friction per trade and 0% cash yield. Simulated results do not guarantee future performance.'}
                            </p>
                        </div>

                        <!-- MODE B: 19-YEAR GLOBAL 7-ETF BACKTEST VS. 60/40 PORTFOLIO -->
                        <div id="wtcFomoMacroWrap" class="hidden space-y-3">
                            <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                                <div class="bg-emerald-50 rounded-2xl p-3 border border-emerald-200">
                                    <div class="text-[10px] font-bold uppercase text-emerald-900">WTC (2007–2026)</div>
                                    <div class="text-lg font-bold text-emerald-800 mt-0.5">{'+258,0 %' if er_da else '+258.0%'}</div>
                                    <div class="text-[10px] font-semibold text-emerald-900">{'Max DD -23,7 %' if er_da else 'Max DD -23.7%'}</div>
                                </div>
                                <div class="bg-[#faf8f5] rounded-2xl p-3 border border-slate-200">
                                    <div class="text-[10px] font-bold uppercase text-slate-500">{'Klassisk 60/40' if er_da else 'Static 60/40'}</div>
                                    <div class="text-lg font-bold text-slate-800 mt-0.5">{'+143,2 %' if er_da else '+143.2%'}</div>
                                    <div class="text-[10px] font-semibold text-rose-700">{'Max DD -36,1 %' if er_da else 'Max DD -36.1%'}</div>
                                </div>
                                <div class="bg-[#faf8f5] rounded-2xl p-3 border border-slate-200">
                                    <div class="text-[10px] font-bold uppercase text-slate-500">{'Klassisk 50/50' if er_da else 'Static 50/50'}</div>
                                    <div class="text-lg font-bold text-slate-800 mt-0.5">{'+119,0 %' if er_da else '+119.0%'}</div>
                                    <div class="text-[10px] font-semibold text-rose-700">{'Max DD -29,9 %' if er_da else 'Max DD -29.9%'}</div>
                                </div>
                                <div class="bg-[#faf8f5] rounded-2xl p-3 border border-slate-200">
                                    <div class="text-[10px] font-bold uppercase text-slate-500">{'100 % Globale Aktier' if er_da else '100% Global ETFs'}</div>
                                    <div class="text-lg font-bold text-slate-800 mt-0.5">{'+241,6 %' if er_da else '+241.6%'}</div>
                                    <div class="text-[10px] font-semibold text-rose-700">{'Max DD -57,4 %' if er_da else 'Max DD -57.4%'}</div>
                                </div>
                            </div>
                            <div class="bg-[#faf8f5] rounded-2xl p-2.5 border border-slate-200">
                                <img src="/wtc_7_portfolio_2007_2026.png" alt="Wealth Trend Compass 19-Year Backtest vs 60/40" class="w-full h-auto rounded-xl object-contain" />
                            </div>
                            <p class="text-[11px] text-slate-500 leading-relaxed">
                                {'19-års backtest (2007–2026) på en ligevægtet global 7-ETF portefølje: WTC slår en klassisk 60/40-portefølje med +114,8 %-point og skærer nedturen fra -36,1 % ned til -23,7 % (og mod -57,4 % for 100 % aktier). Ærligt forbehold: Modellen er bygget til kapitalbevaring i dybe kriser og slår ikke ren US S&P 500/Nasdaq Buy & Hold over 19 år.' if er_da else '19-year backtest (2007–2026) on an equal-weighted global 7-ETF portfolio: WTC outperforms a classic 60/40 benchmark by +114.8 pp while cutting max drawdown from -36.1% to -23.7% (vs. -57.4% for 100% global equities). Honest scope: designed for crisis protection across global assets, not to beat pure US S&P 500/Nasdaq Buy & Hold.'}
                            </p>
                        </div>
                    </div>

                    <!-- LIVE FRIDAY MARKET WEATHER STRIP -->
                    <div class="rounded-2xl p-4 border-2 {w_cls} flex flex-wrap items-center justify-between gap-3">
                        <div class="flex items-start gap-3">
                            <span class="w-3 h-3 rounded-full {w_dot} mt-1.5 shrink-0"></span>
                            <div>
                                <div class="text-xs sm:text-sm font-extrabold uppercase tracking-wide">
                                    {'MARKEDSVEJR' if er_da else 'MARKET WEATHER'} ({_esc(snap['as_of_date'])}): {_esc(w_title)}
                                </div>
                                <div class="text-xs opacity-90 mt-0.5">{_esc(w_summary_line)}</div>
                            </div>
                        </div>
                        <button type="button" onclick="wtcSwitchHomeTab('weather')" class="px-3.5 py-2 rounded-xl bg-white text-[#0f241d] font-bold text-xs border border-slate-300 hover:border-[#0f241d] shadow-sm cursor-pointer whitespace-nowrap">
                            {_esc(ui['weather_btn'])}
                        </button>
                    </div>

                    <!-- COMPACT 2 LIFELINES STRIP -->
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div class="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
                            <span class="text-[10px] font-extrabold uppercase tracking-wider text-emerald-800 bg-emerald-50 px-2.5 py-0.5 rounded-full border border-emerald-200">{_esc(h['pillar_1_tag'])}</span>
                            <h3 class="font-heading text-lg font-bold text-[#0f241d] mt-2 mb-1">{_esc(h['pillar_1_title'])}</h3>
                            <p class="text-xs text-slate-600 leading-relaxed">{_esc(h['pillar_1_body'])}</p>
                        </div>
                        <div class="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm">
                            <span class="text-[10px] font-extrabold uppercase tracking-wider text-amber-900 bg-amber-50 px-2.5 py-0.5 rounded-full border border-amber-200">{_esc(h['pillar_2_tag'])}</span>
                            <h3 class="font-heading text-lg font-bold text-[#0f241d] mt-2 mb-1">{_esc(h['pillar_2_title'])}</h3>
                            <p class="text-xs text-slate-600 leading-relaxed">{_esc(h['pillar_2_body'])}</p>
                        </div>
                    </div>
                </div>

                <!-- TAB 2: MARKET WEATHER (OPEN — PLAIN LANGUAGE ONLY) -->
                <div id="wtcPanel_weather" class="wtc-hpanel hidden bg-white rounded-3xl p-5 sm:p-6 border border-slate-200 shadow-sm space-y-5">
                    <div class="rounded-2xl p-5 border-2 {w_cls}">
                        <div class="text-[11px] font-bold uppercase opacity-75">{'Seneste fredagsluk' if er_da else 'Latest Friday Close'}: {_esc(snap['as_of_date'])}</div>
                        <h2 class="font-heading text-xl sm:text-2xl font-bold mt-0.5">{_esc(w_title)}</h2>
                        <p class="text-xs sm:text-sm font-medium mt-1 opacity-90">{_esc(w_posture)}</p>
                    </div>

                    <div class="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
                        <div class="bg-[#faf8f5] rounded-2xl p-4 border border-slate-200">
                            <div class="flex items-center justify-between gap-2 mb-2">
                                <span class="text-xs font-bold text-[#0f241d]">{'1. Kreditmarkedet' if er_da else '1. Corporate Debt'}</span>
                                <span class="px-2 py-0.5 rounded-full text-[11px] font-bold {chk1_cls}">{_esc(chk1_lbl)}</span>
                            </div>
                            <p class="text-xs text-slate-600 leading-relaxed">{'Måler om obligationsmarkedet trygt låner ud til virksomheder, eller om kapitalen søger i sikre statsobligationer.' if er_da else 'Measures whether bond markets lend freely to businesses or retreat into safe government bonds.'}</p>
                        </div>
                        <div class="bg-[#faf8f5] rounded-2xl p-4 border border-slate-200">
                            <div class="flex items-center justify-between gap-2 mb-2">
                                <span class="text-xs font-bold text-[#0f241d]">{'2. Markedsbredde' if er_da else '2. Market Breadth'}</span>
                                <span class="px-2 py-0.5 rounded-full text-[11px] font-bold {chk2_cls}">{_esc(chk2_lbl)}</span>
                            </div>
                            <p class="text-xs text-slate-600 leading-relaxed">{'Tjekker om optrenden bæres bredt af mange sektorer, eller kun holdes oppe af få store selskaber.' if er_da else 'Checks if the market trend is supported broadly across sectors rather than just a few mega-caps.'}</p>
                        </div>
                        <div class="bg-[#faf8f5] rounded-2xl p-4 border border-slate-200">
                            <div class="flex items-center justify-between gap-2 mb-2">
                                <span class="text-xs font-bold text-[#0f241d]">{'3. Krak-forsikring' if er_da else '3. Crash Insurance'}</span>
                                <span class="px-2 py-0.5 rounded-full text-[11px] font-bold {chk3_cls}">{_esc(chk3_lbl)}</span>
                            </div>
                            <p class="text-xs text-slate-600 leading-relaxed">{'Registrerer om store investorer pludselig betaler overpris for kortsigtet forsikring mod kursfald.' if er_da else 'Detects if large institutional funds suddenly pay a premium for urgent short-term crash protection.'}</p>
                        </div>
                    </div>

                    <div>
                        <div class="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-2">{'Seneste udvikling (uge for uge)' if er_da else 'Recent Weekly Progression'}</div>
                        <div class="grid grid-cols-1 sm:grid-cols-3 gap-2.5">{''.join(recent_cards)}</div>
                    </div>

                    <div>
                        <div class="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-2">{'Modelreference pr. kontotype' if er_da else 'Impersonal Model Reference by Account Type'}</div>
                        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                            <div class="bg-white rounded-2xl p-3.5 border border-slate-200">
                                <div class="font-bold text-[#0f241d]">{'Firma- & Privatpension' if er_da else 'Company & Private Pensions'}</div>
                                <div class="text-slate-600 mt-1">{_esc(w_pen)}</div>
                            </div>
                            <div class="bg-white rounded-2xl p-3.5 border border-slate-200">
                                <div class="font-bold text-[#0f241d]">{'Bankpuljer' if er_da else 'Managed Bank Pools'}</div>
                                <div class="text-slate-600 mt-1">{_esc(w_pool)}</div>
                            </div>
                            <div class="bg-white rounded-2xl p-3.5 border border-slate-200">
                                <div class="font-bold text-[#0f241d]">{'Selvkørende ETF-depot' if er_da else 'Self-Directed ETFs'}</div>
                                <div class="text-slate-600 mt-1">{_esc(w_etf)}</div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- TAB 3: TREND SCREENER TEASER (BLURRED TICKERS/NAMES) -->
                <div id="wtcPanel_screener" class="wtc-hpanel hidden bg-white rounded-3xl p-5 sm:p-6 border border-slate-200 shadow-sm space-y-4">
                    <div>
                        <span class="inline-block text-[11px] font-extrabold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-900 border border-amber-200 mb-1">WTC Pro • Trend Screener</span>
                        <h2 class="font-heading text-xl sm:text-2xl font-bold text-[#0f241d]">{_esc(ui['scr_title'])}</h2>
                        <p class="text-xs sm:text-sm text-slate-600 mt-1">{_esc(ui['scr_sub'])}</p>
                    </div>

                    <div class="overflow-x-auto border border-slate-200 rounded-2xl">
                        <table class="w-full text-left border-collapse text-xs">
                            <thead class="bg-[#faf8f5] border-b border-slate-200 text-[#0f241d]">
                                <tr>
                                    <th class="py-2.5 px-2.5 font-bold">#</th>
                                    <th class="py-2.5 px-2.5 font-bold">Ticker</th>
                                    <th class="py-2.5 px-2.5 font-bold">{'Navn' if er_da else 'Name'}</th>
                                    <th class="py-2.5 px-2.5 font-bold">{'Univers' if er_da else 'Universe'}</th>
                                    <th class="py-2.5 px-2.5 font-bold">{'Valuta' if er_da else 'Curr.'}</th>
                                    <th class="py-2.5 px-2.5 font-bold">{'Sektor' if er_da else 'Sector'}</th>
                                    <th class="py-2.5 px-2.5 font-bold text-right">{'Gulv-afstand' if er_da else 'Floor Buffer'}</th>
                                    <th class="py-2.5 px-2.5 font-bold text-right">{'4U %' if er_da else '4W %'}</th>
                                    <th class="py-2.5 px-2.5 font-bold text-right">{'12U %' if er_da else '12W %'}</th>
                                </tr>
                            </thead>
                            <tbody>{scr_table_rows}</tbody>
                        </table>
                    </div>

                    <div class="bg-[#0f241d] text-white rounded-2xl p-4 sm:p-5 border border-[#d97706] flex flex-wrap items-center justify-between gap-3">
                        <div>
                            <div class="text-sm font-bold">{'Vil du se de 5 navne, uge-grafer og sikkerhedsgrænser?' if er_da else 'Want to reveal all 5 tickers, weekly charts & safety floors?'}</div>
                            <div class="text-xs text-emerald-100/80 mt-0.5">{'Inkluderet i din 30 dages gratis WTC Pro-prøve — intet kreditkort.' if er_da else 'Included in your 30-day free WTC Pro trial — no credit card required.'}</div>
                        </div>
                        <button type="button" onclick="focusWtcTrialForm('screener_teaser_{lang}')" class="px-5 py-2.5 rounded-xl bg-[#d97706] hover:bg-[#b45309] text-white font-bold text-xs sm:text-sm cursor-pointer whitespace-nowrap">
                            {_esc(ui['scr_unlock_btn'])}
                        </button>
                    </div>
                </div>

                <!-- TAB 4: STOCK ANALYSIS (1 FREE INSTANT X-RAY) -->
                <div id="wtcPanel_xray" class="wtc-hpanel hidden bg-white rounded-3xl p-5 sm:p-6 border border-slate-200 shadow-sm space-y-4">
                    <div>
                        <span class="inline-block text-[11px] font-extrabold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-900 border border-emerald-200 mb-1">{_esc(h['xray_badge'])}</span>
                        <h2 class="font-heading text-xl sm:text-2xl font-bold text-[#0f241d]">{'Tjek sikkerhedsgrænsen på din egen aktie eller ETF' if er_da else 'Check the Weekly Safety Floor on Any Stock or ETF'}</h2>
                    </div>

                    <form onsubmit="handleFreeXrayLookup(event)" class="flex flex-col sm:flex-row gap-2.5">
                        <input type="text" id="freeXrayInput" maxlength="32" placeholder="{_esc(h['xray_placeholder'])}" class="flex-1 px-4 py-3 rounded-xl border border-slate-300 bg-[#faf8f5] text-[#0f241d] font-semibold focus:outline-none focus:ring-2 focus:ring-[#0f241d]" required />
                        <button type="submit" class="px-6 py-3 rounded-xl bg-[#0f241d] hover:bg-[#17362c] text-white font-bold text-sm border border-[#d97706] shrink-0 cursor-pointer">
                            {_esc(h['xray_btn'])}
                        </button>
                    </form>

                    <div class="flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
                        <span class="font-semibold text-slate-600 mr-1">{_esc(h['xray_try'])}</span>
                        <button type="button" onclick="triggerQuickXray('SXR8.DE')" class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-amber-50 font-semibold text-slate-700 cursor-pointer">SXR8.DE</button>
                        <button type="button" onclick="triggerQuickXray('NVDA')" class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-amber-50 font-semibold text-slate-700 cursor-pointer">NVDA</button>
                        <button type="button" onclick="triggerQuickXray('NOVO-B.CO')" class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-amber-50 font-semibold text-slate-700 cursor-pointer">NOVO-B.CO</button>
                        <button type="button" onclick="triggerQuickXray('IE00B5BMR087')" class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-amber-50 font-semibold text-slate-700 cursor-pointer">IE00B5BMR087</button>
                    </div>

                    <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2">
                        <div class="bg-[#faf8f5] rounded-2xl p-4 border border-slate-200">
                            <div class="text-xs font-bold text-[#0f241d]">{'1. Ugentlig sikkerhedsgrænse' if er_da else '1. Weekly Safety Floor'}</div>
                            <p class="text-xs text-slate-600 mt-1">{'Rød stiplet linje der kun flytter sig opad i en optrend. Et fredagsluk under linjen viser, at trenden er brudt.' if er_da else 'Dashed red line that only ratchets upward in an uptrend. A Friday close below signals a broken trend.'}</p>
                        </div>
                        <div class="bg-[#faf8f5] rounded-2xl p-4 border border-slate-200">
                            <div class="text-xs font-bold text-[#0f241d]">{'2. Store investorers pengestrøm' if er_da else '2. Institutional Interest'}</div>
                            <p class="text-xs text-slate-600 mt-1">{'Viser om store aktører løbende samler op eller sælger ud under overfladen på ugentlig handelsvolumen.' if er_da else 'Shows whether institutional volume is accumulating or distributing beneath the price action.'}</p>
                        </div>
                        <div class="bg-[#faf8f5] rounded-2xl p-4 border border-slate-200">
                            <div class="text-xs font-bold text-[#0f241d]">{'3. 60+ børser & 100.000+ papirer' if er_da else '3. 60+ Global Exchanges'}</div>
                            <p class="text-xs text-slate-600 mt-1">{'Søg direkte på selskabsnavn, ticker eller ISIN — og hop videre til Google & Yahoo Finance i ny fane.' if er_da else 'Search by company name, ticker, or ISIN — with 1-click links to Google & Yahoo Finance.'}</p>
                        </div>
                    </div>
                </div>

                <!-- TAB 5: DANISH TAX COMPASS (DA) / GLOBAL SECTORS (EN) -->
                <div id="wtcPanel_tax" class="wtc-hpanel hidden bg-white rounded-3xl p-5 sm:p-6 border border-slate-200 shadow-sm">
                    {tab5_html}
                </div>

                <!-- TAB 6: PORTFOLIO WATCHLIST (LOCKED PREVIEW) -->
                <div id="wtcPanel_watchlist" class="wtc-hpanel hidden bg-white rounded-3xl p-5 sm:p-6 border border-slate-200 shadow-sm space-y-4">
                    <div>
                        <span class="inline-block text-[11px] font-extrabold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 mb-1">{'Personlig konto' if er_da else 'Personal Account'}</span>
                        <h2 class="font-heading text-xl sm:text-2xl font-bold text-[#0f241d]">{_esc(ui['wl_title'])}</h2>
                        <p class="text-xs sm:text-sm text-slate-600 mt-1">{_esc(ui['wl_sub'])}</p>
                    </div>
                    <div class="relative rounded-2xl border border-slate-200 bg-[#faf8f5] p-5 overflow-hidden">
                        <div class="space-y-2.5 select-none" style="filter:blur(4px); opacity:0.6;">
                            <div class="bg-white rounded-xl p-3 border border-slate-200 flex justify-between text-xs"><span>Holding ApS · SXR8.DE</span><span class="text-emerald-700 font-bold">+14.2%</span></div>
                            <div class="bg-white rounded-xl p-3 border border-slate-200 flex justify-between text-xs"><span>VSO · EUNL.DE</span><span class="text-emerald-700 font-bold">+9.8%</span></div>
                            <div class="bg-white rounded-xl p-3 border border-slate-200 flex justify-between text-xs"><span>ASK · NOVO-B.CO</span><span class="text-rose-700 font-bold">-4.1%</span></div>
                        </div>
                        <div class="absolute inset-0 flex items-center justify-center p-4 bg-white/50">
                            <button type="button" onclick="focusWtcTrialForm('watchlist_gate_{lang}')" class="px-5 py-3 rounded-xl bg-[#d97706] hover:bg-[#b45309] text-white font-bold text-xs sm:text-sm shadow-lg cursor-pointer">
                                {_esc(ui['wl_btn'])}
                            </button>
                        </div>
                    </div>
                </div>
            </main>

            <!-- RIGHT COLUMN: STICKY 1-CLICK TRIAL CONVERSION CARD (BELOW ACTIVE TAB ON MOBILE, STICKY RIGHT ON DESKTOP) -->
            <aside class="lg:col-span-3 order-2 lg:sticky lg:top-24 space-y-4">
                <div id="wtcTrialCard" class="bg-white rounded-3xl p-5 sm:p-6 border-2 border-[#d97706] shadow-lg">
                    <div class="text-[11px] font-extrabold uppercase tracking-wider text-[#d97706] mb-1">
                        {'30 dages gratis WTC Pro' if er_da else '30-Day Free WTC Pro'}
                    </div>
                    <h2 class="font-heading text-xl font-bold text-[#0f241d] leading-snug mb-2">
                        {_esc(ui['right_h'])}
                    </h2>
                    <p class="text-xs text-slate-600 leading-relaxed mb-4">
                        {_esc(ui['right_sub'])}
                    </p>

                    <ul class="space-y-2 text-xs text-slate-700 mb-4">
                        <li class="flex items-start gap-2"><span class="text-emerald-700 font-bold">&#10003;</span><span>{_esc(ui['right_b1'])}</span></li>
                        <li class="flex items-start gap-2"><span class="text-emerald-700 font-bold">&#10003;</span><span>{_esc(ui['right_b2'])}</span></li>
                        <li class="flex items-start gap-2"><span class="text-emerald-700 font-bold">&#10003;</span><span>{_esc(ui['right_b3'])}</span></li>
                    </ul>

                    <form id="wtcHomeTrialForm" onsubmit="handleHomeDirectTrial(event)" class="space-y-2.5">
                        <input type="email" id="wtcTrialEmailInput" autocomplete="email" placeholder="{_esc(ui['right_ph'])}" required class="w-full px-3.5 py-3 rounded-xl border border-slate-300 bg-[#faf8f5] text-[#0f241d] font-medium focus:outline-none focus:ring-2 focus:ring-[#0f241d]" />
                        <button type="submit" id="wtcTrialSubmitBtn" class="w-full py-3.5 px-4 rounded-xl bg-[#d97706] hover:bg-[#b45309] text-white font-bold text-sm shadow-md transition-all cursor-pointer">
                            {_esc(ui['right_btn'])}
                        </button>
                    </form>

                    <p class="text-[11px] text-slate-500 text-center mt-3 leading-snug">
                        {_esc(ui['right_trust'])}
                    </p>
                    <div class="text-center mt-2.5 pt-2.5 border-t border-slate-100">
                        <button type="button" onclick="openTrialModal('signin')" class="text-xs font-semibold text-[#0f241d] hover:text-[#d97706] cursor-pointer">
                            {_esc(ui['right_signin'])}
                        </button>
                    </div>
                </div>

                <!-- FOUNDER AUTHORITY MINI-CARD -->
                <div class="bg-[#0f241d] text-white rounded-3xl p-4 sm:p-5 border border-[#d97706]/60 shadow-sm">
                    <div class="flex items-center gap-3 mb-2.5">
                        <img src="/henrik-founder.jpg" alt="Henrik Stæhr-Olsen" class="w-12 h-12 rounded-full object-cover border-2 border-[#d97706] shrink-0" />
                        <div>
                            <div class="font-heading font-bold text-sm text-white leading-tight">{_esc(ui['founder_t'])}</div>
                            <div class="text-[11px] text-amber-200 font-semibold">{_esc(ui['founder_r'])}</div>
                        </div>
                    </div>
                    <p class="text-xs text-emerald-50/90 leading-relaxed">{_esc(ui['founder_q'])}</p>
                    <div class="mt-3 pt-2.5 border-t border-white/15 flex items-center justify-between text-[11px] text-emerald-200/80 font-semibold">
                        <span>{'19-års makromodel' if er_da else '19-yr macro model'}</span>
                        <span>{'2022–2026 log' if er_da else '2022–2026 log'}</span>
                    </div>
                </div>
            </aside>
        </div>
    </section>

    {'<!-- PUBLIC_BRIEF_START --><!-- PUBLIC_BRIEF_END -->' if lang == 'en' else ''}

    {_render_pricing_section(c, page_id="home")}

    <!-- FAQ -->
    <section id="faq" class="py-12 max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="text-center mb-8">
            <span class="text-xs font-bold text-[#d97706] uppercase tracking-wider block mb-2">{_esc(h['faq_kicker'])}</span>
            <h2 class="text-3xl font-bold text-[#0f241d]">{_esc(h['faq_h2'])}</h2>
        </div>
        <div class="space-y-3">{faqs_html}</div>
    </section>

    <script src="/{REPLAY_DATA_JS}?v=7"></script>
    <script>
    (function () {{
        var HOME_LANG = '{lang}';
        var FOMO_MODE = 'sp500_5';
        var FOMO_IDX = 0;
        var FOMO_PLAYING = true;
        var FOMO_PAUSE_TICKS = 0;
        var FOMO_TIMER = null;
        var CURRENT_CTA_CTX = 'right_card_trial_' + HOME_LANG;

        var WEATHER_LBL = (HOME_LANG === 'da')
            ? {{ 3: 'Klar Himmel (3/3)', 2: 'Skiftende Vejr (2/3)', 1: 'Stormvejr (1/3)', 0: 'Orkanvarsel (0/3)' }}
            : {{ 3: 'Clear Skies (3/3)', 2: 'Shifting Skies (2/3)', 1: 'Stormy (1/3)', 0: 'Severe Storm (0/3)' }};

        function fmtP(val) {{
            var n = Number(val);
            var s = (n >= 0 ? '+' : '') + n.toFixed(1);
            return HOME_LANG === 'da' ? (s.replace('.', ',') + ' %') : (s + '%');
        }}

        function fmtDd(val) {{
            var s = Number(val).toFixed(1);
            return 'Max DD ' + (HOME_LANG === 'da' ? (s.replace('.', ',') + ' %') : (s + '%'));
        }}

        window.wtcSwitchHomeTab = function (tabId) {{
            document.querySelectorAll('.wtc-hpanel').forEach(function (el) {{
                el.classList.add('hidden');
            }});
            var target = document.getElementById('wtcPanel_' + tabId);
            if (target) target.classList.remove('hidden');

            document.querySelectorAll('.wtc-htab-side').forEach(function (btn) {{
                var active = btn.getAttribute('data-htab') === tabId;
                btn.className = active
                    ? 'wtc-htab-side w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-xs font-bold bg-[#0f241d] text-white shadow-sm transition-all cursor-pointer text-left'
                    : 'wtc-htab-side w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-xs font-semibold text-slate-700 hover:bg-white hover:shadow-sm transition-all cursor-pointer text-left';
            }});
            document.querySelectorAll('.wtc-htab-btn').forEach(function (btn) {{
                var active = btn.getAttribute('data-htab') === tabId;
                btn.className = active
                    ? 'wtc-htab-btn shrink-0 px-3.5 py-2 rounded-xl text-xs font-bold bg-[#0f241d] text-white cursor-pointer'
                    : 'wtc-htab-btn shrink-0 px-3.5 py-2 rounded-xl text-xs font-bold bg-white text-slate-700 border border-slate-200 cursor-pointer';
            }});
            if (tabId === 'overview' && FOMO_MODE !== 'macro_19y') {{
                drawFomoFrame();
            }}
        }};

        window.focusWtcTrialForm = function (ctaId) {{
            if (ctaId) CURRENT_CTA_CTX = ctaId;
            var card = document.getElementById('wtcTrialCard');
            var inp = document.getElementById('wtcTrialEmailInput');
            if (card) card.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
            if (inp) setTimeout(function () {{ inp.focus(); }}, 250);
        }};

        window.handleHomeDirectTrial = function (e) {{
            if (e && e.preventDefault) e.preventDefault();
            var inp = document.getElementById('wtcTrialEmailInput');
            var btn = document.getElementById('wtcTrialSubmitBtn');
            if (!inp) return;
            var email = (inp.value || '').trim().toLowerCase();
            if (!email || email.indexOf('@') === -1 || email.indexOf('.') === -1) {{
                inp.focus();
                return;
            }}
            if (btn) {{
                btn.disabled = true;
                btn.style.opacity = '0.7';
            }}
            var extra = {{
                user: email,
                lp: 'home_' + HOME_LANG,
                cta: CURRENT_CTA_CTX || ('right_card_trial_' + HOME_LANG)
            }};
            var targetUrl = window.WTC
                ? window.WTC.buildCockpitUrl(extra)
                : '{COCKPIT_BASE_URL}?user=' + encodeURIComponent(email) + '&lang=' + HOME_LANG;

            if (window.WTC && window.WTC.pushEventAndNavigate) {{
                window.WTC.pushEventAndNavigate({{
                    event: 'start_trial_click',
                    cta_location: extra.cta,
                    source_page: HOME_LANG === 'da' ? 'da/index.html' : 'index.html',
                    traffic_source: window.WTC.getActiveRef()
                }}, targetUrl, false);
            }} else {{
                window.location.href = targetUrl;
            }}
        }};

        function getFomoData() {{
            if (!window.WTC_REPLAY_DATA) return null;
            return window.WTC_REPLAY_DATA[FOMO_MODE] || window.WTC_REPLAY_DATA.sp500_5 || null;
        }}

        function drawFomoFrame() {{
            var data = getFomoData();
            var canvas = document.getElementById('wtcFomoCanvas');
            if (!data || !canvas || !data.equity_curve || !data.equity_curve.length) return;

            var eq = data.equity_curve;
            var N = eq.length;
            if (FOMO_IDX >= N) FOMO_IDX = N - 1;
            var cur = eq[FOMO_IDX];

            document.getElementById('wtcFomoDate').textContent = cur.date;
            document.getElementById('wtcFomoWeek').textContent = (HOME_LANG === 'da' ? 'Uge ' : 'Week ') + (FOMO_IDX + 1) + ' / ' + N;
            document.getElementById('wtcFomoWtc').textContent = fmtP(cur.wtc_index - 100);
            document.getElementById('wtcFomoWtcDd').textContent = fmtDd((data.metrics && data.metrics.wtc_max_dd_pct) || -19.0);
            var fUseBm = Boolean(data.params && data.params.bm_mode === 'EUR' && cur.bm_index !== undefined);
            var fBmVal = fUseBm ? Number(cur.bm_index) : Number(cur.spy_index);
            var fBmLblEl = document.getElementById('wtcFomoBmLbl');
            if (fBmLblEl) fBmLblEl.textContent = fUseBm ? 'MSCI ACWI (IUSQ.DE)' : 'S&P 500 (SPY)';
            document.getElementById('wtcFomoSpy').textContent = fmtP(fBmVal - 100);
            document.getElementById('wtcFomoSpyDd').textContent = fmtDd(fUseBm ? ((data.metrics && data.metrics.bm_max_dd_pct) || -18.4) : ((data.metrics && data.metrics.spy_max_dd_pct) || -22.5));
            document.getElementById('wtcFomoWeather').textContent = WEATHER_LBL[cur.macro_score] || '';
            document.getElementById('wtcFomoExp').textContent = Math.round(cur.invested_pct) + (HOME_LANG === 'da' ? ' % aktier' : '% equities');

            var dpr = window.devicePixelRatio || 1;
            var rect = canvas.getBoundingClientRect();
            var W = Math.max(280, Math.floor(rect.width));
            var H = 265;
            if (canvas.width !== W * dpr || canvas.height !== H * dpr) {{
                canvas.width = W * dpr;
                canvas.height = H * dpr;
            }}
            var ctx = canvas.getContext('2d');
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            ctx.clearRect(0, 0, W, H);

            var padL = 44, padR = 14, padT = 14, padB = 20;
            var topH = 166, gap = 14;
            var botTop = padT + topH + gap;
            var botH = H - botTop - padB;
            var plotW = W - padL - padR;

            function fBmAt(pt) {{ return fUseBm ? Number(pt.bm_index) : Number(pt.spy_index); }}
            var minY = 99999, maxY = -99999;
            for (var i = 0; i < N; i++) {{
                var fbv = fBmAt(eq[i]);
                if (eq[i].wtc_index < minY) minY = eq[i].wtc_index;
                if (fbv < minY) minY = fbv;
                if (eq[i].wtc_index > maxY) maxY = eq[i].wtc_index;
                if (fbv > maxY) maxY = fbv;
            }}
            minY = Math.floor(minY / 10) * 10;
            maxY = Math.ceil(maxY / 10) * 10 + 10;

            function xP(i) {{ return padL + (i / Math.max(1, N - 1)) * plotW; }}
            function yT(v) {{ return padT + topH - ((v - minY) / Math.max(1, maxY - minY)) * topH; }}

            ctx.strokeStyle = '#f1f5f9';
            ctx.lineWidth = 1;
            ctx.fillStyle = '#64748b';
            ctx.font = '10px Plus Jakarta Sans, sans-serif';
            ctx.textAlign = 'right';
            for (var g = 0; g <= 3; g++) {{
                var v = minY + ((maxY - minY) * g) / 3;
                var y = yT(v);
                ctx.beginPath();
                ctx.moveTo(padL, y);
                ctx.lineTo(W - padR, y);
                ctx.stroke();
                var pVal = Math.round(v - 100);
                ctx.fillText((pVal >= 0 ? '+' : '') + pVal + '%', padL - 6, y + 3);
            }}

            ctx.strokeStyle = 'rgba(148,163,184,0.22)';
            ctx.lineWidth = 1.2;
            ctx.beginPath();
            for (var i = 0; i < N; i++) {{
                if (i === 0) ctx.moveTo(xP(i), yT(eq[i].wtc_index)); else ctx.lineTo(xP(i), yT(eq[i].wtc_index));
            }}
            ctx.stroke();

            ctx.save();
            ctx.strokeStyle = fUseBm ? '#d97706' : '#64748b';
            ctx.lineWidth = fUseBm ? 1.9 : 1.6;
            ctx.setLineDash([4, 4]);
            ctx.beginPath();
            for (var i = 0; i <= FOMO_IDX; i++) {{
                if (i === 0) ctx.moveTo(xP(i), yT(fBmAt(eq[i]))); else ctx.lineTo(xP(i), yT(fBmAt(eq[i])));
            }}
            ctx.stroke();
            ctx.restore();

            ctx.strokeStyle = '#059669';
            ctx.lineWidth = 2.5;
            ctx.beginPath();
            for (var i = 0; i <= FOMO_IDX; i++) {{
                if (i === 0) ctx.moveTo(xP(i), yT(eq[i].wtc_index)); else ctx.lineTo(xP(i), yT(eq[i].wtc_index));
            }}
            ctx.stroke();

            var cx = xP(FOMO_IDX), cy = yT(cur.wtc_index);
            ctx.fillStyle = '#0f241d';
            ctx.beginPath();
            ctx.arc(cx, cy, 4.5, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = '#d97706';
            ctx.lineWidth = 2;
            ctx.stroke();

            var colorMap = {{ 3: '#10b981', 2: '#eab308', 1: '#f97316', 0: '#ef4444' }};
            var barW = Math.max(1.5, (plotW / N) * 0.85);
            for (var i = 0; i <= FOMO_IDX; i++) {{
                var inv = Number(eq[i].invested_pct || 0);
                var bh = Math.max(2, (inv / 100) * botH);
                ctx.fillStyle = colorMap[eq[i].macro_score] || '#94a3b8';
                ctx.fillRect(xP(i) - barW / 2, botTop + botH - bh, barW, bh);
            }}

            ctx.fillStyle = '#64748b';
            ctx.textAlign = 'center';
            var seen = {{}};
            for (var i = 0; i < N; i++) {{
                var yr = eq[i].date.substring(0, 4);
                if (!seen[yr]) {{
                    seen[yr] = true;
                    ctx.fillText(yr, xP(i) + 12, H - 4);
                }}
            }}
        }}

        function startFomoLoop() {{
            if (FOMO_TIMER) clearInterval(FOMO_TIMER);
            FOMO_TIMER = setInterval(function () {{
                if (!FOMO_PLAYING || FOMO_MODE === 'macro_19y') return;
                var data = getFomoData();
                if (!data || !data.equity_curve) return;
                var maxI = data.equity_curve.length - 1;
                if (FOMO_IDX >= maxI) {{
                    FOMO_PAUSE_TICKS += 1;
                    if (FOMO_PAUSE_TICKS >= 42) {{
                        FOMO_PAUSE_TICKS = 0;
                        FOMO_IDX = 0;
                        drawFomoFrame();
                    }}
                }} else {{
                    FOMO_IDX += 2;
                    if (FOMO_IDX > maxI) FOMO_IDX = maxI;
                    drawFomoFrame();
                }}
            }}, 65);
        }}

        window.wtcToggleFomoPlay = function () {{
            FOMO_PLAYING = !FOMO_PLAYING;
            var b = document.getElementById('wtcFomoPlayBtn');
            if (b) b.textContent = FOMO_PLAYING ? '{_esc(ui["btn_pause"])}' : '{_esc(ui["btn_play"])}';
        }};

        window.wtcSelectFomoMode = function (mode) {{
            FOMO_MODE = mode;
            ['sp500_5', 'macro_19y', 'eur_etf_3'].forEach(function (m) {{
                var b = document.getElementById('wtcFomoBtn_' + m);
                if (b) {{
                    b.className = (m === mode)
                        ? 'px-3 py-1.5 rounded-lg text-xs font-bold bg-[#0f241d] text-white cursor-pointer'
                        : 'px-3 py-1.5 rounded-lg text-xs font-bold text-slate-600 hover:text-[#0f241d] cursor-pointer';
                }}
            }});
            var repWrap = document.getElementById('wtcFomoReplayWrap');
            var macWrap = document.getElementById('wtcFomoMacroWrap');
            var playBtn = document.getElementById('wtcFomoPlayBtn');
            if (mode === 'macro_19y') {{
                if (repWrap) repWrap.classList.add('hidden');
                if (macWrap) macWrap.classList.remove('hidden');
                if (playBtn) playBtn.classList.add('hidden');
            }} else {{
                if (repWrap) repWrap.classList.remove('hidden');
                if (macWrap) macWrap.classList.add('hidden');
                if (playBtn) playBtn.classList.remove('hidden');
                FOMO_IDX = 0;
                FOMO_PAUSE_TICKS = 0;
                drawFomoFrame();
            }}
        }};

        window.addEventListener('resize', function () {{
            if (FOMO_MODE !== 'macro_19y') drawFomoFrame();
        }});

        document.addEventListener('DOMContentLoaded', function () {{
            FOMO_IDX = 0;
            drawFomoFrame();
            startFomoLoop();
        }});
    }})();
    </script>
"""
    return head + header + body + _render_footer_and_modals(c, is_home=True)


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
            <div class="grid grid-cols-1 {('md:grid-cols-2 max-w-5xl mx-auto' if len(s['univ_cards']) == 2 else 'md:grid-cols-3')} gap-6">{univ_cards_html}</div>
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
            {_render_case_card(s['case_a'], 'border-2 border-[#0f241d] shadow-md', (f'wtc_screener_eur_etf_3p_fri_{lang}.png' if os.path.exists(f'wtc_screener_eur_etf_3p_fri_{lang}.png') else f'wtc_screener_eur_etf_{lang}.png'))}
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

    tone_warnings = _validate_copy_tone(all_copy)
    if tone_warnings:
        print("WARNING: Tone/jargon check fandt uoenskede ord i site_copy.json:")
        for w in tone_warnings:
            print(w)
    else:
        print("Tone check OK: 0 jargon-/trading-advarsler i site_copy.json.")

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

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from config import ADJUST_PRODUCTS



class ReportFormatter:
    @staticmethod
    def fn(v, dec=0):
        """Форматировать число"""
        if v is None:
            return "N/A"
        if dec == 0:
            return f"{int(v):,}".replace(',', ' ')
        return f"{v:,.{dec}f}".replace(',', ' ')

    @staticmethod
    def fc(curr, prev):
        """Форматировать изменение с эмодзи"""
        if curr is None or prev is None or prev == 0:
            return "—"
        ch = (curr - prev) / prev * 100
        if ch > 10:
            e = "🟢"
        elif ch > 0:
            e = "🔵"
        elif ch > -10:
            e = "🟡"
        else:
            e = "🔴"
        sign = '+' if ch > 0 else ''
        return f"{e} {sign}{ch:.1f}%"

    @staticmethod
    def build(o, g, f, y, a, op) -> str:
        """
        o = organic traffic
        g = google ads
        f = facebook ads
        y = yandex direct
        a = adjust total installs
        op = organic/paid installs breakdown
        """
        fn, fc = ReportFormatter.fn, ReportFormatter.fc

        yesterday = datetime.now() - timedelta(days=1)
        day_before = datetime.now() - timedelta(days=2)
        yesterday_str = yesterday.strftime('%d.%m.%Y')
        day_before_str = day_before.strftime('%d.%m.%Y')
        today_str = datetime.now().strftime('%d.%m.%Y')

        total_installs_yest = sum(
            a.get(f"{product['metric_prefix']}_yesterday", 0) or 0
            for product in ADJUST_PRODUCTS
        )
        total_installs_last = sum(
            a.get(f"{product['metric_prefix']}_last_week", 0) or 0
            for product in ADJUST_PRODUCTS
        )

        total_organic_yest = op.get('total_organic_yesterday', 0) or 0
        total_paid_yest = op.get('total_paid_yesterday', 0) or 0
        total_organic_last = op.get('total_organic_last_week', 0) or 0
        total_paid_last = op.get('total_paid_last_week', 0) or 0

        product_lines = []
        for product in ADJUST_PRODUCTS:
            prefix = product["metric_prefix"]
            product_lines.append(f"""<b>{product["display_name"]}:</b> {fn(a.get(f'{prefix}_yesterday'))} {fc(a.get(f'{prefix}_yesterday'), a.get(f'{prefix}_last_week'))}
   🌱 {fn(op.get(f'{prefix}_organic_yesterday'))} | 💰 {fn(op.get(f'{prefix}_paid_yesterday'))}
   👥 DAU: <b>{fn(a.get(f'{prefix}_dau_yesterday'))}</b>""")

        products_text = "\n\n".join(product_lines)

        return f"""
📊 <b>ЕЖЕДНЕВНЫЙ МАРКЕТИНГОВЫЙ ОТЧЁТ</b>
📅 {today_str}

━━━━━━━━━━━━━━━━━━━━

🌿 <b>ОРГАНИКА (GA4)</b> <i>({yesterday_str})</i>
👥 Пользователи: <b>{fn(o.get('yesterday_users'))}</b> {fc(o.get('yesterday_users'), o.get('last_week_users'))}
📱 Сессии: <b>{fn(o.get('yesterday_sessions'))}</b> {fc(o.get('yesterday_sessions'), o.get('last_week_sessions'))}

━━━━━━━━━━━━━━━━━━━━

🔵 <b>GOOGLE ADS</b> <i>({day_before_str}, задержка 24ч)</i>
👆 Клики: <b>{fn(g.get('yesterday_clicks'))}</b> {fc(g.get('yesterday_clicks'), g.get('last_week_clicks'))}
👁 Показы: <b>{fn(g.get('yesterday_impressions'))}</b>
💰 Расход: <b>${fn(g.get('yesterday_cost'), 2)}</b> {fc(g.get('yesterday_cost'), g.get('last_week_cost'))}

━━━━━━━━━━━━━━━━━━━━

🟣 <b>FACEBOOK ADS</b> <i>({yesterday_str})</i>
👆 Клики: <b>{fn(f.get('yesterday_clicks'))}</b> {fc(f.get('yesterday_clicks'), f.get('last_week_clicks'))}
👥 Охват: <b>{fn(f.get('yesterday_reach'))}</b>
💰 Расход: <b>${fn(f.get('yesterday_cost'), 2)}</b> {fc(f.get('yesterday_cost'), f.get('last_week_cost'))}

━━━━━━━━━━━━━━━━━━━━

🟡 <b>YANDEX DIRECT</b> <i>({yesterday_str})</i>
👆 Клики: <b>{fn(y.get('yesterday_clicks'))}</b> {fc(y.get('yesterday_clicks'), y.get('last_week_clicks'))}
👁 Показы: <b>{fn(y.get('yesterday_impressions'))}</b>
💰 Расход: <b>{fn(y.get('yesterday_cost'), 2)} $</b> {fc(y.get('yesterday_cost'), y.get('last_week_cost'))}

━━━━━━━━━━━━━━━━━━━━

📲 <b>УСТАНОВКИ ПРИЛОЖЕНИЙ (Adjust)</b> <i>({yesterday_str})</i>

📥 <b>Всего: {fn(total_installs_yest)}</b> {fc(total_installs_yest, total_installs_last)}
   🌱 Organic: <b>{fn(total_organic_yest)}</b> {fc(total_organic_yest, total_organic_last)}
   💰 Paid: <b>{fn(total_paid_yest)}</b> {fc(total_paid_yest, total_paid_last)}

┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈

{products_text}

━━━━━━━━━━━━━━━━━━━━

📈 <i>Графики трендов ниже</i>
""".strip()



class DigestFormatter:
    """Форматтер для утреннего дайджеста."""

    @staticmethod
    def fn(v, dec=0):
        if v is None:
            return "N/A"
        if dec == 0:
            return f"{int(v):,}".replace(',', ' ')
        return f"{v:,.{dec}f}".replace(',', ' ')

    @staticmethod
    def fc_short(curr, prev) -> str:
        """Компактное изменение с эмодзи для дайджеста."""
        if curr is None or prev is None or prev == 0:
            return ""
        ch = (curr - prev) / prev * 100
        if ch > 10:
            e = "🟢"
        elif ch > 0:
            e = "🔵"
        elif ch > -10:
            e = "🟡"
        else:
            e = "🔴"
        sign = '+' if ch > 0 else ''
        return f"{e} {sign}{ch:.1f}%"

    @staticmethod
    def build(
        google_cost: Optional[float],
        facebook_cost: Optional[float],
        yandex_cost: Optional[float],
        total_installs: int,
        organic_installs: int,
        paid_installs: int,
        organic_users_ga4: Optional[int],
        adjust_summary: Dict,
        adjust_prev_week: Dict,
        report_date: Optional[datetime] = None,
    ) -> str:
        """
        Компактный дайджест для утренней рассылки.

        adjust_summary: словарь с полями вида product_a_yesterday
        adjust_prev_week: словарь с полями вида product_a_last_week
        """
        fn = DigestFormatter.fn
        fc = DigestFormatter.fc_short

        if report_date is None:
            report_date = datetime.now() - timedelta(days=1)
        date_str = report_date.strftime('%d.%m.%Y')

        total_cost = (google_cost or 0) + (facebook_cost or 0)
        g_str = f"${fn(google_cost, 2)}" if google_cost else "N/A"
        f_str = f"${fn(facebook_cost, 2)}" if facebook_cost else "N/A"
        y_str = f"{fn(yandex_cost, 2)}$" if yandex_cost else "N/A"

        users_str = fn(organic_users_ga4) if organic_users_ga4 else "N/A"
        product_lines = []
        for product in ADJUST_PRODUCTS:
            prefix = product["metric_prefix"]
            current = adjust_summary.get(f"{prefix}_yesterday") or 0
            previous = adjust_prev_week.get(f"{prefix}_last_week") or 0
            product_lines.append(f"{product['display_name']}: <b>{fn(current)}</b> {fc(current, previous)}")

        products_text = "\n\n".join(product_lines)

        return f"""📈 <b> Дайджест за {date_str}</b>

КЛЮЧЕВЫЕ ЦИФРЫ⬇️ 

💰 Общий расход: <b>${fn(total_cost, 2)}</b> (Google: {g_str} | Facebook: {f_str} | Yandex: {y_str})

📥 Установки: <b>{fn(total_installs)}</b> (🌱 Organic: {fn(organic_installs)} | 💰 Paid: {fn(paid_installs)})

👥 Органика (GA4): <b>{users_str}</b> users


Продукты (installs vs прошлая неделя)⬇️

{products_text}

📈 Графики ниже""".strip()


class ProductFormatter:
    """Форматтер для раздела «Продукты» — кампании."""

    @staticmethod
    def fn(v, dec=0):
        if v is None:
            return "N/A"
        if dec == 0:
            return f"{int(v):,}".replace(',', ' ')
        return f"{v:,.{dec}f}".replace(',', ' ')

    @staticmethod
    def build_campaigns(product_display, fb_campaigns, g_campaigns, days,
                        fb_current, fb_previous, g_current, g_previous,
                        period_label=None):
        """Форматирует отчёт по кампаниям с ИТОГО по каждому каналу отдельно."""
        fn = ReportFormatter.fn
        fc = ReportFormatter.fc
        
        from datetime import datetime, timedelta
        end_date = datetime.now() - timedelta(days=1)
        start_date = datetime.now() - timedelta(days=days)
        prev_end = datetime.now() - timedelta(days=days + 1)
        prev_start = datetime.now() - timedelta(days=days * 2)
        period_str = f"{start_date.strftime('%d.%m')}–{end_date.strftime('%d.%m')} vs {prev_start.strftime('%d.%m')}–{prev_end.strftime('%d.%m')}"
        
        parts = []
        label = period_label or f"последние {days} дней"
        header = f"✳️  {product_display} — Активные кампании ({label})\n"
        parts.append(header)
        
        parts.append(f"📣 <b>Facebook Ads ({len(fb_campaigns)} кампаний):</b>\n")
        if fb_campaigns:
            for i, c in enumerate(fb_campaigns, 1):
                emoji_num = f"{i}️⃣" if i <= 9 else f"{i}."
                parts.append(f"""{emoji_num} {c['campaign_name']}
   💰 Spend: ${fn(c.get('spend'), 2)}
   👆 Clicks: {fn(c.get('clicks'))} | 👁 Impressions: {fn(c.get('impressions'))}
   👥 Reach: {fn(c.get('reach'))} | 🔄 Frequency: {fn(c.get('frequency'), 2)}
   📊 CPC: ${fn(c.get('cpc'), 2)} | CPM: ${fn(c.get('cpm'), 2)} | CTR: {fn(c.get('ctr'), 2)}%
""")
            fb_spend_cur = fb_current.get('total_spend', 0) or 0
            fb_spend_prev = fb_previous.get('total_spend', 0) or 0
            fb_clicks_cur = fb_current.get('total_clicks', 0) or 0
            fb_clicks_prev = fb_previous.get('total_clicks', 0) or 0
            parts.append(f"""📊 <b>Итого Facebook ({label}):</b>
💰 Spend: ${fn(fb_spend_cur, 2)} {fc(fb_spend_cur, fb_spend_prev)}
👆 Clicks: {fn(fb_clicks_cur)} {fc(fb_clicks_cur, fb_clicks_prev)}

📅 {period_str}
""")
        else:
            parts.append("Нет активных кампаний в Facebook Ads\n")
        
        parts.append("━━━━━━━━━━━━━━━━━━━━\n")
        
        parts.append(f"📣 <b>Google Ads ({len(g_campaigns)} кампаний):</b>\n")
        if g_campaigns:
            for i, c in enumerate(g_campaigns, 1):
                emoji_num = f"{i}️⃣" if i <= 9 else f"{i}."
                parts.append(f"""{emoji_num} {c['campaign_name']}
   💰 Cost: ${fn(c.get('cost_usd'), 2)}
   👆 Clicks: {fn(c.get('clicks'))} | 👁 Impressions: {fn(c.get('impressions'))}
   📊 CPC: ${fn(c.get('cpc'), 2)} | CPM: ${fn(c.get('cpm'), 2)} | CTR: {fn(c.get('ctr'), 2)}%
   🎯 Conversions: {fn(c.get('conversions'))}
""")
            g_spend_cur = g_current.get('total_spend', 0) or 0
            g_spend_prev = g_previous.get('total_spend', 0) or 0
            g_clicks_cur = g_current.get('total_clicks', 0) or 0
            g_clicks_prev = g_previous.get('total_clicks', 0) or 0
            parts.append(f"""📊 <b>Итого Google Ads ({label}):</b>
💰 Spend: ${fn(g_spend_cur, 2)} {fc(g_spend_cur, g_spend_prev)}
👆 Clicks: {fn(g_clicks_cur)} {fc(g_clicks_cur, g_clicks_prev)}

📅 {period_str}
""")
        else:
            parts.append("Нет активных кампаний в Google Ads\n")
        
        if not fb_campaigns and not g_campaigns:
            return [f"❌ Нет активных кампаний по {product_display} за последние {days} дней"]
        
        text = "\n".join(parts)
        if len(text) <= 4096:
            return [text]
        
        messages = []
        current = ""
        for part in parts:
            if len(current) + len(part) > 4000:
                messages.append(current)
                current = part
            else:
                current += "\n" + part
        if current:
            messages.append(current)
        return messages
        
    @staticmethod
    def _num_emoji(n: int) -> str:
        """Числовой эмодзи для нумерации кампаний."""
        emojis = ['1️⃣', '2️⃣', '3️⃣', '4️⃣', '5️⃣', '6️⃣', '7️⃣', '8️⃣', '9️⃣', '🔟']
        if 1 <= n <= len(emojis):
            return emojis[n - 1]
        return f"{n}."

    @staticmethod
    def _split_messages(lines: List[str], limit: int = 4096) -> List[str]:
        """Разбивает список строк на сообщения, не превышающие лимит."""
        messages = []
        current = ""
        for line in lines:
            if len(current) + len(line) + 1 > limit:
                if current.strip():
                    messages.append(current.strip())
                current = line + "\n"
            else:
                current += line + "\n"
        if current.strip():
            messages.append(current.strip())
        return messages if messages else ["Нет данных."]

    @staticmethod
    def no_campaigns(product_display: str, days: int = 7) -> str:
        return f"Нет активных кампаний по <b>{product_display}</b> за последние {days} дней."

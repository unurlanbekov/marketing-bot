import io
from typing import Dict, List

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.ticker as ticker
import numpy as np



class ChartGenerator:
    @staticmethod
    def create_line_chart(data: List[Dict], x: str, y_list: List[str], title: str, labels: List[str] = None) -> io.BytesIO:
        if not data:
            return None
        plt.style.use('seaborn-v0_8-whitegrid')
        fig, ax = plt.subplots(figsize=(10, 5))
        dates = [r[x] for r in data]
        colors = ['#2E86AB', '#A23B72', '#F18F01', '#C73E1D']
        for i, y in enumerate(y_list):
            vals = [r.get(y, 0) or 0 for r in data]
            label = labels[i] if labels else y
            ax.plot(dates, vals, marker='o', linewidth=2, markersize=4, color=colors[i % len(colors)], label=label)
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d.%m'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=2))
        plt.xticks(rotation=45)
        ax.set_title(title, fontsize=14, fontweight='bold', pad=15)
        ax.legend(loc='upper left')
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        buf.seek(0)
        plt.close()
        return buf

    @staticmethod
    def create_dual_axis_chart(data: List[Dict], x: str, y1: str, y2: str, title: str,
                                label1: str = 'Клики', label2: str = 'Показы') -> io.BytesIO:
        """График с двумя осями Y - для кликов и показов"""
        if not data:
            return None
        plt.style.use('seaborn-v0_8-whitegrid')
        fig, ax1 = plt.subplots(figsize=(10, 5))

        dates = [r[x] for r in data]
        vals1 = [r.get(y1, 0) or 0 for r in data]
        vals2 = [r.get(y2, 0) or 0 for r in data]

        color1 = '#2E86AB'
        ax1.set_ylabel(label1, color=color1, fontsize=11)
        line1 = ax1.plot(dates, vals1, marker='o', linewidth=2, markersize=4, color=color1, label=label1)
        ax1.tick_params(axis='y', labelcolor=color1)
        ax1.xaxis.set_major_formatter(mdates.DateFormatter('%d.%m'))
        ax1.xaxis.set_major_locator(mdates.DayLocator(interval=2))
        plt.xticks(rotation=45)

        ax2 = ax1.twinx()
        color2 = '#A23B72'
        ax2.set_ylabel(label2, color=color2, fontsize=11)
        line2 = ax2.plot(dates, vals2, marker='s', linewidth=2, markersize=4, color=color2, label=label2, linestyle='--')
        ax2.tick_params(axis='y', labelcolor=color2)

        # Легенда
        lines = line1 + line2
        labels_list = [l.get_label() for l in lines]
        ax1.legend(lines, labels_list, loc='upper left')

        ax1.set_title(title, fontsize=14, fontweight='bold', pad=15)
        ax1.grid(True, alpha=0.3)
        plt.tight_layout()

        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        buf.seek(0)
        plt.close()
        return buf

    @staticmethod
    def create_organic_paid_chart(data: List[Dict], title: str = 'Установки: Organic vs Paid') -> io.BytesIO:
        """График organic vs paid installs (общий)"""
        if not data:
            return None
        plt.style.use('seaborn-v0_8-whitegrid')
        fig, ax = plt.subplots(figsize=(10, 5))

        dates = [r['date'] for r in data]
        organic = [r.get('organic_installs', 0) or 0 for r in data]
        paid = [r.get('paid_installs', 0) or 0 for r in data]

        ax.plot(dates, organic, marker='o', linewidth=2.5, markersize=5,
                color='#27AE60', label='Organic', linestyle='-')

        ax.plot(dates, paid, marker='s', linewidth=2.5, markersize=5,
                color='#E74C3C', label='Paid', linestyle='--')

        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d.%m'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=2))
        plt.xticks(rotation=45)
        ax.set_title(title, fontsize=14, fontweight='bold', pad=15)
        ax.legend(loc='upper left')
        ax.grid(True, alpha=0.3)

        # Формат чисел на оси Y
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: format(int(x), ',')))

        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        buf.seek(0)
        plt.close()
        return buf

    @staticmethod
    def create_product_organic_paid_chart(data: List[Dict], product: str) -> io.BytesIO:
        """График organic vs paid для ОДНОГО продукта"""
        if not data:
            return None

        product_data = [r for r in data if r.get('product') == product]
        if not product_data:
            return None

        plt.style.use('seaborn-v0_8-whitegrid')
        fig, ax = plt.subplots(figsize=(10, 5))

        dates = [r['date'] for r in product_data]
        organic = [r.get('organic_installs', 0) or 0 for r in product_data]
        paid = [r.get('paid_installs', 0) or 0 for r in product_data]

        ax.plot(dates, organic, marker='o', linewidth=2.5, markersize=6,
                color='#27AE60', label='Organic', linestyle='-')

        ax.plot(dates, paid, marker='s', linewidth=2.5, markersize=6,
                color='#E74C3C', label='Paid', linestyle='--')

        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d.%m'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=2))
        plt.xticks(rotation=45)
        ax.set_title(f'{product}: Organic vs Paid', fontsize=14, fontweight='bold', pad=15)
        ax.legend(loc='upper left')
        ax.grid(True, alpha=0.3)

        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: format(int(x), ',')))

        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        buf.seek(0)
        plt.close()
        return buf

    @staticmethod
    def create_multi_product_chart(data: List[Dict], date_f: str, prod_f: str, val_f: str, title: str) -> io.BytesIO:
        if not data:
            return None
        plt.style.use('seaborn-v0_8-whitegrid')
        fig, ax = plt.subplots(figsize=(10, 5))
        products = {}
        for r in data:
            p = r[prod_f]
            products.setdefault(p, {'d': [], 'v': []})
            products[p]['d'].append(r[date_f])
            products[p]['v'].append(r.get(val_f, 0) or 0)
        colors = ['#2E86AB', '#A23B72', '#F18F01', '#C73E1D']
        for i, (p, v) in enumerate(products.items()):
            ax.plot(v['d'], v['v'], marker='o', linewidth=2, markersize=4, color=colors[i % len(colors)], label=p)
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d.%m'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=2))
        plt.xticks(rotation=45)
        ax.set_title(title, fontsize=14, fontweight='bold', pad=15)
        ax.legend(loc='upper left')
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        buf.seek(0)
        plt.close()
        return buf



class DigestChartGenerator:
    """Графики для утреннего дайджеста."""

    @staticmethod
    def create_products_installs_line(adjust_daily_data: List[Dict]) -> io.BytesIO:
        if not adjust_daily_data:
            return None

        plt.style.use('seaborn-v0_8-whitegrid')
        fig, ax = plt.subplots(figsize=(11, 5.5))
        fig.patch.set_facecolor('#FAFBFC')
        ax.set_facecolor('#FAFBFC')

        products: dict = {}
        for row in adjust_daily_data:
            p = row.get('product', 'Unknown')
            products.setdefault(p, {'dates': [], 'installs': []})
            products[p]['dates'].append(row['date'])
            products[p]['installs'].append(row.get('installs', 0) or 0)

        colors = {
            'Product A': '#3B82F6', 'Product B': '#8B5CF6',
            'Product C': '#F59E0B', 'Product D': '#EF4444',
        }
        fallback = ['#3B82F6', '#8B5CF6', '#F59E0B', '#EF4444', '#10B981', '#EC4899', '#6366F1', '#14B8A6']

        for i, (product, vals) in enumerate(sorted(products.items())):
            color = colors.get(product, fallback[i % len(fallback)])
            ax.plot(vals['dates'], vals['installs'],
                    marker='o', linewidth=2.5, markersize=7, color=color, label=product,
                    zorder=3, markerfacecolor='white', markeredgecolor=color, markeredgewidth=2)
            ax.fill_between(vals['dates'], vals['installs'], alpha=0.07, color=color)

        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d.%m'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=1))
        plt.xticks(rotation=0, fontsize=10)
        ax.tick_params(axis='y', labelsize=10)
        ax.set_title('Установки по продуктам — 7 дней', fontsize=16, fontweight='bold', pad=18, color='#1E293B')
        ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=False,
                  fontsize=10, framealpha=0.7, edgecolor='#E2E8F0', ncol=2,
                  bbox_to_anchor=(0.01, 0.98))
        ax.grid(True, alpha=0.15, linestyle='--', color='#94A3B8')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#CBD5E1')
        ax.spines['bottom'].set_color('#CBD5E1')
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: format(int(x), ',')))

        plt.tight_layout(pad=1.5)
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight', facecolor=fig.get_facecolor())
        buf.seek(0)
        plt.close()
        return buf

    @staticmethod
    def create_organic_vs_paid_stacked_bar(organic_paid_daily_data: List[Dict]) -> io.BytesIO:
        if not organic_paid_daily_data:
            return None

        plt.style.use('seaborn-v0_8-whitegrid')
        fig, ax = plt.subplots(figsize=(11, 5.5))
        fig.patch.set_facecolor('#FAFBFC')
        ax.set_facecolor('#FAFBFC')

        dates = [r['date'] for r in organic_paid_daily_data]
        organic = [r.get('organic_installs', 0) or 0 for r in organic_paid_daily_data]
        paid = [r.get('paid_installs', 0) or 0 for r in organic_paid_daily_data]
        totals = [o + p for o, p in zip(organic, paid)]

        x = np.arange(len(dates))
        width = 0.55

        ax.bar(x, organic, width, label='Organic', color='#3B82F6', edgecolor='white', linewidth=0.5, zorder=3)
        ax.bar(x, paid, width, bottom=organic, label='Paid', color='#F97316', edgecolor='white', linewidth=0.5, zorder=3)

        max_total = max(totals) if totals else 1
        for i, (o, p, total) in enumerate(zip(organic, paid, totals)):
            if total > 0:
                ax.text(i, total + max_total * 0.02, f'{total:,}',
                        ha='center', va='bottom', fontsize=9, fontweight='bold', color='#475569')
                org_pct = o / total * 100
                if o > max_total * 0.08:  # показываем только если сегмент достаточно высокий
                    ax.text(i, o / 2, f'{org_pct:.1f}%',
                            ha='center', va='center', fontsize=9, fontweight='bold', color='white')
                paid_pct = p / total * 100
                if p > max_total * 0.08:
                    ax.text(i, o + p / 2, f'{paid_pct:.1f}%',
                            ha='center', va='center', fontsize=9, fontweight='bold', color='white')

        date_labels = [d.strftime('%d.%m') if hasattr(d, 'strftime') else str(d) for d in dates]
        ax.set_xticks(x)
        ax.set_xticklabels(date_labels, rotation=0, fontsize=10)
        ax.tick_params(axis='y', labelsize=10)
        ax.set_title('Organic vs Paid — 7 дней', fontsize=16, fontweight='bold', pad=18, color='#1E293B')
        ax.set_ylabel('Installations', fontsize=11, color='#64748B', labelpad=15)
        ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=False,
                  fontsize=10, framealpha=0.7, edgecolor='#E2E8F0',
                  bbox_to_anchor=(0.01, 0.98))
        ax.grid(True, axis='y', alpha=0.15, linestyle='--', color='#94A3B8')
        ax.grid(False, axis='x')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#CBD5E1')
        ax.spines['bottom'].set_color('#CBD5E1')
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: format(int(x), ',')))

        plt.tight_layout(pad=1.5)
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight', facecolor=fig.get_facecolor())
        buf.seek(0)
        plt.close()
        return buf

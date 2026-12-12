import re
import pandas as pd
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data" / "financial_data.csv"
LATEST_YEAR = 2025

COMPANIES = {"microsoft": "Microsoft", "msft": "Microsoft",
             "tesla": "Tesla", "tsla": "Tesla",
             "apple": "Apple", "aapl": "Apple"}

# metric -> (column name, display name, keywords that trigger it)
METRICS = {
    "revenue":     ("Total Revenue", "total revenue", ["revenue", "sales", "turnover"]),
    "net_income":  ("Net Income", "net income", ["net income", "profit", "earnings"]),
    "assets":      ("Total Assets", "total assets", ["asset"]),
    "liabilities": ("Total Liabilities", "total liabilities", ["liabilit", "debt"]),
    "cash_flow":   ("Operating Cash Flow", "operating cash flow", ["cash flow", "cash", "ocf"]),
}

FISCAL_NOTE = ("Note: fiscal years end in Sept (Apple), June (Microsoft) and Dec (Tesla), "
               "so 'FY2025' covers slightly different months for each company.")

HELP_TEXT = """I can answer questions about Microsoft, Tesla and Apple (FY2023-FY2025). Try:
  1. What is the total revenue?
  2. How has net income changed over the last year?
  3. What is Tesla's profit margin?
  4. Compare the companies by total assets
  5. Give me a financial health summary of Apple
You can also ask about total assets, liabilities, or operating cash flow,
name a year (e.g. "Apple revenue in 2023"), or ask a follow-up like "what about Microsoft?".
Type 'help' to see this again or 'quit' to exit."""


def money(millions):
    """Format a value given in USD millions, e.g. 281724 -> $281.7B."""
    if abs(millions) >= 1000:
        return f"${millions / 1000:,.1f}B"
    return f"${millions:,.0f}M"


def pct_change(new, old):
    return (new - old) / old * 100


def direction(p):
    return "increased" if p >= 0 else "decreased"


class FinancialChatbot:
    def __init__(self, data_file=DATA_FILE):
        self.df = pd.read_csv(data_file)
        self.df["Net Margin"] = self.df["Net Income"] / self.df["Total Revenue"] * 100
        self.df["Liab/Assets"] = self.df["Total Liabilities"] / self.df["Total Assets"] * 100
        # Conversation state (remembers the last topic for follow-up questions)
        self.state = {"company": None, "metric": None, "year": None}

    # ---------- data retrieval ----------
    def _get(self, company, year, column):
        row = self.df[(self.df["Company"] == company) & (self.df["Fiscal Year"] == year)]
        return float(row[column].iloc[0])

    # ---------- parsing the user's question ----------
    @staticmethod
    def _find_companies(q):
        found = []
        for key, name in COMPANIES.items():
            if re.search(rf"\b{key}\b", q) and name not in found:
                found.append(name)
        return found

    @staticmethod
    def _find_year(q):
        m = re.search(r"\b(20(?:23|24|25))\b", q)
        if m:
            return int(m.group(1))
        m = re.search(r"\bfy\s?(23|24|25)\b", q)
        if m:
            return 2000 + int(m.group(1))
        return None

    @staticmethod
    def _find_metric(q):
        for key, (_, _, words) in METRICS.items():
            if any(w in q for w in words):
                return key
        return None

    # ---------- main entry point ----------
    def respond(self, user_query):
        q = user_query.lower().strip().replace("'s", "")
        if not q:
            return "Please type a question, or 'help' to see what I can answer."

        if q in ("help", "?", "menu", "what can you do"):
            return HELP_TEXT
        if re.search(r"\b(hi|hello|hey)\b", q) and len(q.split()) <= 3:
            return "Hello! I'm the GFC financial assistant.\n" + HELP_TEXT

        companies = self._find_companies(q)
        year = self._find_year(q)
        metric = self._find_metric(q)
        is_followup = bool(re.match(r"^(what about|how about|and|what of)\b", q)) and metric is None

        # --- intent detection (order matters) ---
        wants_summary = any(w in q for w in ["health", "summary", "summarize", "summarise", "overview", "how is", "how are"])
        wants_margin = "margin" in q
        wants_growth = any(w in q for w in ["grow", "growth", "changed", "change", "trend", "increase", "decrease", "year over year", "yoy", "cagr"])
        wants_compare = any(w in q for w in ["compare", "comparison", " vs", "versus", "highest", "lowest", "best", "biggest", "largest", "which company", "rank"])

        # Follow-up handling using remembered state
        if is_followup and companies and self.state["metric"]:
            metric = self.state["metric"]
            year = year or self.state["year"]
        if metric is None and not (wants_summary or wants_margin) and self.state["metric"] and \
                (companies or year) and not wants_compare:
            metric = self.state["metric"]
        if not wants_growth:
            year = year or LATEST_YEAR

        # --- route to the right handler ---
        if wants_summary:
            return self._summary(companies, year or LATEST_YEAR)
        if wants_margin:
            return self._margin(companies, year or LATEST_YEAR)
        if wants_compare:
            return self._compare(companies, metric or "revenue", year or LATEST_YEAR)
        if wants_growth:
            return self._growth(companies, metric or "net_income", year)
        if metric:
            return self._metric_value(companies, metric, year or LATEST_YEAR)
        return self._fallback()

    # ---------- handlers ----------
    def _targets(self, companies):
        return companies if companies else ["Microsoft", "Tesla", "Apple"]

    def _metric_value(self, companies, metric, year):
        col, label, _ = METRICS[metric]
        self.state.update(metric=metric, year=year, company=companies[0] if len(companies) == 1 else None)
        lines = [f"{c}'s {label} in FY{year} stood at {money(self._get(c, year, col))}." for c in self._targets(companies)]
        extra = "" if companies else "\n" + FISCAL_NOTE
        return "\n".join(lines) + extra + f"\nTip: ask 'how has {label} changed?' to see the trend."

    def _growth(self, companies, metric, year):
        col, label, _ = METRICS[metric]
        self.state.update(metric=metric, company=companies[0] if len(companies) == 1 else None)
        end = year or LATEST_YEAR
        start = end - 1
        if start < 2023:
            return f"I only have data from FY2023, so I can compare FY2024 vs FY2023 or FY2025 vs FY2024 (not FY{end} vs earlier)."
        self.state["year"] = end
        lines = []
        for c in self._targets(companies):
            old, new = self._get(c, start, col), self._get(c, end, col)
            p = pct_change(new, old)
            lines.append(f"{c}: {label} {direction(p)} {abs(p):.1f}% from {money(old)} (FY{start}) to {money(new)} (FY{end}).")
        return "\n".join(lines) + f"\nTip: try 'compare the companies by {label}'."

    def _margin(self, companies, year):
        self.state.update(metric="net_income", year=year, company=companies[0] if len(companies) == 1 else None)
        lines = []
        for c in self._targets(companies):
            m = self._get(c, year, "Net Margin")
            lines.append(f"{c}'s net profit margin in FY{year} was {m:.1f}% (it keeps about ${m:.0f} of every $100 of sales as profit).")
        return "\n".join(lines) + "\nTip: ask 'give me a financial health summary of Tesla'."

    def _compare(self, companies, metric, year):
        col, label, _ = METRICS[metric]
        names = companies if len(companies) >= 2 else ["Microsoft", "Tesla", "Apple"]
        self.state.update(metric=metric, year=year, company=None)
        vals = sorted(((c, self._get(c, year, col)) for c in names), key=lambda x: -x[1])
        lines = [f"Ranking by {label}, FY{year}:"]
        lines += [f"  {i}. {c}: {money(v)}" for i, (c, v) in enumerate(vals, 1)]
        lines.append(f"{vals[0][0]} is highest; {vals[-1][0]} is lowest.")
        lines.append(FISCAL_NOTE)
        return "\n".join(lines)

    def _summary(self, companies, year):
        if not companies:
            return "Which company? I can summarise Microsoft, Tesla or Apple (e.g. 'financial health summary of Apple')."
        out = []
        for c in companies:
            rev, ni = self._get(c, year, "Total Revenue"), self._get(c, year, "Net Income")
            prev_rev, prev_ni = self._get(c, year - 1, "Total Revenue"), self._get(c, year - 1, "Net Income")
            margin, lev = self._get(c, year, "Net Margin"), self._get(c, year, "Liab/Assets")
            cfo = self._get(c, year, "Operating Cash Flow")
            rg, ng = pct_change(rev, prev_rev), pct_change(ni, prev_ni)
            lev_word = "high" if lev > 70 else "moderate" if lev > 45 else "low"
            out.append(
                f"{c} - FY{year} snapshot\n"
                f"  Revenue: {money(rev)} ({rg:+.1f}% YoY)\n"
                f"  Net income: {money(ni)} ({ng:+.1f}% YoY), net margin {margin:.1f}%\n"
                f"  Operating cash flow: {money(cfo)}\n"
                f"  Liabilities are {lev:.0f}% of assets ({lev_word} leverage)")
        self.state.update(company=companies[0] if len(companies) == 1 else None)
        return "\n\n".join(out)

    def _fallback(self):
        return ("Sorry, I didn't understand that. I can answer questions about revenue, net income, "
                "profit margin, assets, liabilities, cash flow, growth and comparisons for "
                "Microsoft, Tesla and Apple. Type 'help' for example questions.")


def main():
    bot = FinancialChatbot()
    print("=" * 62)
    print(" GFC Financial Chatbot  |  Microsoft, Tesla & Apple (FY2023-25)")
    print("=" * 62)
    print(HELP_TEXT)
    while True:
        try:
            q = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBot: Goodbye!")
            break
        if q.lower() in ("quit", "exit", "bye", "q"):
            print("Bot: Goodbye! Thanks for using the GFC Financial Chatbot.")
            break
        print("Bot:", bot.respond(q))


if __name__ == "__main__":
    main()

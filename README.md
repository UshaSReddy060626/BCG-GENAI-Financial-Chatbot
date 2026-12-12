# GFC Financial Chatbot

A Python project that turns the annual reports (10-K filings) of **Microsoft, Apple and Tesla** into plain-English financial answers. It has two parts: a **data analysis notebook** (pandas) and a **rule-based command-line chatbot** that answers questions from the cleaned data.

Built for the **BCG GenAI Job Simulation on Forage** (fictional client: Global Finance Corp.).

![Chatbot demo](images/chatbot_demo_combined.png)

## Project structure

```
gfc-financial-chatbot/
├── chatbot.py                 # the chatbot
├── test_chatbot.py            # 13 automated tests
├── test_results.txt           # output of the tests
├── requirements.txt           # pandas
├── data/
│   └── financial_data.csv     # FY2023-FY2025 figures, USD millions
├── notebooks/
│   └── GFC_Financial_Analysis.ipynb   # data validation, ratios, charts, findings
└── images/
    └── chatbot_demo_combined.png
```

## Part 1: Data analysis (`notebooks/GFC_Financial_Analysis.ipynb`)

- **Data:** revenue, net income, total assets, total liabilities and operating cash flow for FY2023-FY2025, taken from each company's 10-K and checked against SEC filings and company earnings releases.
- **Cleaning and validation:** missing values, duplicates, and assets-vs-liabilities sanity checks.
- **Feature engineering:** YoY growth, CAGR, net margin, debt-to-asset, debt-to-equity, ROA, ROE and cash conversion.
- **Outputs:** trend charts, a written financial-health summary, and AI-ready CSVs (wide, long and "fact sentence" formats).

### Key findings

| Company | Revenue CAGR (FY23-25) | Net margin (FY25) | Liabilities / assets (FY25) | Takeaway |
|---|---|---|---|---|
| Microsoft | ~15% | ~36% | ~45% | Fast growth, expanding margins, healthy balance sheet |
| Apple | ~4% | ~27% | ~79% | Very profitable and cash-rich, but the most leveraged |
| Tesla | ~-1% | ~4% | ~40% | Strong balance sheet, falling profitability |

## Part 2: The chatbot (`chatbot.py`)

### How to run

```
pip install -r requirements.txt
python chatbot.py          # start chatting (type 'quit' to exit)
python test_chatbot.py     # run the automated tests -> writes test_results.txt
```

Requires Python 3.9+.

### Example questions

| # | Example question | Response |
|---|---|---|
| 1 | What is the total revenue? | Revenue for all three companies (or one if named) |
| 2 | How has net income changed over the last year? | YoY % change with start and end values |
| 3 | What is Tesla's profit margin? | Net margin with a plain-English explanation |
| 4 | Compare the companies by total assets | Ranked comparison (works for any metric) |
| 5 | Give me a financial health summary of Apple | Revenue, income, cash flow and leverage snapshot |

Also supported: total assets, liabilities and operating cash flow; picking a year ("Apple revenue in 2023"); follow-ups such as "What about Tesla?"; `help` and `quit`.

### How it works

1. **Data layer:** pandas loads the CSV; net margin and liabilities-to-assets are derived on load.
2. **Rule-based logic:** the question is lower-cased, then keyword and regex rules detect the *company*, *year*, *metric* and *intent* (summary, margin, compare, growth or value lookup). An if/elif chain routes the question to the matching handler, which retrieves the exact figures and returns a plain-English answer.
3. **State management:** the bot remembers the last metric and year, so follow-up questions work.
4. **Error handling:** unrecognised or empty input gets a friendly message with guidance. Requests outside the data range (for example growth before FY2024) get a clear explanation.
5. **Interactive design:** answers end with a suggested next question, and comparisons include a note that fiscal year-ends differ between companies.

### Testing

`test_chatbot.py` runs 13 tests covering every question type, follow-ups, unknown questions and empty input. All 13 pass (see `test_results.txt`).

## Limitations

- **Rule-based:** it matches keywords, not meaning. Unusual phrasing or multi-part questions may not be understood (it then says so and suggests valid questions).
- **Small, static dataset:** 3 companies x 3 fiscal years x 5 metrics, with no quarterly (10-Q) data and no real-time updates.
- **Fiscal years differ:** Apple ends in September, Microsoft in June and Tesla in December, so "FY2025" covers different months for each.
- **Tesla net income** is *attributable to common stockholders*, as originally reported in each year's 10-K. Apple's FY2024 net income includes a one-time tax charge of about $10B.
- **Short memory:** it remembers only the last metric and year.

## Next steps

- NLP intent classification instead of keyword rules
- An LLM with retrieval over the full 10-K text
- A web interface (Flask or Streamlit)
- Live data from SEC EDGAR, plus 10-Q quarterly data

## Disclaimer

This project was built for educational purposes as part of the BCG GenAI Job Simulation on Forage. It is not affiliated with or endorsed by BCG, Forage, Microsoft, Apple or Tesla. Financial data comes from public SEC filings. Nothing here is investment advice.
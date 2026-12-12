from chatbot import FinancialChatbot

bot = FinancialChatbot()
# (query, text that must appear in the reply)
TESTS = [
    ("What is the total revenue?", "Microsoft's total revenue in FY2025 stood at $281.7B"),
    ("How has net income changed over the last year?", "Tesla: net income decreased 46.8%"),
    ("What is Tesla's profit margin?", "4.0%"),
    ("Compare the companies by total assets", "1. Microsoft: $619.0B"),
    ("Give me a financial health summary of Apple", "Apple - FY2025 snapshot"),
    ("Apple revenue in 2023", "$383.3B"),
    ("What are Microsoft's liabilities?", "$275.5B"),
    ("Which company has the highest operating cash flow?", "1. Microsoft: $136.2B"),
    ("What about Tesla?", "Tesla's operating cash flow"),          # follow-up uses state
    ("Tesla net income growth in 2024", "decreased 52.5%"),
    ("What's the weather today?", "Sorry, I didn't understand"),     # error handling
    ("", "Please type a question"),
    ("help", "Try:"),
]

lines, passed = [], 0
for q, expected in TESTS:
    ans = bot.respond(q)
    ok = expected in ans
    passed += ok
    lines.append(f"[{'PASS' if ok else 'FAIL'}] You: {q!r}\n       Bot: {ans}\n")
lines.append(f"RESULT: {passed}/{len(TESTS)} tests passed")
report = "\n".join(lines)
print(report)
open("test_results.txt", "w", encoding="utf-8").write(report)

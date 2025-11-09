# Quick Start Guide

Get up and running with the Financial Document Analyzer in 5 minutes!

## Prerequisites

- Python 3.8 or higher
- Financial documents (PDF or Excel) in `data/financial_documents/`

## Installation

### Option 1: Automated Setup (Recommended)

```bash
chmod +x setup.sh
./setup.sh
```

### Option 2: Manual Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Verify data directory exists
ls data/financial_documents/
```

## Quick Test

Run the example queries to verify everything works:

```bash
python main.py
```

You should see:
1. ✓ Document loading (PDF and Excel files)
2. ✓ RAG indexing pipeline (chunking, embeddings, vector store)
3. ✓ Agent initialization
4. ✓ Processing of 4 example queries (2 direct Q&A, 2 multi-step calculations)

## Your First Query

Try interactive mode:

```bash
python main.py --interactive
```

Then ask a question:
```
❓ Your question: What is the total revenue mentioned in the documents?
```

## Example Queries to Try

### Direct Q&A (Simple Factual Questions)
```
- What was the total revenue?
- What are the main products mentioned?
- What is the company name in the financial report?
- When is the fiscal year end date?
```

### Multi-Step Calculations (Complex Questions)
```
- What was the revenue and what were the expenses? Calculate the profit margin.
- Find the revenue in Q1 and Q2. What is the percentage change?
- What is the total assets and total liabilities? Calculate the equity.
- Compare gross profit and net income. What is the difference?
```

## Understanding the Output

When you run a query, you'll see:

```
================================================================================
Financial Document Agent - Processing Query
================================================================================

❓ Question: What is the total revenue?

🔀 Router Node: Analyzing question...
   Question: What is the total revenue?
   ✓ Routed to: DIRECT Q&A

📚 RAG Retrieval Node: Processing...
   ✓ Retrieved 4 relevant documents
   ✓ Answer generated

================================================================================
Processing Complete
================================================================================

================================================================================
ANSWER
================================================================================

[Your answer appears here based on the retrieved documents]

--------------------------------------------------------------------------------
SOURCES
--------------------------------------------------------------------------------
  • Financial Sample.xlsx
  • FY24_Q1_Consolidated_Financial_Statements.pdf

================================================================================
```

## Troubleshooting

### "No documents found"
**Solution**: Make sure you have PDF or Excel files in `data/financial_documents/`

```bash
ls data/financial_documents/
# Should show your financial documents
```

### "ModuleNotFoundError"
**Solution**: Install dependencies

```bash
pip install -r requirements.txt
```

### Slow first run
**Normal**: The first run downloads the embedding model (~420MB) and indexes documents. Subsequent runs will be much faster by reusing the vector store.

### To force re-indexing
Delete the vector store and run again:

```bash
rm -rf vector_store/
python main.py
```

## Next Steps

1. **Read the README**: Full documentation in `README.md`
2. **Explore Architecture**: Deep dive in `ARCHITECTURE.md`
3. **Add Your Documents**: Place financial PDFs/Excel files in `data/financial_documents/`
4. **Customize**: Edit `config.py` to adjust chunk size, retrieval settings, etc.
5. **Run Tests**: `pytest tests/test_example.py -v`

## Common Use Cases

### Analyzing Quarterly Reports
```
❓ What was the revenue growth compared to last quarter?
❓ What are the key financial metrics mentioned?
❓ Calculate the year-over-year revenue change.
```

### Comparing Financial Statements
```
❓ What is the current ratio? (Current Assets / Current Liabilities)
❓ Compare operating expenses across all quarters.
❓ What is the debt-to-equity ratio?
```

### Extracting Specific Information
```
❓ What are the main revenue streams?
❓ What risks are mentioned in the report?
❓ Who are the key executives mentioned?
```

## Tips for Best Results

1. **Be Specific**: Instead of "revenue", ask "What was the total revenue in Q1 2024?"
2. **Use Full Names**: "Net Income" instead of just "income"
3. **Ask One Thing at a Time**: For direct Q&A, keep questions focused
4. **Chain Questions**: For calculations, combine related questions

## Performance Notes

- **First Query**: 10-30 seconds (includes indexing)
- **Subsequent Queries**: 1-2 seconds for direct Q&A, 3-5 seconds for calculations
- **Vector Store**: Saved to disk, no need to re-index on restart

## Need Help?

- Check `README.md` for detailed documentation
- Check `ARCHITECTURE.md` for technical details
- Review example output from `python main.py`
- Examine `tests/test_example.py` for code examples

---

**Ready to analyze financial documents!** 🚀


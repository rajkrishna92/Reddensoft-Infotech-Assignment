#!/bin/bash

# Setup script for Financial Document Analyzer Agent

echo "========================================"
echo "Financial Document Analyzer - Setup"
echo "========================================"
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Found Python $python_version"
echo ""

# Create virtual environment (optional but recommended)
read -p "Create virtual environment? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]
then
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo "Activating virtual environment..."
    source venv/bin/activate
    echo "✓ Virtual environment created and activated"
    echo ""
fi

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt
echo "✓ Dependencies installed"
echo ""

# Check for data directory
echo "Checking data directory..."
if [ -d "data/financial_documents" ]; then
    file_count=$(ls -1 data/financial_documents | wc -l)
    echo "✓ Found $file_count file(s) in data/financial_documents/"
else
    echo "⚠️  Data directory not found. Creating..."
    mkdir -p data/financial_documents
    echo "Please add your financial documents (PDF or Excel) to:"
    echo "  data/financial_documents/"
fi
echo ""

# Create vector store directory
echo "Creating vector store directory..."
mkdir -p vector_store
echo "✓ Vector store directory ready"
echo ""

echo "========================================"
echo "Setup Complete!"
echo "========================================"
echo ""
echo "To run the agent:"
echo "  python main.py                 # Run example queries"
echo "  python main.py --interactive   # Interactive mode"
echo ""
echo "Make sure to add financial documents to: data/financial_documents/"
echo ""


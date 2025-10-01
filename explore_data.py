#!/usr/bin/env python3
"""
Quick data exploration script for Complete Journey dataset
"""

import sys
import os
sys.path.append('completejourney_py')

from completejourney_py.get_data import get_data
import pandas as pd

def explore_data():
    print("Loading Complete Journey dataset...")
    
    # Load all datasets
    data = get_data()
    
    print(f"\nAvailable datasets: {list(data.keys())}")
    print("=" * 50)
    
    for name, df in data.items():
        print(f"\n{name.upper()}")
        print(f"Shape: {df.shape}")
        print(f"Columns: {list(df.columns)}")
        print("\nFirst 5 rows:")
        print(df.head())
        print("\n" + "=" * 50)

if __name__ == "__main__":
    explore_data()


import pandas as pd
import os

# Simple data viewer
def view_data():
    data_dir = "completejourney_py/completejourney_py/data"
    
    print("Complete Journey Dataset Overview")
    print("=" * 40)
    
    for file in os.listdir(data_dir):
        if file.endswith('.parquet'):
            name = file.replace('.parquet', '')
            filepath = os.path.join(data_dir, file)
            
            print(f"\n{name.upper()}")
            print("-" * 20)
            
            try:
                df = pd.read_parquet(filepath)
                print(f"Rows: {len(df)}")
                print(f"Columns: {list(df.columns)}")
                print("\nFirst 3 rows:")
                print(df.head(3).to_string())
            except Exception as e:
                print(f"Error reading {name}: {e}")
            
            print("\n" + "=" * 40)

if __name__ == "__main__":
    view_data()

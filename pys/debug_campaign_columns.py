import pandas as pd
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def debug_campaign_columns():
    """Debug campaign data columns"""
    
    # Load data
    coupons = pd.read_parquet(os.path.join(DATA_DIR, "coupons.parquet"))
    coupon_redemptions = pd.read_parquet(os.path.join(DATA_DIR, "coupon_redemptions.parquet"))
    
    print("Coupons columns:")
    print(coupons.columns.tolist())
    print(f"Coupons shape: {coupons.shape}")
    print()
    
    print("Coupon redemptions columns:")
    print(coupon_redemptions.columns.tolist())
    print(f"Coupon redemptions shape: {coupon_redemptions.shape}")
    print()
    
    # Try the merge
    coupon_campaigns = coupon_redemptions.merge(coupons[['coupon_upc', 'campaign_id']], on='coupon_upc', how='left')
    
    print("After merge - coupon_campaigns columns:")
    print(coupon_campaigns.columns.tolist())
    print(f"Coupon campaigns shape: {coupon_campaigns.shape}")
    print()
    
    print("Sample of coupon_campaigns:")
    print(coupon_campaigns.head())

if __name__ == "__main__":
    debug_campaign_columns()

import os
import re

def fix_pys_paths():
    """Fix file paths in all Python scripts in the pys folder"""
    
    pys_dir = "pys"
    
    # Files that need path fixes
    files_to_fix = [
        "enhanced_campaign_analysis.py",
        "update_comprehensive_index.py", 
        "create_final_comprehensive_dashboard.py",
        "debug_campaign_columns.py",
        "debug_coupon_analysis.py",
        "fixed_coupon_promotion_impact_analysis.py",
        "coupon_promotion_impact_analysis.py",
        "create_coupon_influence_dashboard.py",
        "create_enhanced_dashboard.py",
        "create_real_standalone_dashboard.py",
        "create_embedded_data.py",
        "detailed_profit_analysis.py",
        "quick_coupon_promo_engagement.py",
        "promo_engagement_breakdown.py",
        "export_dashboard_data.py",
        "fuel_analysis.py",
        "discount_depth_frequency.py",
        "manufacturer_success.py",
        "export_products_with_stats.py",
        "lookup_product_strings.py",
        "top_products_by_dept.py",
        "redemption_engagement_by_cat_store.py",
        "product_responsiveness.py",
        "quick_campaigns_analysis.py",
        "campaign_comparison_analysis.py"
    ]
    
    for filename in files_to_fix:
        filepath = os.path.join(pys_dir, filename)
        if os.path.exists(filepath):
            print(f"Fixing paths in {filename}...")
            
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Fix DATA_DIR path
            content = re.sub(
                r'DATA_DIR = "completejourney_py/completejourney_py/data"',
                'DATA_DIR = "../completejourney_py/completejourney_py/data"',
                content
            )
            
            # Fix outputs path
            content = re.sub(
                r"'outputs/",
                "'../outputs/",
                content
            )
            content = re.sub(
                r'"outputs/',
                '"../outputs/',
                content
            )
            
            # Fix any other relative paths that might be needed
            content = re.sub(
                r'os\.makedirs\(\'outputs\'',
                'os.makedirs(\'../outputs\'',
                content
            )
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            print(f"  Fixed {filename}")
        else:
            print(f"  Skipped {filename} (not found)")
    
    print("Path fixing complete!")

if __name__ == "__main__":
    fix_pys_paths()

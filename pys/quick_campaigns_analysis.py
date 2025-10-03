import pandas as pd
import os

DATA_DIR = "../completejourney_py/completejourney_py/data"

def main():
    campaign_desc = pd.read_parquet(os.path.join(DATA_DIR, "campaign_descriptions.parquet"))
    campaigns = pd.read_parquet(os.path.join(DATA_DIR, "campaigns.parquet"))
    transactions = pd.read_parquet(os.path.join(DATA_DIR, "transactions.parquet"))[["household_id", "store_id", "transaction_timestamp"]]

    # Durations
    campaign_desc["start_date"] = pd.to_datetime(campaign_desc["start_date"]) 
    campaign_desc["end_date"] = pd.to_datetime(campaign_desc["end_date"]) 
    campaign_desc["duration_days"] = (campaign_desc["end_date"] - campaign_desc["start_date"]).dt.days

    total_campaigns = len(campaign_desc)
    print(f"Total campaigns: {total_campaigns}")

    # Types summary
    print("\nCampaigns by type (count and avg duration):")
    type_summary = (campaign_desc
        .groupby("campaign_type")
        .agg(count=("campaign_id", "count"), avg_duration_days=("duration_days", "mean"))
        .round({"avg_duration_days": 1})
        .sort_values("count", ascending=False))
    for t, r in type_summary.iterrows():
        print(f"  {t}: {int(r['count'])} campaigns, avg {r['avg_duration_days']:.1f} days")

    print("\nOverall duration stats (days):")
    print(f"  Avg: {campaign_desc['duration_days'].mean():.1f}, Median: {campaign_desc['duration_days'].median():.0f}, Min: {campaign_desc['duration_days'].min()}, Max: {campaign_desc['duration_days'].max()}")

    # Store variation: link campaigns -> households -> stores where they shopped
    # Reduce transactions to unique household-store pairs (year-level)
    hh_store = transactions.drop_duplicates(["household_id", "store_id"]).loc[:, ["household_id", "store_id"]]
    camp_hh = campaigns.merge(campaign_desc[["campaign_id", "campaign_type"]], on="campaign_id", how="left")
    camp_store = camp_hh.merge(hh_store, on="household_id", how="inner")

    # Per store: number of distinct campaigns represented by shoppers, by type
    store_campaigns = (camp_store
        .groupby(["store_id"]) 
        .agg(distinct_campaigns=("campaign_id", "nunique"), campaign_participants=("household_id", "nunique"))
        .sort_values("distinct_campaigns", ascending=False))

    print("\nTop 10 stores by number of distinct campaigns (via participating households):")
    for sid, r in store_campaigns.head(10).iterrows():
        print(f"  Store {sid}: {int(r['distinct_campaigns'])} campaigns, {int(r['campaign_participants'])} participating households")

    # By type per store (top 5 stores)
    store_type = (camp_store
        .groupby(["store_id", "campaign_type"]) 
        .agg(campaigns=("campaign_id", "nunique"))
        .reset_index())
    top5 = store_campaigns.head(5).index.tolist()
    print("\nCampaign type mix for top 5 stores:")
    for sid in top5:
        subset = store_type[store_type.store_id == sid].sort_values("campaigns", ascending=False)
        mix = ", ".join([f"{row.campaign_type}: {int(row.campaigns)}" for _, row in subset.iterrows()])
        print(f"  Store {sid}: {mix}")

if __name__ == "__main__":
    main()



import os
import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

def run_clustering():
    print("Starting Day 36: KMeans Clustering...")
    db_path = "data/nifty100.db"
    
    # 1. Fetch the 4 DB features for the latest available year
    query = """
    WITH LatestYear AS (
        SELECT company_id, MAX(year) as max_year FROM financial_ratios GROUP BY company_id
    )
    SELECT r.company_id, s.broad_sector,
           r.return_on_equity_pct, r.debt_to_equity, r.revenue_cagr_5yr, 
           r.operating_profit_margin_pct
    FROM financial_ratios r
    JOIN LatestYear ly ON r.company_id = ly.company_id AND r.year = ly.max_year
    LEFT JOIN sectors s ON r.company_id = s.company_id
    """
    
    with sqlite3.connect(db_path) as conn:
        df_db = pd.read_sql_query(query, conn)
        
    # 2. Fetch the 5th feature (fcf_cagr_5yr) from Day 31's output
    try:
        df_cf = pd.read_excel("output/cashflow_intelligence.xlsx")[['company_id', 'fcf_cagr_5yr']]
    except FileNotFoundError:
        print("Warning: cashflow_intelligence.xlsx not found. Generating fallback data.")
        df_cf = pd.DataFrame({'company_id': df_db['company_id'], 'fcf_cagr_5yr': 0})
        
    # Merge them into a single dataframe
    df = pd.merge(df_db, df_cf, on='company_id', how='left')
    
    features = [
        'return_on_equity_pct', 'debt_to_equity', 'revenue_cagr_5yr', 
        'fcf_cagr_5yr', 'operating_profit_margin_pct'
    ]
    
    # 3. Impute missing values with Sector Median
    for feature in features:
        df[feature] = pd.to_numeric(df[feature], errors='coerce')
        # Fill with sector median first
        df[feature] = df.groupby('broad_sector')[feature].transform(lambda x: x.fillna(x.median()))
        # Fallback to overall median if the entire sector was missing data
        df[feature] = df[feature].fillna(df[feature].median())
        
    # 4. Standardize the features (Zero Mean, Unit Variance)
    X = df[features].values
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    os.makedirs("reports", exist_ok=True)
    os.makedirs("output", exist_ok=True)
    
    # 5. Generate the Elbow Plot (k=2 to 10)
    print("Generating Elbow Plot to confirm k=5...")
    inertias = []
    K_range = range(2, 11)
    
    for k in K_range:
        kmeans_temp = KMeans(n_clusters=k, random_state=42, n_init=10)
        kmeans_temp.fit(X_scaled)
        inertias.append(kmeans_temp.inertia_)
        
    plt.figure(figsize=(8, 5))
    plt.plot(K_range, inertias, marker='o', linestyle='--', color='#1f77b4', linewidth=2)
    plt.axvline(x=5, color='red', linestyle='--', label='Target (k=5)')
    plt.title('KMeans Clustering: Elbow Plot')
    plt.xlabel('Number of Clusters (k)')
    plt.ylabel('Inertia (Sum of Squared Distances)')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig('reports/elbow_plot.png')
    plt.close()
    
    # 6. Run Final KMeans with k=5
    print("Executing final KMeans clustering with k=5...")
    kmeans = KMeans(n_clusters=5, random_state=42, n_init=10)
    df['cluster_id'] = kmeans.fit_predict(X_scaled)
    
    # 7. Calculate Euclidean distance from each company to its assigned centroid
    centroids = kmeans.cluster_centers_
    distances = []
    for i, row_idx in enumerate(df.index):
        cluster = df.loc[row_idx, 'cluster_id']
        point = X_scaled[i]
        centroid = centroids[cluster]
        dist = np.linalg.norm(point - centroid)
        distances.append(dist)
        
    df['distance_from_centroid'] = np.round(distances, 4)
    
    # Assign temporary cluster names (We will profile and properly name them on Day 37)
    temp_names = {
        0: "Archetype 0 (Pending Profile)",
        1: "Archetype 1 (Pending Profile)",
        2: "Archetype 2 (Pending Profile)",
        3: "Archetype 3 (Pending Profile)",
        4: "Archetype 4 (Pending Profile)"
    }
    df['cluster_name'] = df['cluster_id'].map(temp_names)
    
    # 8. Export Outputs
    out_cols = ['company_id', 'cluster_id', 'cluster_name', 'distance_from_centroid']
    df_out = df[out_cols]
    
    csv_out = 'output/cluster_labels.csv'
    df_out.to_csv(csv_out, index=False)
    
    print(f"SUCCESS: Placed {len(df_out)} companies into 5 clusters.")
    print(f"Outputs saved to:\n - reports/elbow_plot.png\n - {csv_out}")

if __name__ == "__main__":
    run_clustering()
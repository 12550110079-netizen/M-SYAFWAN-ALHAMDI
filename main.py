import time
import tracemalloc
import heapq
import sys
import pandas as pd
from collections import defaultdict

# Tingkatkan batas rekursi Python untuk pengujian data menengah
sys.setrecursionlimit(5000)

# ==========================================
# 1. ALGORITMA RUTE: GREEDY (DIJKSTRA)
# ==========================================
def greedy_dijkstra(adj, start, target):
    dist = {start: 0.0}
    pq = [(0.0, start)]
    
    while pq:
        curr_cost, u = heapq.heappop(pq)
        if u == target:
            return curr_cost, 0  # Kedalaman rekursi = 0 (iteratif)
        if curr_cost > dist.get(u, float('inf')):
            continue
        for v, w in adj.get(u, []):
            new_cost = curr_cost + w
            if new_cost < dist.get(v, float('inf')):
                dist[v] = new_cost
                heapq.heappush(pq, (new_cost, v))
    return float('inf'), 0

# ==========================================
# 2. ALGORITMA RUTE: DIVIDE AND CONQUER
# ==========================================
def dc_route(adj, nodes_list, start, target, depth=1, max_depth=[1]):
    if depth > max_depth[0]:
        max_depth[0] = depth
        
    # Base case: jika simpul <= 20, selesaikan dengan Dijkstra lokal
    if len(nodes_list) <= 20:
        sub_set = set(nodes_list)
        sub_adj = {u: [(v, w) for v, w in adj[u] if v in sub_set] for u in sub_set if u in adj}
        cost, _ = greedy_dijkstra(sub_adj, start, target)
        return cost

    # Divide berdasarkan urutan koordinat / ID
    mid = len(nodes_list) // 2
    left = nodes_list[:mid]
    right = nodes_list[mid:]
    
    left_set = set(left)
    right_set = set(right)
    
    if start in left_set and target in left_set:
        return dc_route(adj, left, start, target, depth + 1, max_depth)
    if start in right_set and target in right_set:
        return dc_route(adj, right, start, target, depth + 1, max_depth)
    
    # Combine: cari simpul jembatan antara kiri dan kanan
    best_cost = float('inf')
    bridges = []
    for u in left:
        for v, w in adj[u]:
            if v in right_set:
                bridges.append((u, v, w))
                if len(bridges) >= 5:  # Batasi sampel jembatan agar eksekusi wajar
                    break
        if len(bridges) >= 5:
            break
            
    for u, v, w in bridges:
        c1 = dc_route(adj, left, start, u, depth + 1, max_depth)
        c2 = dc_route(adj, right, v, target, depth + 1, max_depth)
        if c1 + w + c2 < best_cost:
            best_cost = c1 + w + c2
            
    return best_cost

# ==========================================
# 3. ALGORITMA BARANG: DYNAMIC PROGRAMMING
# ==========================================
def dp_knapsack(weights, values, W):
    n = len(weights)
    # Menggunakan tabel 2D (atau 1D teroptimasi jika memori terbatas)
    dp = [[0] * (W + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        wi = weights[i - 1]
        vi = values[i - 1]
        for w in range(W + 1):
            if wi <= w:
                dp[i][w] = max(dp[i - 1][w], vi + dp[i - 1][w - wi])
            else:
                dp[i][w] = dp[i - 1][w]
    return dp[n][W], 0

# ==========================================
# 4. ALGORITMA BARANG: BACKTRACKING
# ==========================================
def backtracking_knapsack(weights, values, W, time_limit_s=5.0):
    n = len(weights)
    best = [0]
    max_depth = [0]
    start_time = time.perf_counter()

    def dfs(idx, cur_w, cur_v, depth):
        if depth > max_depth[0]:
            max_depth[0] = depth
        if time.perf_counter() - start_time > time_limit_s:
            return  # Pengaman agar program tidak hang pada data besar
        if idx == n:
            if cur_v > best[0]:
                best[0] = cur_v
            return
        # Cabang 1: Ambil barang (dengan pruning batas berat)
        if cur_w + weights[idx] <= W:
            dfs(idx + 1, cur_w + weights[idx], cur_v + values[idx], depth + 1)
        # Cabang 2: Lewati barang
        dfs(idx + 1, cur_w, cur_v, depth + 1)

    dfs(0, 0, 0, 1)
    return best[0], max_depth[0]

# ==========================================
# FUNGSI PENGUKURAN (PROFILING)
# ==========================================
def measure(func, *args):
    tracemalloc.start()
    t0 = time.perf_counter()
    result = func(*args)
    t1 = time.perf_counter()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    elapsed_ms = (t1 - t0) * 1000
    peak_mb = peak / (1024 * 1024)
    return result, elapsed_ms, peak_mb

if __name__ == "__main__":
    print("Memuat dataset CSV...")
    nodes_df = pd.read_csv("disaster_routing_nodes_L5_5000.csv")
    edges_df = pd.read_csv("disaster_routing_edges_L5_50000.csv")
    items_df = pd.read_csv("disaster_allocation_items_S5_2000.csv")

    # Pastikan nama kolom sesuai dengan file CSV Anda
    node_col = "node_id"
    x_col = "x" if "x" in nodes_df.columns else nodes_df.columns[1]
    u_col, v_col, cost_col = "u", "v", "cost"
    w_col, val_col = "weight_kg", "urgency_value"

    # Pengujian Rute
    print("\n=== HASIL UJI RUTE ===")
    for n_size in [50, 250, 1000, 5000]:
        sub_nodes = nodes_df.head(n_size).sort_values(by=x_col)
        node_ids = sub_nodes[node_col].tolist()
        node_set = set(node_ids)
        sub_edges = edges_df[edges_df[u_col].isin(node_set) & edges_df[v_col].isin(node_set)]
        
        adj = defaultdict(list)
        for _, row in sub_edges.iterrows():
            adj[int(row[u_col])].append((int(row[v_col]), float(row[cost_col])))

        start_node = 0 if 0 in node_set else node_ids[0]
        target_node = node_ids[-1]

        # Uji Greedy
        (g_cost, g_depth), g_ms, g_mb = measure(greedy_dijkstra, adj, start_node, target_node)
        print(f"Greedy      | N={n_size:4d} | Waktu={g_ms:8.2f} ms | Mem={g_mb:6.3f} MB | Rekursi={g_depth} | Cost={g_cost:.2f}")

        # Uji D&C (hanya hingga N=1000 agar tidak terlalu lambat)
        if n_size <= 1000:
            max_d = [1]
            dc_cost, dc_ms, dc_mb = measure(dc_route, adj, node_ids, start_node, target_node, 1, max_d)
            print(f"D&C         | N={n_size:4d} | Waktu={dc_ms:8.2f} ms | Mem={dc_mb:6.3f} MB | Rekursi={max_d[0]} | Cost={dc_cost:.2f}")

    # Pengujian Barang
    print("\n=== HASIL UJI BARANG (KNAPSACK) ===")
    configs = [(15, 150), (100, 1000), (500, 5000)]
    for n_items, W in configs:
        sub_items = items_df.head(n_items)
        weights = sub_items[w_col].astype(int).tolist()
        values = sub_items[val_col].astype(float).tolist()

        # Uji DP
        (dp_val, dp_d), dp_ms, dp_mb = measure(dp_knapsack, weights, values, W)
        print(f"DP          | N={n_items:4d}, W={W:5d} | Waktu={dp_ms:8.2f} ms | Mem={dp_mb:6.3f} MB | Rekursi={dp_d} | Urg={dp_val:.2f}")

        # Uji Backtracking (dengan batas waktu 5 detik)
        (bt_val, bt_d), bt_ms, bt_mb = measure(backtracking_knapsack, weights, values, W, 5.0)
        print(f"Backtracking| N={n_items:4d}, W={W:5d} | Waktu={bt_ms:8.2f} ms | Mem={bt_mb:6.3f} MB | Rekursi={bt_d} | Urg={bt_val:.2f}")
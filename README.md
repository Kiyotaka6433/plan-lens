# PlanLens

**PlanLens** is a high-performance PostgreSQL `EXPLAIN (ANALYZE, BUFFERS)` execution plan visualizer, structural query fingerprinting engine, and automated index recommendation diagnostic tool.

It addresses the core limitation of raw text query plan dumps by transforming multi-megabyte nested PostgreSQL JSON execution trees into normalized Directed Acyclic Graphs (DAGs), identifying planner row estimation skews, and automatically highlighting missing indexes.

---

## Architecture & Data Flow

```
+------------------------------------+
| Raw SQL + EXPLAIN (ANALYZE, JSON)  |
+------------------------------------+
                  |
                  v
+------------------------------------+
|      Streaming Parser Engine       |  <-- Jackson / DFS Aggregation
| (Buffers, Workers, JIT & Triggers) |
+------------------------------------+
                  |
                  v
+------------------------------------+
|  Structural Fingerprint Normalizer |  <-- Parameter Stripping & Hashing
+------------------------------------+
                  |
                  v
+------------------------------------+
| Heuristic Diagnostics & Index Engine|  <-- Row Skew & Seq Scan Filter Checks
+------------------------------------+
                  |
                  v
+------------------------------------+
|   Normalized DAG Payload (JSON)    |  <-- Nodes & Edges for React Flow / ELK.js
+------------------------------------+
```

---

## 9-Week Architectural Roadmap

### Phase 1: Infrastructure and Connection Sandboxing (Weeks 1–2)
* **Dynamic Connectivity**: Configure Spring Boot / FastAPI backend with dynamic JDBC connection pooling to support arbitrary user-provided PostgreSQL databases.
* **Strict Sandboxing**: Enforce read-only transactions on every intercepted query (`SET TRANSACTION READ ONLY`) before execution to ensure destructive SQL fails before reaching the planner.
* **Baseline Environment**: Initialize a synthetic, pre-seeded PostgreSQL environment to establish local testing baselines.

### Phase 2: Execution Engine and Streaming Parsing (Weeks 3–4)
* **I/O Metrics Capture**: Intercept raw queries and wrap them strictly in `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` to capture Shared Hit Blocks and Shared Read Blocks.
* **Streaming Deserialization**: Implement Jackson / ijson streaming `JsonParser` to instantiate node entities on the fly without loading multi-megabyte JSON strings into memory.
* **Root-Level Anomalies**: Write custom parsers for the `Triggers` array (which lives outside the main Plan tree) and Just-In-Time (JIT) compilation timing stats located at the bottom of the payload.

### Phase 3: Graph Normalization and Fingerprinting (Week 5)
* **DFS Aggregation**: Build a Depth-First Search (DFS) algorithm to aggregate metrics across nested `Workers` arrays created by `Gather` and `Gather Merge` nodes to calculate true parallel execution costs.
* **Structural Fingerprinting**: Implement a regex-based normalizer that strips parameter constants from raw SQL and hashes the skeletal structure, enabling query grouping over time.
* **Payload Transformation**: Transform parsed execution trees into a flattened, normalized node-and-edge JSON payload for frontend DAG renderers.

### Phase 4: DAG Visualization and Layout Routing (Weeks 6–7)
* **Canvas Layer**: Initialize React frontend with React Flow for the interactive graphing canvas.
* **Algorithmic Routing**: Integrate ELK.js (Eclipse Layout Kernel) for orthogonal edge routing to prevent overlapping lines in deep query trees exceeding 30 nodes.
* **Node Clustering**: Develop a collapsible cluster system specifically for Common Table Expressions (CTEs) and deeply nested sub-queries to prevent DOM lag on massive plans.

### Phase 5: Advanced Analytics and State Diffing (Week 8)
* **State Persistence**: Deploy an embedded database (SQLite / H2) to persist normalized execution graphs and structural fingerprints.
* **Missing Index Engine**: Automatically query `pg_indexes` and propose `CREATE INDEX` statements when detecting `Seq Scan` coupled with high `Rows Removed by Filter`.
* **Row Estimation Skew**: Color-code frontend nodes where the planner's `Plan Rows` significantly diverges from `Actual Rows` to flag stale database statistics.
* **Regression Tracking**: Create a side-by-side graph diffing view to track historical performance degradation.

### Phase 6: Dockerization and Distribution (Week 9)
* **Containerization**: Bundle application backend, React frontend, and embedded history database into a unified `docker-compose.yml` stack.
* **Self-Hosted Setup**: Finalize local configuration files for seamless deployment on developer machines.

---

## Prototype Engine Usage

Run the built-in diagnostic parser prototype ([plan_lens.py](file:///c:/Users/aryan/New%20folder/plan-lens/plan_lens.py)):

```bash
python plan_lens.py
```

### Sample Output Payload

```json
{
  "fingerprint": "a9f81b2c4d3e5f6a",
  "total_cost": 1845.20,
  "actual_time_ms": 42.15,
  "nodes": [
    {
      "id": "node_1",
      "type": "Seq Scan",
      "relation": "orders",
      "plan_rows": 10,
      "actual_rows": 45000,
      "skew_ratio": 4500.0,
      "missing_index_candidate": true,
      "suggested_index": "CREATE INDEX idx_orders_filter ON orders (status, created_at);"
    }
  ]
}
```

---

## License

Distributed under the MIT License. See `LICENSE` for details.

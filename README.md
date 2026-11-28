# 🚚 Delivery Route Optimization — ADA Capstone Project

A mini-project implementing multiple algorithmic paradigms to solve a real-world e-commerce delivery routing problem, inspired by platforms like Amazon and Flipkart.

---

## 📁 Project Structure

```
delivery-route-mini-project/
├── notebooks/
│   └── delivery_route_optimization.ipynb   # Main notebook with all code & analysis
├── images/                                 # Output plots (route maps, performance graphs)
├── requirements.txt                        # Python dependencies
└── README.md                               # This file
```

---

## 🧠 Algorithm Strategies

### 1. Recurrence-Based Route Cost Function
A recursive function that computes the minimum travel cost across all delivery routes. The base case returns to the warehouse once all nodes are visited; the recursive case selects the next unvisited node minimizing cumulative cost.

**Output:** Minimum route cost via brute-force recursive traversal.

### 2. Greedy Parcel Selection
Uses a **value-to-weight ratio** greedy strategy (fractional knapsack style) to select the most profitable parcels within the vehicle's weight capacity.

**Output:** Selected parcel list, total value loaded, total weight used.

### 3. Dynamic Programming — Time Window Scheduling
A DP table checks whether parcels can be delivered within their time windows. Each parcel has an `[earliest, latest]` delivery window. DP validates feasible scheduling order.

**Output:** Feasible delivery schedule respecting time windows.

### 4. Dijkstra's Shortest Path
Runs Dijkstra's algorithm from the warehouse (node 0) to each customer location using a weighted graph.

**Output:** Shortest path distances and routes to all delivery locations.

### 5. Minimum Spanning Tree (Prim's Algorithm)
Builds an MST of the delivery graph when return-to-base is not required. Useful for estimating lower-bound route cost.

**Output:** MST edges and total MST weight.

### 6. TSP — Held-Karp Dynamic Programming
Solves the Traveling Salesman Problem optimally for small inputs (n ≤ 10) using bitmask DP. Returns the optimal delivery sequence and total distance.

**Output:** Optimal TSP route and minimum total distance.

### 7. Profiling & Visualization
- `time` module: Measures execution time for each algorithm
- `memory_profiler`: Tracks memory usage
- `networkx` + `matplotlib`: Plots route graphs
- Profit vs Weight and Time vs Location Count charts

---

## 📊 Summary Table

| Algorithm | Time Complexity | Space Complexity | Use Case |
|---|---|---|---|
| Recursive Route Cost | O(n!) | O(n) | Exact cost, small n |
| Greedy Knapsack | O(n log n) | O(n) | Parcel selection |
| DP Time Window | O(n²) | O(n²) | Schedule validation |
| Dijkstra | O((V+E) log V) | O(V) | Shortest path |
| Prim's MST | O(E log V) | O(V) | Network planning |
| TSP Held-Karp | O(n² · 2ⁿ) | O(n · 2ⁿ) | Optimal routing |

---

## 🔍 Reflection

- **Optimization vs Realism:** The TSP optimal route doesn't always align with time windows. A combined approach is needed for real deployments.
- **Algorithm Trade-offs:** Greedy is fastest (O(n log n)) but suboptimal. DP gives exact results at higher cost. TSP becomes infeasible beyond n=15.
- **NP-hard Challenge:** TSP brute-force fails around n=12–13; Held-Karp extends feasibility to ~n=20.
- **Visualization:** Route graphs clearly show clustering opportunities; profit/weight plots reveal high-ROI parcel patterns.
- **Feature Suggestion:** Adding fuel cost as an edge weight function and multi-vehicle dispatch would significantly improve realism.

---

## ▶️ How to Run

```bash
# 1. Clone repo and navigate
git clone <repo-url>
cd delivery-route-mini-project

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Launch JupyterLab
jupyter lab notebooks/delivery_route_optimization.ipynb
```

---

## 📚 References
- Cormen, Leiserson, Rivest, Stein — *Introduction to Algorithms* (CLRS)
- MIT OCW: TSP and NP-hard problems
- GeeksforGeeks: Held-Karp, Dijkstra, Prim implementations
- NetworkX Documentation: https://networkx.org/

---

*Submitted for ADA Capstone Assignment — v1.0-submission*

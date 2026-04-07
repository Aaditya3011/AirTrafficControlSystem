import streamlit as st
import networkx as nx
import matplotlib.pyplot as plt
import heapq
import json
import os

DATA_FILE = "data.json"

# -------------------------------
# LOAD / SAVE DATA
# -------------------------------
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            try:
                data = json.load(f)
                if "graphs" not in data:
                    data["graphs"] = [{"name": "Default Graph", "airports": {}, "routes": [], "flights": []}]
                return data
            except:
                return {"graphs": [{"name": "Default Graph", "airports": {}, "routes": [], "flights": []}]}
    else:
        return {"graphs": [{"name": "Default Graph", "airports": {}, "routes": [], "flights": []}]}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

data = load_data()

# -------------------------------
# STREAMLIT CONFIG
# -------------------------------
st.set_page_config(page_title="Air Traffic Control", layout="wide")
st.markdown("<h1 style='color:#4CAF50;'>✈️ Air Traffic Control System</h1>", unsafe_allow_html=True)

# -------------------------------
# SIDEBAR CONTROLS
# -------------------------------
st.sidebar.header("⚙️ Controls")

# Select Graph
graph_names = [g['name'] for g in data["graphs"]]
current_graph_index = st.sidebar.selectbox("Select Graph", range(len(graph_names)), format_func=lambda x: graph_names[x])
current_graph_data = data["graphs"][current_graph_index]

# Create new graph
new_graph_name = st.sidebar.text_input("New Graph Name")
if st.sidebar.button("Create New Graph"):
    if new_graph_name:
        data["graphs"].append({"name": new_graph_name, "airports": {}, "routes": [], "flights": []})
        current_graph_index = len(data["graphs"]) - 1
        current_graph_data = data["graphs"][current_graph_index]
        save_data(data)
        st.sidebar.success(f"New graph '{new_graph_name}' created and selected!")
    else:
        st.sidebar.error("Enter a graph name!")

# -------------------------------
# BUILD NETWORKX GRAPH
# -------------------------------
G = nx.Graph()
for airport, pos in current_graph_data.get("airports", {}).items():
    G.add_node(airport, pos=tuple(pos))
for src, dest, cost in current_graph_data.get("routes", []):
    G.add_edge(src, dest, weight=cost)

# -------------------------------
# DASHBOARD METRICS
# -------------------------------
colA, colB, colC = st.columns(3)
colA.metric("Total Airports", len(G.nodes))
colB.metric("Total Routes", len(G.edges))
colC.metric("Total Flights", len(current_graph_data.get("flights", [])))

# -------------------------------
# SHOW STORED DATA
# -------------------------------
with st.expander("📂 Show Stored Data (Airports, Routes, Flights)", expanded=False):
    st.write("### Airports")
    st.write(current_graph_data.get("airports", {}))
    st.write("### Routes")
    st.write(current_graph_data.get("routes", []))
    st.write("### Flights")
    st.write(current_graph_data.get("flights", []))

# -------------------------------
# ADD AIRPORT
# -------------------------------
with st.sidebar.expander("➕ Add Airport"):
    name = st.text_input("Airport Name", "")
    x = st.number_input("X Coordinate", value=0)
    y = st.number_input("Y Coordinate", value=0)
    if st.button("Add Airport"):
        if name:
            if name in G.nodes:
                st.warning("Airport already exists!")
            else:
                G.add_node(name, pos=(x,y))
                current_graph_data.setdefault("airports", {})[name] = [x,y]
                save_data(data)
                st.success(f"Airport '{name}' added!")

# -------------------------------
# -------------------------------
# ADD ROUTE
# -------------------------------
with st.sidebar.expander("🛣️ Add Route"):
    route_src = st.text_input("Source Airport", key="route_src")
    route_dest = st.text_input("Destination Airport", key="route_dest")
    route_cost = st.number_input("Route Cost", min_value=1, value=1, key="route_cost")
    if st.button("Add Route"):
        if route_src in G.nodes and route_dest in G.nodes:
            G.add_edge(route_src, route_dest, weight=route_cost)
            current_graph_data.setdefault("routes", []).append([route_src, route_dest, route_cost])
            save_data(data)
            st.success(f"Route '{route_src} → {route_dest}' added!")
        else:
            st.error("Invalid airports!")

# -------------------------------
# ADD FLIGHTS DYNAMICALLY
# -------------------------------
with st.sidebar.expander("✈️ Add Flights"):
    num_flights = st.number_input("Number of Flights to Add", min_value=1, max_value=10, value=1, step=1, key="num_flights")
    for i in range(1, num_flights + 1):
        st.markdown(f"**Flight {i} Details**")
        flight_name = st.text_input(f"Flight Name {i}", key=f"flight_name_{i}")
        flight_src = st.text_input(f"Source Airport {i}", key=f"flight_src_{i}")
        flight_dest = st.text_input(f"Destination Airport {i}", key=f"flight_dest_{i}")
        flight_fuel = st.number_input(f"Fuel Needed {i}", min_value=1, value=1, key=f"flight_fuel_{i}")
        flight_profit = st.number_input(f"Profit {i}", min_value=1, value=1, key=f"flight_profit_{i}")
        if st.button(f"Add Flight {i}", key=f"add_flight_{i}"):
            if flight_src in G.nodes and flight_dest in G.nodes:
                current_graph_data.setdefault("flights", []).append({
                    "flight": flight_name,
                    "src": flight_src,
                    "dest": flight_dest,
                    "fuel": flight_fuel,
                    "profit": flight_profit
                })
                save_data(data)
                st.success(f"Flight '{flight_name}' added!")
            else:
                st.error("Invalid airports!")

# -------------------------------
# DISPLAY GRAPH
# -------------------------------
st.subheader("🌍 Airport Network")
if len(G.nodes)>0:
    pos = nx.get_node_attributes(G,'pos')
    fig, ax = plt.subplots()
    nx.draw(G,pos,with_labels=True,node_color="#4CAF50",node_size=2500,font_color="white")
    labels = nx.get_edge_attributes(G,'weight')
    nx.draw_networkx_edge_labels(G,pos,edge_labels=labels)
    st.pyplot(fig)

# -------------------------------
# Dijkstra, MST, Warshall, Knapsack
# -------------------------------
# --- Dijkstra ---
st.subheader("📍 Shortest Routes (Dijkstra)")
start_airport = st.text_input("Starting Airport for Shortest Routes", "")
if st.button("Find Shortest Routes"):
    if start_airport in G.nodes:
        dist = {node: float('inf') for node in G.nodes}
        prev = {node: None for node in G.nodes}
        dist[start_airport] = 0
        pq = [(0, start_airport)]
        while pq:
            d, u = heapq.heappop(pq)
            for v in G.neighbors(u):
                w = G[u][v]['weight']
                if dist[v] > d + w:
                    dist[v] = d + w
                    prev[v] = u
                    heapq.heappush(pq, (dist[v], v))
        st.success("Distances from " + start_airport)
        st.write(dist)

        # Highlight shortest paths in red
        fig, ax = plt.subplots()
        nx.draw(G,pos,with_labels=True,node_color="#4CAF50",node_size=2500,font_color="white")
        labels = nx.get_edge_attributes(G,'weight')
        nx.draw_networkx_edge_labels(G,pos,edge_labels=labels)
        for dest in G.nodes:
            if dest==start_airport or prev[dest] is None:
                continue
            path=[]
            current=dest
            while current!=start_airport:
                path.append((prev[current],current))
                current=prev[current]
            nx.draw_networkx_edges(G,pos,edgelist=path, edge_color="red", width=3)
        st.pyplot(fig)
    else:
        st.error("Invalid starting airport!")

# --- MST ---
st.subheader("🌐 Minimum Cost Network (MST)")
if st.button("Generate MST"):
    mst = nx.minimum_spanning_tree(G)
    fig, ax = plt.subplots()
    nx.draw(G,pos,with_labels=True,node_color="#4CAF50",node_size=2500,font_color="white")
    labels = nx.get_edge_attributes(G,'weight')
    nx.draw_networkx_edge_labels(G,pos,edge_labels=labels)
    nx.draw_networkx_edges(G,pos,edgelist=mst.edges(), edge_color="green", width=3)
    st.pyplot(fig)

# --- Warshall ---
st.subheader("🔗 Connectivity (Warshall)")
if st.button("Compute Connectivity"):
    nodes = list(G.nodes)
    n = len(nodes)
    index = {nodes[i]: i for i in range(n)}
    matrix = [[0]*n for _ in range(n)]
    for u,v in G.edges:
        matrix[index[u]][index[v]] = 1
        matrix[index[v]][index[u]] = 1
    for k in range(n):
        for i in range(n):
            for j in range(n):
                matrix[i][j] = matrix[i][j] or (matrix[i][k] and matrix[k][j])
    table = {nodes[i]: {nodes[j]: matrix[i][j] for j in range(n)} for i in range(n)}
    st.table(table)

# --- Knapsack ---
st.subheader("🎒 Flight Optimization (Knapsack)")
flights = current_graph_data.get("flights", [])
if flights:
    total_fuel_capacity = st.number_input("Total Fuel Capacity", min_value=1, value=10)
    if st.button("Optimize Flights"):
        n = len(flights)
        dp = [[0]*(total_fuel_capacity+1) for _ in range(n+1)]
        for i in range(1,n+1):
            for w in range(total_fuel_capacity+1):
                if flights[i-1]["fuel"] <= w:
                    dp[i][w] = max(flights[i-1]["profit"] + dp[i-1][w-flights[i-1]["fuel"]],
                                   dp[i-1][w])
                else:
                    dp[i][w] = dp[i-1][w]
        # Backtrack
        w = total_fuel_capacity
        selected = []
        for i in range(n,0,-1):
            if dp[i][w] != dp[i-1][w]:
                selected.append(flights[i-1])
                w -= flights[i-1]["fuel"]
        selected.reverse()
        st.success(f"Maximum Profit: {dp[n][total_fuel_capacity]}")
        st.markdown("### Selected Flights")
        for f in selected:
            st.write(f"{f['flight']}: {f['src']} → {f['dest']} | Fuel: {f['fuel']} | Profit: {f['profit']}")
else:
    st.info("No flights available for optimization.")
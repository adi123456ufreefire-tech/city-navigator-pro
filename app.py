
import streamlit as st
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import json
import time
import os

from algorithms.graph import CityGraph
from algorithms.sorting import merge_sort, quick_sort
from algorithms.search import brute_force_search, rabin_karp_search


# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="City Navigator Pro",
    page_icon="🗺️",
    layout="wide"
)


# ---------------- LOAD CITY DATA ----------------

DATA_FILE = "data/city_data.json"


def load_city():
    with open(DATA_FILE, "r") as file:
        return json.load(file)


def create_graph(data):
    city = CityGraph()

    for location in data["locations"]:
        city.add_location(location)

    for road in data["roads"]:
        city.add_road(
            road[0],
            road[1],
            road[2],
            road[3]
        )

    return city


if "city" not in st.session_state:
    city_data = load_city()
    st.session_state.city = create_graph(city_data)


city = st.session_state.city


# ---------------- HELPER FUNCTIONS ----------------

def get_route_details(start, end):

    path, distance = city.dijkstra(start, end)

    if path is None:
        return None

    total_time = 0

    for i in range(len(path) - 1):
        total_time += city.graph[path[i]][path[i + 1]]["time"]

    return {
        "route": " → ".join(path),
        "path": path,
        "distance": distance,
        "time": total_time,
        "stops": max(0, len(path) - 2)
    }


def get_all_routes(start):

    routes = []

    for destination in city.graph:

        if destination == start:
            continue

        details = get_route_details(start, destination)

        if details:
            routes.append(details)

    return routes


# ---------------- SIDEBAR ----------------

st.sidebar.title("🗺️ City Navigator Pro")

page = st.sidebar.radio(
    "Navigation Menu",
    [
        "Dashboard",
        "Shortest Route",
        "Route Sorting",
        "Destination Search",
        "Manage City",
        "Algorithm Analysis"
    ]
)


# ---------------- DASHBOARD ----------------

if page == "Dashboard":

    st.title("🗺️ City Navigator Pro")

    st.write(
        "Smart City Navigation using Graph Algorithms "
        "and String Matching."
    )

    col1, col2, col3 = st.columns(3)

    locations = len(city.graph)

    roads = sum(
        len(edges) for edges in city.graph.values()
    ) // 2

    col1.metric("Total Locations", locations)
    col2.metric("Road Connections", roads)
    col3.metric("Algorithms", "5")

    st.divider()

    st.subheader("📍 City Road Network")

    graph_visual = nx.Graph()

    for location in city.graph:
        graph_visual.add_node(location)

    for source in city.graph:
        for destination, details in city.graph[source].items():

            if not graph_visual.has_edge(source, destination):
                graph_visual.add_edge(
                    source,
                    destination,
                    weight=details["distance"]
                )

    fig, ax = plt.subplots(figsize=(12, 7))

    pos = nx.spring_layout(
        graph_visual,
        seed=42
    )

    nx.draw(
        graph_visual,
        pos,
        with_labels=True,
        node_color="skyblue",
        node_size=2200,
        font_size=9,
        font_weight="bold",
        edge_color="gray",
        ax=ax
    )

    edge_labels = nx.get_edge_attributes(
        graph_visual,
        "weight"
    )

    nx.draw_networkx_edge_labels(
        graph_visual,
        pos,
        edge_labels=edge_labels,
        ax=ax
    )

    ax.set_title("City Road Network (Distance in KM)")
    st.pyplot(fig)
    plt.close(fig)

    st.info(
        "This map shows the sample road connections "
        "between city locations."
    )


# ---------------- SHORTEST ROUTE ----------------

elif page == "Shortest Route":

    st.title("🚗 Shortest Route Finder")

    st.write(
        "Find the shortest route using Dijkstra's algorithm."
    )

    locations = list(city.graph.keys())

    col1, col2 = st.columns(2)

    start = col1.selectbox(
        "Starting Location",
        locations
    )

    end = col2.selectbox(
        "Destination",
        locations,
        index=min(1, len(locations) - 1)
    )

    if st.button("Find Shortest Route"):

        if start == end:
            st.warning("Choose two different locations.")

        else:
            result = get_route_details(start, end)

            if result:

                st.success("Shortest route found!")

                st.subheader("Route")

                st.write(result["route"])

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Distance",
                    f'{result["distance"]} km'
                )

                col2.metric(
                    "Travel Time",
                    f'{result["time"]} minutes'
                )

                col3.metric(
                    "Intermediate Stops",
                    result["stops"]
                )

                st.subheader("Route Details")

                for i, location in enumerate(result["path"]):
                    st.write(f"{i + 1}. {location}")

            else:
                st.error("No route available between these locations.")


# ---------------- ROUTE SORTING ----------------

elif page == "Route Sorting":

    st.title("📊 Route Sorting")

    st.write(
        "Rank reachable destinations according to distance, "
        "travel time or intermediate stops."
    )

    locations = list(city.graph.keys())

    start = st.selectbox(
        "Select Starting Location",
        locations
    )

    metric = st.selectbox(
        "Sort Routes By",
        ["distance", "time", "stops"]
    )

    algorithm = st.selectbox(
        "Select Sorting Algorithm",
        ["Merge Sort", "Quick Sort"]
    )

    if st.button("Sort Routes"):

        routes = get_all_routes(start)

        if algorithm == "Merge Sort":
            sorted_routes = merge_sort(routes, metric)
        else:
            sorted_routes = quick_sort(routes, metric)

        if sorted_routes:

            df = pd.DataFrame([
                {
                    "Destination": item["path"][-1],
                    "Route": item["route"],
                    "Distance (KM)": item["distance"],
                    "Time (Minutes)": item["time"],
                    "Intermediate Stops": item["stops"]
                }
                for item in sorted_routes
            ])

            st.success("Routes sorted successfully!")

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.warning("No available routes.")


# ---------------- DESTINATION SEARCH ----------------

elif page == "Destination Search":

    st.title("🔍 Destination Search")

    st.write(
        "Find locations using partial names with "
        "Brute Force and Rabin-Karp algorithms."
    )

    locations = list(city.graph.keys())

    pattern = st.text_input(
        "Enter destination name or partial name",
        placeholder="Example: and"
    )

    algorithm = st.selectbox(
        "Select Search Algorithm",
        ["Brute Force", "Rabin-Karp"]
    )

    if st.button("Search Destination"):

        if not pattern.strip():
            st.warning("Please enter a search keyword.")

        else:

            start_time = time.perf_counter()

            if algorithm == "Brute Force":
                results = brute_force_search(
                    locations,
                    pattern
                )

            else:
                results = rabin_karp_search(
                    locations,
                    pattern
                )

            end_time = time.perf_counter()

            duration = (end_time - start_time) * 1000

            st.metric(
                "Execution Time",
                f"{duration:.6f} ms"
            )

            if results:

                st.success(
                    f"{len(results)} matching locations found!"
                )

                for result in results:
                    st.write(f"📍 {result}")

            else:
                st.warning("No matching destinations found.")


# ---------------- MANAGE CITY ----------------

elif page == "Manage City":

    st.title("➕ Manage City Locations and Roads")

    st.subheader("Add New Location")

    with st.form("location_form"):

        new_location = st.text_input(
            "Location Name"
        )

        location_submit = st.form_submit_button(
            "Add Location"
        )

        if location_submit:

            if new_location.strip():

                name = new_location.strip()

                if name not in city.graph:
                    city.add_location(name)
                    st.success(f"{name} added successfully!")

                else:
                    st.warning("Location already exists.")

            else:
                st.warning("Enter a valid location name.")

    st.divider()

    st.subheader("Connect Two Locations")

    locations = list(city.graph.keys())

    with st.form("road_form"):

        source = st.selectbox(
            "Starting Location",
            locations,
            key="road_source"
        )

        destination = st.selectbox(
            "Destination",
            locations,
            key="road_destination"
        )

        distance = st.number_input(
            "Distance (KM)",
            min_value=0.1,
            value=5.0
        )

        travel_time = st.number_input(
            "Travel Time (Minutes)",
            min_value=1,
            value=10
        )

        road_submit = st.form_submit_button(
            "Add Road"
        )

        if road_submit:

            if source == destination:
                st.warning("Choose two different locations.")

            else:

                city.add_road(
                    source,
                    destination,
                    distance,
                    travel_time
                )

                st.success(
                    f"Road connected: {source} ↔ {destination}"
                )

    st.divider()

    st.subheader("All Available Locations")

    st.write(list(city.graph.keys()))


# ---------------- ALGORITHM ANALYSIS ----------------

elif page == "Algorithm Analysis":

    st.title("⚡ Algorithm Performance Analysis")

    st.write(
        "Compare sorting and pattern matching algorithms "
        "using execution time."
    )

    st.subheader("Sorting Algorithm Comparison")

    locations = list(city.graph.keys())

    start = st.selectbox(
        "Select Starting Location",
        locations,
        key="analysis_start"
    )

    if st.button("Compare Sorting Algorithms"):

        routes = get_all_routes(start)

        if routes:

            start_time = time.perf_counter()
            merge_sort(routes.copy(), "distance")
            merge_time = time.perf_counter() - start_time

            start_time = time.perf_counter()
            quick_sort(routes.copy(), "distance")
            quick_time = time.perf_counter() - start_time

            df = pd.DataFrame({
                "Algorithm": ["Merge Sort", "Quick Sort"],
                "Execution Time (ms)": [
                    merge_time * 1000,
                    quick_time * 1000
                ]
            })

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )

            st.bar_chart(
                df.set_index("Algorithm")
            )

        else:
            st.warning("No routes available for comparison.")

    st.divider()

    st.subheader("Pattern Matching Comparison")

    search_text = st.text_input(
        "Enter a search keyword",
        value="a",
        key="analysis_search"
    )

    if st.button("Compare Search Algorithms"):

        if search_text:

            locations = list(city.graph.keys())

            start_time = time.perf_counter()
            brute_force_search(locations, search_text)
            brute_time = time.perf_counter() - start_time

            start_time = time.perf_counter()
            rabin_karp_search(locations, search_text)
            rabin_time = time.perf_counter() - start_time

            search_df = pd.DataFrame({
                "Algorithm": ["Brute Force", "Rabin-Karp"],
                "Execution Time (ms)": [
                    brute_time * 1000,
                    rabin_time * 1000
                ]
            })

            st.dataframe(
                search_df,
                use_container_width=True,
                hide_index=True
            )

            st.bar_chart(
                search_df.set_index("Algorithm")
            )

        else:
            st.warning("Enter a search keyword.")


# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "City Navigator Pro | Graph Algorithms | "
    "Dijkstra | Merge Sort | Quick Sort | "
    "Brute Force | Rabin-Karp"
)

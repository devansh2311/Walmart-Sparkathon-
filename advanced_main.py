import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import folium
from streamlit_folium import st_folium
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import concurrent.futures
import time
import pydeck as pdk
import openrouteservice
from openrouteservice import convert
import json

# Import our advanced modules
from advanced_assigner import WalmartDeliveryAssigner
from advanced_optimizer import WalmartRouteOptimizer
from advanced_visualizer import WalmartDeliveryVisualizer
from analytics import WalmartDeliveryAnalytics
from database import save_to_db, load_from_db

# Set page config
st.set_page_config(
    page_title="Delivery Planner",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Walmart branding
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #0071ce 0%, #ffc220 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 10px;
        border-left: 4px solid #0071ce;
        margin: 0.5rem 0;
    }
    .success-metric {
        border-left-color: #28a745;
    }
    .warning-metric {
        border-left-color: #ffc107;
    }
    .danger-metric {
        border-left-color: #dc3545;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'data_loaded' not in st.session_state:
    st.session_state.data_loaded = False
if 'assignments_made' not in st.session_state:
    st.session_state.assignments_made = False
if 'orders_df' not in st.session_state:
    st.session_state.orders_df = None
if 'partners_df' not in st.session_state:
    st.session_state.partners_df = None
if 'stores_df' not in st.session_state:
    st.session_state.stores_df = None
if 'customers_df' not in st.session_state:
    st.session_state.customers_df = None
if 'traffic_data' not in st.session_state:
    st.session_state.traffic_data = None
if 'weather_data' not in st.session_state:
    st.session_state.weather_data = None
if 'zones_df' not in st.session_state:
    st.session_state.zones_df = None
if 'pricing_df' not in st.session_state:
    st.session_state.pricing_df = None
if 'delivery_history' not in st.session_state:
    st.session_state.delivery_history = None
if 'partner_performance' not in st.session_state:
    st.session_state.partner_performance = None
if 'assignments' not in st.session_state:
    st.session_state.assignments = []
if 'partner_routes' not in st.session_state:
    st.session_state.partner_routes = {}
if 'updated_orders' not in st.session_state:
    st.session_state.updated_orders = None
if 'scores_df' not in st.session_state:
    st.session_state.scores_df = None
if 'selected_partner_id' not in st.session_state:
    st.session_state.selected_partner_id = None

# Initialize visualizer
visualizer = WalmartDeliveryVisualizer()

# Main header
st.markdown("""
<div class="main-header">
    <h1>🚚 Walmart Smart Last-Mile Delivery System</h1>
    <p>AI-Powered Delivery Partner Assignment & Route Optimization</p>
</div>
""", unsafe_allow_html=True)

# Sidebar
st.sidebar.title("🎛️ Control Panel")

# Data upload section
st.sidebar.header("📁 Data Upload")
upload_option = st.sidebar.radio(
    "Choose upload method:",
    ["Upload CSV Files", "Use Sample Data", "Load from Database"]
)

# Initialize data variables
orders_df = st.session_state.orders_df
partners_df = st.session_state.partners_df
stores_df = st.session_state.stores_df
customers_df = st.session_state.customers_df
traffic_data = st.session_state.traffic_data
weather_data = st.session_state.weather_data
zones_df = st.session_state.zones_df
pricing_df = st.session_state.pricing_df
delivery_history = st.session_state.delivery_history
partner_performance = st.session_state.partner_performance

def load_sample_data():
    """Load sample data from CSV files"""
    try:
        # Load orders with proper data types and date parsing
        orders = pd.read_csv('data/orders.csv')
        orders['priority_level'] = pd.to_numeric(orders['priority_level'], errors='coerce').fillna(1)
        orders['package_weight'] = pd.to_numeric(orders['package_weight'], errors='coerce').fillna(1)
        orders['assigned'] = orders.get('assigned', False)
        
        # Parse dates with specific format for orders
        date_columns = ['delivery_deadline', 'created_at', 'updated_at']
        for col in date_columns:
            orders[col] = pd.to_datetime(orders[col], format='%m/%d/%Y %H:%M', errors='coerce')
        
        # Load partners with proper data types
        partners = pd.read_csv('data/partners.csv')
        partners['capacity_kg'] = pd.to_numeric(partners['capacity_kg'], errors='coerce').fillna(25)
        partners['current_lat'] = pd.to_numeric(partners['current_lat'], errors='coerce').fillna(28.603)
        partners['current_lng'] = pd.to_numeric(partners['current_lng'], errors='coerce').fillna(77.201)
        partners['is_available'] = partners['is_available'].astype(bool)
        
        # Load other data
        stores = pd.read_csv('data/stores.csv')
        customers = pd.read_csv('data/customers.csv')
        traffic_data = pd.read_csv('data/traffic_data.csv')
        weather_data = pd.read_csv('data/weather_data.csv')
        delivery_history = pd.read_csv('data/delivery_history.csv')
        partner_performance = pd.read_csv('data/partner_performance.csv')
        zones = pd.read_csv('data/zones.csv')
        pricing = pd.read_csv('data/pricing.csv')
        
        # Convert dates in external data with ISO format
        for df in [traffic_data, weather_data]:
            date_cols = df.filter(like='time').columns.tolist() + df.filter(like='date').columns.tolist() + ['created_at']
            for col in date_cols:
                if col in df.columns:
                    df[col] = pd.to_datetime(df[col], format='%Y-%m-%d %H:%M', errors='coerce')
        
        # Convert dates in delivery history
        delivery_history_date_cols = ['pickup_time', 'delivery_time', 'created_at']
        for col in delivery_history_date_cols:
            if col in delivery_history.columns:
                delivery_history[col] = pd.to_datetime(delivery_history[col], format='%Y-%m-%d %H:%M', errors='coerce')
        
        return {
            'orders': orders,
            'partners': partners,
            'stores': stores,
            'customers': customers,
            'traffic_data': traffic_data,
            'weather_data': weather_data,
            'delivery_history': delivery_history,
            'partner_performance': partner_performance,
            'zones': zones,
            'pricing': pricing
        }
    except Exception as e:
        st.error(f"Error loading sample data: {str(e)}")
        return None

if upload_option == "Upload CSV Files":
    uploaded_files = {}
    file_names = [
        "orders.csv", "partners.csv", "stores.csv", "customers.csv",
        "traffic_data.csv", "weather_data.csv", "zones.csv", "pricing.csv",
        "delivery_history.csv", "partner_performance.csv"
    ]
    
    for file_name in file_names:
        uploaded_files[file_name] = st.sidebar.file_uploader(
            f"Upload {file_name}", type="csv", key=file_name
        )
    
    # Load uploaded data
    if all(uploaded_files.values()):
        try:
            orders_df = pd.read_csv(uploaded_files["orders.csv"])
            partners_df = pd.read_csv(uploaded_files["partners.csv"])
            stores_df = pd.read_csv(uploaded_files["stores.csv"])
            customers_df = pd.read_csv(uploaded_files["customers.csv"])
            traffic_data = pd.read_csv(uploaded_files["traffic_data.csv"])
            weather_data = pd.read_csv(uploaded_files["weather_data.csv"])
            zones_df = pd.read_csv(uploaded_files["zones.csv"])
            pricing_df = pd.read_csv(uploaded_files["pricing.csv"])
            delivery_history = pd.read_csv(uploaded_files["delivery_history.csv"])
            partner_performance = pd.read_csv(uploaded_files["partner_performance.csv"])
            
            # Update session state
            st.session_state.orders_df = orders_df
            st.session_state.partners_df = partners_df
            st.session_state.stores_df = stores_df
            st.session_state.customers_df = customers_df
            st.session_state.traffic_data = traffic_data
            st.session_state.weather_data = weather_data
            st.session_state.zones_df = zones_df
            st.session_state.pricing_df = pricing_df
            st.session_state.delivery_history = delivery_history
            st.session_state.partner_performance = partner_performance
            st.session_state.data_loaded = True
            
            st.sidebar.success("✅ All data loaded successfully!")
            
        except Exception as e:
            st.sidebar.error(f"❌ Error loading data: {str(e)}")

elif upload_option == "Use Sample Data":
    if st.sidebar.button("Load Sample Data"):
        try:
            # Load sample data from data folder
            sample_data = load_sample_data()
            if sample_data:
                orders_df = sample_data['orders']
                partners_df = sample_data['partners']
                stores_df = sample_data['stores']
                customers_df = sample_data['customers']
                traffic_data = sample_data['traffic_data']
                weather_data = sample_data['weather_data']
                zones_df = sample_data['zones']
                pricing_df = sample_data['pricing']
                delivery_history = sample_data['delivery_history']
                partner_performance = sample_data['partner_performance']
                
                # Update session state
                st.session_state.orders_df = orders_df
                st.session_state.partners_df = partners_df
                st.session_state.stores_df = stores_df
                st.session_state.customers_df = customers_df
                st.session_state.traffic_data = traffic_data
                st.session_state.weather_data = weather_data
                st.session_state.zones_df = zones_df
                st.session_state.pricing_df = pricing_df
                st.session_state.delivery_history = delivery_history
                st.session_state.partner_performance = partner_performance
                st.session_state.data_loaded = True
                
                st.sidebar.success("✅ Sample data loaded successfully!")
            
        except Exception as e:
            st.sidebar.error(f"❌ Error loading sample data: {str(e)}")

elif upload_option == "Load from Database":
    if st.sidebar.button("Load from Database"):
        try:
            orders_df, partners_df, assignments_df = load_from_db()
            st.session_state.orders_df = orders_df
            st.session_state.partners_df = partners_df
            st.session_state.data_loaded = True
            st.sidebar.success("✅ Data loaded from database!")
        except Exception as e:
            st.sidebar.error(f"❌ Error loading from database: {str(e)}")

# Main application logic
if st.session_state.data_loaded and st.session_state.orders_df is not None and st.session_state.partners_df is not None:
    
    # Get data from session state
    orders_df = st.session_state.orders_df
    partners_df = st.session_state.partners_df
    stores_df = st.session_state.stores_df
    customers_df = st.session_state.customers_df
    traffic_data = st.session_state.traffic_data
    weather_data = st.session_state.weather_data
    zones_df = st.session_state.zones_df
    pricing_df = st.session_state.pricing_df
    delivery_history = st.session_state.delivery_history
    partner_performance = st.session_state.partner_performance
    
    # Initialize advanced components
    assigner = WalmartDeliveryAssigner()
    optimizer = WalmartRouteOptimizer()
    analytics = WalmartDeliveryAnalytics()
    
    # Load external data into components
    assigner.load_external_data(traffic_data, weather_data, partner_performance, pricing_df)
    optimizer.load_external_data(traffic_data, weather_data)
    analytics.load_data(
        delivery_history=delivery_history,
        partner_performance=partner_performance,
        orders_data=orders_df,
        customers_data=customers_df,
        traffic_data=traffic_data,
        weather_data=weather_data,
        stores_data=stores_df,
        zones_data=zones_df
    )
    
    # Add 'assigned' column to orders if not present
    if 'assigned' not in orders_df.columns:
        orders_df['assigned'] = False
    
    # Sidebar filters
    st.sidebar.header("🔍 Filters")
    zone_filter = st.sidebar.selectbox(
        "Filter by Zone:",
        ["All Zones"] + list(orders_df['zone'].unique())
    )
    
    partner_filter = st.sidebar.text_input("Search Partner by ID or Name:")
    
    # --- Data Filtering (always available) ---
    filtered_orders = orders_df.copy()
    filtered_partners = partners_df.copy()

    if zone_filter != "All Zones":
        filtered_orders = filtered_orders[filtered_orders['zone'] == zone_filter]
        filtered_partners = filtered_partners[filtered_partners['zone'] == zone_filter]

    if partner_filter:
        filtered_partners = filtered_partners[
            (filtered_partners['partner_id'].astype(str).str.contains(partner_filter)) |
            (filtered_partners['name'].str.contains(partner_filter, case=False))
        ]

    # Check data size to prevent excessive processing
    if len(filtered_orders) > 200:
        st.warning(f"⚠️ Large dataset detected ({len(filtered_orders)} orders). Processing may take longer.")
        filtered_orders = filtered_orders.head(200)

    if len(filtered_partners) > 200:
        st.warning(f"⚠️ Large partner dataset detected ({len(filtered_partners)} partners). Processing may take longer.")
        filtered_partners = filtered_partners.head(200)

    st.info(f"Processing {len(filtered_orders)} orders with {len(filtered_partners)} partners...")
    
    # Main tabs
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📊 Dashboard", "🗺️ Route Optimization", "📈 Analytics", "⚙️ Manual Controls", "📋 Reports", "📦 Inventory & Product Analytics"
    ])
    
    with tab1:
        st.header("📊 Real-Time Dashboard")
        
        # KPI Metrics
        kpis = analytics.calculate_kpis()
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f"""
            <div class="metric-card {'success-metric' if kpis['delivery_success_rate'] >= 95 else 'warning-metric'}">
                <h3>🎯 Success Rate</h3>
                <h2>{kpis['delivery_success_rate']}%</h2>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="metric-card {'success-metric' if kpis['customer_satisfaction'] >= 4.5 else 'warning-metric'}">
                <h3>⭐ Customer Rating</h3>
                <h2>{kpis['customer_satisfaction']}/5.0</h2>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
            <div class="metric-card">
                <h3>⏱️ Avg Delivery Time</h3>
                <h2>{kpis['average_delivery_time']} min</h2>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            st.markdown(f"""
            <div class="metric-card">
                <h3>💰 Cost per Delivery</h3>
                <h2>${kpis['cost_per_delivery']}</h2>
            </div>
            """, unsafe_allow_html=True)
        
        # Assignment and Optimization
        def run_full_assignment():
            with st.spinner("Running AI-powered assignment and route optimization..."):
                try:
                    # Add progress tracking
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    status_text.text("Initializing assigner...")
                    progress_bar.progress(10)
                    
                    # Initialize assigner with external data
                    assigner = WalmartDeliveryAssigner()
                    assigner.load_external_data(traffic_data, weather_data, partner_performance, pricing_df)
                    
                    status_text.text("Filtering data...")
                    progress_bar.progress(20)
                    
                    # Filter data based on sidebar selections
                    filtered_orders = orders_df.copy()
                    filtered_partners = partners_df.copy()
                    
                    if zone_filter != "All Zones":
                        filtered_orders = filtered_orders[filtered_orders['zone'] == zone_filter]
                        filtered_partners = filtered_partners[filtered_partners['zone'] == zone_filter]
                    
                    if partner_filter:
                        filtered_partners = filtered_partners[
                            (filtered_partners['partner_id'].astype(str).str.contains(partner_filter)) |
                            (filtered_partners['name'].str.contains(partner_filter, case=False))
                        ]
                    
                    # Check data size to prevent excessive processing
                    if len(filtered_orders) > 200:  # Increased from 50
                        st.warning(f"⚠️ Large dataset detected ({len(filtered_orders)} orders). Processing may take longer.")
                        # Limit to first 200 orders for performance
                        filtered_orders = filtered_orders.head(200)
                    
                    if len(filtered_partners) > 200:  # Increased from 100
                        st.warning(f"⚠️ Large partner dataset detected ({len(filtered_partners)} partners). Processing may take longer.")
                        # Limit to first 200 partners for performance
                        filtered_partners = filtered_partners.head(200)
                    
                    st.info(f"Processing {len(filtered_orders)} orders with {len(filtered_partners)} partners...")
                    
                    status_text.text("Running AI assignment...")
                    progress_bar.progress(40)
                    
                    # Run assignment with timeout using threading
                    import threading
                    import time
                    
                    assignment_result = [None, None, None]  # [assignments, updated_orders, scores_df]
                    assignment_error = [None]
                    
                    def run_assignment():
                        try:
                            result = assigner.assign_orders_to_partners(
                                filtered_orders, filtered_partners
                            )
                            assignment_result[0] = result[0]  # assignments
                            assignment_result[1] = result[1]  # updated_orders
                            assignment_result[2] = result[2]  # scores_df
                        except Exception as e:
                            assignment_error[0] = e
                    
                    # Start assignment in a separate thread
                    assignment_thread = threading.Thread(target=run_assignment)
                    assignment_thread.start()
                    
                    # Wait for completion or timeout (60 seconds - increased from 30)
                    assignment_thread.join(timeout=60)
                    
                    if assignment_thread.is_alive():
                        st.error("❌ Assignment process timed out. Please try with fewer orders or partners.")
                        st.session_state.assignments_made = False
                        return
                    
                    if assignment_error[0]:
                        raise assignment_error[0]
                    
                    assignments, updated_orders, scores_df = assignment_result
                    
                    status_text.text("Generating routes...")
                    progress_bar.progress(70)
                    
                    if assignments:
                        # Generate partner routes in parallel
                        partner_routes = {}
                        optimizer = WalmartRouteOptimizer()
                        optimizer.load_external_data(traffic_data, weather_data)
                        
                        # Group assigned orders by partner
                        partner_to_orders = {}
                        for assignment in assignments:
                            partner_to_orders.setdefault(assignment['partner_id'], []).append(assignment['order_id'])
                        
                        route_times = {}
                        start_time = time.time()
                        def route_task(partner_id, assigned_orders):
                            t0 = time.time()
                            route_data = optimizer.optimize_partner_route(
                                partner_id, assigned_orders, updated_orders, filtered_partners
                            )
                            t1 = time.time()
                            route_times[partner_id] = t1 - t0
                            return partner_id, route_data
                        
                        with concurrent.futures.ThreadPoolExecutor() as executor:
                            future_to_partner = {
                                executor.submit(route_task, partner_id, assigned_orders): partner_id
                                for partner_id, assigned_orders in partner_to_orders.items()
                            }
                            for future in concurrent.futures.as_completed(future_to_partner):
                                partner_id, route_data = future.result()
                                partner_routes[partner_id] = route_data
                        total_route_time = time.time() - start_time
                        print(f"Total route generation time: {total_route_time:.2f} seconds")
                        for pid, t in route_times.items():
                            print(f"Route for partner {pid} took {t:.2f} seconds")
                        
                        st.session_state.partner_routes = partner_routes
                        
                        status_text.text("Finalizing...")
                        progress_bar.progress(90)
                        
                        st.session_state.assignments = assignments
                        st.session_state.updated_orders = updated_orders
                        st.session_state.scores_df = scores_df
                        st.session_state.assignments_made = True
                        
                        progress_bar.progress(100)
                        status_text.text("Complete!")
                        
                        st.success(f"✅ Successfully assigned {len(assignments)} orders to partners!")
                        
                        # Show assignment summary
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Orders Assigned", len(assignments))
                        with col2:
                            st.metric("Partners Used", len(set([a['partner_id'] for a in assignments])))
                        with col3:
                            avg_score = scores_df['composite_score'].mean() if not scores_df.empty else 0
                            st.metric("Avg Assignment Score", f"{avg_score:.1f}")
                    else:
                        st.warning("⚠️ No assignments made. Check partner availability and order requirements.")
                        st.session_state.assignments_made = False
                    
                except Exception as e:
                    st.error(f"❌ Error during assignment: {str(e)}")
                    st.error("Please check your data and try again.")
                    st.session_state.assignments_made = False
        
        def run_fast_assignment():
            """Simple assignment without complex scoring - much faster"""
            with st.spinner("Running fast assignment..."):
                try:
                    # Simple assignment: assign orders to available partners in same zone
                    assignments = []
                    assigned_orders = set()
                    partner_loads = {}
                    
                    # Filter available partners
                    available_partners = filtered_partners[filtered_partners['is_available'] == True]
                    
                    # Group partners by zone for faster lookup
                    zone_partners = {}
                    for zone in available_partners['zone'].unique():
                        zone_partners[zone] = available_partners[available_partners['zone'] == zone].to_dict('records')
                    
                    # Simple assignment loop
                    for _, order in filtered_orders.iterrows():
                        if order['order_id'] in assigned_orders:
                            continue
                            
                        zone = order['zone']
                        if zone not in zone_partners:
                            continue
                        
                        # Find first available partner with capacity
                        for partner in zone_partners[zone]:
                            current_load = partner_loads.get(partner['partner_id'], 0)
                            if current_load + order['package_weight'] <= partner['capacity_kg']:
                                assignments.append({
                                    'partner_id': partner['partner_id'],
                                    'order_id': order['order_id'],
                                    'score': 75.0,  # Default score
                                    'assigned_at': datetime.now()
                                })
                                assigned_orders.add(order['order_id'])
                                partner_loads[partner['partner_id']] = current_load + order['package_weight']
                                break
                    
                    if assignments:
                        st.session_state.assignments = assignments
                        st.session_state.updated_orders = filtered_orders.copy()
                        st.session_state.assignments_made = True
                        st.success(f"✅ Fast assignment completed! Assigned {len(assignments)} orders.")
                    else:
                        st.warning("⚠️ No assignments made with fast mode.")
                        
                except Exception as e:
                    st.error(f"❌ Error in fast assignment: {str(e)}")
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            if st.button("🚀 Run AI Assignment & Optimization", type="primary"):
                run_full_assignment()
        
        with col2:
            if st.button("⚡ Fast Assignment (Simple)"):
                run_fast_assignment()
        
        # Display assignments if available
        if ('assignments' in st.session_state and 
            st.session_state.assignments is not None and 
            len(st.session_state.assignments) > 0 and
            'partner_routes' in st.session_state and 
            st.session_state.partner_routes is not None and
            len(st.session_state.partner_routes) > 0):
            st.subheader("📋 Current Assignments")
            
            # Debug information
            with st.expander("🔍 Debug Information"):
                assignments_count = len(st.session_state.assignments) if st.session_state.assignments is not None else 0
                partner_routes_count = len(st.session_state.partner_routes) if st.session_state.partner_routes is not None else 0
                st.write(f"Assignments count: {assignments_count}")
                st.write(f"Partner routes count: {partner_routes_count}")
                st.write(f"Assignments made: {st.session_state.assignments_made}")
                st.write("Session state keys:", list(st.session_state.keys()))
            
            # Create assignments table
            assignment_data = []
            for assignment in st.session_state.assignments:
                try:
                    partner = filtered_partners[filtered_partners['partner_id'] == assignment['partner_id']].iloc[0]
                    order = st.session_state.updated_orders[st.session_state.updated_orders['order_id'] == assignment['order_id']].iloc[0]
                    
                    assignment_data.append({
                        'Partner ID': assignment['partner_id'],
                        'Partner Name': partner['name'],
                        'Order ID': assignment['order_id'],
                        'Score': round(assignment['score'], 2),
                        'Zone': order['zone'],
                        'Priority': order['priority_level']
                    })
                except Exception as e:
                    st.warning(f"Error processing assignment: {e}")
                    continue
            
            if assignment_data:
                st.dataframe(pd.DataFrame(assignment_data), use_container_width=True)
    
    with tab2:
        st.header("🗺️ Route Optimization & Visualization")
        st.subheader("📍 Interactive Delivery Map (Folium)")

        # Sidebar controls for partner/order selection
        selected_partner_id = st.selectbox(
            "Select Delivery Partner (show only this partner's route):",
            options=[None] + filtered_partners['partner_id'].tolist(),
            format_func=lambda x: f"Partner {x}" if x else "All Partners"
        )
        selected_order_id = st.selectbox(
            "Select Parcel/Order (highlight assigned partner and route):",
            options=[None] + filtered_orders['order_id'].tolist(),
            format_func=lambda x: f"Order {x}" if x else "All Parcels"
        )

        # Determine which partner to highlight
        highlight_partner_id = None
        if selected_partner_id:
            highlight_partner_id = selected_partner_id
        elif selected_order_id:
            # Show only the route segment for the selected order
            assigned_partner_id = None
            for assignment in st.session_state.assignments:
                if assignment['order_id'] == selected_order_id:
                    assigned_partner_id = assignment['partner_id']
                    break
            if assigned_partner_id and assigned_partner_id in st.session_state.partner_routes:
                partners_for_map = filtered_partners[filtered_partners['partner_id'] == assigned_partner_id]
                # Find the pickup and delivery indices for this order in the route
                route_data = st.session_state.partner_routes[assigned_partner_id]
                order_ids = [a['order_id'] for a in st.session_state.assignments if a['partner_id'] == assigned_partner_id]
                # Each order has pickup and delivery in order: [start, pickup1, delivery1, pickup2, delivery2, ...]
                # Find the index of this order in order_ids
                try:
                    order_idx = order_ids.index(selected_order_id)
                    pickup_idx = 1 + order_idx * 2
                    delivery_idx = pickup_idx + 1
                    # Always include the starting point (index 0)
                    route_points = [route_data['locations'][0], route_data['locations'][pickup_idx], route_data['locations'][delivery_idx]]
                    # Create a new route_data dict for just this segment
                    route_data_segment = dict(route_data)
                    route_data_segment['locations'] = route_points
                    # Optionally, filter etas if present
                    if 'etas' in route_data_segment:
                        route_data_segment['etas'] = [route_data['etas'][pickup_idx-1], route_data['etas'][delivery_idx-1]] if len(route_data['etas']) > delivery_idx-1 else []
                    partner_routes_for_map = {assigned_partner_id: route_data_segment}
                except Exception as e:
                    # Fallback: show only the partner's full route
                    partner_routes_for_map = {assigned_partner_id: route_data}
                assignments_for_map = [a for a in st.session_state.assignments if a['order_id'] == selected_order_id]
            else:
                partners_for_map = filtered_partners.iloc[0:0]  # Empty
                partner_routes_for_map = {}
                assignments_for_map = []
        elif highlight_partner_id:
            partners_for_map = filtered_partners[filtered_partners['partner_id'] == highlight_partner_id]
            partner_routes_for_map = {k: v for k, v in st.session_state.partner_routes.items() if str(k) == str(highlight_partner_id)}
            assignments_for_map = [a for a in st.session_state.assignments if str(a['partner_id']) == str(highlight_partner_id)]
        else:
            partners_for_map = filtered_partners
            partner_routes_for_map = st.session_state.partner_routes
            assignments_for_map = st.session_state.assignments

        # Create the advanced Folium map
        visualizer = WalmartDeliveryVisualizer()
        dashboard_map = visualizer.create_dashboard_map(
            orders_df=filtered_orders,
            partners_df=partners_for_map,
            partner_routes=partner_routes_for_map,
            stores_df=None,  # Add if you want store locations
            traffic_data=None,  # Add if you want traffic overlays
            weather_data=None,  # Add if you want weather overlays
            zones_df=None,  # Add if you want zone overlays
            assignments=assignments_for_map
        )
        st.components.v1.html(dashboard_map._repr_html_(), height=600)

        # Route details and analytics (always show, with message if missing)
        st.subheader("🚗 Route Details & Analytics")
        if ('assignments' in st.session_state and 
            st.session_state.assignments is not None and 
            len(st.session_state.assignments) > 0 and
            'partner_routes' in st.session_state and 
            st.session_state.partner_routes is not None and
            len(st.session_state.partner_routes) > 0):
            total_distance = sum(route_data['total_distance'] for route_data in st.session_state.partner_routes.values())
            total_time = sum(route_data['total_time'] for route_data in st.session_state.partner_routes.values())
            total_orders = len(st.session_state.assignments)
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Routes", len(st.session_state.partner_routes))
            with col2:
                st.metric("Total Distance", f"{total_distance:.1f} km")
            with col3:
                st.metric("Total Time", f"{total_time:.1f} min")
            with col4:
                st.metric("Total Orders", total_orders)
            # Route efficiency metrics
            if total_orders > 0:
                avg_distance_per_order = total_distance / total_orders
                avg_time_per_order = total_time / total_orders
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Avg Distance/Order", f"{avg_distance_per_order:.1f} km")
                with col2:
                    st.metric("Avg Time/Order", f"{avg_time_per_order:.1f} min")
            st.markdown("---")
            # Individual partner routes
            for partner_id, route_data in st.session_state.partner_routes.items():
                try:
                    partner = filtered_partners[filtered_partners['partner_id'] == partner_id].iloc[0]
                    assigned_orders = [a for a in st.session_state.assignments if a['partner_id'] == partner_id]
                    with st.expander(f"🚚 Partner {partner_id} - {partner['name']} ({partner['vehicle_type'].upper()})", expanded=True):
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("Total Distance", f"{route_data['total_distance']:.1f} km")
                        with col2:
                            st.metric("Total Time", f"{route_data['total_time']:.1f} min")
                        with col3:
                            st.metric("Orders Assigned", len(assigned_orders))
                        with col4:
                            efficiency = (len(assigned_orders) / route_data['total_distance']) if route_data['total_distance'] > 0 else 0
                            st.metric("Efficiency", f"{efficiency:.2f} orders/km")
                        st.markdown("**📍 Route Overview:**")
                        route_points = route_data['locations']
                        if len(route_points) > 1:
                            route_info = []
                            for i, point in enumerate(route_points):
                                if i == 0:
                                    route_info.append(f"**{i+1}.** 🚚 **Starting Point** - Partner {partner_id}")
                                else:
                                    order_index = (i - 1) // 2
                                    is_pickup = (i - 1) % 2 == 0
                                    if is_pickup:
                                        route_info.append(f"**{i+1}.** 📦 **Pickup** - Order {order_index + 1}")
                                    else:
                                        route_info.append(f"**{i+1}.** 🏠 **Delivery** - Order {order_index + 1}")
                            cols = st.columns(3)
                            for i, info in enumerate(route_info):
                                cols[i % 3].markdown(info)
                        route_efficiency = len(assigned_orders) / route_data['total_distance'] if route_data['total_distance'] > 0 else 0
                        st.metric("Route Efficiency", f"{route_efficiency:.2f} orders/km")
                except Exception as e:
                    st.warning(f"Error processing route for partner {partner_id}: {e}")
                    continue
        else:
            st.info("No route details available. Please run AI Assignment & Optimization.")
    
    with tab3:
        st.header("📈 Advanced Analytics")
        
        # Analytics tabs
        analytics_tab1, analytics_tab2, analytics_tab3, analytics_tab4, analytics_tab5 = st.tabs([
            "📊 Performance Metrics", "🔮 Demand Prediction", "👥 Partner Analysis", "📈 Prediction Accuracy", "⚠️ Anomalies"
        ])
        
        with analytics_tab1:
            st.subheader("Performance Metrics")
            
            # Get KPIs
            kpis = analytics.calculate_kpis()
            
            # Display KPIs in columns
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Delivery Success Rate", f"{kpis['delivery_success_rate']}%")
                st.metric("Customer Satisfaction", f"{kpis['customer_satisfaction']}/5.0")
                
            with col2:
                st.metric("Average Delivery Time", f"{kpis['average_delivery_time']} min")
                st.metric("Cost per Delivery", f"${kpis['cost_per_delivery']}")
                
            with col3:
                st.metric("Partner Utilization", f"{kpis['partner_utilization']}%")
                st.metric("Peak Hour Capacity", kpis['peak_hour_capacity'])
        
        with analytics_tab2:
            st.subheader("Demand Prediction")
            
            # Zone selection for prediction
            zones = orders_df['zone'].unique()
            selected_zone = st.selectbox(
                "Select Zone for Prediction",
                ["All Zones"] + list(zones)
            )
            
            # Days ahead selection
            days_ahead = st.slider("Prediction Days", 1, 30, 7)
            
            # Get predictions
            zone_for_pred = None if selected_zone == "All Zones" else selected_zone
            demand_pred = analytics.predict_demand(zone=zone_for_pred, days_ahead=days_ahead)
            
            if demand_pred is not None and not demand_pred.empty:
                # Show predictions table
                st.dataframe(demand_pred, use_container_width=True)
                
                # Plot predictions
                fig = go.Figure()
                
                # Add predicted orders line
                fig.add_trace(go.Scatter(
                    x=demand_pred['date'],
                    y=demand_pred['predicted_orders'],
                    mode='lines+markers',
                    name='Predicted Orders',
                    line=dict(color='blue')
                ))
                
                fig.update_layout(
                    title=f"Demand Forecast - {selected_zone}",
                    xaxis_title="Date",
                    yaxis_title="Predicted Orders",
                    hovermode='x unified'
                )
                
                st.plotly_chart(fig, use_container_width=True)
                
                # Show model metrics if available
                metrics = analytics.get_model_metrics()
                if metrics:
                    st.subheader("Model Performance Metrics")
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.metric("Training MAPE", f"{metrics['train_mape']:.2f}%")
                        st.metric("Training RMSE", f"{metrics['train_rmse']:.2f}")
                        
                    with col2:
                        st.metric("Test MAPE", f"{metrics['test_mape']:.2f}%")
                        st.metric("Test RMSE", f"{metrics['test_rmse']:.2f}")
            else:
                st.warning("No predictions available. This could be due to insufficient data or model initialization issues.")
        
        with analytics_tab3:
            st.subheader("Partner Analysis")
            
            # Partner performance analysis
            partner_analysis = analytics.analyze_partner_performance()
            if not partner_analysis.empty:
                st.dataframe(partner_analysis, use_container_width=True)
                
                # Performance chart
                fig = px.bar(
                    partner_analysis,
                    x='partner_id',
                    y='efficiency_score',
                    title="Partner Efficiency Scores",
                    color='on_time_rate',
                    color_continuous_scale='RdYlGn'
                )
                st.plotly_chart(fig, use_container_width=True)
        
        with analytics_tab4:
            st.subheader("Prediction Accuracy Analysis")
            
            # Get prediction accuracy analysis
            accuracy_df = analytics.analyze_prediction_accuracy()
            if accuracy_df is not None and not accuracy_df.empty:
                # Show accuracy metrics
                st.dataframe(accuracy_df, use_container_width=True)
                
                # Plot actual vs predicted
                fig = go.Figure()
                
                fig.add_trace(go.Scatter(
                    x=accuracy_df['date'],
                    y=accuracy_df['actual'],
                    mode='lines+markers',
                    name='Actual Orders',
                    line=dict(color='blue')
                ))
                
                fig.add_trace(go.Scatter(
                    x=accuracy_df['date'],
                    y=accuracy_df['predicted'],
                    mode='lines+markers',
                    name='Predicted Orders',
                    line=dict(color='red')
                ))
                
                fig.update_layout(
                    title="Actual vs Predicted Orders",
                    xaxis_title="Date",
                    yaxis_title="Orders",
                    hovermode='x unified'
                )
                
                st.plotly_chart(fig, use_container_width=True)
                
                # Show error distribution
                fig = px.histogram(
                    accuracy_df,
                    x='percentage_error',
                    title="Prediction Error Distribution",
                    labels={'percentage_error': 'Percentage Error (%)'}
                )
                st.plotly_chart(fig, use_container_width=True)
        
        with analytics_tab5:
            st.subheader("Anomaly Detection")
            
            # Anomaly threshold selection
            threshold = st.slider("Anomaly Detection Threshold (Z-score)", 1.0, 5.0, 2.0, 0.1)
            
            # Get anomalies
            anomalies_df = analytics.get_anomalies(threshold=threshold)
            if anomalies_df is not None and not anomalies_df.empty:
                st.dataframe(anomalies_df, use_container_width=True)
                
                # Plot anomalies
                fig = go.Figure()
                
                # Add all orders
                daily_orders = orders_df.groupby(
                    pd.to_datetime(orders_df['created_at']).dt.date
                ).size()
                
                fig.add_trace(go.Scatter(
                    x=daily_orders.index,
                    y=daily_orders.values,
                    mode='lines',
                    name='Daily Orders',
                    line=dict(color='blue')
                ))
                
                # Add anomalies
                fig.add_trace(go.Scatter(
                    x=anomalies_df['date'],
                    y=anomalies_df['order_count'],
                    mode='markers',
                    name='Anomalies',
                    marker=dict(
                        color='red',
                        size=10,
                        symbol='circle'
                    )
                ))
                
                fig.update_layout(
                    title="Order Anomalies Detection",
                    xaxis_title="Date",
                    yaxis_title="Orders",
                    hovermode='x unified'
                )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No anomalies detected with the current threshold.")
    
    with tab4:
        st.header("⚙️ Manual Controls")
        
        st.subheader("Manual Assignment Override")
        
        # Manual assignment interface
        col1, col2 = st.columns(2)
        
        with col1:
            selected_order = st.selectbox(
                "Select Order:",
                options=filtered_orders[~filtered_orders['assigned']]['order_id'].tolist()
            )
        
        with col2:
            selected_partner = st.selectbox(
                "Select Partner:",
                options=filtered_partners[filtered_partners['is_available']]['partner_id'].tolist()
            )
        
        if st.button("Assign Order Manually"):
            if selected_order and selected_partner:
                # Add manual assignment logic here
                st.success(f"Order {selected_order} manually assigned to Partner {selected_partner}")
        
        st.subheader("Re-optimize Routes")
        if st.button("🔄 Re-optimize All Routes"):
            st.info("Route re-optimization feature would be implemented here")
    
    with tab5:
        st.header("📋 Reports & Export")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("📊 Generate Analytics Report"):
                report = analytics.export_analytics_report()
                st.success("Analytics report generated successfully!")
                st.json(report)
        
        with col2:
            if st.button("💾 Save to Database"):
                if st.session_state.assignments_made:
                    assignments_df = pd.DataFrame(st.session_state.assignments)
                    save_to_db(st.session_state.updated_orders, filtered_partners, assignments_df)
                    st.success("Data saved to database successfully!")
        
        # Export assignments
        if st.session_state.assignments_made and 'assignments' in st.session_state:
            st.subheader("Export Assignments")
            
            # Create export data
            export_data = []
            for assignment in st.session_state.assignments:
                partner = filtered_partners[filtered_partners['partner_id'] == assignment['partner_id']].iloc[0]
                order = st.session_state.updated_orders[st.session_state.updated_orders['order_id'] == assignment['order_id']].iloc[0]
                
                export_data.append({
                    'partner_id': assignment['partner_id'],
                    'partner_name': partner['name'],
                    'order_id': assignment['order_id'],
                    'customer_id': order.get('customer_id', 'N/A'),
                    'zone': order['zone'],
                    'priority_level': order['priority_level'],
                    'package_weight': order['package_weight'],
                    'assignment_score': round(assignment['score'], 2),
                    'assigned_at': assignment['assigned_at']
                })
            
            export_df = pd.DataFrame(export_data)
            
            # Download button
            csv = export_df.to_csv(index=False)
            st.download_button(
                label="📥 Download Assignments CSV",
                data=csv,
                file_name=f"walmart_assignments_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
            
            st.dataframe(export_df, use_container_width=True)

    with tab6:
        st.header("📦 Inventory & Product Analytics")
        st.info("Analyze product, category, and brand demand to help with inventory management.")
        product_analysis = analytics.product_inventory_analysis()
        if product_analysis:
            st.subheader("Top Products by Quantity")
            st.dataframe(product_analysis['top_products'].head(10), use_container_width=True)
            st.bar_chart(product_analysis['top_products'].set_index('product_name').head(10)['total_quantity'])

            st.subheader("Top Categories by Quantity")
            st.dataframe(product_analysis['top_categories'], use_container_width=True)
            st.bar_chart(product_analysis['top_categories'].set_index('category')['total_quantity'])

            st.subheader("Top Brands by Quantity")
            st.dataframe(product_analysis['top_brands'], use_container_width=True)
            st.bar_chart(product_analysis['top_brands'].set_index('brand')['total_quantity'])

            st.subheader("Promotion Impact")
            st.dataframe(product_analysis['promotion_impact'], use_container_width=True)
            st.bar_chart(product_analysis['promotion_impact'].set_index('promotion_applied')['total_quantity'])
        else:
            st.warning("No product-level data available. Please ensure order_items.csv is generated.")

else:
    st.info("👆 Please upload data files or load sample data to begin using the Walmart Delivery System.")
    
    # Show sample data structure
    with st.expander("📋 Sample Data Structure"):
        st.write("""
        **Required CSV Files:**
        - `orders.csv`: Customer orders with pickup/delivery locations
        - `partners.csv`: Delivery partner information
        - `stores.csv`: Walmart store locations
        - `customers.csv`: Customer information and preferences
        - `traffic_data.csv`: Real-time traffic conditions
        - `weather_data.csv`: Weather conditions
        - `zones.csv`: Delivery zone configurations
        - `pricing.csv`: Dynamic pricing rules
        - `delivery_history.csv`: Historical delivery data
        - `partner_performance.csv`: Partner performance metrics
        """)

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #666;">
    <p>🚚 Walmart Smart Last-Mile Delivery System | Powered by AI & Advanced Analytics</p>
</div>
""", unsafe_allow_html=True) 
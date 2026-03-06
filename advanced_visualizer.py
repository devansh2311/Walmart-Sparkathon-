import folium
from folium.plugins import AntPath, HeatMap, MarkerCluster
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import openrouteservice

class WalmartDeliveryVisualizer:
    def __init__(self):
        self.colors = ['red', 'blue', 'green', 'purple', 'orange', 'darkred', 'lightred', 'beige', 'darkblue', 'darkgreen']
        self.map_layers = {}
        
    def create_base_map(self, center_lat, center_lng, zoom_start=12):
        """Create base map with Walmart branding"""
        m = folium.Map(
            location=[center_lat, center_lng],
            zoom_start=zoom_start,
            tiles='OpenStreetMap',
            control_scale=True
        )
        
        # Add Walmart branding
        folium.TileLayer(
            tiles='https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
            attr='Walmart Delivery System',
            name='Base Map'
        ).add_to(m)
        
        return m
    
    def add_store_locations(self, map_obj, stores_df):
        """Add Walmart store locations to map with compatible icons"""
        if stores_df is None or stores_df.empty:
            return map_obj
            
        store_layer = folium.FeatureGroup(name='Walmart Stores', show=True)
        
        for _, store in stores_df.iterrows():
            # Use fa-shopping-cart for all stores (guaranteed to work)
            icon_color = 'blue'
            icon_name = 'shopping-cart'
            folium.Marker(
                location=[store['lat'], store['lng']],
                popup=f"""
                <b>{store['store_name']}</b><br>
                Type: {store['store_type']}<br>
                Address: {store['address']}<br>
                Zone: {store['zone']}<br>
                Capacity: {store['pickup_capacity']} orders/day
                """,
                icon=folium.Icon(color=icon_color, icon=icon_name, prefix='fa'),
                tooltip=store['store_name']
            ).add_to(store_layer)
        
        store_layer.add_to(map_obj)
        self.map_layers['stores'] = store_layer
        return map_obj
    
    def add_traffic_heatmap(self, map_obj, traffic_data):
        """Add traffic heatmap layer"""
        if traffic_data is None or traffic_data.empty:
            return map_obj
        
        # Create heatmap data
        heatmap_data = []
        for _, row in traffic_data.iterrows():
            # Check if lat/lng columns exist
            if 'lat' in row and 'lng' in row:
                # Traffic intensity based on level
                intensity = {'low': 0.3, 'medium': 0.6, 'high': 1.0}.get(row['traffic_level'], 0.5)
                heatmap_data.append([row['lat'], row['lng'], intensity])
        
        if heatmap_data:
            HeatMap(
                heatmap_data,
                name='Traffic Conditions',
                radius=25,
                blur=15,
                max_zoom=13
            ).add_to(map_obj)
        
        return map_obj
    
    def add_weather_overlay(self, map_obj, weather_data):
        """Add weather conditions overlay"""
        if weather_data is None or weather_data.empty:
            return map_obj
        
        weather_layer = folium.FeatureGroup(name='Weather Conditions', show=False)
        
        for _, weather in weather_data.iterrows():
            # Check if lat/lng columns exist
            if 'lat' in weather and 'lng' in weather:
                # Weather condition colors
                weather_colors = {
                    'clear': 'yellow',
                    'cloudy': 'gray',
                    'rain': 'blue',
                    'snow': 'white',
                    'storm': 'red',
                    'fog': 'lightgray'
                }
                
                color = weather_colors.get(weather['weather_condition'], 'gray')
                
                folium.CircleMarker(
                    location=[weather['lat'], weather['lng']],
                    radius=20,
                    popup=f"""
                    <b>Weather: {weather['weather_condition']}</b><br>
                    Temperature: {weather['temperature_c']}°C<br>
                    Humidity: {weather['humidity_percent']}%<br>
                    Wind: {weather['wind_speed_kmh']} km/h
                    """,
                    color=color,
                    fill=True,
                    fillOpacity=0.3
                ).add_to(weather_layer)
        
        weather_layer.add_to(map_obj)
        self.map_layers['weather'] = weather_layer
        return map_obj
    
    def add_delivery_zones(self, map_obj, zones_df):
        """Add delivery zone boundaries"""
        if zones_df is None or zones_df.empty:
            return map_obj
            
        zones_layer = folium.FeatureGroup(name='Delivery Zones', show=False)
        
        for _, zone in zones_df.iterrows():
            folium.Circle(
                location=[zone['center_lat'], zone['center_lng']],
                radius=zone['radius_km'] * 1000,  # Convert to meters
                popup=f"""
                <b>{zone['zone_name']}</b><br>
                Radius: {zone['radius_km']} km<br>
                Partners: {zone['partner_count']}<br>
                Daily Orders: {zone['order_volume_daily']}<br>
                Est. Delivery Time: {zone['estimated_delivery_time_min']} min
                """,
                color='blue',
                fill=True,
                fillOpacity=0.1,
                weight=2
            ).add_to(zones_layer)
        
        zones_layer.add_to(map_obj)
        self.map_layers['zones'] = zones_layer
        return map_obj
    
    def add_partner_routes(self, map_obj, partner_routes, orders_df, partners_df, show_etas=True):
        """Add optimized partner routes with ETA information and road-following polylines using ORS"""
        if not partner_routes:
            return map_obj
        
        import streamlit as st
        ORS_API_KEY = st.secrets["ORS_API_KEY"] if "ORS_API_KEY" in st.secrets else "YOUR_ORS_API_KEY_HERE"
        client = None
        if ORS_API_KEY and ORS_API_KEY != "YOUR_ORS_API_KEY_HERE":
            client = openrouteservice.Client(key=ORS_API_KEY)
        else:
            client = None
        
        routes_layer = folium.FeatureGroup(name='Partner Routes', show=True)
        colors = [
            'red', 'blue', 'green', 'purple', 'orange', 'darkred', 'darkblue',
            'darkgreen', 'black', 'gray', 'cadetblue', 'darkpurple'
        ]
        
        for i, (partner_id, route_data) in enumerate(partner_routes.items()):
            try:
                partner = partners_df[partners_df['partner_id'] == partner_id].iloc[0]
                color = colors[i % len(colors)]
                route_points = [loc for loc in route_data['locations']]
                if len(route_points) > 1:
                    if client:
                        try:
                            coords = [(lng, lat) for lat, lng in route_points]
                            ors_route = client.directions(coords, profile='driving-car', format='geojson')
                            polyline = ors_route['features'][0]['geometry']['coordinates']
                            polyline_latlng = [(lat, lng) for lng, lat in polyline]
                            folium.PolyLine(
                                polyline_latlng,
                                color=color,
                                weight=4,
                                opacity=0.8,
                                popup=f"""
                                <div style='width: 250px;'>
                                    <h4>🚚 Partner {partner_id} Route</h4>
                                    <b>{partner['name']}</b><br>
                                    Vehicle: {partner['vehicle_type']}<br>
                                    Total Distance: {route_data['total_distance']:.1f} km<br>
                                    Total Time: {route_data['total_time']:.1f} min<br>
                                    Orders: {len(route_data['locations']) - 1} stops
                                </div>""",
                                tooltip=f"Partner {partner_id} - {partner['name']}"
                            ).add_to(routes_layer)
                        except Exception as e:
                            print(f"ORS routing failed for partner {partner_id}: {e}. Showing straight line.")
                            folium.PolyLine(
                                route_points,
                                color=color,
                                weight=4,
                                opacity=0.8,
                                popup=f"""
                                <div style='width: 250px;'>
                                    <h4>🚚 Partner {partner_id} Route</h4>
                                    <b>{partner['name']}</b><br>
                                    Vehicle: {partner['vehicle_type']}<br>
                                    Total Distance: {route_data['total_distance']:.1f} km<br>
                                    Total Time: {route_data['total_time']:.1f} min<br>
                                    Orders: {len(route_data['locations']) - 1} stops
                                </div>""",
                                tooltip=f"Partner {partner_id} - {partner['name']}"
                            ).add_to(routes_layer)
                    else:
                        folium.PolyLine(
                            route_points,
                            color=color,
                            weight=4,
                            opacity=0.8,
                            popup=f"""
                            <div style='width: 250px;'>
                                <h4>🚚 Partner {partner_id} Route</h4>
                                <b>{partner['name']}</b><br>
                                Vehicle: {partner['vehicle_type']}<br>
                                Total Distance: {route_data['total_distance']:.1f} km<br>
                                Total Time: {route_data['total_time']:.1f} min<br>
                                Orders: {len(route_data['locations']) - 1} stops
                            </div>""",
                            tooltip=f"Partner {partner_id} - {partner['name']}"
                        ).add_to(routes_layer)

                    # Add stop markers for each point in the route
                    for j, location in enumerate(route_points):
                        if j == 0:
                            # Partner starting point
                            folium.CircleMarker(
                                location=location,
                                radius=15,
                                popup=f"""
                                <div style=\"width: 200px;\">
                                    <h4>🚚 Partner {partner_id}</h4>
                                    <b>{partner['name']}</b><br>
                                    Vehicle: {partner['vehicle_type']}<br>
                                    Zone: {partner['zone']}<br>
                                    Capacity: {partner['capacity_kg']} kg<br>
                                    <hr>
                                    <b>Starting Point</b>
                                </div>
                                """,
                                color=color,
                                fill=True,
                                fillOpacity=0.8,
                                weight=3
                            ).add_to(routes_layer)
                        else:
                            # Order pickup/delivery points
                            order_index = (j - 1) // 2  # Calculate which order this is
                            is_pickup = (j - 1) % 2 == 0
                            if is_pickup:
                                icon_type = "📦"
                                stop_type = "Pickup"
                            else:
                                icon_type = "🏠"
                                stop_type = "Delivery"
                            # Get ETA information if available
                            eta_info = ""
                            if show_etas and j-1 < len(route_data.get('etas', [])):
                                eta_info = route_data['etas'][j-1]
                                eta_time = eta_info['eta'].strftime('%H:%M')
                                eta_text = f"<br>ETA: {eta_time}<br>Travel: {eta_info['travel_time_minutes']:.1f} min"
                            else:
                                eta_text = ""
                            folium.CircleMarker(
                                location=location,
                                radius=10,
                                popup=f"""
                                <div style=\"width: 200px;\">
                                    <h4>{icon_type} Stop {j}</h4>
                                    <b>{stop_type}</b><br>
                                    Order: {order_index + 1}<br>
                                    {eta_text}
                                </div>
                                """,
                                color=color,
                                fill=True,
                                fillOpacity=0.7,
                                weight=2
                            ).add_to(routes_layer)
            
            except Exception as e:
                print(f"Error processing route for partner {partner_id}: {e}")
                continue
        
        routes_layer.add_to(map_obj)
        self.map_layers['partner_routes'] = routes_layer
        return map_obj
    
    def add_order_clusters(self, map_obj, orders_df):
        """Add order location clusters with compatible icons"""
        if orders_df is None or orders_df.empty:
            return map_obj
        
        # Separate pickup and delivery locations
        pickup_locations = [[row['pickup_lat'], row['pickup_lng']] for _, row in orders_df.iterrows()]
        delivery_locations = [[row['drop_lat'], row['drop_lng']] for _, row in orders_df.iterrows()]
        
        # Create clusters
        pickup_cluster = MarkerCluster(
            name='Pickup Locations',
            overlay=True,
            control=True
        )
        
        delivery_cluster = MarkerCluster(
            name='Delivery Locations',
            overlay=True,
            control=True
        )
        
        # Add pickup markers (fa-arrow-up, green)
        for i, (lat, lng) in enumerate(pickup_locations):
            order = orders_df.iloc[i]
            folium.Marker(
                location=[lat, lng],
                popup=f"""
                <b>Order {order['order_id']}</b><br>
                Weight: {order['package_weight']} kg<br>
                Priority: {order['priority_level']}<br>
                Deadline: {order['delivery_deadline']}
                """,
                icon=folium.Icon(color='green', icon='arrow-up', prefix='fa')
            ).add_to(pickup_cluster)
        
        # Add delivery markers (fa-arrow-down, red)
        for i, (lat, lng) in enumerate(delivery_locations):
            order = orders_df.iloc[i]
            folium.Marker(
                location=[lat, lng],
                popup=f"""
                <b>Order {order['order_id']}</b><br>
                Customer: {order.get('customer_id', 'N/A')}<br>
                Zone: {order['zone']}<br>
                Status: {order.get('order_status', 'N/A')}
                """,
                icon=folium.Icon(color='red', icon='arrow-down', prefix='fa')
            ).add_to(delivery_cluster)
        
        pickup_cluster.add_to(map_obj)
        delivery_cluster.add_to(map_obj)
        
        return map_obj
    
    def add_real_time_tracking(self, map_obj, partner_locations):
        """Add real-time partner location tracking with fa-user icon"""
        if not partner_locations:
            return map_obj
            
        tracking_layer = folium.FeatureGroup(name='Live Tracking', show=True)
        
        for partner_id, location in partner_locations.items():
            folium.Marker(
                location=location,
                popup=f"Partner {partner_id} - Live Location",
                icon=folium.Icon(color='orange', icon='user', prefix='fa')
            ).add_to(tracking_layer)
        
        tracking_layer.add_to(map_obj)
        self.map_layers['tracking'] = tracking_layer
        return map_obj
    
    def add_partner_locations(self, map_obj, partners_df, partner_routes=None, orders_df=None, assignments=None):
        """Add all partner locations to the map with enhanced popups and compatible icons"""
        if partners_df is None or partners_df.empty:
            return map_obj
            
        partners_layer = folium.FeatureGroup(name='All Partners', show=False)
        
        for _, partner in partners_df.iterrows():
            # Determine if this partner is delivering (has a route)
            is_delivering = partner_routes and partner['partner_id'] in partner_routes
            icon_color = 'gray'
            icon_name = 'ban'
            # Use only compatible icons for each vehicle type and status
            if partner['is_available']:
                if is_delivering:
                    if partner['vehicle_type'] == 'van':
                        icon_color = 'red'
                        icon_name = 'truck'
                    elif partner['vehicle_type'] == 'EV':
                        icon_color = 'green'
                        icon_name = 'bolt'  # fallback to 'car' if not visible
                    else:  # bike
                        icon_color = 'orange'
                        icon_name = 'bicycle'
                else:
                    if partner['vehicle_type'] == 'van':
                        icon_color = 'blue'
                        icon_name = 'truck'
                    elif partner['vehicle_type'] == 'EV':
                        icon_color = 'green'
                        icon_name = 'bolt'  # fallback to 'car' if not visible
                    else:  # bike
                        icon_color = 'orange'
                        icon_name = 'bicycle'
            
            # Gather assigned orders and route info
            assigned_orders = []
            if assignments is not None:
                assigned_orders = [a for a in assignments if a['partner_id'] == partner['partner_id']]
            route_data = None
            if partner_routes and partner['partner_id'] in partner_routes:
                route_data = partner_routes[partner['partner_id']]
            
            # Orders info
            orders_html = "<ul>"
            if assigned_orders and orders_df is not None:
                for a in assigned_orders:
                    try:
                        order = orders_df[orders_df['order_id'] == a['order_id']].iloc[0]
                        orders_html += f"<li>Order <b>{order['order_id']}</b> (Priority: {order['priority_level']}, Weight: {order['package_weight']}kg, Zone: {order['zone']})</li>"
                    except Exception:
                        orders_html += f"<li>Order <b>{a['order_id']}</b></li>"
                orders_html += "</ul>"
            else:
                orders_html = "<i>No orders assigned</i>"
            
            # Route/ETA info
            eta_html = ""
            end_location_html = ""
            efficiency_html = ""
            utilization_html = ""
            if route_data:
                total_distance = route_data.get('total_distance', 0)
                total_time = route_data.get('total_time', 0)
                etas = route_data.get('etas', [])
                end_location = route_data['locations'][-1] if 'locations' in route_data and route_data['locations'] else None
                efficiency = (len(assigned_orders) / total_distance) if total_distance > 0 else 0
                utilization = (sum(a.get('package_weight', 0) for a in assigned_orders) / partner['capacity_kg'] * 100) if partner['capacity_kg'] > 0 else 0
                eta_html = f"<b>ETA:</b> {etas[-1]['eta'].strftime('%H:%M') if etas else 'N/A'}<br>"
                end_location_html = f"<b>End Location:</b> {end_location if end_location else 'N/A'}<br>"
                efficiency_html = f"<b>Route Efficiency:</b> {efficiency:.2f} orders/km<br>"
                utilization_html = f"<b>Capacity Utilization:</b> {utilization:.1f}%<br>"
            
            popup_html = f'''
                <div style="width: 260px;">
                    <h4>🚚 Partner {partner['partner_id']}</h4>
                    <b>{partner['name']}</b><br>
                    Vehicle: {partner['vehicle_type']}<br>
                    Zone: {partner['zone']}<br>
                    Capacity: {partner['capacity_kg']} kg<br>
                    Status: {'🟢 Available' if partner['is_available'] else '🔴 Busy'}<br>
                    {utilization_html}
                    {efficiency_html}
                    <hr>
                    <b>Orders Assigned:</b><br>
                    {orders_html}
                    <hr>
                    {eta_html}
                    {end_location_html}
                </div>
            '''
            
            folium.Marker(
                location=[partner['current_lat'], partner['current_lng']],
                popup=folium.Popup(popup_html, max_width=350),
                icon=folium.Icon(color=icon_color, icon=icon_name, prefix='fa'),
                tooltip=f"{partner['partner_id']} - {partner['name']} ({'Delivering' if is_delivering else 'Available'})"
            ).add_to(partners_layer)
        
        partners_layer.add_to(map_obj)
        self.map_layers['all_partners'] = partners_layer
        return map_obj
    
    def create_dashboard_map(self, orders_df, partners_df, partner_routes, 
                           stores_df=None, traffic_data=None, weather_data=None, 
                           zones_df=None, assignments=None):
        """Create comprehensive dashboard map with all layers"""
        
        # Calculate center point
        if orders_df is not None and not orders_df.empty:
            center_lat = orders_df['pickup_lat'].mean()
            center_lng = orders_df['pickup_lng'].mean()
        else:
            center_lat, center_lng = 40.7505, -73.9934  # Default to Manhattan
        
        # Create base map with better styling
        m = folium.Map(
            location=[center_lat, center_lng],
            zoom_start=12,
            tiles='OpenStreetMap',
            control_scale=True
        )
        
        # Add multiple tile layers for better visualization
        folium.TileLayer(
            tiles='https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
            attr='OpenStreetMap',
            name='Street Map'
        ).add_to(m)
        
        folium.TileLayer(
            tiles='https://{s}.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png',
            attr='Hot OSM',
            name='Hot OSM'
        ).add_to(m)
        
        folium.TileLayer(
            tiles='https://{s}.tile.openstreetmap.fr/osmfr/{z}/{x}/{y}.png',
            attr='OSM France',
            name='OSM France'
        ).add_to(m)
        
        # Add all layers
        if stores_df is not None:
            m = self.add_store_locations(m, stores_df)
        
        if traffic_data is not None:
            m = self.add_traffic_heatmap(m, traffic_data)
        
        if weather_data is not None:
            m = self.add_weather_overlay(m, weather_data)
        
        if zones_df is not None:
            m = self.add_delivery_zones(m, zones_df)
        
        # Add partner routes with enhanced styling
        m = self.add_partner_routes(m, partner_routes, orders_df, partners_df)
        
        # Add order clusters with better styling
        m = self.add_order_clusters(m, orders_df)
        
        # Add partner locations (pass routes, orders, assignments for enhanced popups)
        m = self.add_partner_locations(m, partners_df, partner_routes, orders_df, assignments)
        
        # Add layer control with better styling
        folium.LayerControl(
            position='topright',
            collapsed=False,
            overlay=True,
            control=True
        ).add_to(m)
        
        # Add fullscreen option
        folium.plugins.Fullscreen(
            position='topleft',
            title='Expand me',
            title_cancel='Exit me',
            force_separate_button=True
        ).add_to(m)
        
        # Add minimap
        folium.plugins.MiniMap(
            tile_layer='OpenStreetMap',
            position='bottomright',
            width=150,
            height=150,
            collapsed_width=25,
            collapsed_height=25
        ).add_to(m)
        
        # Add measure tool
        folium.plugins.MeasureControl(
            position='topleft',
            primary_length_unit='kilometers',
            secondary_length_unit='miles',
            primary_area_unit='sqkilometers',
            secondary_area_unit='acres'
        ).add_to(m)
        
        return m
    
    def create_performance_dashboard(self, partner_performance_df):
        """Create performance metrics visualization"""
        # This would typically use plotly or other charting libraries
        # For now, return a summary DataFrame
        if partner_performance_df is None or partner_performance_df.empty:
            return pd.DataFrame()
            
        return partner_performance_df.groupby('partner_id').agg({
            'deliveries_completed': 'sum',
            'on_time_deliveries': 'sum',
            'total_distance_km': 'sum',
            'total_earnings': 'sum',
            'customer_ratings': 'mean'
        }).round(2) 
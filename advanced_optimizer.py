from ortools.constraint_solver import routing_enums_pb2, pywrapcp
import numpy as np
import pandas as pd
from haversine import haversine, Unit
from datetime import datetime, timedelta

class WalmartRouteOptimizer:
    def __init__(self):
        self.traffic_data = None
        self.weather_data = None
        self.vehicle_speeds = {
            'bike': 25,  # km/h
            'car': 35,   # km/h
            'van': 40,   # km/h
            'truck': 45  # km/h
        }
        
    def load_external_data(self, traffic_data, weather_data):
        """Load real-time traffic and weather data"""
        self.traffic_data = traffic_data
        self.weather_data = weather_data
    
    def calculate_traffic_multiplier(self, zone):
        """Calculate traffic impact on travel time"""
        if self.traffic_data is None:
            return 1.0
        
        zone_traffic = self.traffic_data[self.traffic_data['zone'] == zone]
        if zone_traffic.empty:
            return 1.0
        
        # Traffic level multipliers
        traffic_multipliers = {
            'low': 1.0,
            'medium': 1.3,
            'high': 1.8
        }
        
        avg_traffic = zone_traffic['traffic_level'].mode().iloc[0] if not zone_traffic.empty else 'medium'
        return traffic_multipliers.get(avg_traffic, 1.0)
    
    def calculate_weather_multiplier(self, zone):
        """Calculate weather impact on travel time"""
        if self.weather_data is None:
            return 1.0
        
        zone_weather = self.weather_data[self.weather_data['zone'] == zone]
        if zone_weather.empty:
            return 1.0
        
        # Weather condition multipliers
        weather_multipliers = {
            'clear': 1.0,
            'cloudy': 1.1,
            'rain': 1.3,
            'snow': 1.8,
            'storm': 2.2,
            'fog': 1.4
        }
        
        avg_weather = zone_weather['weather_condition'].mode().iloc[0] if not zone_weather.empty else 'clear'
        return weather_multipliers.get(avg_weather, 1.0)
    
    def create_enhanced_distance_matrix(self, locations, zones, vehicle_type):
        """Create distance matrix with traffic and weather considerations"""
        n = len(locations)
        matrix = np.zeros((n, n))
        
        base_speed = self.vehicle_speeds.get(vehicle_type, 30)
        
        for i, (lat1, lng1) in enumerate(locations):
            for j, (lat2, lng2) in enumerate(locations):
                if i != j:
                    # Calculate base distance
                    distance_km = haversine((lat1, lng1), (lat2, lng2), unit=Unit.KILOMETERS)
                    
                    # Get zone for traffic/weather calculation
                    zone = zones[i] if i < len(zones) else zones[0]
                    
                    # Apply traffic and weather multipliers
                    traffic_mult = self.calculate_traffic_multiplier(zone)
                    weather_mult = self.calculate_weather_multiplier(zone)
                    
                    # Calculate adjusted travel time (in minutes)
                    adjusted_time = (distance_km / base_speed) * 60 * traffic_mult * weather_mult
                    
                    matrix[i][j] = adjusted_time
                else:
                    matrix[i][j] = 0
        
        return matrix.tolist()
    
    def optimize_route_with_constraints(self, locations, zones, vehicle_type, time_windows=None):
        """Optimize route with time windows and constraints"""
        if len(locations) <= 1:
            return [0]
        
        # Create enhanced distance matrix
        distance_matrix = self.create_enhanced_distance_matrix(locations, zones, vehicle_type)
        
        # Create routing model
        manager = pywrapcp.RoutingIndexManager(len(distance_matrix), 1, 0)
        routing = pywrapcp.RoutingModel(manager)
        
        def time_callback(from_index, to_index):
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            return int(distance_matrix[from_node][to_node] * 1000)  # Convert to milliseconds
        
        transit_callback_index = routing.RegisterTransitCallback(time_callback)
        routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)
        
        # Add time window constraints if provided
        if time_windows:
            routing.AddDimension(
                transit_callback_index,
                0,  # no slack
                300,  # maximum time per vehicle (5 hours)
                False,  # start cumul to zero
                "Time"
            )
            time_dimension = routing.GetDimensionOrDie("Time")
            
            for location_idx, time_window in enumerate(time_windows):
                if location_idx < len(time_windows):
                    index = manager.NodeToIndex(location_idx)
                    time_dimension.CumulVar(index).SetRange(time_window[0], time_window[1])
        
        # Set search parameters
        search_parameters = pywrapcp.DefaultRoutingSearchParameters()
        search_parameters.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC)
        search_parameters.local_search_metaheuristic = (
            routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH)
        search_parameters.time_limit.seconds = 30
        
        # Solve
        solution = routing.SolveWithParameters(search_parameters)
        
        if solution:
            route = []
            index = routing.Start(0)
            while not routing.IsEnd(index):
                route.append(manager.IndexToNode(index))
                index = solution.Value(routing.NextVar(index))
            route.append(manager.IndexToNode(index))
            return route
        else:
            # Fallback: simple route
            return [0] + list(range(1, len(locations))) + [0]
    
    def calculate_eta(self, route, locations, zones, vehicle_type, start_time=None):
        """Calculate ETA for each stop in the route"""
        if start_time is None:
            start_time = datetime.now()
        
        base_speed = self.vehicle_speeds.get(vehicle_type, 30)
        current_time = start_time
        etas = []
        
        for i in range(len(route) - 1):
            current_idx = route[i]
            next_idx = route[i + 1]
            
            if current_idx < len(locations) and next_idx < len(locations):
                lat1, lng1 = locations[current_idx]
                lat2, lng2 = locations[next_idx]
                
                # Calculate distance
                distance_km = haversine((lat1, lng1), (lat2, lng2), unit=Unit.KILOMETERS)
                
                # Get zone for traffic/weather
                zone = zones[current_idx] if current_idx < len(zones) else zones[0]
                
                # Apply multipliers
                traffic_mult = self.calculate_traffic_multiplier(zone)
                weather_mult = self.calculate_weather_multiplier(zone)
                
                # Calculate travel time
                travel_time_minutes = (distance_km / base_speed) * 60 * traffic_mult * weather_mult
                
                # Add service time (pickup/delivery)
                service_time = 5 if i % 2 == 0 else 3  # 5 min pickup, 3 min delivery
                
                # Update current time
                current_time += timedelta(minutes=travel_time_minutes + service_time)
                etas.append({
                    'stop_index': next_idx,
                    'eta': current_time,
                    'travel_time_minutes': travel_time_minutes,
                    'service_time_minutes': service_time,
                    'distance_km': distance_km
                })
        
        return etas
    
    def optimize_partner_route(self, partner_id, assigned_orders, orders_df, partner_df):
        """Optimize route for a specific partner"""
        # Use dictionary lookup for O(1) access instead of DataFrame filtering
        partner_dict = {row['partner_id']: row for _, row in partner_df.iterrows()}
        order_dict = {row['order_id']: row for _, row in orders_df.iterrows()}
        
        partner = partner_dict.get(partner_id)
        if partner is None:
            return {
                'partner_id': partner_id,
                'route': [],
                'locations': [],
                'etas': [],
                'total_distance': 0,
                'total_time': 0
            }
        
        # Build locations list: [depot, pickup1, delivery1, pickup2, delivery2, ...]
        locations = [(partner['current_lat'], partner['current_lng'])]  # Depot
        zones = [partner['zone']]
        
        for order_id in assigned_orders:
            order = order_dict.get(order_id)
            if order is None:
                continue
            # Add pickup location
            locations.append((order['pickup_lat'], order['pickup_lng']))
            zones.append(order['zone'])
            # Add delivery location
            locations.append((order['drop_lat'], order['drop_lng']))
            zones.append(order['zone'])
        
        # Optimize route
        route = self.optimize_route_with_constraints(
            locations, zones, partner['vehicle_type']
        )
        
        # Calculate ETAs
        etas = self.calculate_eta(
            route, locations, zones, partner['vehicle_type']
        )
        
        return {
            'partner_id': partner_id,
            'route': route,
            'locations': locations,
            'etas': etas,
            'total_distance': sum(eta['distance_km'] for eta in etas),
            'total_time': sum(eta['travel_time_minutes'] + eta['service_time_minutes'] for eta in etas)
        } 
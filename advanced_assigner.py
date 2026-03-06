import pandas as pd
import numpy as np
from haversine import haversine, Unit
from datetime import datetime, timedelta
import json

class WalmartDeliveryAssigner:
    def __init__(self):
        self.traffic_data = None
        self.weather_data = None
        self.partner_performance = None
        self.pricing_data = None
        
    def load_external_data(self, traffic_data, weather_data, partner_performance, pricing_data):
        """Load real-time external data for optimization"""
        self.traffic_data = traffic_data
        self.weather_data = weather_data
        self.partner_performance = partner_performance
        self.pricing_data = pricing_data
    
    def calculate_distance_score(self, partner_lat, partner_lng, order_pickup_lat, order_pickup_lng):
        """Calculate distance-based score (lower distance = higher score)"""
        try:
            distance = haversine((partner_lat, partner_lng), (order_pickup_lat, order_pickup_lng), unit=Unit.KILOMETERS)
            return max(0, 100 - distance * 10)  # Score decreases with distance
        except Exception as e:
            print(f"Error calculating distance score: {e}")
            return 50  # Default score
    
    def calculate_capacity_score(self, partner_capacity, order_weight, current_load):
        """Calculate capacity-based score"""
        try:
            available_capacity = partner_capacity - current_load
            if available_capacity < order_weight:
                return 0
            return min(100, (available_capacity / partner_capacity) * 100)
        except Exception as e:
            print(f"Error calculating capacity score: {e}")
            return 50  # Default score
    
    def calculate_performance_score(self, partner_id):
        """Calculate performance-based score from historical data"""
        if self.partner_performance is None:
            return 50  # Default score
        
        try:
            partner_data = self.partner_performance[self.partner_performance['partner_id'] == partner_id]
            if partner_data.empty:
                return 50
            
            # Calculate weighted performance score
            on_time_rate = partner_data['on_time_deliveries'].sum() / partner_data['deliveries_completed'].sum()
            avg_rating = partner_data['customer_ratings'].mean()
            
            performance_score = (on_time_rate * 60) + (avg_rating * 8)  # Max 100
            return min(100, max(0, performance_score))
        except Exception as e:
            print(f"Error calculating performance score: {e}")
            return 50  # Default score
    
    def calculate_traffic_score(self, zone):
        """Calculate traffic impact score"""
        if self.traffic_data is None:
            return 50
        
        try:
            zone_traffic = self.traffic_data[self.traffic_data['zone'] == zone]
            if zone_traffic.empty:
                return 50
            
            # Traffic level scoring (high traffic = lower score)
            traffic_levels = {'low': 100, 'medium': 70, 'high': 40}
            avg_traffic = zone_traffic['traffic_level'].mode().iloc[0] if not zone_traffic.empty else 'medium'
            return traffic_levels.get(avg_traffic, 50)
        except Exception as e:
            print(f"Error calculating traffic score: {e}")
            return 50  # Default score
    
    def calculate_weather_score(self, zone):
        """Calculate weather impact score"""
        if self.weather_data is None:
            return 50
        
        try:
            zone_weather = self.weather_data[self.weather_data['zone'] == zone]
            if zone_weather.empty:
                return 50
            
            # Weather condition scoring
            weather_scores = {
                'clear': 100, 'cloudy': 90, 'rain': 70, 
                'snow': 40, 'storm': 20, 'fog': 60
            }
            avg_weather = zone_weather['weather_condition'].mode().iloc[0] if not zone_weather.empty else 'clear'
            return weather_scores.get(avg_weather, 50)
        except Exception as e:
            print(f"Error calculating weather score: {e}")
            return 50  # Default score
    
    def calculate_urgency_score(self, order_deadline, priority_level):
        """Calculate order urgency score"""
        try:
            now = datetime.now()
            deadline = pd.to_datetime(order_deadline)
            time_until_deadline = (deadline - now).total_seconds() / 3600  # hours
            
            # Convert priority_level to numeric
            try:
                priority_level = float(priority_level)
            except (ValueError, TypeError):
                priority_level = 1.0  # Default priority
            
            # Higher priority and less time = higher urgency score
            urgency_score = (priority_level * 20) + max(0, 100 - time_until_deadline * 10)
            return min(100, urgency_score)
        except Exception as e:
            print(f"Error calculating urgency score: {e}")
            return 50  # Default score
    
    def calculate_assignment_scores(self, orders, partners):
        """Calculate comprehensive assignment scores for all order-partner combinations"""
        scores = []
        
        try:
            # Filter unassigned orders first
            unassigned_orders = orders[~orders.get('assigned', False)]
            
            # Pre-filter available partners by zone for efficiency
            available_partners = partners[partners['is_available'] == True]
            zone_partners = {}
            for zone in available_partners['zone'].unique():
                zone_partners[zone] = available_partners[available_partners['zone'] == zone]
            
            # Limit processing to prevent long delays
            max_combinations = 1000  # Safety limit
            combination_count = 0
            
            for _, order in unassigned_orders.iterrows():
                if combination_count >= max_combinations:
                    print(f"Reached maximum combinations limit ({max_combinations})")
                    break
                    
                zone = order['zone']
                if zone not in zone_partners:
                    continue
                    
                zone_available_partners = zone_partners[zone]
                
                # Limit partners per order to prevent excessive processing
                max_partners_per_order = 20
                if len(zone_available_partners) > max_partners_per_order:
                    # Take top partners by capacity for efficiency
                    zone_available_partners = zone_available_partners.nlargest(max_partners_per_order, 'capacity_kg')
                
                for _, partner in zone_available_partners.iterrows():
                    if combination_count >= max_combinations:
                        break
                        
                    try:
                        # Calculate individual scores
                        distance_score = self.calculate_distance_score(
                            partner['current_lat'], partner['current_lng'],
                            order['pickup_lat'], order['pickup_lng']
                        )
                        
                        capacity_score = self.calculate_capacity_score(
                            partner['capacity_kg'], order['package_weight'], 0  # Assuming no current load
                        )
                        
                        performance_score = self.calculate_performance_score(partner['partner_id'])
                        traffic_score = self.calculate_traffic_score(order['zone'])
                        weather_score = self.calculate_weather_score(order['zone'])
                        urgency_score = self.calculate_urgency_score(order['delivery_deadline'], order['priority_level'])
                        
                        # Weighted composite score
                        composite_score = (
                            distance_score * 0.25 +
                            capacity_score * 0.20 +
                            performance_score * 0.20 +
                            traffic_score * 0.15 +
                            weather_score * 0.10 +
                            urgency_score * 0.10
                        )
                        
                        scores.append({
                            'order_id': order['order_id'],
                            'partner_id': partner['partner_id'],
                            'composite_score': composite_score,
                            'distance_score': distance_score,
                            'capacity_score': capacity_score,
                            'performance_score': performance_score,
                            'traffic_score': traffic_score,
                            'weather_score': weather_score,
                            'urgency_score': urgency_score
                        })
                        
                        combination_count += 1
                        
                    except Exception as e:
                        print(f"Error processing order {order['order_id']} and partner {partner['partner_id']}: {e}")
                        continue
            
            print(f"Processed {combination_count} order-partner combinations")
            return pd.DataFrame(scores)
        except Exception as e:
            print(f"Error calculating assignment scores: {e}")
            return pd.DataFrame()
    
    def optimize_assignments(self, scores_df, orders, partners):
        """Optimize assignments using greedy algorithm with constraints"""
        if scores_df.empty:
            return [], pd.DataFrame()
        
        try:
            # Pre-build dictionaries for O(1) lookups (major performance improvement)
            partner_dict = {row['partner_id']: row for _, row in partners.iterrows()}
            order_dict = {row['order_id']: row for _, row in orders.iterrows()}
            
            # Sort by composite score (highest first)
            scores_df = scores_df.sort_values('composite_score', ascending=False)
            
            assignments = []
            assigned_orders = set()
            partner_loads = {}
            
            for _, score_row in scores_df.iterrows():
                order_id = score_row['order_id']
                partner_id = score_row['partner_id']
                
                # Skip if order already assigned
                if order_id in assigned_orders:
                    continue
                
                # Check partner capacity using dictionary lookup (O(1) instead of O(n))
                partner = partner_dict.get(partner_id)
                order = order_dict.get(order_id)
                
                if partner is None or order is None:
                    continue
                
                current_load = partner_loads.get(partner_id, 0)
                if current_load + order['package_weight'] <= partner['capacity_kg']:
                    # Make assignment
                    assignments.append({
                        'partner_id': partner_id,
                        'order_id': order_id,
                        'score': score_row['composite_score'],
                        'assigned_at': datetime.now()
                    })
                    
                    assigned_orders.add(order_id)
                    partner_loads[partner_id] = current_load + order['package_weight']
            
            return assignments, pd.DataFrame(assignments)
        except Exception as e:
            print(f"Error optimizing assignments: {e}")
            return [], pd.DataFrame()
    
    def assign_orders_to_partners(self, orders, partners):
        """Main assignment function"""
        try:
            # Calculate scores
            scores_df = self.calculate_assignment_scores(orders, partners)
            
            # Optimize assignments
            assignments, assignments_df = self.optimize_assignments(scores_df, orders, partners)
            
            # Update orders as assigned
            for assignment in assignments:
                orders.loc[orders['order_id'] == assignment['order_id'], 'assigned'] = True
            
            return assignments, orders, scores_df
        except Exception as e:
            print(f"Error in assign_orders_to_partners: {e}")
            return [], orders, pd.DataFrame() 
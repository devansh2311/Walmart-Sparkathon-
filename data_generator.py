import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

def generate_sample_data(num_days=30, orders_per_day=100):
    """Generate sample data for the delivery planner app with more realistic day-to-day variation"""
    
    # Fixed seed for reproducibility
    np.random.seed(42)
    random.seed(42)
    
    # Base date for data generation
    base_date = datetime(2024, 7, 1)
    
    # Define zones and their characteristics
    zones = ['North Delhi', 'South Delhi', 'East Delhi', 'West Delhi', 'Central Delhi']
    zone_weights = {
        'North Delhi': 0.25,
        'South Delhi': 0.3,
        'East Delhi': 0.15,
        'West Delhi': 0.2,
        'Central Delhi': 0.1
    }
    
    # Store locations
    stores = {
        1001: {'lat': 28.603, 'lng': 77.201, 'zone': 'Central Delhi'},
        1002: {'lat': 28.605, 'lng': 77.205, 'zone': 'South Delhi'},
        1003: {'lat': 28.601, 'lng': 77.198, 'zone': 'North Delhi'}
    }
    
    # --- NEW: Promotion days ---
    promotion_days = set(random.sample(range(num_days), k=max(1, num_days // 15)))  # 1-2 promo days per month
    
    # --- Product catalog for order items ---
    product_catalog = [
        {'product_id': 'P001', 'product_name': 'Milk', 'category': 'Dairy', 'brand': 'Amul', 'unit_price': 50},
        {'product_id': 'P002', 'product_name': 'Bread', 'category': 'Bakery', 'brand': 'Harvest', 'unit_price': 40},
        {'product_id': 'P003', 'product_name': 'Eggs', 'category': 'Dairy', 'brand': 'Keggs', 'unit_price': 60},
        {'product_id': 'P004', 'product_name': 'Butter', 'category': 'Dairy', 'brand': 'Amul', 'unit_price': 55},
        {'product_id': 'P005', 'product_name': 'Apple', 'category': 'Fruits', 'brand': 'FreshFarm', 'unit_price': 30},
        {'product_id': 'P006', 'product_name': 'Banana', 'category': 'Fruits', 'brand': 'FreshFarm', 'unit_price': 20},
        {'product_id': 'P007', 'product_name': 'Potato', 'category': 'Vegetables', 'brand': 'Local', 'unit_price': 25},
        {'product_id': 'P008', 'product_name': 'Tomato', 'category': 'Vegetables', 'brand': 'Local', 'unit_price': 28},
        {'product_id': 'P009', 'product_name': 'Chips', 'category': 'Snacks', 'brand': 'Lays', 'unit_price': 35},
        {'product_id': 'P010', 'product_name': 'Cola', 'category': 'Beverages', 'brand': 'Coke', 'unit_price': 45},
        {'product_id': 'P011', 'product_name': 'Juice', 'category': 'Beverages', 'brand': 'Tropicana', 'unit_price': 60},
        {'product_id': 'P012', 'product_name': 'Paneer', 'category': 'Dairy', 'brand': 'Amul', 'unit_price': 80},
        {'product_id': 'P013', 'product_name': 'Chicken', 'category': 'Meat', 'brand': 'Godrej', 'unit_price': 150},
        {'product_id': 'P014', 'product_name': 'Rice', 'category': 'Grains', 'brand': 'IndiaGate', 'unit_price': 90},
        {'product_id': 'P015', 'product_name': 'Atta', 'category': 'Grains', 'brand': 'Aashirvaad', 'unit_price': 60},
    ]
    
    # Generate orders data
    orders_data = []
    order_id = 1
    order_items_data = []
    
    for day in range(num_days):
        current_date = base_date + timedelta(days=day)
        weekday = current_date.weekday()
        
        # --- NEW: Weekday/weekend effect ---
        if weekday >= 5:  # Saturday/Sunday
            day_orders = int(orders_per_day * 0.7)  # 30% fewer orders on weekends
        else:
            day_orders = orders_per_day
        
        # --- NEW: Daily fluctuation ---
        fluctuation = np.random.normal(1.0, 0.15)  # ±15% noise
        day_orders = int(day_orders * fluctuation)
        
        # --- NEW: Promotion day spike ---
        if day in promotion_days:
            day_orders = int(day_orders * np.random.uniform(1.3, 1.5))
        
        # Add daily patterns (more orders during peak hours)
        hourly_patterns = {
            'morning_peak': (8, 11),
            'lunch_peak': (12, 14),
            'evening_peak': (17, 20)
        }
        
        # Generate orders for each hour
        for hour in range(6, 23):  # Operating hours: 6 AM to 11 PM
            # Calculate base orders for this hour
            if hour >= hourly_patterns['morning_peak'][0] and hour <= hourly_patterns['morning_peak'][1]:
                base_orders = int(day_orders * 0.4 / 3)  # 40% during morning peak
            elif hour >= hourly_patterns['lunch_peak'][0] and hour <= hourly_patterns['lunch_peak'][1]:
                base_orders = int(day_orders * 0.3 / 2)  # 30% during lunch peak
            elif hour >= hourly_patterns['evening_peak'][0] and hour <= hourly_patterns['evening_peak'][1]:
                base_orders = int(day_orders * 0.2 / 3)  # 20% during evening peak
            else:
                base_orders = int(day_orders * 0.1 / 16)  # 10% during off-peak
            
            # Add some randomness
            num_orders = int(np.random.normal(base_orders, max(1, base_orders * 0.2)))
            
            for _ in range(max(0, num_orders)):
                # Select zone based on weights
                zone = np.random.choice(list(zone_weights.keys()), p=list(zone_weights.values()))
                
                # Select store
                store_id = random.choice(list(stores.keys()))
                store = stores[store_id]
                
                # Generate coordinates within the zone
                drop_lat = store['lat'] + np.random.uniform(-0.05, 0.05)
                drop_lng = store['lng'] + np.random.uniform(-0.05, 0.05)
                
                # Generate order details
                created_at = current_date + timedelta(hours=hour, minutes=random.randint(0, 59))
                delivery_deadline = created_at + timedelta(hours=random.randint(1, 4))
                
                order = {
                    'order_id': f'ORD{order_id:04d}',
                    'customer_id': f'C{random.randint(1, 20):03d}',
                    'store_id': store_id,
                    'pickup_lat': store['lat'],
                    'pickup_lng': store['lng'],
                    'drop_lat': drop_lat,
                    'drop_lng': drop_lng,
                    'package_weight': round(random.uniform(1, 10), 2),
                    'delivery_deadline': delivery_deadline.strftime('%m/%d/%Y %H:%M'),
                    'zone': zone,
                    'priority_level': random.choices([1, 2, 3], weights=[0.5, 0.3, 0.2])[0],
                    'order_status': random.choice(['pending', 'assigned', 'completed']),
                    'order_type': random.choice(['express', 'standard', 'same_day', 'next_day']),
                    'payment_method': random.choice(['credit_card', 'cash', 'walmart_pay']),
                    'total_amount': round(random.uniform(30, 150), 2),
                    'tip_amount': round(random.uniform(0, 10), 2),
                    'special_instructions': random.choice([
                        'Leave at door', 'Ring doorbell', 'Call when arriving',
                        'Leave with doorman', 'Contactless delivery'
                    ]),
                    'created_at': created_at.strftime('%m/%d/%Y %H:%M'),
                    'updated_at': created_at.strftime('%m/%d/%Y %H:%M')
                }
                
                orders_data.append(order)
                order_id += 1
                # --- NEW: Generate 1-5 products for this order ---
                num_products = random.randint(1, 5)
                chosen_products = random.choices(product_catalog, k=num_products)
                for prod in chosen_products:
                    quantity = random.randint(1, 4)
                    promo = random.choices([True, False], weights=[0.15, 0.85])[0]
                    order_items_data.append({
                        'order_id': order['order_id'],
                        'product_id': prod['product_id'],
                        'product_name': prod['product_name'],
                        'category': prod['category'],
                        'brand': prod['brand'],
                        'quantity': quantity,
                        'unit_price': prod['unit_price'],
                        'total_product_amount': prod['unit_price'] * quantity,
                        'promotion_applied': promo
                    })
    
    orders_df = pd.DataFrame(orders_data)
    order_items_df = pd.DataFrame(order_items_data)
    
    # Generate delivery history
    delivery_history_data = []
    delivery_id = 1
    
    for order in orders_data:
        if order['order_status'] == 'completed':
            created_at = datetime.strptime(order['created_at'], '%m/%d/%Y %H:%M')
            pickup_time = created_at + timedelta(minutes=random.randint(10, 30))
            delivery_time = pickup_time + timedelta(minutes=random.randint(20, 60))
            
            # Calculate distances and durations
            actual_distance = round(random.uniform(1, 10), 1)
            estimated_distance = actual_distance * random.uniform(0.9, 1.1)
            actual_duration = random.randint(20, 60)
            estimated_duration = int(actual_duration * random.uniform(0.9, 1.1))
            
            delivery = {
                'delivery_id': f'D{delivery_id:03d}',
                'order_id': order['order_id'],
                'partner_id': random.randint(101, 120),
                'store_id': order['store_id'],
                'customer_id': order['customer_id'],
                'pickup_time': pickup_time.strftime('%Y-%m-%d %H:%M'),
                'delivery_time': delivery_time.strftime('%Y-%m-%d %H:%M'),
                'actual_distance_km': actual_distance,
                'estimated_distance_km': estimated_distance,
                'actual_duration_min': actual_duration,
                'estimated_duration_min': estimated_duration,
                'customer_rating': random.choices([3, 4, 5], weights=[0.1, 0.3, 0.6])[0],
                'delivery_notes': random.choice([
                    'On time', 'Delayed due to traffic', 'Quick delivery',
                    'Customer very satisfied', 'Slight delay'
                ]),
                'created_at': created_at.strftime('%Y-%m-%d %H:%M')
            }
            
            delivery_history_data.append(delivery)
            delivery_id += 1
    
    delivery_history_df = pd.DataFrame(delivery_history_data)
    
    # Generate weather data
    weather_data = []
    
    for day in range(num_days):
        current_date = base_date + timedelta(days=day)
        
        for hour in range(24):
            for zone in zones:
                weather = {
                    'timestamp': (current_date + timedelta(hours=hour)).strftime('%Y-%m-%d %H:%M'),
                    'zone': zone,
                    'temperature_c': random.randint(20, 35),
                    'humidity_percent': random.randint(40, 90),
                    'wind_speed_kmh': random.randint(0, 30),
                    'precipitation_mm': round(random.uniform(0, 10), 1),
                    'weather_condition': random.choice(['clear', 'cloudy', 'rain', 'storm', 'fog']),
                    'visibility_km': random.randint(5, 15),
                    'lat': 28.6 + random.uniform(-0.1, 0.1),
                    'lng': 77.2 + random.uniform(-0.1, 0.1),
                    'created_at': (current_date + timedelta(hours=hour)).strftime('%Y-%m-%d %H:%M')
                }
                weather_data.append(weather)
    
    weather_df = pd.DataFrame(weather_data)
    
    # Generate traffic data
    traffic_data = []
    
    for day in range(num_days):
        current_date = base_date + timedelta(days=day)
        
        for hour in range(24):
            for zone in zones:
                # Traffic patterns based on time
                if hour in [8, 9, 10, 17, 18, 19]:  # Peak hours
                    traffic_level = random.choice(['high', 'high', 'medium'])
                elif hour in [11, 12, 13, 14, 15, 16]:  # Mid-day
                    traffic_level = random.choice(['medium', 'medium', 'low'])
                else:  # Off-peak
                    traffic_level = random.choice(['low', 'low', 'medium'])
                
                traffic = {
                    'timestamp': (current_date + timedelta(hours=hour)).strftime('%Y-%m-%d %H:%M'),
                    'zone': zone,
                    'traffic_level': traffic_level,
                    'avg_speed_kmh': random.randint(10, 50),
                    'congestion_score': random.randint(1, 10),
                    'created_at': (current_date + timedelta(hours=hour)).strftime('%Y-%m-%d %H:%M')
                }
                traffic_data.append(traffic)
    
    traffic_df = pd.DataFrame(traffic_data)
    
    # Save generated data
    orders_df.to_csv('data/orders.csv', index=False)
    delivery_history_df.to_csv('data/delivery_history.csv', index=False)
    weather_df.to_csv('data/weather_data.csv', index=False)
    traffic_df.to_csv('data/traffic_data.csv', index=False)
    order_items_df.to_csv('data/order_items.csv', index=False)
    
    print(f"Generated {len(orders_df)} orders")
    print(f"Generated {len(delivery_history_df)} delivery records")
    print(f"Generated {len(weather_df)} weather records")
    print(f"Generated {len(traffic_df)} traffic records")

if __name__ == "__main__":
    generate_sample_data(num_days=30, orders_per_day=100)
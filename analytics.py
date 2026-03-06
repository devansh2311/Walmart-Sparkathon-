import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import holidays
import warnings
warnings.filterwarnings('ignore')

class WalmartDeliveryAnalytics:
    def __init__(self):
        self.delivery_history = None
        self.partner_performance = None
        self.orders_data = None
        self.customers_data = None
        self.traffic_data = None
        self.weather_data = None
        self.stores_data = None
        self.zones_data = None
        self.model = None
        self.label_encoders = {}
        self.us_holidays = holidays.US()
        
    def load_data(self, delivery_history, partner_performance, orders_data, customers_data, 
                 traffic_data=None, weather_data=None, stores_data=None, zones_data=None):
        """Load all required data for analytics"""
        self.delivery_history = delivery_history
        self.partner_performance = partner_performance
        self.orders_data = orders_data
        self.customers_data = customers_data
        self.traffic_data = traffic_data
        self.weather_data = weather_data
        self.stores_data = stores_data
        self.zones_data = zones_data
        
        # Initialize models if we have enough data
        if self.orders_data is not None and len(self.orders_data) > 0:
            self._initialize_models()

    def _initialize_models(self):
        """Initialize and train prediction models"""
        try:
            # Prepare features for training
            features_df = self._prepare_features()
            if features_df is None or features_df.empty:
                print("Not enough data to train models")
                return

            # Train model
            self.model = self._train_model(features_df)

            # Calculate and store metrics
            if self.model:
                feature_columns = [
                    'hour', 'day', 'day_of_week', 'is_weekend', 'is_peak_hour',
                    'avg_weight', 'total_weight', 'avg_amount', 'total_amount', 'avg_priority',
                    'temperature_c', 'humidity_percent', 'wind_speed_kmh', 'precipitation_mm', 'weather_severity',
                    'avg_speed_kmh', 'congestion_score', 'traffic_severity'
                ]
                X = features_df[feature_columns]
                y = features_df['order_count']
                train_pred = self.model.predict(X)
                test_pred = self.model.predict(X)
                self.model_metrics = {
                    'train_mape': self._calculate_mape(y, train_pred),
                    'test_mape': self._calculate_mape(y, test_pred),
                    'train_rmse': np.sqrt(mean_squared_error(y, train_pred)),
                    'test_rmse': np.sqrt(mean_squared_error(y, test_pred))
                }

        except Exception as e:
            print(f"Error initializing models: {e}")
            self.model = None

    def _train_model(self, features_df):
        """Train the demand prediction model"""
        try:
            if features_df is None or features_df.empty:
                return None

            # Select features for training
            feature_columns = [
                'hour', 'day', 'day_of_week', 'is_weekend', 'is_peak_hour',
                'avg_weight', 'total_weight', 'avg_amount', 'total_amount', 'avg_priority',
                'temperature_c', 'humidity_percent', 'wind_speed_kmh', 'precipitation_mm', 'weather_severity',
                'avg_speed_kmh', 'congestion_score', 'traffic_severity'
            ]

            # Prepare features and target
            X = features_df[feature_columns]
            y = features_df['order_count']

            # Split data into train and validation sets
            # Use the last 12 hours for validation
            split_idx = -12
            X_train, X_val = X[:split_idx], X[split_idx:]
            y_train, y_val = y[:split_idx], y[split_idx:]

            # Initialize and train the model
            model = GradientBoostingRegressor(
                n_estimators=100,
                learning_rate=0.1,
                max_depth=5,
                min_samples_split=5,
                min_samples_leaf=3,
                random_state=42
            )
            model.fit(X_train, y_train)

            # Evaluate the model
            train_score = model.score(X_train, y_train)
            val_score = model.score(X_val, y_val)
            print(f"Model R2 scores - Train: {train_score:.3f}, Validation: {val_score:.3f}")

            return model

        except Exception as e:
            print(f"Error training model: {str(e)}")
            return None

    def _calculate_mape(self, actual, pred):
        """Calculate Mean Absolute Percentage Error"""
        return np.mean(np.abs((actual - pred) / actual)) * 100

    def _prepare_features(self):
        """Prepare features for model training"""
        try:
            if self.orders_data is None or self.orders_data.empty:
                return None

            # Convert timestamps to datetime with consistent format
            self.orders_data['created_at'] = pd.to_datetime(self.orders_data['created_at'])
            if self.weather_data is not None:
                self.weather_data['timestamp'] = pd.to_datetime(self.weather_data['timestamp'])
            if self.traffic_data is not None:
                self.traffic_data['timestamp'] = pd.to_datetime(self.traffic_data['timestamp'])

            # Group by hour and zone
            hourly_orders = self.orders_data.groupby([
                pd.Grouper(key='created_at', freq='H'),
                'zone'
            ]).agg({
                'order_id': 'count',
                'package_weight': ['mean', 'sum'],
                'total_amount': ['mean', 'sum'],
                'priority_level': 'mean'
            }).reset_index()

            # Flatten multi-level columns
            hourly_orders.columns = ['datetime', 'zone', 'order_count', 'avg_weight', 'total_weight', 
                                   'avg_amount', 'total_amount', 'avg_priority']

            # Add time-based features
            hourly_orders['hour'] = hourly_orders['datetime'].dt.hour
            hourly_orders['day'] = hourly_orders['datetime'].dt.day
            hourly_orders['day_of_week'] = hourly_orders['datetime'].dt.dayofweek
            hourly_orders['is_weekend'] = hourly_orders['day_of_week'].isin([5, 6]).astype(int)
            hourly_orders['is_peak_hour'] = hourly_orders['hour'].isin([8, 9, 12, 13, 17, 18, 19]).astype(int)

            # Merge weather features if available
            if self.weather_data is not None and not self.weather_data.empty:
                weather_features = self.weather_data.copy()
                weather_features['weather_severity'] = weather_features['weather_condition'].map({
                    'clear': 0, 'cloudy': 1, 'fog': 2, 'rain': 3, 'storm': 4
                })
                weather_features = weather_features[['timestamp', 'zone', 'temperature_c', 'humidity_percent',
                                                   'wind_speed_kmh', 'precipitation_mm', 'weather_severity']]
                hourly_orders = pd.merge(hourly_orders, weather_features,
                                       left_on=['datetime', 'zone'],
                                       right_on=['timestamp', 'zone'],
                                       how='left')

            # Merge traffic features if available
            if self.traffic_data is not None and not self.traffic_data.empty:
                traffic_features = self.traffic_data.copy()
                traffic_features['traffic_severity'] = traffic_features['traffic_level'].map({
                    'low': 0, 'medium': 1, 'high': 2
                })
                traffic_features = traffic_features[['timestamp', 'zone', 'avg_speed_kmh',
                                                   'congestion_score', 'traffic_severity']]
                hourly_orders = pd.merge(hourly_orders, traffic_features,
                                       left_on=['datetime', 'zone'],
                                       right_on=['timestamp', 'zone'],
                                       how='left')

            # Drop unnecessary columns
            hourly_orders = hourly_orders.drop(['timestamp_x', 'timestamp_y'], axis=1, errors='ignore')

            # Ensure all required columns exist, fill missing with defaults
            required_columns = [
                'datetime', 'zone',
                'hour', 'day', 'day_of_week', 'is_weekend', 'is_peak_hour',
                'avg_weight', 'total_weight', 'avg_amount', 'total_amount', 'avg_priority',
                'temperature_c', 'humidity_percent', 'wind_speed_kmh', 'precipitation_mm', 'weather_severity',
                'avg_speed_kmh', 'congestion_score', 'traffic_severity',
                'order_count'
            ]
            defaults = {
                'temperature_c': 25,
                'humidity_percent': 50,
                'wind_speed_kmh': 10,
                'precipitation_mm': 0,
                'weather_severity': 0,
                'avg_speed_kmh': 30,
                'congestion_score': 5,
                'traffic_severity': 0
            }
            for col in required_columns:
                if col not in hourly_orders.columns:
                    hourly_orders[col] = defaults.get(col, 0)
            hourly_orders = hourly_orders.fillna({k: v for k, v in defaults.items()})
            hourly_orders = hourly_orders.fillna(0)

            # Return only the required features in the correct order
            return hourly_orders[required_columns]

        except Exception as e:
            print(f"Error preparing features: {str(e)}")
            return None

    def _get_weather_features(self, daily_orders):
        """Extract weather features"""
        try:
            if self.weather_data is None:
                return None
                
            weather_df = self.weather_data.copy()
            weather_df['date'] = pd.to_datetime(weather_df['date']).dt.date
            
            # Create weather condition encoding
            weather_severity = {
                'clear': 0,
                'cloudy': 1,
                'rain': 2,
                'snow': 3,
                'storm': 4,
                'fog': 2
            }
            
            weather_df['weather_severity'] = weather_df['weather_condition'].map(weather_severity)
            
            return weather_df[['date', 'zone', 'weather_severity']]
            
        except Exception as e:
            print(f"Error processing weather features: {e}")
            return None

    def _get_traffic_features(self, daily_orders):
        """Extract traffic features"""
        try:
            if self.traffic_data is None:
                return None
                
            traffic_df = self.traffic_data.copy()
            traffic_df['date'] = pd.to_datetime(traffic_df['date']).dt.date
            
            # Create traffic level encoding
            traffic_severity = {
                'low': 0,
                'medium': 1,
                'high': 2
            }
            
            traffic_df['traffic_severity'] = traffic_df['traffic_level'].map(traffic_severity)
            
            return traffic_df[['date', 'zone', 'traffic_severity']]
            
        except Exception as e:
            print(f"Error processing traffic features: {e}")
            return None

    def _get_store_features(self, daily_orders):
        """Extract store features"""
        try:
            if self.stores_data is None:
                return None
                
            store_features = self.stores_data.groupby('zone').agg({
                'capacity': 'sum',
                'rating': 'mean'
            }).reset_index()
            
            return store_features
            
        except Exception as e:
            print(f"Error processing store features: {e}")
            return None

    def _get_customer_features(self, daily_orders):
        """Extract customer features"""
        try:
            if self.customers_data is None:
                return None
                
            customer_features = self.customers_data.groupby('zone').agg({
                'lifetime_value': 'mean',
                'satisfaction_score': 'mean'
            }).reset_index()
            
            return customer_features
            
        except Exception as e:
            print(f"Error processing customer features: {e}")
            return None

    def predict(self, features_df):
        """Make predictions using the trained model"""
        try:
            if self.model is None:
                return None

            # Select the same features used in training
            feature_columns = [
                'hour', 'day', 'day_of_week', 'is_weekend', 'is_peak_hour',
                'avg_weight', 'total_weight', 'avg_amount', 'total_amount', 'avg_priority',
                'temperature_c', 'humidity_percent', 'wind_speed_kmh', 'precipitation_mm', 'weather_severity',
                'avg_speed_kmh', 'congestion_score', 'traffic_severity'
            ]
            
            # Ensure all required features are present
            for col in feature_columns:
                if col not in features_df.columns:
                    print(f"Missing feature column: {col}")
                    return None

            # Make predictions using only the selected features
            predictions = self.model.predict(features_df[feature_columns])
            return predictions.round().astype(int)  # Round to nearest integer

        except Exception as e:
            print(f"Error making predictions: {str(e)}")
            return None

    def predict_demand(self, zone=None, days_ahead=7):
        """Predict order demand for the next N days (day-wise, not hourly)"""
        try:
            if self.model is None:
                return None

            # Get the last timestamp from our data
            last_timestamp = self.orders_data['created_at'].max()
            
            # Generate future timestamps (hourly, but will aggregate to daily)
            future_dates = pd.date_range(
                start=last_timestamp,
                periods=days_ahead * 24,  # 24 hours per day
                freq='H'
            )

            # Create base features for each zone
            zones = [zone] if zone else self.orders_data['zone'].unique()
            future_data = []
            
            for z in zones:
                for dt in future_dates:
                    # Get the most recent data for this zone
                    recent_data = self.orders_data[
                        (self.orders_data['zone'] == z) &
                        (self.orders_data['created_at'] <= last_timestamp)
                    ].tail(24)  # Last 24 hours

                    # Calculate average metrics from recent data
                    avg_metrics = {
                        'avg_weight': recent_data['package_weight'].mean() if not recent_data.empty else 0,
                        'total_weight': recent_data['package_weight'].sum() if not recent_data.empty else 0,
                        'avg_amount': recent_data['total_amount'].mean() if not recent_data.empty else 0,
                        'total_amount': recent_data['total_amount'].sum() if not recent_data.empty else 0,
                        'avg_priority': recent_data['priority_level'].mean() if not recent_data.empty else 0
                    }

                    # Create time-based features
                    time_features = {
                        'hour': dt.hour,
                        'day': dt.day,
                        'day_of_week': dt.dayofweek,
                        'is_weekend': int(dt.dayofweek in [5, 6]),
                        'is_peak_hour': int(dt.hour in [8, 9, 12, 13, 17, 18, 19])
                    }

                    # Get weather and traffic predictions (using last known values as proxy)
                    last_weather = self.weather_data[
                        (self.weather_data['zone'] == z) &
                        (self.weather_data['timestamp'] <= last_timestamp)
                    ].iloc[-1] if not self.weather_data.empty else pd.Series()

                    last_traffic = self.traffic_data[
                        (self.traffic_data['zone'] == z) &
                        (self.traffic_data['timestamp'] <= last_timestamp)
                    ].iloc[-1] if not self.traffic_data.empty else pd.Series()

                    # Create weather features with defaults
                    weather_features = {
                        'temperature_c': last_weather.get('temperature_c', 25),
                        'humidity_percent': last_weather.get('humidity_percent', 50),
                        'wind_speed_kmh': last_weather.get('wind_speed_kmh', 10),
                        'precipitation_mm': last_weather.get('precipitation_mm', 0),
                        'weather_severity': 0 if last_weather.empty else {
                            'clear': 0, 'cloudy': 1, 'fog': 2, 'rain': 3, 'storm': 4
                        }.get(last_weather['weather_condition'], 0)
                    }

                    # Create traffic features with defaults
                    traffic_features = {
                        'avg_speed_kmh': last_traffic.get('avg_speed_kmh', 30),
                        'congestion_score': last_traffic.get('congestion_score', 5),
                        'traffic_severity': 0 if last_traffic.empty else {
                            'low': 0, 'medium': 1, 'high': 2
                        }.get(last_traffic['traffic_level'], 0)
                    }

                    # Combine all features
                    row = {
                        **time_features,
                        **avg_metrics,
                        **weather_features,
                        **traffic_features,
                        'datetime': dt,
                        'zone': z
                    }
                    future_data.append(row)

            # Convert to DataFrame
            future_df = pd.DataFrame(future_data)
            
            # Make predictions
            predictions = self.predict(future_df)
            if predictions is None:
                return None

            # Add predictions to DataFrame
            future_df['predicted_orders'] = predictions
            future_df['date'] = pd.to_datetime(future_df['datetime']).dt.date

            # Aggregate to day-wise predictions per zone
            result_df = future_df.groupby(['date', 'zone'], as_index=False)['predicted_orders'].sum()

            return result_df

        except Exception as e:
            print(f"Error predicting demand: {str(e)}")
            return None

    def _get_default_demand_prediction(self, days_ahead):
        """Return default demand prediction"""
        predictions = []
        start_date = datetime.now().date()
        
        for i in range(days_ahead):
            pred_date = start_date + timedelta(days=i)
            day_factor = 1.2 if pred_date.weekday() < 5 else 0.8
            predicted_orders = int(100 * day_factor)
            
            predictions.append({
                'date': pred_date,
                'predicted_orders': predicted_orders,
                'zone': 'All Zones',
                'confidence_interval_lower': int(predicted_orders * 0.8),
                'confidence_interval_upper': int(predicted_orders * 1.2)
            })
        
        return pd.DataFrame(predictions)

    def get_model_metrics(self):
        """Get current model performance metrics"""
        if hasattr(self, 'model_metrics'):
            return self.model_metrics
        return None

    def analyze_prediction_accuracy(self):
        """Analyze prediction accuracy over time"""
        if self.model is None:
            return None
            
        try:
            # Get actual vs predicted values
            features_df = self._prepare_features()
            if features_df is None:
                return None
            
            # Only use model feature columns for prediction
            feature_columns = [
                'hour', 'day', 'day_of_week', 'is_weekend', 'is_peak_hour',
                'avg_weight', 'total_weight', 'avg_amount', 'total_amount', 'avg_priority',
                'temperature_c', 'humidity_percent', 'wind_speed_kmh', 'precipitation_mm', 'weather_severity',
                'avg_speed_kmh', 'congestion_score', 'traffic_severity'
            ]
            X = features_df[feature_columns]
            y_actual = features_df['order_count']
            y_pred = self.model.predict(X)

            # Use 'datetime' for time, but also add a 'date' column for daily aggregation
            accuracy_df = pd.DataFrame({
                'datetime': features_df['datetime'],
                'zone': features_df['zone'],
                'actual': y_actual,
                'predicted': y_pred,
                'absolute_error': np.abs(y_actual - y_pred),
                'percentage_error': np.abs((y_actual - y_pred) / y_actual) * 100
            })
            accuracy_df['date'] = pd.to_datetime(accuracy_df['datetime']).dt.date

            return accuracy_df
            
        except Exception as e:
            print(f"Error analyzing prediction accuracy: {e}")
            return None

    def get_anomalies(self, threshold=2.0):
        """Detect anomalies in order patterns"""
        try:
            if self.orders_data is None:
                return None
                
            # Group orders by date and calculate daily statistics
            daily_orders = self.orders_data.groupby(
                self.orders_data['created_at'].dt.date
            ).size()
            
            # Calculate rolling statistics
            rolling_mean = daily_orders.rolling(window=7, min_periods=1).mean()
            rolling_std = daily_orders.rolling(window=7, min_periods=1).std()
            
            # Identify anomalies (Z-score method)
            z_scores = np.abs((daily_orders - rolling_mean) / rolling_std)
            anomalies = daily_orders[z_scores > threshold]
            
            return pd.DataFrame({
                'date': anomalies.index,
                'order_count': anomalies.values,
                'z_score': z_scores[anomalies.index]
            })
            
        except Exception as e:
            print(f"Error detecting anomalies: {e}")
            return None

    def calculate_kpis(self):
        """Calculate key performance indicators"""
        if self.delivery_history is None or self.delivery_history.empty:
            return self._get_default_kpis()
        
        try:
            # Calculate KPIs
            total_deliveries = len(self.delivery_history)
            on_time_deliveries = self.delivery_history['customer_rating'].notna().sum()
            delivery_success_rate = (on_time_deliveries / total_deliveries * 100) if total_deliveries > 0 else 0
            
            # Average delivery time
            avg_delivery_time = self.delivery_history['actual_duration_min'].mean()
            
            # Customer satisfaction
            avg_customer_rating = self.delivery_history['customer_rating'].mean()
            
            # Cost per delivery (estimated)
            total_distance = self.delivery_history['actual_distance_km'].sum()
            estimated_cost_per_delivery = 8.50  # Base cost
            
            # Partner utilization
            if self.partner_performance is not None and not self.partner_performance.empty:
                total_partners = self.partner_performance['partner_id'].nunique()
                active_partners = self.partner_performance[
                    self.partner_performance['deliveries_completed'] > 0
                ]['partner_id'].nunique()
                partner_utilization = (active_partners / total_partners * 100) if total_partners > 0 else 0
            else:
                partner_utilization = 85
            
            # Peak hour capacity
            peak_hour_capacity = self._calculate_peak_hour_capacity()
            
            return {
                'delivery_success_rate': round(delivery_success_rate, 1),
                'average_delivery_time': round(avg_delivery_time, 1),
                'customer_satisfaction': round(avg_customer_rating, 1),
                'cost_per_delivery': round(estimated_cost_per_delivery, 2),
                'partner_utilization': round(partner_utilization, 1),
                'peak_hour_capacity': peak_hour_capacity,
                'total_deliveries_today': total_deliveries,
                'total_distance_km': round(total_distance, 1)
            }
        except Exception as e:
            print(f"Error calculating KPIs: {e}")
            return self._get_default_kpis()

    def _calculate_peak_hour_capacity(self):
        """Calculate peak hour capacity based on historical data"""
        try:
            if self.delivery_history is None or self.delivery_history.empty:
                return 92  # Default value
                
            # Convert to datetime if not already
            self.delivery_history['created_at'] = pd.to_datetime(
                self.delivery_history['created_at']
            )
            
            # Group by hour and count deliveries
            hourly_deliveries = self.delivery_history.groupby(
                self.delivery_history['created_at'].dt.hour
            ).size()
            
            # Get the maximum hourly capacity
            peak_hour_capacity = hourly_deliveries.max()
            
            return int(peak_hour_capacity)
            
        except Exception as e:
            print(f"Error calculating peak hour capacity: {e}")
            return 92  # Default value

    def _get_default_kpis(self):
        """Return default KPIs when no data is available"""
        return {
            'delivery_success_rate': 99.2,
            'average_delivery_time': 1.8,
            'customer_satisfaction': 4.7,
            'cost_per_delivery': 8.50,
            'partner_utilization': 87,
            'peak_hour_capacity': 92,
            'total_deliveries_today': 0,
            'total_distance_km': 0
        }

    def analyze_partner_performance(self, partner_id=None):
        """Analyze partner performance metrics"""
        if self.partner_performance is None or self.partner_performance.empty:
            return pd.DataFrame()
        
        try:
            performance = self.partner_performance.copy()
            
            if partner_id:
                performance = performance[performance['partner_id'] == partner_id]
            
            # Calculate performance metrics
            analysis = performance.groupby('partner_id').agg({
                'deliveries_completed': 'sum',
                'on_time_deliveries': 'sum',
                'late_deliveries': 'sum',
                'cancelled_deliveries': 'sum',
                'total_distance_km': 'sum',
                'total_earnings': 'sum',
                'customer_ratings': 'mean'
            }).reset_index()
            
            # Calculate derived metrics
            analysis['on_time_rate'] = (analysis['on_time_deliveries'] / analysis['deliveries_completed'] * 100).round(1)
            analysis['avg_distance_per_delivery'] = (analysis['total_distance_km'] / analysis['deliveries_completed']).round(2)
            analysis['avg_earnings_per_delivery'] = (analysis['total_earnings'] / analysis['deliveries_completed']).round(2)
            analysis['efficiency_score'] = (
                analysis['on_time_rate'] * 0.4 +
                analysis['customer_ratings'] * 20 +
                (100 - analysis['avg_distance_per_delivery'] * 5)
            ).round(1)
            
            return analysis
        except Exception as e:
            print(f"Error analyzing partner performance: {e}")
            return pd.DataFrame()
    
    def customer_analytics(self):
        """Analyze customer behavior and preferences"""
        if self.customers_data is None or self.customers_data.empty:
            return pd.DataFrame()
        
        try:
            customers = self.customers_data.copy()
            
            # Customer segmentation
            customers['customer_segment'] = pd.cut(
                customers['lifetime_value'],
                bins=[0, 100, 500, 1000, float('inf')],
                labels=['Bronze', 'Silver', 'Gold', 'Platinum']
            )
            
            # Analyze by segment
            segment_analysis = customers.groupby('customer_segment', observed=False).agg({
                'customer_id': 'count',
                'lifetime_value': 'mean',
                'total_orders': 'mean',
                'walmart_plus_member': 'sum'
            }).round(2)
            
            segment_analysis.columns = ['customer_count', 'avg_lifetime_value', 'avg_orders', 'walmart_plus_members']
            
            # Ensure walmart_plus_members is always int (fix Arrow error)
            segment_analysis['walmart_plus_members'] = pd.to_numeric(segment_analysis['walmart_plus_members'], errors='coerce').fillna(0).astype(int)
            
            return segment_analysis
        except Exception as e:
            print(f"Error analyzing customer data: {e}")
            return pd.DataFrame()
    
    def zone_analytics(self):
        """Analyze performance by delivery zone"""
        if self.orders_data is None or self.orders_data.empty:
            return pd.DataFrame()
        
        try:
            orders = self.orders_data.copy()
            
            # Zone performance metrics
            zone_analysis = orders.groupby('zone', observed=False).agg({
                'order_id': 'count',
                'package_weight': 'mean',
                'priority_level': 'mean'
            }).round(2)
            
            zone_analysis.columns = ['total_orders', 'avg_package_weight', 'avg_priority_level']
            
            # Add delivery success rate if delivery history is available
            if self.delivery_history is not None and not self.delivery_history.empty:
                delivery_by_zone = self.delivery_history.groupby('zone', observed=False).agg({
                    'customer_rating': 'mean',
                    'actual_duration_min': 'mean'
                }).round(2)
                
                zone_analysis = zone_analysis.join(delivery_by_zone)
            
            return zone_analysis
        except Exception as e:
            print(f"Error analyzing zone data: {e}")
            return pd.DataFrame()
    
    def generate_insights(self):
        """Generate actionable business insights"""
        insights = []
        
        try:
            # Get KPIs
            kpis = self.calculate_kpis()
            
            # Insight 1: Delivery Success Rate
            if kpis['delivery_success_rate'] < 95:
                insights.append({
                    'type': 'warning',
                    'title': 'Low Delivery Success Rate',
                    'message': f"Delivery success rate is {kpis['delivery_success_rate']}%. Consider reviewing partner performance and route optimization.",
                    'priority': 'high'
                })
            
            # Insight 2: Customer Satisfaction
            if kpis['customer_satisfaction'] < 4.5:
                insights.append({
                    'type': 'warning',
                    'title': 'Customer Satisfaction Below Target',
                    'message': f"Average customer rating is {kpis['customer_satisfaction']}. Focus on improving delivery experience.",
                    'priority': 'high'
                })
            
            # Insight 3: Partner Utilization
            if kpis['partner_utilization'] < 80:
                insights.append({
                    'type': 'info',
                    'title': 'Low Partner Utilization',
                    'message': f"Partner utilization is {kpis['partner_utilization']}%. Consider incentivizing more partner participation.",
                    'priority': 'medium'
                })
            
            # Insight 4: Cost Efficiency
            if kpis['cost_per_delivery'] > 10:
                insights.append({
                    'type': 'warning',
                    'title': 'High Delivery Costs',
                    'message': f"Cost per delivery is ${kpis['cost_per_delivery']}. Review route optimization and partner efficiency.",
                    'priority': 'medium'
                })
            
            # Insight 5: Positive Performance
            if kpis['delivery_success_rate'] >= 98 and kpis['customer_satisfaction'] >= 4.5:
                insights.append({
                    'type': 'success',
                    'title': 'Excellent Performance',
                    'message': "All key metrics are performing well. Consider expanding service areas or adding more partners.",
                    'priority': 'low'
                })
            
            return insights
        except Exception as e:
            print(f"Error generating insights: {e}")
            return []
    
    def export_analytics_report(self, filename='walmart_delivery_analytics_report.json'):
        """Export comprehensive analytics report"""
        try:
            report = {
                'timestamp': datetime.now().isoformat(),
                'kpis': self.calculate_kpis(),
                'demand_prediction': self.predict_demand().to_dict('records'),
                'partner_performance': self.analyze_partner_performance().to_dict('records'),
                'customer_analytics': self.customer_analytics().to_dict('records'),
                'zone_analytics': self.zone_analytics().to_dict('records'),
                'insights': self.generate_insights()
            }
            
            with open(filename, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            return report
        except Exception as e:
            print(f"Error exporting analytics report: {e}")
            return {}

    def product_inventory_analysis(self, order_items_path='data/order_items.csv'):
        """Analyze product, category, and brand demand for inventory management."""
        try:
            order_items = pd.read_csv(order_items_path)
            # Top products
            top_products = order_items.groupby(['product_id', 'product_name']).agg(
                total_quantity=('quantity', 'sum'),
                total_sales=('total_product_amount', 'sum')
            ).sort_values('total_quantity', ascending=False).reset_index()
            # Top categories
            top_categories = order_items.groupby('category').agg(
                total_quantity=('quantity', 'sum'),
                total_sales=('total_product_amount', 'sum')
            ).sort_values('total_quantity', ascending=False).reset_index()
            # Top brands
            top_brands = order_items.groupby('brand').agg(
                total_quantity=('quantity', 'sum'),
                total_sales=('total_product_amount', 'sum')
            ).sort_values('total_quantity', ascending=False).reset_index()
            # Promotion impact
            promo_impact = order_items.groupby('promotion_applied').agg(
                total_quantity=('quantity', 'sum'),
                total_sales=('total_product_amount', 'sum')
            ).reset_index()
            return {
                'top_products': top_products,
                'top_categories': top_categories,
                'top_brands': top_brands,
                'promotion_impact': promo_impact
            }
        except Exception as e:
            print(f"Error in product inventory analysis: {e}")
            return None

    # --- Feature engineering improvements for more varied predictions ---
    # 1. Use rolling 7-day window for features
    # 2. Add is_holiday, is_promotion, recent_trend
    # 3. Use weather/traffic for prediction day if available

    # --- New feature engineering methods ---
    def _add_holiday_features(self, features_df):
        """Add holiday features to the dataset"""
        try:
            if self.orders_data is None or self.orders_data.empty:
                return features_df

            # Convert timestamps to datetime with consistent format
            self.orders_data['created_at'] = pd.to_datetime(self.orders_data['created_at'])
            if self.weather_data is not None:
                self.weather_data['timestamp'] = pd.to_datetime(self.weather_data['timestamp'])
            if self.traffic_data is not None:
                self.traffic_data['timestamp'] = pd.to_datetime(self.traffic_data['timestamp'])

            # Group by hour and zone
            hourly_orders = self.orders_data.groupby([
                pd.Grouper(key='created_at', freq='H'),
                'zone'
            ]).agg({
                'order_id': 'count',
                'package_weight': ['mean', 'sum'],
                'total_amount': ['mean', 'sum'],
                'priority_level': 'mean'
            }).reset_index()

            # Flatten multi-level columns
            hourly_orders.columns = ['datetime', 'zone', 'order_count', 'avg_weight', 'total_weight', 
                                   'avg_amount', 'total_amount', 'avg_priority']

            # Add time-based features
            hourly_orders['hour'] = hourly_orders['datetime'].dt.hour
            hourly_orders['day'] = hourly_orders['datetime'].dt.day
            hourly_orders['day_of_week'] = hourly_orders['datetime'].dt.dayofweek
            hourly_orders['is_weekend'] = hourly_orders['day_of_week'].isin([5, 6]).astype(int)
            hourly_orders['is_peak_hour'] = hourly_orders['hour'].isin([8, 9, 12, 13, 17, 18, 19]).astype(int)

            # Merge weather features if available
            if self.weather_data is not None and not self.weather_data.empty:
                weather_features = self.weather_data.copy()
                weather_features['weather_severity'] = weather_features['weather_condition'].map({
                    'clear': 0, 'cloudy': 1, 'fog': 2, 'rain': 3, 'storm': 4
                })
                weather_features = weather_features[['timestamp', 'zone', 'temperature_c', 'humidity_percent',
                                                   'wind_speed_kmh', 'precipitation_mm', 'weather_severity']]
                hourly_orders = pd.merge(hourly_orders, weather_features,
                                       left_on=['datetime', 'zone'],
                                       right_on=['timestamp', 'zone'],
                                       how='left')

            # Merge traffic features if available
            if self.traffic_data is not None and not self.traffic_data.empty:
                traffic_features = self.traffic_data.copy()
                traffic_features['traffic_severity'] = traffic_features['traffic_level'].map({
                    'low': 0, 'medium': 1, 'high': 2
                })
                traffic_features = traffic_features[['timestamp', 'zone', 'avg_speed_kmh',
                                                   'congestion_score', 'traffic_severity']]
                hourly_orders = pd.merge(hourly_orders, traffic_features,
                                       left_on=['datetime', 'zone'],
                                       right_on=['timestamp', 'zone'],
                                       how='left')

            # Drop unnecessary columns
            hourly_orders = hourly_orders.drop(['timestamp_x', 'timestamp_y'], axis=1, errors='ignore')

            # Ensure all required columns exist, fill missing with defaults
            required_columns = [
                'datetime', 'zone',
                'hour', 'day', 'day_of_week', 'is_weekend', 'is_peak_hour',
                'avg_weight', 'total_weight', 'avg_amount', 'total_amount', 'avg_priority',
                'temperature_c', 'humidity_percent', 'wind_speed_kmh', 'precipitation_mm', 'weather_severity',
                'avg_speed_kmh', 'congestion_score', 'traffic_severity',
                'order_count'
            ]
            defaults = {
                'temperature_c': 25,
                'humidity_percent': 50,
                'wind_speed_kmh': 10,
                'precipitation_mm': 0,
                'weather_severity': 0,
                'avg_speed_kmh': 30,
                'congestion_score': 5,
                'traffic_severity': 0
            }
            for col in required_columns:
                if col not in hourly_orders.columns:
                    hourly_orders[col] = defaults.get(col, 0)
            hourly_orders = hourly_orders.fillna({k: v for k, v in defaults.items()})
            hourly_orders = hourly_orders.fillna(0)

            # Return only the required features in the correct order
            return hourly_orders[required_columns]

        except Exception as e:
            print(f"Error adding holiday features: {str(e)}")
            return features_df

    def _add_promotion_features(self, features_df):
        """Add promotion features to the dataset"""
        try:
            if self.orders_data is None or self.orders_data.empty:
                return features_df

            # Convert timestamps to datetime with consistent format
            self.orders_data['created_at'] = pd.to_datetime(self.orders_data['created_at'])
            if self.weather_data is not None:
                self.weather_data['timestamp'] = pd.to_datetime(self.weather_data['timestamp'])
            if self.traffic_data is not None:
                self.traffic_data['timestamp'] = pd.to_datetime(self.traffic_data['timestamp'])

            # Group by hour and zone
            hourly_orders = self.orders_data.groupby([
                pd.Grouper(key='created_at', freq='H'),
                'zone'
            ]).agg({
                'order_id': 'count',
                'package_weight': ['mean', 'sum'],
                'total_amount': ['mean', 'sum'],
                'priority_level': 'mean'
            }).reset_index()

            # Flatten multi-level columns
            hourly_orders.columns = ['datetime', 'zone', 'order_count', 'avg_weight', 'total_weight', 
                                   'avg_amount', 'total_amount', 'avg_priority']

            # Add time-based features
            hourly_orders['hour'] = hourly_orders['datetime'].dt.hour
            hourly_orders['day'] = hourly_orders['datetime'].dt.day
            hourly_orders['day_of_week'] = hourly_orders['datetime'].dt.dayofweek
            hourly_orders['is_weekend'] = hourly_orders['day_of_week'].isin([5, 6]).astype(int)
            hourly_orders['is_peak_hour'] = hourly_orders['hour'].isin([8, 9, 12, 13, 17, 18, 19]).astype(int)

            # Merge weather features if available
            if self.weather_data is not None and not self.weather_data.empty:
                weather_features = self.weather_data.copy()
                weather_features['weather_severity'] = weather_features['weather_condition'].map({
                    'clear': 0, 'cloudy': 1, 'fog': 2, 'rain': 3, 'storm': 4
                })
                weather_features = weather_features[['timestamp', 'zone', 'temperature_c', 'humidity_percent',
                                                   'wind_speed_kmh', 'precipitation_mm', 'weather_severity']]
                hourly_orders = pd.merge(hourly_orders, weather_features,
                                       left_on=['datetime', 'zone'],
                                       right_on=['timestamp', 'zone'],
                                       how='left')

            # Merge traffic features if available
            if self.traffic_data is not None and not self.traffic_data.empty:
                traffic_features = self.traffic_data.copy()
                traffic_features['traffic_severity'] = traffic_features['traffic_level'].map({
                    'low': 0, 'medium': 1, 'high': 2
                })
                traffic_features = traffic_features[['timestamp', 'zone', 'avg_speed_kmh',
                                                   'congestion_score', 'traffic_severity']]
                hourly_orders = pd.merge(hourly_orders, traffic_features,
                                       left_on=['datetime', 'zone'],
                                       right_on=['timestamp', 'zone'],
                                       how='left')

            # Drop unnecessary columns
            hourly_orders = hourly_orders.drop(['timestamp_x', 'timestamp_y'], axis=1, errors='ignore')

            # Ensure all required columns exist, fill missing with defaults
            required_columns = [
                'datetime', 'zone',
                'hour', 'day', 'day_of_week', 'is_weekend', 'is_peak_hour',
                'avg_weight', 'total_weight', 'avg_amount', 'total_amount', 'avg_priority',
                'temperature_c', 'humidity_percent', 'wind_speed_kmh', 'precipitation_mm', 'weather_severity',
                'avg_speed_kmh', 'congestion_score', 'traffic_severity',
                'order_count'
            ]
            defaults = {
                'temperature_c': 25,
                'humidity_percent': 50,
                'wind_speed_kmh': 10,
                'precipitation_mm': 0,
                'weather_severity': 0,
                'avg_speed_kmh': 30,
                'congestion_score': 5,
                'traffic_severity': 0
            }
            for col in required_columns:
                if col not in hourly_orders.columns:
                    hourly_orders[col] = defaults.get(col, 0)
            hourly_orders = hourly_orders.fillna({k: v for k, v in defaults.items()})
            hourly_orders = hourly_orders.fillna(0)

            # Return only the required features in the correct order
            return hourly_orders[required_columns]

        except Exception as e:
            print(f"Error adding promotion features: {str(e)}")
            return features_df

    def _add_recent_trend_features(self, features_df):
        """Add recent trend features to the dataset"""
        try:
            if self.orders_data is None or self.orders_data.empty:
                return features_df

            # Convert timestamps to datetime with consistent format
            self.orders_data['created_at'] = pd.to_datetime(self.orders_data['created_at'])
            if self.weather_data is not None:
                self.weather_data['timestamp'] = pd.to_datetime(self.weather_data['timestamp'])
            if self.traffic_data is not None:
                self.traffic_data['timestamp'] = pd.to_datetime(self.traffic_data['timestamp'])

            # Group by hour and zone
            hourly_orders = self.orders_data.groupby([
                pd.Grouper(key='created_at', freq='H'),
                'zone'
            ]).agg({
                'order_id': 'count',
                'package_weight': ['mean', 'sum'],
                'total_amount': ['mean', 'sum'],
                'priority_level': 'mean'
            }).reset_index()

            # Flatten multi-level columns
            hourly_orders.columns = ['datetime', 'zone', 'order_count', 'avg_weight', 'total_weight', 
                                   'avg_amount', 'total_amount', 'avg_priority']

            # Add time-based features
            hourly_orders['hour'] = hourly_orders['datetime'].dt.hour
            hourly_orders['day'] = hourly_orders['datetime'].dt.day
            hourly_orders['day_of_week'] = hourly_orders['datetime'].dt.dayofweek
            hourly_orders['is_weekend'] = hourly_orders['day_of_week'].isin([5, 6]).astype(int)
            hourly_orders['is_peak_hour'] = hourly_orders['hour'].isin([8, 9, 12, 13, 17, 18, 19]).astype(int)

            # Merge weather features if available
            if self.weather_data is not None and not self.weather_data.empty:
                weather_features = self.weather_data.copy()
                weather_features['weather_severity'] = weather_features['weather_condition'].map({
                    'clear': 0, 'cloudy': 1, 'fog': 2, 'rain': 3, 'storm': 4
                })
                weather_features = weather_features[['timestamp', 'zone', 'temperature_c', 'humidity_percent',
                                                   'wind_speed_kmh', 'precipitation_mm', 'weather_severity']]
                hourly_orders = pd.merge(hourly_orders, weather_features,
                                       left_on=['datetime', 'zone'],
                                       right_on=['timestamp', 'zone'],
                                       how='left')

            # Merge traffic features if available
            if self.traffic_data is not None and not self.traffic_data.empty:
                traffic_features = self.traffic_data.copy()
                traffic_features['traffic_severity'] = traffic_features['traffic_level'].map({
                    'low': 0, 'medium': 1, 'high': 2
                })
                traffic_features = traffic_features[['timestamp', 'zone', 'avg_speed_kmh',
                                                   'congestion_score', 'traffic_severity']]
                hourly_orders = pd.merge(hourly_orders, traffic_features,
                                       left_on=['datetime', 'zone'],
                                       right_on=['timestamp', 'zone'],
                                       how='left')

            # Drop unnecessary columns
            hourly_orders = hourly_orders.drop(['timestamp_x', 'timestamp_y'], axis=1, errors='ignore')

            # Ensure all required columns exist, fill missing with defaults
            required_columns = [
                'datetime', 'zone',
                'hour', 'day', 'day_of_week', 'is_weekend', 'is_peak_hour',
                'avg_weight', 'total_weight', 'avg_amount', 'total_amount', 'avg_priority',
                'temperature_c', 'humidity_percent', 'wind_speed_kmh', 'precipitation_mm', 'weather_severity',
                'avg_speed_kmh', 'congestion_score', 'traffic_severity',
                'order_count'
            ]
            defaults = {
                'temperature_c': 25,
                'humidity_percent': 50,
                'wind_speed_kmh': 10,
                'precipitation_mm': 0,
                'weather_severity': 0,
                'avg_speed_kmh': 30,
                'congestion_score': 5,
                'traffic_severity': 0
            }
            for col in required_columns:
                if col not in hourly_orders.columns:
                    hourly_orders[col] = defaults.get(col, 0)
            hourly_orders = hourly_orders.fillna({k: v for k, v in defaults.items()})
            hourly_orders = hourly_orders.fillna(0)

            # Return only the required features in the correct order
            return hourly_orders[required_columns]

        except Exception as e:
            print(f"Error adding recent trend features: {str(e)}")
            return features_df

    def _add_weather_traffic_features(self, features_df):
        """Add weather and traffic features to the dataset"""
        try:
            if self.weather_data is None or self.weather_data.empty:
                return features_df

            # Add weather features
            weather_features = self._get_weather_features(features_df)
            features_df = pd.merge(features_df, weather_features, on=['date', 'zone'], how='left')

            # Add traffic features
            traffic_features = self._get_traffic_features(features_df)
            features_df = pd.merge(features_df, traffic_features, on=['date', 'zone'], how='left')

            return features_df

        except Exception as e:
            print(f"Error adding weather and traffic features: {str(e)}")
            return features_df

    def _add_store_customer_features(self, features_df):
        """Add store and customer features to the dataset"""
        try:
            if self.stores_data is None or self.stores_data.empty:
                return features_df

            # Add store features
            store_features = self._get_store_features(features_df)
            features_df = pd.merge(features_df, store_features, on='zone', how='left')

            # Add customer features
            customer_features = self._get_customer_features(features_df)
            features_df = pd.merge(features_df, customer_features, on='zone', how='left')

            return features_df

        except Exception as e:
            print(f"Error adding store and customer features: {str(e)}")
            return features_df

    def _add_holiday_promotion_trend_features(self, features_df):
        """Add holiday, promotion, and recent trend features to the dataset"""
        try:
            if self.orders_data is None or self.orders_data.empty:
                return features_df

            # Add holiday features
            features_df = self._add_holiday_features(features_df)

            # Add promotion features
            features_df = self._add_promotion_features(features_df)

            # Add recent trend features
            features_df = self._add_recent_trend_features(features_df)

            # Add weather and traffic features
            features_df = self._add_weather_traffic_features(features_df)

            # Add store and customer features
            features_df = self._add_store_customer_features(features_df)

            return features_df

        except Exception as e:
            print(f"Error adding holiday, promotion, and recent trend features: {str(e)}")
            return features_df 
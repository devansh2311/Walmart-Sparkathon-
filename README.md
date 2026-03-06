# 🚚 Walmart Smart Last-Mile Delivery System

A comprehensive, AI-powered delivery partner assignment and route optimization system designed for Walmart's last-mile delivery operations.

## 🎯 Features

### 🤖 AI-Powered Assignment Engine
- **Multi-factor scoring**: Distance, capacity, performance, traffic, weather, urgency
- **Real-time optimization**: Dynamic assignment based on current conditions
- **Performance-based matching**: Historical partner performance integration
- **Capacity management**: Automatic load balancing across partners

### 🗺️ Advanced Route Optimization
- **Google OR-Tools integration**: Professional-grade route optimization
- **Traffic-aware routing**: Real-time traffic data integration
- **Weather impact calculation**: Weather condition adjustments
- **ETA predictions**: Accurate arrival time estimates
- **Multi-vehicle support**: Bike, car, van, truck optimization

### 📊 Business Intelligence Dashboard
- **Real-time KPIs**: Success rate, customer satisfaction, delivery times
- **Predictive analytics**: Demand forecasting and capacity planning
- **Partner performance**: Efficiency scores and performance tracking
- **Customer analytics**: Segmentation and behavior analysis
- **Actionable insights**: Automated business recommendations

### 🎨 Interactive Visualization
- **Multi-layer maps**: Routes, traffic, weather, zones, stores
- **Real-time tracking**: Live partner location monitoring
- **Route visualization**: Color-coded partner routes with ETAs
- **Performance charts**: Interactive analytics visualizations

### ⚙️ Operational Controls
- **Manual assignment override**: Human-in-the-loop control
- **Route re-optimization**: Dynamic route updates
- **Zone filtering**: Geographic area management
- **Partner search**: Quick partner identification

## 📁 Project Structure

```
delivery_planner_app/
├── advanced_main.py              # Main Streamlit application
├── advanced_assigner.py          # AI-powered assignment engine
├── advanced_optimizer.py         # Route optimization with constraints
├── advanced_visualizer.py        # Interactive map visualization
├── analytics.py                  # Business intelligence & analytics
├── database.py                   # SQLite data persistence
├── requirements.txt              # Python dependencies
├── README.md                     # This file
├── data/                         # Sample data files
│   ├── orders.csv               # Customer orders
│   ├── partners.csv             # Delivery partners
│   ├── stores.csv               # Walmart store locations
│   ├── customers.csv            # Customer information
│   ├── traffic_data.csv         # Real-time traffic data
│   ├── weather_data.csv         # Weather conditions
│   ├── zones.csv                # Delivery zones
│   ├── pricing.csv              # Dynamic pricing
│   ├── delivery_history.csv     # Historical deliveries
│   └── partner_performance.csv  # Partner metrics
└── outputs/                     # Generated reports & exports
    └── assignments.csv          # Assignment exports
```

## 🚀 Quick Start

### 1. Installation

```bash
# Clone the repository
git clone <repository-url>
cd delivery_planner_app

# Install dependencies
pip install -r requirements.txt
```

### 2. Run the Application

```bash
# Start the Streamlit app
streamlit run advanced_main.py
```

### 3. Load Data

The application supports three data loading methods:

1. **Upload CSV Files**: Upload your own data files
2. **Use Sample Data**: Load pre-configured sample data
3. **Load from Database**: Restore previous session data

## 📊 Data Requirements

### Core Files (Required)
- **orders.csv**: Customer orders with pickup/delivery locations
- **partners.csv**: Delivery partner information and availability

### Advanced Files (Optional)
- **stores.csv**: Walmart store locations and capacities
- **customers.csv**: Customer profiles and preferences
- **traffic_data.csv**: Real-time traffic conditions
- **weather_data.csv**: Weather data and forecasts
- **zones.csv**: Delivery zone configurations
- **pricing.csv**: Dynamic pricing rules
- **delivery_history.csv**: Historical delivery data
- **partner_performance.csv**: Partner performance metrics

## 🎛️ Usage Guide

### 1. Dashboard Tab
- View real-time KPIs and performance metrics
- Run AI-powered assignment and optimization
- Monitor current assignments and scores

### 2. Route Optimization Tab
- Interactive map with all delivery routes
- Real-time ETA calculations
- Route details and optimization metrics

### 3. Analytics Tab
- Performance metrics and partner analysis
- Demand prediction and forecasting
- Customer segmentation and insights
- Automated business recommendations

### 4. Manual Controls Tab
- Override AI assignments manually
- Re-optimize routes with new constraints
- Fine-tune delivery parameters

### 5. Reports Tab
- Generate comprehensive analytics reports
- Export assignments and performance data
- Save session data to database

## 🔧 Configuration

### Assignment Scoring Weights
The system uses weighted scoring for partner-order matching:

- **Distance Score**: 25% - Proximity to pickup location
- **Capacity Score**: 20% - Available load capacity
- **Performance Score**: 20% - Historical performance
- **Traffic Score**: 15% - Current traffic conditions
- **Weather Score**: 10% - Weather impact
- **Urgency Score**: 10% - Order priority and deadline

### Vehicle Speed Profiles
- **Bike**: 25 km/h
- **Car**: 35 km/h
- **Van**: 40 km/h
- **Truck**: 45 km/h

## 📈 Performance Metrics

### Key Performance Indicators
- **Delivery Success Rate**: Target ≥95%
- **Customer Satisfaction**: Target ≥4.5/5.0
- **Average Delivery Time**: Target ≤2 hours
- **Cost per Delivery**: Target ≤$10
- **Partner Utilization**: Target ≥80%

### Business Intelligence
- **Demand Forecasting**: 7-day order predictions
- **Capacity Planning**: Partner allocation optimization
- **Route Efficiency**: Distance and time optimization
- **Customer Insights**: Behavior and preference analysis

## 🔒 Security & Compliance

- **Data Encryption**: End-to-end data protection
- **GDPR Compliance**: Customer data privacy
- **Partner Verification**: Background check integration
- **Fraud Detection**: ML-based anomaly detection

## 🛠️ Technical Architecture

### Frontend
- **Streamlit**: Interactive web interface
- **Folium**: Interactive map visualization
- **Plotly**: Advanced charting and analytics

### Backend
- **Pandas**: Data manipulation and analysis
- **OR-Tools**: Route optimization engine
- **Haversine**: Geographic distance calculations
- **SQLAlchemy**: Database operations

### AI/ML Components
- **Multi-factor Scoring**: Weighted assignment algorithm
- **Predictive Analytics**: Demand forecasting
- **Performance Optimization**: Route efficiency algorithms

## 📞 Support

For technical support or feature requests, please contact:
- **Email**: support@walmart-delivery.com
- **Documentation**: [Wiki Link]
- **Issues**: [GitHub Issues]

## 📄 License

This project is proprietary software developed for Walmart Inc.
All rights reserved.

---

**Built with ❤️ for Walmart's Last-Mile Delivery Excellence** 
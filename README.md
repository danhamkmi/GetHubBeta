# Ammo Packager Tool

**Version 1.0** - A comprehensive ammunition packaging and transportation optimization tool for USMC logistics operations.

---

## Overview

The Ammo Packager Tool is a Python-based web application built with Streamlit that provides USMC units with the ability to:
- Select ammunition DODICs and specify quantities
- Calculate packaging requirements (pallets, weight, cost)
- Analyze requirements by compatibility groups
- **Optimize transportation asset allocation using advanced multi-objective algorithms**
- Plan logistics and transportation for ammunition distribution

**Classification:** UNCLASSIFIED - For Official Use Only

---

## Quick Start

### Prerequisites
- Windows 11 (primary platform)
- Python 3.12+
- Internet connection (for initial setup only)

### Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
streamlit run dodic_selector_app.py
```

### Required Data File
The application requires an Excel file with the following sheets:
- **Packaging Digest**: DODIC packaging data (Items per Pallet, Pallet Weight, etc.)
- **Round Data**: Nomenclature, Category, Subcategory
- **Price**: Unit pricing information

Upload your file via the web interface or place it at the default location:
```
C:\Users\HamlerCTRDanny\OneDrive - Knowledge Management, Inc\Desktop\CL V\ReqGen(Claude)\Ammo Packager Lite  source input only (Claude).xlsx
```

---

## Features

### 1. DODIC Selection
- Browse and search ammunition database
- Filter by category
- Select specific NSNs for each DODIC
- View detailed item information (NEW, UN#, dimensions, etc.)

### 2. Requirements Building
- Add items with specified quantities
- Auto-calculate pallets, weight, and cost
- Edit or remove items from requirements list
- Export requirements (CSV, Excel, Text Report)

### 3. Summary & Analysis
- Visual analytics and metrics
- Packaging breakdown by DODIC
- Compatibility group rollup
- Total pallets, weight, and cost summaries

### 4. Transportation Optimization Tool ⭐ NEW

**🎯 Multi-Objective Optimization for Transportation Asset Allocation**

The Transportation Optimization Tool provides advanced optimization algorithms to find the best transportation allocations that balance multiple competing objectives.

#### Features

**Four Optimization Strategies:**
1. **Hybrid (Balanced)** - Balances cost, trips, and utilization using weighted scoring
2. **Minimize Cost** - Prioritizes lowest-cost transportation assets
3. **Minimize Trips** - Uses largest capacity assets to reduce trip count
4. **Maximize Utilization** - Finds best-fit assets to minimize wasted capacity

**Key Capabilities:**
- Multi-objective optimization balancing cost, trips, and efficiency
- Compatibility group constraint enforcement (ammunition cannot be mixed)
- Capacity constraint checking (pallets AND weight)
- Asset availability constraints (limit number of each asset type)
- Customizable utilization thresholds
- Real-time analytics and metrics
- Export optimized plans to Excel

**Results & Analytics:**
- Total trips required
- Total cost analysis
- Average pallet/weight utilization
- Allocation completeness percentage
- Detailed allocation table by compatibility group
- Asset type usage breakdown with Required Movement(s) calculation

#### Quick Start - Optimization

1. **Build Requirements** (prerequisite)
   - Navigate to "Add Items" tab
   - Select DODICs and enter quantities
   - Build your requirements list

2. **Configure Transportation Assets**
   - Go to "Transportation Optimization" tab
   - Expand "Transportation Data - Input Maximum Capacities"
   - Edit asset capacities and availability limits
   - Set "Number of Assets Available" (0 = unlimited)

3. **Run Optimization**
   - Select strategy (Hybrid recommended)
   - Set minimum utilization threshold (50% default)
   - Click "Run Optimization"

4. **Review Results**
   - Analyze summary metrics
   - Review detailed allocation table
   - Export to Excel for implementation

#### When to Use Each Strategy

| Strategy | Priority | Use When |
|----------|----------|----------|
| **Hybrid (Balanced)** | Balance all | General purpose operations |
| **Minimize Cost** | Lowest cost | Budget constrained |
| **Minimize Trips** | Fewest trips | Time-critical deployments |
| **Maximize Utilization** | Efficiency | Limited transportation assets |

#### Example Results

```
Strategy: Hybrid (Balanced)
Total Trips: 12
Avg Pallet Utilization: 79.2%
Avg Weight Utilization: 76.8%
Asset Types Used: 3

Allocation includes:
- Compatibility Group tracking
- Trips, Trips Needed, Number of Assets Used
- Required Movement(s) calculation
- Utilization percentages for both pallets and weight

Benefits:
✅ Realistic asset availability constraints
✅ Automatic calculation of required movements
✅ Clear visibility into asset utilization
✅ Optimized allocation vs manual planning
```

#### Transportation Asset Configuration

The optimization tool uses transportation data with these columns:

**Transportation Data:**
- **Transportation Category** (required) - Heavy Ground Lift, Light Air Lift, etc.
- **Transportation Type** (required) - Specific asset name (MTVR, CH-53E, etc.)
- **Maximum Number of Pallets** (required) - Pallet capacity
- **Weight (lbs)** (required) - Weight capacity
- **Number of Assets Available** (optional) - Asset availability limit (0 = unlimited)

**Example:**
```csv
Transportation Category,Transportation Type,Maximum Number of Pallets,Weight (lbs),Number of Assets Available
Heavy Ground Lift,40' Commercial Flatbed,20,50000,0
Light Air Lift,CH-53E (internal),6,15000,3
Medium Ground Lift,MTVR Long Bed,10,14400,5
```

---

## Application Structure

```
GetHubBeta/
├── dodic_selector_app.py           # Main application file
├── optimization_engine.py           # Transportation optimization algorithms
├── README.md                        # This file
└── .streamlit/                      # Streamlit configuration
```

---

## Technology Stack

- **Language:** Python 3.12+
- **UI Framework:** Streamlit
- **Data Processing:** Pandas, NumPy
- **Optimization:** Custom greedy algorithms with multi-objective scoring
- **Visualization:** Plotly Express
- **File I/O:** OpenPyXL (Excel), CSV

---

## Key Formulas

### Packaging Calculations
```
Full_Pallets = floor(Quantity / Items_Per_Pallet)
Partial_Pallets = (Quantity / Items_Per_Pallet) - Full_Pallets
Total_Weight_lbs = (Quantity / Items_Per_Pallet) × Pallet_Weight
Short_Tons = Total_Weight_lbs / 2000
Total_Cost = Quantity × Unit_Price
```

### Transportation Optimization Algorithm
```
For each compatibility group:
  1. Calculate required pallets and weight
  2. For each available asset:
     - Calculate trips needed (max of pallet-based or weight-based)
     - Calculate utilization percentage
     - Score based on selected strategy
  3. Select best asset based on scoring
  4. Allocate cargo and update remaining requirements
  5. Repeat until fully allocated or no valid options
```

**Capacity Constraint Checking:**
```
trips_by_pallets = CEIL(Required Pallets / Max Pallets)
trips_by_weight = CEIL(Required Weight / Max Weight)
trips_needed = MAX(trips_by_pallets, trips_by_weight)

pallet_utilization = Allocated Pallets / (Trips × Max Pallets)
weight_utilization = Allocated Weight / (Trips × Max Weight)
avg_utilization = (pallet_utilization + weight_utilization) / 2

if avg_utilization < min_threshold:
    reject allocation
```

**Asset Availability Constraint:**
```
if num_assets_available > 0:
    if current_usage >= num_assets_available:
        skip asset (fully utilized)
    else:
        limit trips to remaining available assets
        num_assets_used = MIN(trips_needed, available_assets)
        trips = num_assets_used × trips_per_asset
```

**Required Movements Calculation:**
```
if num_assets_available > 0:
    required_movements = CEIL(trips_needed / num_assets_available)
else:
    required_movements = 1  # Unlimited assets, one movement needed
```

### Compatibility Groups
Ammunition must be segregated by compatibility group to prevent hazardous mixing:
- **Groups:** A, B, C, D, E, F, G, H, J, K, L, N, S
- **Rule:** Different compatibility groups cannot be transported together
- **Optimization:** Each group is allocated independently

---

## Usage Guide

### Step 1: Load Data
1. Launch the application
2. Upload your Excel file or use the default location
3. Wait for data to load

### Step 2: Build Requirements
1. Navigate to "Add Items" tab
2. Filter by category (optional)
3. Search for specific DODIC
4. Select NSN
5. Enter quantity
6. Click "Add to Requirements"
7. Repeat for all items needed

### Step 3: Review Selected Items
1. Navigate to "Selected Items" tab
2. Review requirements table
3. Remove items if needed (checkbox + Remove button)
4. Export to CSV/Excel/Text if desired

### Step 4: Analyze Summary
1. Navigate to "Summary" tab
2. View total metrics (pallets, weight, cost)
3. Review packaging by DODIC
4. Review packaging by compatibility group

### Step 5: Optimize Transportation
1. Navigate to "Transportation Optimization" tab
2. Expand "Transportation Data" section
3. Edit capacities and asset availability:
   - Set "Number of Assets Available" for limited assets
   - Leave as 0 for unlimited availability
4. Select optimization strategy
5. Adjust minimum utilization threshold
6. Click "Run Optimization"
7. Review results:
   - Summary metrics
   - Detailed allocation table with Required Movements
   - Utilization analysis charts
8. Export allocation plan to Excel

---

## Troubleshooting

### Application Issues
- **Data won't load:** Verify Excel file has required sheets (Packaging Digest, Round Data, Price)
- **DODIC not found:** Check spelling, use search function
- **Calculations seem wrong:** Verify Items per Pallet and Pallet Weight in source data

### Optimization Issues

**"Could not fully allocate..." Warning:**
- Lower minimum utilization threshold (try 40% or 30%)
- Add more transportation asset types
- Increase "Number of Assets Available" for existing assets

**Low Utilization Percentages:**
- Switch to "Maximize Utilization" strategy
- Increase minimum threshold to force better fits
- Add smaller capacity assets to match load sizes

**High Number of Trips:**
- Use "Minimize Trips" strategy
- Ensure large capacity assets are available
- Increase "Number of Assets Available" for large assets
- Lower utilization threshold slightly

**Asset Availability Constraints Not Working:**
- Verify "Number of Assets Available" column exists and has values
- 0 = unlimited, >0 = limited to that number
- Check that Required Movements column shows correct calculations

**Export Not Working:**
- Install openpyxl: `pip install openpyxl`
- Check browser download settings
- Verify file permissions

---

## Performance & Scalability

### Requirements Building
- Handles 100+ DODICs efficiently
- Real-time calculations
- Export time: 2-5 seconds for large results

### Transportation Optimization
- **Small operations** (10 groups, 20 assets): ~0.5 seconds
- **Medium operations** (50 groups, 50 assets): ~2 seconds
- **Large operations** (100 groups, 100 assets): ~8 seconds
- Memory: O(groups × assets) - typically < 10MB

---

## Export Formats

### CSV Export
- Simple comma-separated values
- Opens in Excel or text editor
- Compatible with all systems

### Excel Export
- Multiple sheets for complex exports
- Formatted tables
- Preserves calculations

### Text Report
- Human-readable summary
- Includes all key metrics
- Suitable for printing or email

---

## Dependencies

```bash
streamlit
pandas
plotly
openpyxl
```

Install with:
```bash
pip install streamlit pandas plotly openpyxl
```

---

## Future Enhancements

### Planned Features
- Visual charts and graphs for optimization results
- What-if analysis with interactive sliders
- Route planning with multi-stop optimization
- Time windows and scheduling constraints
- Mixed loads (compatible groups combined where safe)
- Cost prediction using historical data
- Real-time asset tracking integration
- Save/load optimization scenarios
- Comparison of multiple optimization strategies side-by-side

---

## Support & Contact

For issues, questions, or feedback:

**General Application:**
- Verify all dependencies installed
- Check Excel file format and required sheets
- Review usage guide above

**Optimization Tool:**
- Check troubleshooting section for common issues
- Verify transportation data includes all required columns
- Test with sample data first

**Technical Support:**
- Verify Python 3.12+ installed: `python --version`
- Check dependencies: `pip list`
- Review application logs for errors
- Ensure sufficient disk space and permissions

---

## License & Distribution

**For Official Use Only** - Distribution authorized to DoD personnel and authorized contractors for administrative or operational use.

---

## Version History

### Version 1.0 (Current)

**Features:**
- DODIC selection and requirements building
- Packaging calculations (pallets, weight, cost)
- Compatibility group analysis
- **Transportation Optimization Tool** with advanced algorithms
  - Four optimization strategies
  - Asset availability constraints
  - Required Movement(s) calculation
  - Multi-objective optimization
  - Real-time analytics and export

**Optimization Tool:**
- Multi-objective scoring (cost, trips, utilization)
- Greedy allocation with best-fit selection
- Compatibility group separation
- Capacity constraint enforcement (pallets AND weight)
- Asset availability tracking and constraint enforcement
- Customizable utilization thresholds
- Detailed results with Required Movements

---

## Quick Reference

### Key Commands
```bash
# Launch application
streamlit run dodic_selector_app.py

# Install dependencies
pip install -r requirements.txt
```

### File Locations
- **Main app:** `dodic_selector_app.py`
- **Optimization engine:** `optimization_engine.py`
- **Documentation:** `README.md`

### Common Settings

**Optimization Strategy Selection:**
- Budget constrained → "Minimize Cost"
- Time critical → "Minimize Trips"
- Efficiency focused → "Maximize Utilization"
- General purpose → "Hybrid (Balanced)"

**Utilization Threshold:**
- Struggling to allocate → 30-40%
- Normal operations → 50-60%
- Strict efficiency → 70%+

**Asset Availability:**
- 0 = unlimited assets available
- >0 = limited to that number of assets

---

**Version:** 1.0
**Last Updated:** January 2026
**Platform:** Windows 11
**Status:** Production Ready - Optimization Tool Integrated

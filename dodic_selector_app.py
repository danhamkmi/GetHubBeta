import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import io
import math

st.set_page_config(
    page_title="DODIC Selector", 
    page_icon="🎯", 
    layout="wide"
)

# Custom CSS
st.markdown("""
    <style>
    /* Increase base font size */
    html, body, [class*="css"] {
        font-size: 18px !important;
    }

    /* Increase font size for all text elements */
    .stMarkdown, .stText, p, span, div {
        font-size: 18px !important;
    }

    /* Increase font size for labels */
    label, .stSelectbox label, .stTextInput label, .stNumberInput label {
        font-size: 18px !important;
    }

    /* Increase font size for inputs */
    input, select, textarea {
        font-size: 18px !important;
    }

    /* Increase font size for buttons */
    .stButton button {
        font-size: 18px !important;
        padding: 0.5rem 1rem !important;
    }

    /* Increase font size for metrics */
    [data-testid="stMetricValue"] {
        font-size: 28px !important;
    }
    [data-testid="stMetricLabel"] {
        font-size: 18px !important;
    }

    /* Increase font size for dataframes and tables */
    .stDataFrame, .stDataFrame td, .stDataFrame th {
        font-size: 16px !important;
    }

    /* Increase font size for tabs */
    .stTabs [data-baseweb="tab"] {
        font-size: 18px !important;
    }

    /* Increase font size for expander */
    .streamlit-expanderHeader {
        font-size: 18px !important;
    }

    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
        font-weight: bold;
    }
    .dodic-card {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
        margin-bottom: 1rem;
    }
    .selected-item {
        background-color: #e7f3ff;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        border: 1px solid #1f77b4;
    }
    /* Left justify all table data */
    .stDataFrame td {
        text-align: left !important;
    }
    .stDataFrame th {
        text-align: left !important;
    }
    /* Left justify data editor cells */
    div[data-testid="stDataFrameResizable"] td {
        text-align: left !important;
    }
    div[data-testid="stDataFrameResizable"] th {
        text-align: left !important;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'data_loaded' not in st.session_state:
    st.session_state.data_loaded = False
if 'selected_items' not in st.session_state:
    st.session_state.selected_items = []
if 'df_data' not in st.session_state:
    st.session_state.df_data = None

# Load the Excel file
@st.cache_data
def load_data(file_source):
    try:
        excel_file = pd.ExcelFile(file_source)
        
        # Load data from different sheets
        df_packaging = pd.read_excel(excel_file, sheet_name='Packaging Digest')
        df_round = pd.read_excel(excel_file, sheet_name='Round Data')
        df_price = pd.read_excel(excel_file, sheet_name='Price')
        
        # Merge data to get complete info
        df_merged = df_packaging.merge(
            df_round[['DODIC', 'Nomenclature', 'Category', 'Subcategory']], 
            on='DODIC', 
            how='left'
        )
        
        # Merge with price data
        df_merged = df_merged.merge(df_price, on='DODIC', how='left')
        
        # Remove duplicates, keeping first occurrence
        df_merged = df_merged.drop_duplicates(subset=['DODIC', 'NSN'], keep='first')
        
        return df_merged
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        return None

# Header
st.markdown('<h1 class="main-header">🎯 DODIC Selector & Requirements Calculator</h1>', unsafe_allow_html=True)

# File Upload Section
st.markdown("---")
uploaded_file = st.file_uploader(
    "📁 Upload Ammo Packager Excel File",
    type=['xlsx'],
    help="Drag and drop your Excel file here or click to browse"
)

if uploaded_file is not None:
    # Load data from uploaded file
    with st.spinner("Loading ammunition data..."):
        df_data = load_data(uploaded_file)
        if df_data is not None:
            st.session_state.df_data = df_data
            st.session_state.data_loaded = True
            st.success("✅ Data loaded successfully!")
else:
    # Try to load from default path if no file uploaded
    try:
        default_path = r'C:\Users\HamlerCTRDanny\OneDrive - Knowledge Management, Inc\Desktop\CL V\ReqGen(Claude)\Ammo Packager Lite  source input only (Claude).xlsx'
        with st.spinner("Loading ammunition data from default location..."):
            df_data = load_data(default_path)
            if df_data is not None:
                st.session_state.df_data = df_data
                st.session_state.data_loaded = True
                st.info("📂 Loaded data from default file location")
    except:
        st.warning("⚠️ Please upload an Excel file to continue")
        st.session_state.data_loaded = False

st.markdown("---")

# Load data
df_data = st.session_state.df_data

if df_data is not None and not df_data.empty:
    st.session_state.data_loaded = True
    
    # Sidebar - Filters
    with st.sidebar:
        st.markdown("### 🔍 Filters")
        
        # Category filter
        categories = ['All'] + sorted(df_data['Category'].dropna().unique().tolist())
        selected_category = st.selectbox("Filter by Category", categories)
        
        if selected_category != 'All':
            df_filtered = df_data[df_data['Category'] == selected_category]
        else:
            df_filtered = df_data
        
        # Search box
        search_term = st.text_input("🔎 Search DODIC or Nomenclature", "")
        if search_term:
            mask = (
                df_filtered['DODIC'].astype(str).str.contains(search_term, case=False, na=False) |
                df_filtered['Nomenclature'].astype(str).str.contains(search_term, case=False, na=False)
            )
            df_filtered = df_filtered[mask]
        
        st.markdown("---")
        st.markdown("### 📊 Statistics")
        st.metric("Total DODICs", len(df_data['DODIC'].unique()))
        st.metric("Total Items", len(df_data))
        st.metric("Filtered Items", len(df_filtered))
        
        st.markdown("---")
        if st.button("🗑️ Clear All Selections", use_container_width=True):
            st.session_state.selected_items = []
            st.rerun()
    
    # Main content
    tab1, tab2, tab3, tab4 = st.tabs(["➕ Add Items", "📋 Selected Items", "📊 Summary", "🚚 Transportation Optimization"])
    
    with tab1:
        st.markdown("## ➕ Add Items to Requirements")
        
        # DODIC Selection
        st.markdown("### 1️⃣ Select DODIC")
        
        # Create display options with DODIC and Nomenclature
        dodic_options = df_filtered[['DODIC', 'Nomenclature', 'NSN']].drop_duplicates('DODIC')
        dodic_display = dodic_options.apply(
            lambda x: f"{x['DODIC']} - {x['Nomenclature']}" if pd.notna(x['Nomenclature']) else f"{x['DODIC']}", 
            axis=1
        ).tolist()
        
        selected_dodic_display = st.selectbox(
            "Choose DODIC",
            dodic_display,
            help="Select the ammunition DODIC"
        )
        
        # Extract DODIC from selection
        selected_dodic = selected_dodic_display.split(' - ')[0]
        
        # Get all NSNs for selected DODIC
        dodic_data = df_filtered[df_filtered['DODIC'] == selected_dodic]
        
        if not dodic_data.empty:
            # NSN Selection
            st.markdown("### 2️⃣ Select NSN")
            nsn_list = dodic_data['NSN'].dropna().unique().tolist()
            
            if len(nsn_list) > 1:
                selected_nsn = st.selectbox(
                    "Choose NSN (multiple available for this DODIC)",
                    nsn_list,
                    help="Select the specific NSN for this DODIC"
                )
            elif len(nsn_list) == 1:
                selected_nsn = nsn_list[0]
                st.info(f"📌 NSN: **{selected_nsn}**")
            else:
                selected_nsn = None
                st.warning("⚠️ No NSN available for this DODIC")
            
            # Get specific item data
            if selected_nsn:
                item_data = dodic_data[dodic_data['NSN'] == selected_nsn].iloc[0]
                
                # Additional item details
                with st.expander("📋 Additional Item Details"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.write(f"**End Item:** {item_data.get('End Item', 'N/A')}")
                        st.write(f"**NEW (lbs):** {item_data.get('NEW (lbs)', 'N/A')}")
                        st.write(f"**UN #:** {item_data.get('UN #', 'N/A')}")
                    with col2:
                        st.write(f"**Items per Pallet:** {item_data.get('Items per Pallet', 'N/A')}")
                        st.write(f"**Pallet Weight:** {item_data.get('Pallet Weight', 'N/A')}")
                        price = item_data.get('Price', 0)
                        if pd.notna(price):
                            st.write(f"**Unit Price:** ${price:.4f}")
                    with col3:
                        st.write(f"**Pallet Length:** {item_data.get('Pallet Length', 'N/A')}")
                        st.write(f"**Pallet Width:** {item_data.get('Pallet Width', 'N/A')}")
                        st.write(f"**Pallet Height:** {item_data.get('Pallet Height', 'N/A')}")
                
                # Quantity Input
                st.markdown("### 3️⃣ Enter Quantity")
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    quantity = st.number_input(
                        "Quantity Required",
                        min_value=1,
                        value=1,
                        step=1,
                        help="Enter the quantity needed"
                    )
                
                with col2:
                    st.write("")
                    st.write("")
                    if st.button("➕ Add to Requirements", type="primary", use_container_width=True):
                        # Calculate values
                        items_per_pallet = item_data.get('Items per Pallet', 1)
                        pallet_weight = item_data.get('Pallet Weight', 0)
                        price = item_data.get('Price', 0)
                        
                        # Calculate pallets needed
                        if pd.notna(items_per_pallet) and items_per_pallet > 0:
                            pallets_needed = quantity / items_per_pallet
                        else:
                            pallets_needed = 0
                        
                        # Calculate total weight
                        if pd.notna(pallet_weight) and pd.notna(items_per_pallet) and items_per_pallet > 0:
                            total_weight = (quantity / items_per_pallet) * pallet_weight
                        else:
                            total_weight = 0
                        
                        # Calculate total cost
                        if pd.notna(price):
                            total_cost = quantity * price
                        else:
                            total_cost = 0
                        
                        # Format UN # properly
                        un_num = item_data.get('UN #', '')
                        if pd.notna(un_num) and un_num != '':
                            try:
                                un_formatted = f"{int(float(un_num)):04d}"
                            except:
                                un_formatted = ''
                        else:
                            un_formatted = ''
                        
                        # Add to selected items
                        new_item = {
                            'DODIC': selected_dodic,
                            'NSN': selected_nsn,
                            'Nomenclature': item_data.get('Nomenclature', 'N/A'),
                            'Quantity': quantity,
                            'Pallets': round(pallets_needed, 2),
                            'Weight (lbs)': round(total_weight, 2),
                            'Cost': round(total_cost, 2),
                            'Compatibility Group': item_data.get('Compatibility Group', 'N/A'),
                            'Category': item_data.get('Category', 'N/A'),
                            'UN #': un_formatted,
                            'NEW': item_data.get('NEW (lbs)', '')
                        }
                        
                        st.session_state.selected_items.append(new_item)
                        st.success(f"✅ Added {quantity} units of {selected_dodic} to requirements!")
                        st.rerun()
    
    with tab2:
        st.markdown("## 📋 Selected Requirements")
        
        if st.session_state.selected_items:
            # Convert to DataFrame
            df_selected = pd.DataFrame(st.session_state.selected_items)
            
            # Create comprehensive summary table
            st.markdown("### 📊 Requirements Summary Table")
            
            # Initialize session state for checkboxes if not exists
            if 'items_to_remove' not in st.session_state:
                st.session_state.items_to_remove = set()
            
            # Prepare data for display - add missing columns from the image
            display_data = []
            
            for idx, item in enumerate(st.session_state.selected_items):
                # Calculate Short Tons
                weight_lbs = item.get('Weight (lbs)', 0)
                short_tons = weight_lbs / 2000 if weight_lbs > 0 else 0
                
                # Get full pallets (rounded down) and partial pallets
                total_pallets = item['Pallets']
                full_pallets = math.floor(total_pallets)
                partial_pallets = total_pallets - full_pallets
                
                display_data.append({
                    'Remove': False,
                    'DODIC': item['DODIC'],
                    'Nomenclature': item['Nomenclature'],
                    'NSN': item['NSN'],
                    'Compatibility Group': item.get('Compatibility Group', 'N/A'),
                    'UN #': item.get('UN #', ''),
                    'Quantity': f"{item['Quantity']:,}",
                    'Packs': '',
                    'Pallets': full_pallets,
                    'Partial Pallets': f"{partial_pallets:.3f}" if partial_pallets > 0 else "0.000",
                    'Weight (lbs)': f"{int(item['Weight (lbs)']):,}",
                    'Short Tons': f"{short_tons:,.3f}",
                    'NEW (lbs)': item.get('NEW', ''),
                    'Cost ($)': f"${item['Cost']:,.2f}",
                    '_idx': idx  # Hidden column to track actual index
                })
            
            # Create DataFrame
            df_display = pd.DataFrame(display_data)
            
            # Calculate TOTAL row
            total_pallets_sum = df_selected['Pallets'].sum()
            total_full_pallets = math.floor(total_pallets_sum)
            total_partial_pallets = total_pallets_sum - total_full_pallets
            
            total_row = pd.DataFrame([{
                'Remove': False,
                'DODIC': 'TOTAL',
                'Nomenclature': '',
                'NSN': '',
                'Compatibility Group': '',
                'UN #': '',
                'Quantity': f"{int(df_selected['Quantity'].sum()):,}",
                'Packs': '',
                'Pallets': total_full_pallets,
                'Partial Pallets': f"{total_partial_pallets:.3f}" if total_partial_pallets > 0 else "0.000",
                'Weight (lbs)': f"{int(df_selected['Weight (lbs)'].sum()):,}",
                'Short Tons': f"{(df_selected['Weight (lbs)'].sum() / 2000):,.3f}",
                'NEW (lbs)': '',
                'Cost ($)': f"${df_selected['Cost'].sum():,.2f}",
                '_idx': -1  # TOTAL row marker
            }])
            
            # Insert TOTAL row at the beginning
            df_display = pd.concat([total_row, df_display], ignore_index=True)
            
            # Display the table with editable remove column
            edited_df = st.data_editor(
                df_display,
                use_container_width=True,
                hide_index=True,
                height=400,
                disabled=['DODIC', 'Nomenclature', 'NSN', 'Compatibility Group', 'UN #', 
                         'Quantity', 'Packs', 'Pallets', 'Partial Pallets', 'Weight (lbs)', 
                         'Short Tons', 'NEW (lbs)', 'Cost ($)', '_idx'],
                column_config={
                    'Remove': st.column_config.CheckboxColumn(
                        'Remove',
                        help='Check TOTAL to select all, or check individual items',
                        default=False,
                        disabled=False
                    ),
                    '_idx': None  # Hide the index column
                },
                key='requirements_table_editor'
            )
            
            # Check if TOTAL row checkbox was checked - if so, select all items
            if edited_df.iloc[0]['Remove'] == True:
                # If TOTAL is checked, mark all items for removal
                for i in range(1, len(edited_df)):
                    edited_df.at[i, 'Remove'] = True
            
            # Add remove button below the table
            col1, col2 = st.columns([1, 3])
            with col1:
                if st.button("🗑️ Remove Selected Items", type="secondary", use_container_width=True):
                    # Get indices of checked rows (excluding TOTAL row)
                    indices_to_remove = []
                    for i, row in edited_df.iterrows():
                        if i > 0 and row['Remove'] == True and row['_idx'] >= 0:  # Skip TOTAL row (index 0)
                            indices_to_remove.append(int(row['_idx']))
                    
                    if indices_to_remove:
                        # Remove items in reverse order to maintain correct indices
                        for idx in sorted(indices_to_remove, reverse=True):
                            if 0 <= idx < len(st.session_state.selected_items):
                                st.session_state.selected_items.pop(idx)
                        st.success(f"✅ Removed {len(indices_to_remove)} item(s)")
                        st.rerun()
                    else:
                        st.warning("⚠️ Please select items to remove by checking the boxes")
            
            with col2:
                st.info("💡 Tip: Check the TOTAL row checkbox to select all items at once!")
            
            st.markdown("---")
            
            # Summary metrics
            st.markdown("### 📊 Total Summary")
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                total_items = len(df_selected)
                st.metric("Total Line Items", total_items)
            
            with col2:
                total_pallets = df_selected['Pallets'].sum()
                st.metric("Total Pallets", f"{math.floor(total_pallets):,}")
            
            with col3:
                total_weight = df_selected['Weight (lbs)'].sum()
                st.metric("Total Weight", f"{total_weight:,.0f} lbs")
            
            with col4:
                total_cost = df_selected['Cost'].sum()
                st.metric("Total Cost", f"${total_cost:,.2f}")
            
            # Data table
            st.markdown("### 📄 Requirements Table")
            
            # Format the display dataframe for the table
            df_table_display = df_selected[['DODIC', 'NSN', 'Nomenclature', 'Quantity', 'Pallets', 'Weight (lbs)', 'Cost']].copy()
            df_table_display['Quantity'] = df_table_display['Quantity'].apply(lambda x: f"{x:,}")
            df_table_display['Pallets'] = df_table_display['Pallets'].apply(lambda x: f"{math.floor(x):,}")
            df_table_display['Weight (lbs)'] = df_table_display['Weight (lbs)'].apply(lambda x: f"{x:,.0f}")
            df_table_display['Cost'] = df_table_display['Cost'].apply(lambda x: f"${x:,.2f}")
            
            st.dataframe(
                df_table_display,
                use_container_width=True,
                hide_index=True
            )
            
            # Export options
            st.markdown("---")
            st.markdown("### 💾 Export Requirements")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                csv = df_selected.to_csv(index=False)
                st.download_button(
                    "📥 Download CSV",
                    csv,
                    f"requirements_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    "text/csv",
                    use_container_width=True
                )
            
            with col2:
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    df_selected.to_excel(writer, index=False, sheet_name='Requirements')
                output.seek(0)
                st.download_button(
                    "📥 Download Excel",
                    output,
                    f"requirements_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
            
            with col3:
                # Create summary report
                summary_text = f"""AMMUNITION REQUIREMENTS SUMMARY
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

TOTAL SUMMARY:
- Line Items: {total_items}
- Total Pallets: {total_pallets:.2f}
- Total Weight: {total_weight:,.0f} lbs
- Total Cost: ${total_cost:,.2f}

DETAILED REQUIREMENTS:
"""
                for idx, item in enumerate(st.session_state.selected_items, 1):
                    summary_text += f"""
{idx}. DODIC: {item['DODIC']}
   NSN: {item['NSN']}
   Nomenclature: {item['Nomenclature']}
   Quantity: {item['Quantity']:,}
   Pallets: {item['Pallets']:.2f}
   Weight: {item['Weight (lbs)']:,.2f} lbs
   Cost: ${item['Cost']:,.2f}
"""
                
                st.download_button(
                    "📥 Download Report",
                    summary_text,
                    f"requirements_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                    "text/plain",
                    use_container_width=True
                )
        
        else:
            st.info("📝 No items selected yet. Go to 'Add Items' tab to start building your requirements.")
    
    with tab3:
        st.markdown("## 📊 Requirements Summary & Analysis")
        
        if st.session_state.selected_items:
            df_selected = pd.DataFrame(st.session_state.selected_items)
            
            # Overview metrics
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("📦 Total DODICs", len(df_selected['DODIC'].unique()))
            with col2:
                st.metric("📊 Total Quantity", f"{df_selected['Quantity'].sum():,}")
            with col3:
                st.metric("🚚 Total Pallets", f"{math.floor(df_selected['Pallets'].sum()):,}")
            with col4:
                st.metric("💰 Total Cost", f"${df_selected['Cost'].sum():,.2f}")
            
            st.markdown("---")
            
            # Detailed item listing by category
            st.markdown("### 📊 Output - Packaging by DODIC")
            
            # Create comprehensive summary table (same as in Selected Items tab)
            display_data = []
            
            for idx, item in enumerate(st.session_state.selected_items):
                # Calculate Short Tons
                weight_lbs = item.get('Weight (lbs)', 0)
                short_tons = weight_lbs / 2000 if weight_lbs > 0 else 0
                
                # Get full pallets (rounded down) and partial pallets
                total_pallets = item['Pallets']
                full_pallets = math.floor(total_pallets)
                partial_pallets = total_pallets - full_pallets
                
                display_data.append({
                    'DODIC': item['DODIC'],
                    'Nomenclature': item['Nomenclature'],
                    'NSN': item['NSN'],
                    'Compatibility Group': item.get('Compatibility Group', 'N/A'),
                    'UN #': item.get('UN #', ''),
                    'Quantity': f"{item['Quantity']:,}",
                    'Packs': '',
                    'Pallets': full_pallets,
                    'Partial Pallets': f"{partial_pallets:.3f}" if partial_pallets > 0 else "0.000",
                    'Weight (lbs)': f"{int(item['Weight (lbs)']):,}",
                    'Short Tons': f"{short_tons:,.3f}",
                    'NEW (lbs)': item.get('NEW', ''),
                    'Cost ($)': f"${item['Cost']:,.2f}"
                })
            
            # Create DataFrame
            df_display = pd.DataFrame(display_data)
            
            # Calculate TOTAL row
            total_pallets_sum = df_selected['Pallets'].sum()
            total_full_pallets = math.floor(total_pallets_sum)
            total_partial_pallets = total_pallets_sum - total_full_pallets
            
            total_row = {
                'DODIC': 'TOTAL',
                'Nomenclature': '',
                'NSN': '',
                'Compatibility Group': '',
                'UN #': '',
                'Quantity': f"{int(df_selected['Quantity'].sum()):,}",
                'Packs': '',
                'Pallets': total_full_pallets,
                'Partial Pallets': f"{total_partial_pallets:.3f}" if total_partial_pallets > 0 else "0.000",
                'Weight (lbs)': f"{int(df_selected['Weight (lbs)'].sum()):,}",
                'Short Tons': f"{(df_selected['Weight (lbs)'].sum() / 2000):,.3f}",
                'NEW (lbs)': '',
                'Cost ($)': f"${df_selected['Cost'].sum():,.2f}"
            }
            
            # Insert TOTAL row at the beginning
            df_display = pd.concat([pd.DataFrame([total_row]), df_display], ignore_index=True)
            
            # Display the table
            st.dataframe(
                df_display,
                use_container_width=True,
                hide_index=True,
                height=400
            )
            
            # By compatibility group
            if 'Compatibility Group' in df_selected.columns:
                st.markdown("---")
                st.markdown("### Output - Packaging by Group")
                
                # Define all possible compatibility groups
                all_compat_groups = ['B', 'C', 'D', 'E', 'F', 'G', 'H', 'J', 'S', 'N/A', 'C, D, & E']
                
                # Calculate summary for existing groups
                compat_summary = df_selected.groupby('Compatibility Group').agg({
                    'Pallets': 'sum',
                    'Weight (lbs)': 'sum'
                })
                
                # Create a complete dataframe with all groups
                compat_display = []
                for group in all_compat_groups:
                    if group in compat_summary.index:
                        pallets = compat_summary.loc[group, 'Pallets']
                        weight = compat_summary.loc[group, 'Weight (lbs)']
                    else:
                        pallets = 0
                        weight = 0
                    
                    compat_display.append({
                        'Compatibility Group': group,
                        'Group Pallets': f"{pallets:,.3f}",
                        'Group Weight': f"{int(weight):,}"
                    })
                
                compat_df = pd.DataFrame(compat_display)
                
                st.dataframe(compat_df, use_container_width=True, hide_index=True, height=450)
        
        else:
            st.info("📝 No items selected yet. Add items to see summary and analysis.")
    
    with tab4:
        # Transportation Optimization Tab
        st.markdown("## 🚚 Transportation Optimization")
        
        # Transportation Data Table Section - MOVED HERE
        with st.expander("🚚 Transportation Data - Input Maximum Capacities", expanded=False):
            st.markdown("### Edit Transportation Capacities")
            st.info("📝 Modify the maximum number of pallets and weight limits for each transportation type. Changes will affect calculations.")
            
            # Initialize transportation data in session state if not exists
            if 'transport_data' not in st.session_state:
                # Default transportation data from the image
                st.session_state.transport_data = pd.DataFrame({
                    'Transportation Category': [
                        'Heavy Ground Lift', '463L Pallets', '463L Pallets', 'Light Air Lift',
                        'Light Air Lift', 'Light Air Lift', 'Light Air Lift', 'Light Ground Lift',
                        'Light Ground Lift', 'Light Ground Lift', 'Heavy Ground Lift', 'Heavy Ground Lift',
                        'Heavy Ground Lift', 'Medium Ground Lift', 'Medium Ground Lift', 'Medium Ground Lift',
                        'Medium Ground Lift', 'Light Air Lift', 'Light Air Lift', 'Light Air Lift', 'Light Air Lift'
                    ],
                    'Transportation Type': [
                        "40' Commercial Flatbed", '463L Double-Stacked', '463L Single-Stacked', 'CH-53E (external)',
                        'CH-53E (internal)', 'CH-53K (external)', 'CH-53K (internal)', 'HMMWV',
                        'JLTV', 'JLTV Trailer', 'LVSR Cargo MK18 w/Flatrack', 'LVSR Tractor Trailer w/M870A2-S',
                        'LVSR Trailer (PLST) w/Flatrack', 'MTVR Long (20\') Bed', 'MTVR Short Bed', 'MTVR Tractor Trailer w/M870A2-S',
                        'MTVR Trailer M593', 'MV-22 (external)', 'MV-22 (internal)', 'UH-1Y (external)', 'UH-1Y (internal)'
                    ],
                    'Maximum Number of Pallets': [
                        20, 8, 4, None, 6, None, 12, 2, 2, 2, 10, 16, 10, 10, 6, 16, 4, None, 4, None, 2
                    ],
                    'Weight (lbs)': [
                        50000, 10000, 10000, 27000, 15000, 27000, 12000, 2500, 3500, 5100,
                        22000, 80000, 33000, 14400, 14400, 32000, 11500, 10000, 10000, 2500, 2500
                    ]
                })
            
            # Check if reset was requested
            if 'reset_transport' not in st.session_state:
                st.session_state.reset_transport = False
            if 'transport_editor_key' not in st.session_state:
                st.session_state.transport_editor_key = 0
            
            # If we just completed a reset on previous render, show message and increment key
            if st.session_state.reset_transport:
                st.success("✅ Reset to default 21 transportation types. All changes reverted.")
                st.session_state.reset_transport = False
                st.session_state.transport_editor_key += 1  # Force editor refresh with new key
            
            # Reset to defaults button - place BEFORE the data editor
            col1, col2 = st.columns([1, 4])
            with col1:
                if st.button("🔄 Reset to Defaults", use_container_width=True, help="Reset to original 21 rows and remove any added/deleted rows", key='reset_btn_opt'):
                    # Reset the data immediately
                    st.session_state.transport_data = pd.DataFrame({
                        'Transportation Category': [
                            'Heavy Ground Lift', '463L Pallets', '463L Pallets', 'Light Air Lift',
                            'Light Air Lift', 'Light Air Lift', 'Light Air Lift', 'Light Ground Lift',
                            'Light Ground Lift', 'Light Ground Lift', 'Heavy Ground Lift', 'Heavy Ground Lift',
                            'Heavy Ground Lift', 'Medium Ground Lift', 'Medium Ground Lift', 'Medium Ground Lift',
                            'Medium Ground Lift', 'Light Air Lift', 'Light Air Lift', 'Light Air Lift', 'Light Air Lift'
                        ],
                        'Transportation Type': [
                            "40' Commercial Flatbed", '463L Double-Stacked', '463L Single-Stacked', 'CH-53E (external)',
                            'CH-53E (internal)', 'CH-53K (external)', 'CH-53K (internal)', 'HMMWV',
                            'JLTV', 'JLTV Trailer', 'LVSR Cargo MK18 w/Flatrack', 'LVSR Tractor Trailer w/M870A2-S',
                            'LVSR Trailer (PLST) w/Flatrack', 'MTVR Long (20\') Bed', 'MTVR Short Bed', 'MTVR Tractor Trailer w/M870A2-S',
                            'MTVR Trailer M593', 'MV-22 (external)', 'MV-22 (internal)', 'UH-1Y (external)', 'UH-1Y (internal)'
                        ],
                        'Maximum Number of Pallets': [
                            20, 8, 4, None, 6, None, 12, 2, 2, 2, 10, 16, 10, 10, 6, 16, 4, None, 4, None, 2
                        ],
                        'Weight (lbs)': [
                            50000, 10000, 10000, 27000, 15000, 27000, 12000, 2500, 3500, 5100,
                            22000, 80000, 33000, 14400, 14400, 32000, 11500, 10000, 10000, 2500, 2500
                        ]
                    })
                    st.session_state.reset_transport = True
                    st.rerun()
            with col2:
                st.info("ℹ️ Reset will restore original 21 rows and remove any custom additions")
            
            # Display editable transportation data table with dynamic key
            edited_transport = st.data_editor(
                st.session_state.transport_data,
                use_container_width=True,
                num_rows="dynamic",
                height=800,
                column_config={
                    'Transportation Category': st.column_config.SelectboxColumn(
                        'Transportation Category',
                        options=['Heavy Ground Lift', '463L Pallets', 'Light Air Lift', 'Light Ground Lift', 'Medium Ground Lift'],
                        required=True
                    ),
                    'Transportation Type': st.column_config.TextColumn(
                        'Transportation Type',
                        required=True
                    ),
                    'Maximum Number of Pallets': st.column_config.NumberColumn(
                        'Maximum Number of Pallets',
                        help='Click to edit the maximum pallet capacity',
                        min_value=0,
                        max_value=1000,
                        step=1,
                        required=False
                    ),
                    'Weight (lbs)': st.column_config.NumberColumn(
                        'Weight (lbs)',
                        help='Click to edit the weight capacity',
                        min_value=0,
                        max_value=1000000,
                        step=100,
                        required=False
                    )
                },
                key=f'transportation_data_editor_{st.session_state.transport_editor_key}'  # Dynamic key
            )
            
            # Update session state with edited data
            st.session_state.transport_data = edited_transport
        
        st.markdown("---")
        
        if not st.session_state.selected_items:
            st.info("📝 No requirements selected. Add items in the 'Add Items' tab to enable optimization.")
        else:
            # Prepare data
            df_selected = pd.DataFrame(st.session_state.selected_items)
            
            # Calculate compatibility group summary
            compat_summary = df_selected.groupby('Compatibility Group').agg({
                'Pallets': 'sum',
                'Weight (lbs)': 'sum'
            }).reset_index()
            compat_summary.columns = ['Compatibility Group', 'Group Pallets', 'Group Weight']
            
            # Display current requirements
            st.markdown("### 📊 Requirements Summary")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Pallets", f"{df_selected['Pallets'].sum():.2f}")
            with col2:
                st.metric("Total Weight", f"{df_selected['Weight (lbs)'].sum():,.0f} lbs")
            with col3:
                st.metric("Compatibility Groups", len(compat_summary))
            
            st.markdown("---")
            
            # Optimization settings
            st.markdown("### ⚙️ Optimization Settings")
            
            col1, col2 = st.columns(2)
            with col1:
                optimization_goal = st.selectbox(
                    "Optimization Goal",
                    ["Minimize Total Trips", "Maximize Asset Utilization", "Balance Both"],
                    help="Choose the primary optimization objective"
                )
            
            with col2:
                include_categories = st.multiselect(
                    "Include Transportation Categories",
                    st.session_state.transport_data['Transportation Category'].unique().tolist(),
                    default=st.session_state.transport_data['Transportation Category'].unique().tolist(),
                    help="Select which transportation categories to include in optimization"
                )
            
            # Filter transport data based on selected categories
            filtered_transport = st.session_state.transport_data[
                st.session_state.transport_data['Transportation Category'].isin(include_categories)
            ]
            
            # Run optimization and reset buttons
            col1, col2, col3 = st.columns([1, 1, 3])
            with col1:
                if st.button("🎯 Run Optimization", type="primary", use_container_width=True):
                    with st.spinner("Optimizing transportation allocation..."):
                        # Optimization algorithm
                        results = {
                            'allocations': [],
                            'total_trips': 0,
                            'unallocated': []
                        }

                        # Group requirements by compatibility group
                        for idx, compat_req in compat_summary.iterrows():
                            compat_group = compat_req['Compatibility Group']
                            required_pallets = float(compat_req['Group Pallets'])
                            required_weight = float(compat_req['Group Weight'])

                            if required_pallets == 0 and required_weight == 0:
                                continue

                            # Find suitable transportation options
                            remaining_pallets = required_pallets
                            remaining_weight = required_weight

                            # Sort transport options by capacity (descending)
                            transport_sorted = filtered_transport.sort_values(
                                by='Maximum Number of Pallets',
                                ascending=False,
                                na_position='last'
                            )

                            for t_idx, transport in transport_sorted.iterrows():
                                if remaining_pallets <= 0 and remaining_weight <= 0:
                                    break

                                transport_type = transport['Transportation Type']
                                max_pallets = transport.get('Maximum Number of Pallets', 0)
                                max_weight = transport.get('Weight (lbs)', 0)

                                # Handle None values
                                if pd.isna(max_pallets):
                                    max_pallets = 0
                                if pd.isna(max_weight):
                                    max_weight = 0

                                if max_pallets == 0 and max_weight == 0:
                                    continue

                                # Calculate trips needed
                                trips_by_pallets = math.ceil(remaining_pallets / max_pallets) if max_pallets > 0 else float('inf')
                                trips_by_weight = math.ceil(remaining_weight / max_weight) if max_weight > 0 else float('inf')
                                trips_needed = min(trips_by_pallets, trips_by_weight)

                                if trips_needed > 0 and trips_needed != float('inf'):
                                    # Calculate actual allocation
                                    pallets_allocated = min(remaining_pallets, trips_needed * max_pallets)
                                    weight_allocated = min(remaining_weight, trips_needed * max_weight)

                                    results['allocations'].append({
                                        'Compatibility Group': compat_group,
                                        'Transportation Type': transport_type,
                                        'Transportation Category': transport.get('Transportation Category', ''),
                                        'Trips': int(trips_needed),
                                        'Pallets Allocated': round(pallets_allocated, 2),
                                        'Weight Allocated (lbs)': int(round(weight_allocated, 0)),
                                        'Max Pallets per Trip': max_pallets,
                                        'Max Weight per Trip (lbs)': int(max_weight),
                                        'Utilization (Pallets)': round((pallets_allocated / (trips_needed * max_pallets)) * 100, 1) if max_pallets > 0 else 0,
                                        'Utilization (Weight)': round((weight_allocated / (trips_needed * max_weight)) * 100, 1) if max_weight > 0 else 0
                                    })

                                    remaining_pallets -= pallets_allocated
                                    remaining_weight -= weight_allocated
                                    results['total_trips'] += int(trips_needed)

                            # Track unallocated if any
                            if remaining_pallets > 0.01 or remaining_weight > 0:
                                results['unallocated'].append({
                                    'Compatibility Group': compat_group,
                                    'Unallocated Pallets': round(remaining_pallets, 2),
                                    'Unallocated Weight (lbs)': int(round(remaining_weight, 0))
                                })

                        st.session_state.optimization_results = results
                        st.success("✅ Optimization complete!")
                        st.rerun()

            with col2:
                if st.button("🔄 Reset Optimization", type="secondary", use_container_width=True):
                    if 'optimization_results' in st.session_state:
                        del st.session_state.optimization_results
                        st.success("✅ Optimization results cleared!")
                        st.rerun()
                    else:
                        st.info("No optimization results to reset")

            # Display results if available
            if 'optimization_results' in st.session_state and st.session_state.optimization_results:
                results = st.session_state.optimization_results
                
                st.markdown("---")
                st.markdown("### 📋 Optimization Results")
                
                # Summary metrics
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Trips Required", results['total_trips'])
                with col2:
                    allocated_pallets = sum([a['Pallets Allocated'] for a in results['allocations']])
                    st.metric("Pallets Allocated", f"{allocated_pallets:.2f}")
                with col3:
                    allocated_weight = sum([a['Weight Allocated (lbs)'] for a in results['allocations']])
                    st.metric("Weight Allocated", f"{allocated_weight:,} lbs")
                with col4:
                    unique_assets = len(set([a['Transportation Type'] for a in results['allocations']]))
                    st.metric("Asset Types Used", unique_assets)
                
                st.markdown("---")
                
                # Allocation table
                st.markdown("### 🚛 Transportation Allocation Plan")
                
                if results['allocations']:
                    df_allocations = pd.DataFrame(results['allocations'])
                    
                    # Format for display
                    display_df = df_allocations[[
                        'Compatibility Group', 'Transportation Category', 'Transportation Type',
                        'Trips', 'Pallets Allocated', 'Weight Allocated (lbs)',
                        'Utilization (Pallets)', 'Utilization (Weight)'
                    ]].copy()
                    
                    # Apply formatting
                    display_df['Pallets Allocated'] = display_df['Pallets Allocated'].apply(lambda x: f"{x:.2f}")
                    display_df['Weight Allocated (lbs)'] = display_df['Weight Allocated (lbs)'].apply(lambda x: f"{x:,}")
                    display_df['Utilization (Pallets)'] = display_df['Utilization (Pallets)'].apply(lambda x: f"{x:.1f}%")
                    display_df['Utilization (Weight)'] = display_df['Utilization (Weight)'].apply(lambda x: f"{x:.1f}%")
                    
                    st.dataframe(display_df, use_container_width=True, hide_index=True, height=400)
                    
                    # Charts
                    st.markdown("---")
                    st.markdown("### 📊 Utilization Analysis")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        # Trips by transportation type
                        trips_by_type = df_allocations.groupby('Transportation Type')['Trips'].sum().reset_index()
                        trips_by_type = trips_by_type.sort_values('Trips', ascending=False).head(10)
                        
                        fig1 = px.bar(
                            trips_by_type,
                            x='Transportation Type',
                            y='Trips',
                            title='Trips by Transportation Type (Top 10)',
                            color='Trips',
                            color_continuous_scale='Blues'
                        )
                        fig1.update_layout(showlegend=False, height=400)
                        st.plotly_chart(fig1, use_container_width=True)
                    
                    with col2:
                        # Pallets by compatibility group
                        pallets_by_group = df_allocations.groupby('Compatibility Group')['Pallets Allocated'].sum().reset_index()
                        
                        fig2 = px.pie(
                            pallets_by_group,
                            values='Pallets Allocated',
                            names='Compatibility Group',
                            title='Pallet Allocation by Compatibility Group',
                            hole=0.4
                        )
                        fig2.update_layout(height=400)
                        st.plotly_chart(fig2, use_container_width=True)
                    
                    # Utilization by category
                    st.markdown("### 📈 Asset Utilization by Category")
                    
                    avg_utilization = df_allocations.groupby('Transportation Category').agg({
                        'Utilization (Pallets)': 'mean',
                        'Utilization (Weight)': 'mean',
                        'Trips': 'sum'
                    }).reset_index()
                    
                    avg_utilization.columns = ['Transportation Category', 'Avg Pallet Utilization (%)', 'Avg Weight Utilization (%)', 'Total Trips']
                    avg_utilization['Avg Pallet Utilization (%)'] = avg_utilization['Avg Pallet Utilization (%)'].apply(lambda x: f"{x:.1f}%")
                    avg_utilization['Avg Weight Utilization (%)'] = avg_utilization['Avg Weight Utilization (%)'].apply(lambda x: f"{x:.1f}%")
                    
                    st.dataframe(avg_utilization, use_container_width=True, hide_index=True)
                
                # Unallocated items warning
                if results['unallocated']:
                    st.markdown("---")
                    st.warning("⚠️ Some requirements could not be fully allocated!")
                    
                    df_unallocated = pd.DataFrame(results['unallocated'])
                    df_unallocated['Unallocated Weight (lbs)'] = df_unallocated['Unallocated Weight (lbs)'].apply(lambda x: f"{x:,}")
                    st.dataframe(df_unallocated, use_container_width=True, hide_index=True)
                    
                    st.info("💡 Consider adding more transportation assets or adjusting capacity limits in the 'Add Items' tab.")
                
                # Export optimization results
                st.markdown("---")
                st.markdown("### 💾 Export Results")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # CSV export
                    csv = df_allocations.to_csv(index=False)
                    st.download_button(
                        "📥 Download Allocation Plan (CSV)",
                        csv,
                        f"transportation_allocation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        "text/csv",
                        use_container_width=True
                    )
                
                with col2:
                    # Excel export
                    output = io.BytesIO()
                    with pd.ExcelWriter(output, engine='openpyxl') as writer:
                        df_allocations.to_excel(writer, sheet_name='Allocation Plan', index=False)
                        if results['unallocated']:
                            pd.DataFrame(results['unallocated']).to_excel(writer, sheet_name='Unallocated', index=False)
                    output.seek(0)
                    
                    st.download_button(
                        "📥 Download Allocation Plan (Excel)",
                        output,
                        f"transportation_allocation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
            
            else:
                st.info("💡 Click 'Run Optimization' to generate transportation allocation plan")

else:
    # Welcome screen when no data is loaded
    st.markdown("""
    <div style='text-align: center; padding: 3rem; background-color: #f5f5f5; border-radius: 10px; margin-top: 2rem;'>
        <h2>👋 Welcome to DODIC Selector & Requirements Calculator</h2>
        <p style='font-size: 1.2rem; color: #666; margin-top: 1rem;'>
            Select ammunition DODICs, specify quantities, and calculate requirements
        </p>
        <br>
        <h3>✨ Features:</h3>
        <ul style='text-align: left; display: inline-block; font-size: 1.1rem; margin-top: 1rem;'>
            <li>🎯 Select DODICs from complete ammunition database</li>
            <li>📦 Choose specific NSNs for each DODIC</li>
            <li>📊 Enter quantities and auto-calculate pallets, weight, and cost</li>
            <li>📋 Build and manage requirements list</li>
            <li>📈 Visual analytics and summaries</li>
            <li>💾 Export as CSV, Excel, or text report</li>
        </ul>
        <br>
        <p style='font-size: 1.3rem; color: #1f77b4; margin-top: 2rem;'>
            <strong>👆 Upload your Excel file above to get started</strong>
        </p>
    </div>
    """, unsafe_allow_html=True)

# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #666; padding: 20px;'>"
    "DODIC Selector & Requirements Calculator | Built with Streamlit"
    "</div>",
    unsafe_allow_html=True
)
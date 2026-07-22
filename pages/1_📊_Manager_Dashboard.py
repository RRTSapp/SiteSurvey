import streamlit as st
import pandas as pd
import os
import zipfile
import io
import xml.etree.ElementTree as ET
import folium
from streamlit_folium import st_folium

# Set page configuration for a wide layouts layout
st.set_page_config(page_title="Manager Dashboard", page_icon="📊", layout="wide")
st.title("📊 Survey Management & Engineering Dashboard")
st.write("Review field entries, track grid connection corridors, and crosscheck boundary paths.")
st.markdown("---")

CSV_PATH = "survey_data/submissions.csv"

# Helper function to extract coordinate paths out from KML/KMZ upload layers safely
def parse_kml_coordinates(file_path):
    try:
        points = []
        if file_path.endswith('.kmz'):
            with zipfile.ZipFile(file_path, 'r') as z:
                kml_name = [f for f in z.namelist() if f.endswith('.kml')]
                kml_data = z.read(kml_name[0])
                root = ET.fromstring(kml_data)
        else:
            with open(file_path, 'r', encoding='utf-8') as f:
                root = ET.fromstring(f.read())
                
        # Wildcard tag extraction to capture coordinates across varying KML generation engines
        for coords in root.findall('.//{http://opengis.net}coordinates') or root.findall('.//coordinates'):
            coord_text = coords.text.strip()
            for line in coord_text.split():
                parts = line.split(',')
                if len(parts) >= 2:
                    lon, lat = float(parts[0]), float(parts[1])
                    points.append([lat, lon]) # Folium requires [Latitude, Longitude] format
        return points
    except Exception as e:
        return None

# Check if data exists
if not os.path.exists(CSV_PATH) or os.stat(CSV_PATH).st_size == 0:
    st.info("ℹ️ No submission data available yet. Please complete a site survey form first.")
else:
    # Load Master Database
    df = pd.read_csv(CSV_PATH)
    
    # --- SECTION 1: EXECUTIVE ENGINEERING METRICS ---
    st.markdown("### 📈 Key Feasibility Metrics")
    col1, col2, col3, col4 = st.columns(4)
    
    col1.metric("Total Sites Surveyed", f"{len(df)} Sites")
    col2.metric("Total Land Evaluated", f"{df['Area (Acres)'].sum():.1f} Acres")
    
    avg_dist = df["Substation Distance (KM)"].mean()
    col3.metric("Avg Substation Distance", f"{avg_dist:.2f} KM")
    
    ht_risk_count = len(df[df["HT Line Crossing"] == "Yes"])
    if ht_risk_count > 0:
        col4.metric("Sites with HT Line Risks", ht_risk_count, delta=f"{ht_risk_count} Red Flags", delta_color="inverse")
    else:
        col4.metric("Sites with HT Line Risks", "0 Sites", delta="Clear", delta_color="normal")
        
    st.markdown("---")
    
    # --- SECTION 2: DATAFRAME LEDGER ---
    st.markdown("### 📋 Master Survey Ledger")
    st.dataframe(df, use_container_width=True)
    
    # --- SECTION 3: DATA PACKAGE EXPORTER ---
    st.markdown("### 📦 Data Package Exporter")
    st.caption("Generate a unified ZIP container containing the consolidated CSV records alongside every uploaded KMZ mapping profile.")
    
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
        zip_file.write(CSV_PATH, arcname="master_submissions.csv")
        boundary_dir = "survey_data/boundaries"
        if os.path.exists(boundary_dir):
            for file in os.listdir(boundary_dir):
                zip_file.write(os.path.join(boundary_dir, file), arcname=f"boundaries/{file}")
                
    st.download_button(
        label="📥 Download Complete Dataset Archive (.ZIP)",
        data=zip_buffer.getvalue(),
        file_name=f"Solar_Surveys_Master_Export_{pd.Timestamp.now().strftime('%Y%m%d')}.zip",
        mime="application/zip"
    )
    
    st.markdown("---")
    
    # --- SECTION 4: GEOSPATIAL INSPECTOR & RISK RISK ANALYSIS ---
    st.markdown("### 🗺️ Interactive Property & Grid Inspector")
    
    project_options = df["Project Name"].unique()
    selected_project = st.selectbox("Select a project site to inspect terrain and evacuation paths:", project_options)
    
    # Isolate selected record parameters
    project_row = df[df["Project Name"] == selected_project].iloc[-1]
    center_lat = float(project_row["Latitude"])
    center_lon = float(project_row["Longitude"])
    filename_ref = project_row["Boundary File Link"]
    
    # Dynamic Alert System for High-Tension Crossings
    if project_row["HT Line Crossing"] == "Yes":
        st.error(
            f"⚠️ **HIGH-VOLTAGE INTERFERENCE HAZARD:** Field staff reported an active **{project_row['HT Line Voltage']}** "
            f"overhead high-tension transmission line crossing inside this plot boundary. "
            f"Requires an estimated **{project_row['RoW Clearance Required (M)']}m** Right of Way (RoW) exclusion corridor buffer. "
            f"**Field Remarks:** *{project_row['HT Line Path Remarks']}*"
        )
    else:
        st.success("✅ **TRANSMISSION CLEARANCE:** No high-voltage overhead lines cross this parcel layout.")

    # Side-by-side engineering specifications display
    col_spec1, col_spec2 = st.columns(2)
    with col_spec1:
        st.markdown(f"**Target Pooling Station:** {project_row['Substation Name']}")
        st.markdown(f"**Interconnection Line Length:** {project_row['Substation Distance (KM)']} KM")
    with col_spec2:
        st.markdown(f"**Grid Tie-in Voltage:** {project_row['Grid Voltage']}")
        st.markdown(f"**Site Area & Terrain:** {project_row['Area (Acres)']} Acres ({project_row['Terrain']})")

    # Render Map Layers
    full_boundary_path = os.path.join("survey_data/boundaries", str(filename_ref))
    
    # Build Map Canvas Base
    m = folium.Map(location=[center_lat, center_lon], zoom_start=15, control_scale=True)
    folium.TileLayer(
        tile='https://google.com{x}&y={y}&z={z}', 
        attr='Google Satellite Imagery', 
        name='Satellite Infrastructure View'
    ).add_to(m)
    
    # Add central pin location marker
    folium.Marker(
        [center_lat, center_lon], 
        popup=f"<b>{selected_project}</b><br>Center Coordinate Fix", 
        icon=folium.Icon(color="orange" if project_row["HT Line Crossing"] == "No" else "red", icon="sun", prefix="fa")
    ).add_to(m)
    
    # Plot boundary polygon lines from file pathways
    if os.path.exists(full_boundary_path):
        poly_coords = parse_kml_coordinates(full_boundary_path)
        if poly_coords and len(poly_coords) > 1:
            folium.Polygon(
                locations=poly_coords,
                color="#00FF00" if project_row["HT Line Crossing"] == "No" else "#FF0000",
                weight=3,
                fill=True,
                fill_color="#00FF00" if project_row["HT Line Crossing"] == "No" else "#FF0000",
                fill_opacity=0.20,
                tooltip=f"{selected_project} Real-Estate Parcel Border"
            ).add_to(m)
            m.fit_bounds(poly_coords)
        else:
            st.warning("⚠️ Reference spatial path arrays could not be parsed dynamically. Plotting base center point instead.")
    else:
        st.error("📂 Associated KMZ map array asset missing or unreadable on backend storage nodes.")
        
    # Inject active map into the app view
    st_folium(m, width="100%", height=600, returned_objects=[])
      

import streamlit as st
import pandas as pd
import datetime
import os

# Page configuration
st.set_page_config(page_title="Solar Site Survey Portal", page_icon="☀️", layout="centered")

st.title("☀️ Ground Mounted Solar Site Survey Portal")
st.write("Complete this checklist while on-site. Fields marked with * are required.")
st.markdown("---")

# Initialize directories to save data safely
os.makedirs("survey_data/media", exist_ok=True)
os.makedirs("survey_data/boundaries", exist_ok=True)

# Create the form
with st.form("survey_form", clear_on_submit=True):
    
    st.header("1. Project & Surveyor Info")
    project_name = st.text_input("Project Name/ID *").strip()
    surveyor_name = st.text_input("Surveyor Name *").strip()
    survey_date = st.date_input("Survey Date", datetime.date.today())
    
    st.markdown("##### GPS Center Point Coordinates")
    st.caption("Tip: Open Google Maps on your phone, drop a pin, and copy the coordinates.")
    gps_lat = st.number_input("Latitude (e.g., 12.971600)", format="%.6f", value=0.0)
    gps_lon = st.number_input("Longitude (e.g., 77.594600)", format="%.6f", value=0.0)

    st.markdown("---")

    st.header("2. Land & Boundary Data")
    land_area = st.number_input("Total Land Area (in Acres)", min_value=0.0, step=0.1)
    terrain_type = st.selectbox("Terrain Type", ["Flat", "Sloping", "Hilly", "Uneven/Undulating"])
    
    st.markdown("##### 🗺️ Site Boundary KMZ File")
    boundary_file = st.file_uploader("Upload Boundary File (.kmz, .kml) *", type=["kmz", "kml"])

    st.markdown("---")

    st.header("3. Approvals & Permissions Status")
    land_conversion = st.selectbox("Land Use Conversion Status", ["Not Started", "In Progress", "Approved / Obtained", "Not Required"])
    ceig_approval = st.selectbox("CEIG / Electrical Inspectorate Clearance", ["Not Started", "In Progress", "Approved / Obtained"])
    discom_noc = st.selectbox("DISCOM Connection Connectivity / NOC", ["Not Started", "In Progress", "Approved / Obtained"])
    env_clearance = st.selectbox("Environmental Clearance Status", ["Not Started", "In Progress", "Approved / Obtained", "Exempted"])

    st.markdown("---")

    # UPDATED SECTION 4: Grid Engineering, HT Lines, and Substations
    st.header("4. Grid Connectivity & HT Line Crossings")
    st.caption("Identify nearby substations and details about existing high-voltage lines crossing the site.")
    
    substation_name = st.text_input("Target Substation Name (e.g., 110/33kV EHV Substation)")
    distance_substation = st.number_input("Exact Distance to Nearest Substation Corridor (in KM)", min_value=0.0, step=0.1)
    voltage_level = st.selectbox("Available Voltage Level at Target Substation", ["Low Voltage", "11 kV", "33 kV", "66 kV", "110 kV", "220 kV", "Unknown"])
    
    st.markdown("##### ⚡ High-Tension (HT) Line Details")
    ht_crossing = st.radio("Are there any existing HT overhead lines crossing inside the property boundary?", ["No", "Yes"])
    
    # Conditional fields that open up or remain baseline depending on selection
    ht_voltage = st.selectbox("Voltage of Crossing HT Line", ["N/A - No Crossing", "11 kV", "33 kV", "66 kV", "110 kV", "220 kV", "400 kV"])
    row_clearance = st.number_input("Estimated Right of Way (RoW) / Corridor Clearance Width required (Meters)", min_value=0.0, step=1.0, value=0.0)
    ht_remarks = st.text_input("HT Line Pathway Remarks (e.g., 'Crosses northern corner diagonally', 'Requires shifting')")

    st.markdown("---")

    st.header("5. Required Photo Uploads")
    photo_south = st.file_uploader("Upload Photo: Facing True South *", type=["png", "jpg", "jpeg"])
    photo_soil = st.file_uploader("Upload Photo: Soil Close-up *", type=["png", "jpg", "jpeg"])
    photo_ht = st.file_uploader("Upload Photo: Crossing HT Lines / Existing Transmission Poles", type=["png", "jpg", "jpeg"])

    st.markdown("---")

    st.header("6. Remarks")
    remarks = st.text_area("Field Notes / Regulatory Risks / Special Instructions")

    submit_button = st.form_submit_button("Submit Survey Report")

if submit_button:
    if not project_name or not surveyor_name or not boundary_file or not photo_south or not photo_soil:
        st.error("❌ Please fill out all required fields (*), upload mandatory photos, and attach the KMZ boundary file.")
    elif gps_lat == 0.0 or gps_lon == 0.0:
        st.error("❌ Please provide valid GPS coordinates for the center point location.")
    else:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        clean_project_name = "".join(x for x in project_name if x.isalnum())
        
        ext = "kmz" if boundary_file.name.endswith(".kmz") else "kml"
        kmz_filename = f"{clean_project_name}_{timestamp}.{ext}"
        kmz_filepath = os.path.join("survey_data/boundaries", kmz_filename)
        
        with open(kmz_filepath, "wb") as f:
            f.write(boundary_file.getbuffer())
            
        for name, file in [("south", photo_south), ("soil", photo_soil), ("ht_line", photo_ht)]:
            if file is not None:
                filename = f"survey_data/media/{clean_project_name}_{timestamp}_{name}.jpg"
                with open(filename, "wb") as f:
                    f.write(file.getbuffer())
        
        survey_data = {
            "Project Name": project_name,
            "Surveyor": surveyor_name,
            "Date": str(survey_date),
            "Latitude": gps_lat,
            "Longitude": gps_lon,
            "Area (Acres)": land_area,
            "Terrain": terrain_type,
            "Boundary File Link": kmz_filename,
            "Land Conversion Status": land_conversion,
            "CEIG Clearance": ceig_approval,
            "DISCOM NOC": discom_noc,
            "Environmental Clearance": env_clearance,
            # New Fields Saved Here
            "Substation Name": substation_name,
            "Substation Distance (KM)": distance_substation,
            "Grid Voltage": voltage_level,
            "HT Line Crossing": ht_crossing,
            "HT Line Voltage": ht_voltage,
            "RoW Clearance Required (M)": row_clearance,
            "HT Line Path Remarks": ht_remarks,
            "Remarks": remarks
        }
        
        df = pd.DataFrame([survey_data])
        csv_path = "survey_data/submissions.csv"
        
        if not os.path.isfile(csv_path):
            df.to_csv(csv_path, index=False)
        else:
            df.to_csv(csv_path, mode='a', header=False, index=False)
            
        st.success("✅ Survey Report containing grid connectivity matrix updated and saved!")
        st.balloons()

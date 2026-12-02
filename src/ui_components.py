"""
Reusable UI renderers for Soil Sampling SOP, Nearest Lab Locator, Support Desk,
About Section, and Production Hosting Footer.
Allows clean invocation in both the Pre-Login Portal and Post-Login Application.
"""

import html
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from typing import Optional, Dict, Any

from src.soil_guide_and_locator import (
    SAMPLING_STEPS,
    REGIONAL_DEPTH_PROFILES,
    STATE_DISTRICT_REGION_MAP,
    get_region_for_district,
    CROP_TYPE_DEPTH_RULES,
    SOIL_TEST_LABS,
    find_nearest_soil_labs
)

# Register browser Geolocation component once at module level (Streamlit >= 1.51)
_GPS_LOCATION_HTML = """
<div class="gps-wrap">
    <button id="gps-btn" type="button" class="gps-btn">📍 Detect My Current Location</button>
    <span id="gps-status" class="gps-status">Click to allow browser location access and find the closest soil testing lab.</span>
</div>
"""

_GPS_LOCATION_CSS = """
.gps-wrap {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    padding: 6px 2px;
    font-family: "Source Sans", "Source Sans Pro", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}
.gps-btn {
    background-color: #1b5e20;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 9px 18px;
    font-size: 0.9rem;
    font-weight: 600;
    cursor: pointer;
    box-shadow: 0 2px 5px rgba(27, 94, 32, 0.22);
    transition: background-color 0.15s ease, transform 0.1s ease;
}
.gps-btn:hover {
    background-color: #2e7d32;
}
.gps-btn:active {
    transform: scale(0.98);
}
.gps-btn:disabled {
    background-color: #6c8c6e;
    cursor: wait;
}
.gps-status {
    font-size: 0.84rem;
    color: #4a5568;
}
"""

_GPS_LOCATION_JS = """
export default function(component) {
    const { data, setStateValue, parentElement } = component;
    const btn = parentElement.getElementById("gps-btn");
    const statusEl = parentElement.getElementById("gps-status");
    if (!btn || !statusEl) return;

    if (data && data.has_loc) {
        btn.textContent = "🔄 Refresh My Current Location";
        statusEl.textContent = "Location active. Click to re-detect.";
    }

    btn.onclick = () => {
        if (!navigator.geolocation) {
            statusEl.textContent = "Geolocation is not supported by this browser.";
            setStateValue("location", { error: "Geolocation is not supported by your browser." });
            return;
        }
        btn.disabled = true;
        btn.textContent = "⏳ Requesting Location...";
        statusEl.textContent = "Please click 'Allow' on your browser's location permission prompt.";

        navigator.geolocation.getCurrentPosition(
            (pos) => {
                btn.disabled = false;
                btn.textContent = "🔄 Refresh My Current Location";
                const lat = Number(pos.coords.latitude.toFixed(5));
                const lon = Number(pos.coords.longitude.toFixed(5));
                const accuracy = Math.round(pos.coords.accuracy || 0);
                statusEl.textContent = `Detected (${lat}°, ${lon}°)`;
                setStateValue("location", { lat, lon, accuracy, error: null });
            },
            (err) => {
                btn.disabled = false;
                btn.textContent = "📍 Detect My Current Location";
                let msg = "Unable to retrieve your location.";
                if (err.code === 1) {
                    msg = "Location permission was denied. Please allow location access in your browser address bar, or use manual coordinates.";
                } else if (err.code === 2) {
                    msg = "Location signal is unavailable on this device. Please try again or use manual coordinates.";
                } else if (err.code === 3) {
                    msg = "Location request timed out. Please click the button again or use manual coordinates.";
                }
                statusEl.textContent = msg;
                setStateValue("location", { error: msg });
            },
            { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 }
        );
    };
}
"""

_GPS_LOCATION_COMPONENT = (
    st.components.v2.component(
        "agrisage_gps_locator",
        html=_GPS_LOCATION_HTML,
        css=_GPS_LOCATION_CSS,
        js=_GPS_LOCATION_JS,
    )
    if hasattr(st.components, "v2")
    else None
)


def render_gps_location_button(key: str, has_loc: bool = False) -> Optional[Dict[str, Any]]:
    """Reusable browser GPS location button backed by Streamlit components.v2."""
    if _GPS_LOCATION_COMPONENT is None:
        return None
    gps_result = _GPS_LOCATION_COMPONENT(
        key=key,
        data={"has_loc": bool(has_loc)},
        on_location_change=lambda: None,
    )
    payload = getattr(gps_result, "location", None)
    return payload if isinstance(payload, dict) else None


def render_soil_sampling_guide(user_region_hint: str = "", user_state_hint: str = "", user_district_hint: str = ""):
    st.markdown("### ⛏️ Complete Scientific Soil Sampling Protocol")
    st.markdown(
        "Accurate recommendations start with a representative soil sample. "
        "A lab test report is only as accurate as how the soil was extracted from the earth."
    )

    st.info(
        "💡 **Core Guideline:** Collect 10–20 sub-samples in a **Zig-Zag** pattern across the field, "
        "mix thoroughly in a clean plastic container, and use the **quartering method** to retain a 500g composite sample."
    )

    st.markdown("#### 📋 8-Step Scientific Sampling Procedure")

    # Build a responsive 4x2 equal-height CSS Grid so every box aligns cleanly across rows
    cards_html_parts = [
        """<style>
.sampling-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    grid-auto-rows: 1fr;
    gap: 16px;
    align-items: stretch;
    margin: 10px 0 24px 0;
}
@media (max-width: 1150px) {
    .sampling-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}
@media (max-width: 640px) {
    .sampling-grid {
        grid-template-columns: 1fr;
    }
}
.sampling-card {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-top: 3px solid #2e7d32;
    border-radius: 10px;
    padding: 18px 18px 16px 18px;
    display: flex;
    flex-direction: column;
    height: 100%;
    box-sizing: border-box;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
    transition: box-shadow 0.2s ease, transform 0.2s ease, border-color 0.2s ease;
}
.sampling-card:hover {
    border-color: #81c784;
    border-top-color: #1b5e20;
    box-shadow: 0 6px 16px rgba(27, 94, 32, 0.09);
    transform: translateY(-2px);
}
.sampling-card-step {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 1.12rem;
    font-weight: 700;
    color: #1f2937;
    margin: 0 0 6px 0;
    line-height: 1.3;
}
.sampling-card-title {
    font-size: 0.93rem;
    font-weight: 700;
    color: #1b5e20;
    margin: 0 0 12px 0;
    padding-bottom: 8px;
    border-bottom: 1px solid #edf2f7;
    min-height: 2.5em;
    display: flex;
    align-items: center;
    line-height: 1.3;
}
.sampling-card-points {
    margin: 0;
    padding-left: 16px;
    color: #374151;
    font-size: 0.87rem;
    line-height: 1.55;
    flex: 1 1 auto;
}
.sampling-card-points li {
    margin-bottom: 8px;
}
.sampling-card-points li:last-child {
    margin-bottom: 0;
}
</style>
<div class="sampling-grid">"""
    ]

    for step_info in SAMPLING_STEPS:
        icon = html.escape(str(step_info.get("icon", "")))
        step_num = html.escape(str(step_info.get("step", "")))
        title = html.escape(str(step_info.get("title", "")))
        pts = step_info.get("points") or [step_info.get("details", "")]
        li_items = "".join(f"<li>{html.escape(pt.strip())}</li>" for pt in pts if pt and pt.strip())
        cards_html_parts.append(
            f'<div class="sampling-card">'
            f'<div class="sampling-card-step"><span>{icon}</span><span>Step {step_num}</span></div>'
            f'<div class="sampling-card-title">{title}</div>'
            f'<ul class="sampling-card-points">{li_items}</ul>'
            f'</div>'
        )

    cards_html_parts.append("</div>")
    st.markdown("\n".join(cards_html_parts), unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 🌍 Regional Soil Profiles: Why Topsoil vs Deep Subsoil?")
    st.markdown("""
    - **Topsoil (0–15 cm):** Holds maximum active organic matter, biological respiration, surface nitrogen mineralization, and broadcast fertilizer residues.
    - **Deep Subsoil (15–60+ cm):** Crucial where water percolation leaches nitrates and sulfates deep down (e.g. desert sandy soils), in deep swell-shrink Vertisols where taproot crops forage for moisture and potassium, or in perennial fruit orchards where feeder roots span several feet deep.
    """)

    regions_list = list(REGIONAL_DEPTH_PROFILES.keys())
    states_list = sorted(STATE_DISTRICT_REGION_MAP.keys())
    guide_key_suffix = user_region_hint or user_district_hint or "default"

    lookup_mode = st.radio(
        "Choose how to find your soil sampling depth profile:",
        ["📍 By State & District", "🌍 By Agro-Ecological Region"],
        horizontal=True,
        key=f"guide_lookup_mode_{guide_key_suffix}"
    )

    if lookup_mode == "📍 By State & District":
        sd_c1, sd_c2 = st.columns(2, gap="medium")
        default_st_idx = states_list.index(user_state_hint) if user_state_hint in states_list else (states_list.index("Karnataka") if "Karnataka" in states_list else 0)
        with sd_c1:
            sel_state = st.selectbox(
                "Select State:",
                states_list,
                index=default_st_idx,
                key=f"guide_state_{guide_key_suffix}"
            )
        districts_for_state = sorted(STATE_DISTRICT_REGION_MAP.get(sel_state, {}).keys())
        default_dist_idx = districts_for_state.index(user_district_hint) if user_district_hint in districts_for_state else (districts_for_state.index("Uttara Kannada") if "Uttara Kannada" in districts_for_state else 0)
        with sd_c2:
            sel_district = st.selectbox(
                "Select District:",
                districts_for_state,
                index=default_dist_idx,
                key=f"guide_district_{sel_state}_{guide_key_suffix}"
            )
        mapped_region = get_region_for_district(sel_state, sel_district)
        selected_region = mapped_region if mapped_region in REGIONAL_DEPTH_PROFILES else regions_list[0]
        st.success(f"📍 **{sel_district}, {sel_state}** → Mapped Agro-Ecological Region: **{selected_region}**")
    else:
        default_reg_idx = regions_list.index(user_region_hint) if user_region_hint in regions_list else 0
        selected_region = st.selectbox(
            "Select your agro-ecological region directly:",
            regions_list,
            index=default_reg_idx,
            key=f"reg_selector_{guide_key_suffix}"
        )

    reg_details = REGIONAL_DEPTH_PROFILES[selected_region]
    rcol1, rcol2 = st.columns(2, gap="medium", border=True)
    with rcol1:
        st.markdown(f"#### 🏷️ Profile: {selected_region}")
        st.markdown(f"**Recommended Sampling Depth:** `{reg_details['depth_range']}`")
        st.markdown(f"**Classification Category:** `{reg_details['category']}`")
        st.markdown(f"**Dominant Soil Types:** {', '.join(reg_details['soil_types'])}")
        st.markdown(f"**Typical Cropping Systems:** {', '.join(reg_details['crops'])}")

    with rcol2:
        st.markdown("#### ⚙️ Practical Field Instructions")
        st.write(f"- **Recommended Sampling Tool:** {reg_details['recommended_tools']}")
        st.write(f"- **Crucial Regional Precaution:** {reg_details['specific_precautions']}")
        st.markdown("**🔬 Scientific Rationale (Topsoil vs Deep):**")
        st.info(reg_details["why_top_or_deep"])

    st.markdown("#### 🌾 Quick Depth Table by Crop Category")
    crop_depth_df = pd.DataFrame(CROP_TYPE_DEPTH_RULES).rename(
        columns={
            "crop_group": "Crop Category",
            "depth": "Recommended Depth",
            "focus": "Agronomic Focus",
        }
    )
    st.dataframe(crop_depth_df, use_container_width=True, hide_index=True)


def render_nearest_labs_locator(key_prefix: str = "main"):
    st.markdown("### 📍 Locate Nearest Soil Testing Laboratories (STLs)")
    st.markdown("Find certified ICAR, State Agricultural University (SAU), and Krishi Vigyan Kendra (KVK) testing facilities near your field.")

    loc_c1, loc_c2, loc_c3 = st.columns([1, 1, 1.35])
    with loc_c1:
        state_filter = st.selectbox(
            "Filter by State / Union Territory:",
            ["All States / Nationwide", "Punjab", "Haryana", "Delhi", "Maharashtra", "Karnataka", "Tamil Nadu", "Rajasthan", "Uttar Pradesh", "West Bengal", "Gujarat", "Kerala"],
            key=f"{key_prefix}_state_filter"
        )
    with loc_c2:
        search_kw = st.text_input("Search District, City, Institute, or Pincode:", placeholder="e.g. Pune, Ludhiana, GKVK, 560065", key=f"{key_prefix}_kw")
    with loc_c3:
        loc_mode = st.radio(
            "Locate By:",
            ["Preset Region / State", "My Coordinates (Latitude / Longitude)", "📍 Use My Location"],
            horizontal=True,
            key=f"{key_prefix}_locmode"
        )

    user_latitude = None
    user_longitude = None
    if loc_mode == "My Coordinates (Latitude / Longitude)":
        geo_c1, geo_c2 = st.columns(2)
        user_latitude = geo_c1.number_input("Field Latitude (°N)", value=18.5204, format="%.4f", key=f"{key_prefix}_lat")
        user_longitude = geo_c2.number_input("Field Longitude (°E)", value=73.8567, format="%.4f", key=f"{key_prefix}_lon")
        st.caption("Coordinates automatically compute real-time Haversine distance in km.")
    elif loc_mode == "📍 Use My Location":
        gps_state_key = f"{key_prefix}_gps_loc"
        saved_gps = st.session_state.get(gps_state_key)

        if _GPS_LOCATION_COMPONENT is not None:
            gps_result = _GPS_LOCATION_COMPONENT(
                key=f"{key_prefix}_gps_btn",
                data={"has_loc": bool(saved_gps and saved_gps.get("lat") is not None)},
                on_location_change=lambda: None,
            )
            loc_payload = getattr(gps_result, "location", None)
            if isinstance(loc_payload, dict):
                if loc_payload.get("error"):
                    st.warning(f"⚠️ {loc_payload['error']}")
                elif loc_payload.get("lat") is not None and loc_payload.get("lon") is not None:
                    st.session_state[gps_state_key] = loc_payload
                    saved_gps = loc_payload
        else:
            st.info("Live browser location requires Streamlit >= 1.51. Please use **My Coordinates (Latitude / Longitude)**.")

        if saved_gps and saved_gps.get("lat") is not None and saved_gps.get("lon") is not None:
            user_latitude = float(saved_gps["lat"])
            user_longitude = float(saved_gps["lon"])
            acc_txt = f" (±{saved_gps['accuracy']} m accuracy)" if saved_gps.get("accuracy") else ""
            st.success(
                f"📍 **Your Live Location Detected:** `{user_latitude:.5f}° N, {user_longitude:.5f}° E`{acc_txt} — "
                "Labs below are sorted from nearest to farthest."
            )
            if state_filter != "All States / Nationwide":
                st.caption("Tip: Set the State filter to **All States / Nationwide** to see the closest lab regardless of state borders.")

    matching_labs = find_nearest_soil_labs(
        user_lat=user_latitude,
        user_lon=user_longitude,
        filter_state=state_filter,
        filter_query=search_kw,
        limit=10
    )

    st.markdown(f"#### Found **{len(matching_labs)}** Certified Soil Testing Laboratories")
    for lab in matching_labs:
        with st.container():
            dist_badge = f" • 📏 **{lab['distance_km']} km away**" if lab.get("distance_km") is not None else ""
            if user_latitude is not None and user_longitude is not None:
                directions_url = (
                    f"https://www.google.com/maps/dir/?api=1"
                    f"&origin={user_latitude},{user_longitude}"
                    f"&destination={lab['lat']},{lab['lon']}&travelmode=driving"
                )
                maps_links_html = (
                    f'<a href="{directions_url}" target="_blank" style="text-decoration: none; color: #1b5e20; font-weight: 700; margin-right: 18px;">'
                    f'🧭 Get Turn-by-Turn Driving Directions ({lab["distance_km"]} km)</a>'
                    f'<a href="https://www.google.com/maps/search/?api=1&query={lab["lat"]},{lab["lon"]}" target="_blank" style="text-decoration: none; color: #1565c0; font-weight: 600;">'
                    f'🗺️ View Pin ({lab["lat"]}, {lab["lon"]})</a>'
                )
            else:
                maps_links_html = (
                    f'<a href="https://www.google.com/maps/search/?api=1&query={lab["lat"]},{lab["lon"]}" target="_blank" style="text-decoration: none; color: #1565c0; font-weight: 600;">'
                    f'🗺️ Open in Google Maps Navigation ({lab["lat"]}, {lab["lon"]})</a>'
                )

            st.markdown(f"""
<div class="metric-card">
<div style="display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap;">
<h4 style="margin: 0; color: #1b5e20;">🏢 {lab['name']} {dist_badge}</h4>
<span style="background-color: #e8f5e9; color: #2e7d32; padding: 4px 10px; border-radius: 12px; font-weight: 600; font-size: 0.8rem;">{lab['type']}</span>
</div>
<p style="margin: 6px 0 4px 0; color: #333;"><b>📍 Address:</b> {lab['address']}</p>
<div style="display: flex; flex-wrap: wrap; gap: 16px; font-size: 0.85rem; color: #555;">
<span><b>District:</b> {lab['district']}, {lab['state']} (PIN: {lab['pincode']})</span>
<span><b>📞 Phone:</b> {lab['phone']}</span>
<span><b>✉️ Email:</b> <a href="mailto:{lab['email']}">{lab['email']}</a></span>
<span><b>🕒 Hours:</b> {lab['timing']}</span>
</div>
<div style="margin-top: 8px;">
<b>🧪 Testing Capabilities:</b> {', '.join(lab['services'])}
</div>
<div style="margin-top: 8px;">
{maps_links_html}
</div>
</div>
""", unsafe_allow_html=True)

    if matching_labs:
        st.markdown("#### 🗺️ Map of Matching Soil Testing Laboratories")
        map_points = [{"lat": lab["lat"], "lon": lab["lon"], "color": "#2e7d32", "size": 18000} for lab in matching_labs]
        if user_latitude is not None and user_longitude is not None:
            map_points.append({"lat": user_latitude, "lon": user_longitude, "color": "#1565c0", "size": 26000})
            st.caption("🔵 Blue Pin = Your Location  •  🟢 Green Pins = Certified Soil Testing Laboratories")
            st.map(pd.DataFrame(map_points), color="color", size="size", zoom=6)
        else:
            st.map(pd.DataFrame(map_points), color="color", size="size", zoom=5)


def render_support_desk(auth_mgr, emailjs_config: Optional[Dict[str, str]] = None, pre_user: Optional[Dict[str, Any]] = None, key_prefix: str = "main"):
    target_email = auth_mgr.get_admin_support_email()
    st.markdown("### 📬 Helpdesk & Customer Support Desk")
    st.markdown(f"Have questions or need assistance? Messages submitted below are dispatched directly to **`{target_email}`**.")

    pre_name = pre_user.get("full_name", "") if pre_user else ""
    pre_email = pre_user.get("email", "") if pre_user else ""

    with st.form(f"{key_prefix}_support_form", clear_on_submit=True):
        s_name = st.text_input("Your Full Name *", value=pre_name, key=f"{key_prefix}_sname")
        s_email = st.text_input("Your Email Address *", value=pre_email, key=f"{key_prefix}_semail")
        s_category = st.selectbox(
            "Inquiry Category *",
            [
                "Soil Sampling Instructions & Depth Advice",
                "Nearest Testing Lab Assistance",
                "Interpreting Soil Health Card / Lab Report",
                "Crop & Fertilizer Recommendation Clarification",
                "Anomaly or Sensor Error Inquiry",
                "Account Access / Login Assistance",
                "System Bug / Feedback"
            ],
            key=f"{key_prefix}_scat"
        )
        s_subject = st.text_input("Subject *", placeholder="e.g. Sampling depth advice for coffee laterite land", key=f"{key_prefix}_ssubj")
        s_message = st.text_area("Detailed Message / Question *", height=120, placeholder="Please describe your question...", key=f"{key_prefix}_smsg")
        submitted = st.form_submit_button(f"📨 Send Message to {target_email}", type="primary", use_container_width=True)

        if submitted:
            if not s_name.strip() or not s_email.strip() or not s_subject.strip() or not s_message.strip():
                st.error("Please fill in all required fields (Name, Email, Subject, and Message).")
            elif "@" not in s_email or "." not in s_email:
                st.error("Please enter a valid email address.")
            else:
                ticket_res = auth_mgr.submit_support_ticket(
                    sender_name=s_name,
                    sender_email=s_email,
                    subject=s_subject,
                    category=s_category,
                    message=s_message,
                    emailjs_config=emailjs_config
                )
                if ticket_res.get("error"):
                    st.warning(f"⚠️ Your ticket `#{ticket_res['ticket_id']}` was saved in the database, but email delivery to `{ticket_res['target_admin_email']}` failed.")
                    st.error(f"**Email Delivery Error:** {ticket_res['error']}")
                else:
                    st.success(f"✅ Thank you, {s_name}! Your message has been sent to `{ticket_res['target_admin_email']}`.")
                    st.info(f"""
                    - **Ticket Reference ID:** `#{ticket_res['ticket_id']}`
                    - **Delivered To:** `{ticket_res['target_admin_email']}`
                    - **Status:** {ticket_res['email_status']}
                    - We will reply to `{s_email}` promptly.
                    """)

    # Platform Overview, Developer Info & Legal Disclosures (displayed exclusively on the Support page)
    render_support_info_and_legal()


def sync_remember_cookie():
    """Write or clear the SameSite=Lax remember-me session and last-username cookies on the parent browser."""
    from urllib.parse import quote

    pending_set = st.session_state.pop("_pending_cookie_set", None)
    pending_clear = st.session_state.pop("_pending_cookie_clear", False)
    pending_last_user = st.session_state.pop("_pending_last_user", None)

    js_lines = []
    if pending_set:
        token_val, max_age = pending_set
        safe_tok = quote(str(token_val), safe="")
        js_lines.append(
            f'window.parent.document.cookie = "bhumedha_remember={safe_tok}; path=/; max-age={int(max_age)}; SameSite=Lax";'
        )
    elif pending_clear:
        js_lines.append(
            'window.parent.document.cookie = "bhumedha_remember=; path=/; max-age=0; SameSite=Lax";'
        )

    if pending_last_user is not None:
        safe_user = quote(str(pending_last_user).strip(), safe="")
        js_lines.append(
            f'window.parent.document.cookie = "bhumedha_last_user={safe_user}; path=/; max-age=2592000; SameSite=Lax";'
        )

    if js_lines:
        script_body = "\n    ".join(js_lines)
        components.html(
            f"""<script>
try {{
    {script_body}
}} catch (e) {{}}
</script>""",
            height=0,
            scrolling=False,
        )


def render_how_agrisage_helps(base_dir: str, on_get_started=None):
    """Render the visual Pre-Login showcase explaining how AgriSage helps farmers and agronomists."""
    import os

    hero_img = os.path.join(base_dir, "assets", "agrisage_hero_smart_farming.jpg")
    impact_img = os.path.join(base_dir, "assets", "agrisage_workflow_impact.jpg")

    # 1. Hero Section
    h_c1, h_c2 = st.columns([1.1, 1], gap="large")
    with h_c1:
        st.markdown("### 🌾 How BhooMedha (भूमेधा) Helps Smart Farming")
        st.markdown("""
<p style="font-size: 1.0rem; color: #2d3748; line-height: 1.65; margin-bottom: 14px;">
<b>Bhū (भू)</b> means Earth and <b>Medhā (मेधा)</b> means Intelligence — <i>Intelligence Rooted in Nature.</i>
Every season, farmers lose yield and income due to <b>blanket Urea overuse</b>, <b>mismatched crop selection</b>,
and <b>unverified soil test errors</b>. <b>BhooMedha</b> turns your soil report and local climate into a clear,
scientific, and eco-friendly action plan in seconds.
</p>
<div style="display:flex; flex-wrap:wrap; gap:8px; margin-bottom:16px;">
<span class="banner-pill">✅ Right Crop for Your Soil</span>
<span class="banner-pill">✅ Exact Dosage (kg/acre)</span>
<span class="banner-pill">✅ Transparent SHAP AI</span>
<span class="banner-pill">✅ Organic + Cost Savings</span>
</div>
""", unsafe_allow_html=True)

    with h_c2:
        if os.path.exists(hero_img):
            st.image(
                hero_img,
                caption="Farmers & agronomists turning N-P-K soil readings into precision crop decisions",
                use_container_width=True,
            )

    # 2. Key Impact Metrics Strip
    st.markdown("""
<div class="admin-kpi-grid" style="margin-top: 14px; margin-bottom: 20px;">
<div class="metric-card" style="border-left-color:#1b5e20;">
<div style="font-size:0.78rem; font-weight:700; color:#4a5568; text-transform:uppercase;">Crop ML Accuracy</div>
<div style="font-size:1.75rem; font-weight:800; color:#1b5e20; margin:4px 0;">98.86%</div>
<div style="font-size:0.8rem; color:#64748b;">22 Indian crops classified</div>
</div>
<div class="metric-card" style="border-left-color:#1565c0;">
<div style="font-size:0.78rem; font-weight:700; color:#4a5568; text-transform:uppercase;">Dosage Precision</div>
<div style="font-size:1.75rem; font-weight:800; color:#1565c0; margin:4px 0;">R² = 0.963</div>
<div style="font-size:0.8rem; color:#64748b;">10 fertilizer grades (kg/acre)</div>
</div>
<div class="metric-card" style="border-left-color:#2e7d32;">
<div style="font-size:0.78rem; font-weight:700; color:#4a5568; text-transform:uppercase;">Carbon Reduction</div>
<div style="font-size:1.75rem; font-weight:800; color:#2e7d32; margin:4px 0;">48% – 97%</div>
<div style="font-size:0.8rem; color:#64748b;">Lower CO₂e via organic IPNS</div>
</div>
<div class="metric-card" style="border-left-color:#ef6c00;">
<div style="font-size:0.78rem; font-weight:700; color:#4a5568; text-transform:uppercase;">Regional Coverage</div>
<div style="font-size:1.75rem; font-weight:800; color:#ef6c00; margin:4px 0;">182 Districts</div>
<div style="font-size:0.8rem; color:#64748b;">21 states &amp; 14 ICAR/SAU labs</div>
</div>
</div>
""", unsafe_allow_html=True)

    # 3. Traditional Guesswork vs BhooMedha Smart Precision
    st.markdown("---")
    st.markdown("### ⚖️ Traditional Guesswork vs. BhooMedha Smart AI")

    cmp_c1, cmp_c2 = st.columns([1.05, 1.1], gap="large")
    with cmp_c1:
        if os.path.exists(impact_img):
            st.image(
                impact_img,
                caption="Left: Blanket fertilizer overuse & stressed crops  |  Right: AI-balanced nutrition & healthy root growth",
                use_container_width=True,
            )
    with cmp_c2:
        st.markdown("""
<div class="metric-card" style="border-left-color:#c62828; background:#fff8f8; margin-bottom:10px;">
<b style="color:#b71c1c;">❌ Problem 1: Uniform Blanket Fertilization</b>
<p style="margin:4px 0 0 0; font-size:0.88rem; color:#374151;">Applying excess Urea wastes money, burns roots, and pollutes groundwater.<br/>
<b style="color:#1b5e20;">✅ BhooMedha Solution:</b> Predicts exact fertilizer grade, kg/acre dosage, and a 3-stage split schedule (Basal → Vegetative → Flowering).</p>
</div>
<div class="metric-card" style="border-left-color:#ef6c00; background:#fffbf2; margin-bottom:10px;">
<b style="color:#e65100;">❌ Problem 2: Faulty Sensor or Lab Card Typos</b>
<p style="margin:4px 0 0 0; font-size:0.88rem; color:#374151;">A single decimal typo (e.g., pH 1.5 or N 890) can ruin crop advice.<br/>
<b style="color:#1b5e20;">✅ BhooMedha Solution:</b> Dual-layer <b>Isolation Forest Anomaly Guard</b> automatically catches corrupted soil readings before inference.</p>
</div>
<div class="metric-card" style="border-left-color:#1565c0; background:#f4f9ff; margin-bottom:10px;">
<b style="color:#0d47a1;">❌ Problem 3: "Black-Box" Recommendations</b>
<p style="margin:4px 0 0 0; font-size:0.88rem; color:#374151;">Farmers hesitate to trust AI if it cannot explain why a crop was chosen.<br/>
<b style="color:#1b5e20;">✅ BhooMedha Solution:</b> <b>Explainable AI (SHAP)</b> shows clear charts and plain-English reasons for every crop and dosage decision.</p>
</div>
<div class="metric-card" style="border-left-color:#2e7d32; background:#f1f8e9; margin-bottom:0;">
<b style="color:#1b5e20;">❌ Problem 4: Declining Soil Carbon & High Emissions</b>
<p style="margin:4px 0 0 0; font-size:0.88rem; color:#374151;">Chemical-only farming depletes soil organic matter over time.<br/>
<b style="color:#1b5e20;">✅ BhooMedha Solution:</b> <b>Natural vs Chemical (IPNS)</b> blends Vermicompost, FYM, or Neem Cake—quantifying ₹/acre cost and kg CO₂e saved.</p>
</div>
""", unsafe_allow_html=True)

    # 4. End-to-End 4-Step Journey
    st.markdown("---")
    st.markdown("### 🔄 How It Works: From Soil Sample to Harvest Plan")
    st.markdown("""
<div class="admin-kpi-grid">
<div class="metric-card" style="border-left-color:#1b5e20;">
<div style="font-size:1.35rem; margin-bottom:4px;">⛏️ <b>Step 1</b></div>
<div style="font-weight:700; color:#1b5e20; margin-bottom:6px;">Sample Soil Properly</div>
<p style="margin:0; font-size:0.86rem; color:#374151; line-height:1.55;">Follow our 8-Step Zig-Zag SOP and District-wise depth advice, and locate your nearest certified ICAR/SAU Soil Testing Lab.</p>
</div>
<div class="metric-card" style="border-left-color:#1565c0;">
<div style="font-size:1.35rem; margin-bottom:4px;">📄 <b>Step 2</b></div>
<div style="font-weight:700; color:#1565c0; margin-bottom:6px;">Upload Lab Card or Enter Data</div>
<p style="margin:0; font-size:0.86rem; color:#374151; line-height:1.55;">Upload your PDF/TXT Soil Health Card for automatic N-P-K-pH extraction, or type values directly and screen with the Anomaly Guard.</p>
</div>
<div class="metric-card" style="border-left-color:#6a1b9a;">
<div style="font-size:1.35rem; margin-bottom:4px;">🧠 <b>Step 3</b></div>
<div style="font-weight:700; color:#6a1b9a; margin-bottom:6px;">Get AI Plan + SHAP Proof</div>
<p style="margin:0; font-size:0.86rem; color:#374151; line-height:1.55;">Receive Top-5 suitable crops, exact fertilizer formulation &amp; kg/acre dosage, plus transparent SHAP visual justifications.</p>
</div>
<div class="metric-card" style="border-left-color:#ef6c00;">
<div style="font-size:1.35rem; margin-bottom:4px;">🌿 <b>Step 4</b></div>
<div style="font-weight:700; color:#e65100; margin-bottom:6px;">Simulate, Blend &amp; Export</div>
<p style="margin:0; font-size:0.86rem; color:#374151; line-height:1.55;">Compare Natural vs Chemical IPNS blends, test climate changes in the What-If Simulator, and export your season log as PDF/CSV.</p>
</div>
</div>
""", unsafe_allow_html=True)

    # 5. Who Benefits Most?
    st.markdown("### 👥 Who Benefits Most from BhooMedha?")
    st.markdown("""
<div class="admin-kpi-grid">
<div class="metric-card" style="border-left-color:#2e7d32; background:#ffffff;">
<b style="color:#1b5e20;">👨‍🌾 Farmers &amp; Cultivators</b>
<p style="margin:6px 0 0 0; font-size:0.86rem; color:#4a5568; line-height:1.55;">Avoid costly fertilizer mistakes, boost yield confidence, and get clear split-dosing schedules in plain language.</p>
</div>
<div class="metric-card" style="border-left-color:#1565c0; background:#ffffff;">
<b style="color:#0d47a1;">🔬 Agronomists &amp; KVK Officers</b>
<p style="margin:6px 0 0 0; font-size:0.86rem; color:#4a5568; line-height:1.55;">Audit every ML decision with game-theoretic SHAP attribution plots and nutrient gap diagnostics (ΔN, ΔP, ΔK).</p>
</div>
<div class="metric-card" style="border-left-color:#00695c; background:#ffffff;">
<b style="color:#004d40;">🧪 Soil Testing Labs</b>
<p style="margin:6px 0 0 0; font-size:0.86rem; color:#4a5568; line-height:1.55;">Pair Soil Health Cards with instant PDF parsing, sensor outlier detection, and verified ICAR crop prescriptions.</p>
</div>
<div class="metric-card" style="border-left-color:#ef6c00; background:#ffffff;">
<b style="color:#e65100;">🌍 Sustainable Growers</b>
<p style="margin:6px 0 0 0; font-size:0.86rem; color:#4a5568; line-height:1.55;">Transition smoothly to organic Vermicompost, FYM, and Neem Cake while tracking exact carbon (CO₂e) savings.</p>
</div>
</div>
""", unsafe_allow_html=True)

    if on_get_started is not None:
        st.markdown("")
        c_mid1, c_mid2, c_mid3 = st.columns([1, 1.4, 1])
        with c_mid2:
            st.button(
                "🔐 Ready to Try? Go to Sign In / Register",
                type="primary",
                use_container_width=True,
                key="how_helps_cta_bottom",
                on_click=on_get_started,
            )


def render_user_profile(auth_mgr, user: Dict[str, Any], is_admin_profile: bool = False):
    """Render self-service Profile & Account Settings page for both Farmers/Users and System Admins."""
    is_admin_acct = is_admin_profile or (user.get("role") == "System Admin")
    if is_admin_acct:
        st.markdown("### 🛡️ Admin Profile & Account Settings")
    else:
        st.markdown("### 👤 My Profile & Account Settings")
    created_str = str(user.get("created_at", ""))[:10]
    st.markdown(
        f"Manage your personal details, location, and account security for **`@{user.get('username', '')}`**"
        + (f" &bull; Member since `{created_str}`" if created_str else "")
        + "."
    )

    flash_msg = st.session_state.pop("profile_flash_msg", None)
    if flash_msg:
        st.success(flash_msg)
        st.toast(flash_msg)

    prof_c1, prof_c2 = st.columns(2, gap="medium", border=True)

    with prof_c1:
        with st.container(border=False, key="user_profile_left_card"):
            st.markdown("#### ✏️ Administrator Details & Location" if is_admin_acct else "#### ✏️ Personal Details & Location")
            uid = user.get("id")
            role_options = [
                "Farmer / Cultivator",
                "Agronomist / Scientist",
                "Soil Testing Lab Analyst",
                "Extension Officer",
            ]
            current_role = user.get("role", role_options[0])
            if current_role not in role_options:
                role_options.insert(0, current_role)

            st.text_input("Username (cannot be changed)", value=user.get("username", ""), disabled=True, key=f"prof_user_{uid}")
            p_name = st.text_input("Full Name *", value=user.get("full_name", ""), placeholder="Enter your full name", key=f"prof_name_{uid}")
            p_email = st.text_input("Email Address *", value=user.get("email", ""), placeholder="Enter your email address", key=f"prof_email_{uid}")
            if is_admin_acct:
                st.text_input("Role (locked for Admin governance)", value="System Admin", disabled=True, key=f"prof_role_admin_{uid}")
                p_role = "System Admin"
            else:
                p_role = st.selectbox("Role", role_options, index=role_options.index(current_role), key=f"prof_role_{uid}")

            states_options = ["Not Specified"] + sorted(STATE_DISTRICT_REGION_MAP.keys())
            saved_state = user.get("state", "") or "Not Specified"
            if saved_state not in states_options:
                saved_state = "Not Specified"

            loc_c1, loc_c2 = st.columns(2, gap="small")
            with loc_c1:
                p_state = st.selectbox(
                    "State",
                    states_options,
                    index=states_options.index(saved_state),
                    key=f"prof_state_{uid}"
                )
            with loc_c2:
                if p_state != "Not Specified":
                    dist_options = ["Not Specified"] + sorted(STATE_DISTRICT_REGION_MAP.get(p_state, {}).keys())
                    saved_dist = user.get("district", "") or "Not Specified"
                    dist_idx = dist_options.index(saved_dist) if saved_dist in dist_options else 0
                    p_district = st.selectbox(
                        "District",
                        dist_options,
                        index=dist_idx,
                        key=f"prof_dist_{uid}_{p_state}"
                    )
                else:
                    p_district = "Not Specified"
                    st.selectbox("District", ["Select State first"], disabled=True, key=f"prof_dist_disabled_{uid}")

            region_options = ["Not Specified"] + list(REGIONAL_DEPTH_PROFILES.keys())
            auto_region = get_region_for_district(p_state, p_district) if (p_state != "Not Specified" and p_district != "Not Specified") else ""
            saved_region = user.get("region", "Not Specified")
            if auto_region and (p_state != saved_state or p_district != (user.get("district", "") or "Not Specified") or saved_region == "Not Specified"):
                default_region = auto_region
            else:
                default_region = saved_region
            if default_region not in region_options:
                region_options.insert(1, default_region)

            p_region = st.selectbox(
                "Agro-Ecological Region (auto-matched from District, editable)",
                region_options,
                index=region_options.index(default_region),
                key=f"prof_region_{uid}_{p_state}_{p_district}"
            )

            if st.button("💾 Save Profile Changes", type="primary", use_container_width=True, key=f"prof_save_{uid}"):
                ok, msg, updated_user = auth_mgr.update_user_profile(
                    user_id=int(user["id"]),
                    full_name=p_name,
                    email=p_email,
                    role=p_role,
                    region=p_region,
                    state="" if p_state == "Not Specified" else p_state,
                    district="" if p_district == "Not Specified" else p_district,
                )
                if ok and updated_user:
                    st.session_state.auth_user = updated_user
                    st.session_state["profile_flash_msg"] = f"✅ {msg}"
                    st.rerun()
                else:
                    st.error(f"❌ {msg}")

    with prof_c2:
        with st.container(border=False, key="user_profile_right_card"):
            st.markdown("#### 🔐 Change Password & Security")
            st.markdown(
                "<p style='font-size:0.88rem; color:#4a5568; margin-bottom:12px;'>"
                "Update your login password regularly to keep your soil history and account secure."
                "</p>",
                unsafe_allow_html=True,
            )
            with st.form("user_password_change_form", clear_on_submit=True, border=False):
                curr_pwd = st.text_input("Current Password *", type="password", placeholder="Enter your current password")
                new_pwd = st.text_input("New Password (min 4 characters) *", type="password", placeholder="Enter a new password")
                conf_pwd = st.text_input("Confirm New Password *", type="password", placeholder="Re-enter your new password")

                if st.form_submit_button("🔑 Update Password", type="primary", use_container_width=True):
                    if new_pwd != conf_pwd:
                        st.error("❌ New password and confirmation do not match.")
                    else:
                        ok, msg = auth_mgr.change_user_password(int(user["id"]), curr_pwd, new_pwd)
                        if ok:
                            st.success(f"✅ {msg}")
                        else:
                            st.error(f"❌ {msg}")
            if is_admin_acct:
                st.info(
                    "🛡️ **Admin Security Policy:** Persistent 7-day Remember-Me browser cookies are "
                    "disabled for System Admin accounts. Your role stays locked to `System Admin` to "
                    "prevent accidental lockout."
                )


def render_about_section(unlocked_hint: bool = False):
    st.markdown("### 📖 About Us & Developer Profile")
    p_c1, p_c2 = st.columns([1.25, 1])
    module_heading = "🧠 Core Intelligence Modules (Unlocked After Login):" if unlocked_hint else "🧠 Core Intelligence Modules:"
    with p_c1:
        st.markdown(f"""
#### 🌾 BhooMedha (भूमेधा) — Intelligence Rooted in Nature.
**BhooMedha** (*Bhū* = Earth/Soil, *Medhā* = Intelligence/Wisdom) is an AI-powered agricultural decision-support platform integrating **Machine Learning and Explainable AI (XAI)**
to eliminate fertilizer mismanagement, restore biological soil health, and optimize crop yields across India's diverse agro-ecological zones.

##### {module_heading}
1. **Soil Anomaly Detection:** Unsupervised Isolation Forest algorithm detecting anomalous salinity, pH corruption, or sensor transpositions.
2. **Supervised Crop Recommendation:** Multi-class Random Forest (98.86% accuracy across 22 crops) trained on soil & climatic parameters.
3. **Precision Fertilizer Engine:** Supervised classification (90.72% accuracy) & dosage regression ($R^2 = 0.963$) estimating exact kg/acre applications.
4. **Explainable AI with SHAP:** Transparent, game-theoretic TreeExplainer attributions showing why each nutrient influenced the recommendation.
5. **Natural vs. Chemical Allocation (IPNS):** Balances farmyard manure, vermicompost, and synthetic fertilizer to lower input costs and $CO_2e$ footprints.
6. **What-If Scenario Simulator:** Interactive climate and soil intervention perturbation simulator.
7. **History Logging & Export:** Persistent SQLite tracking of recommendations with one-click CSV report export.
""")
    with p_c2:
        st.markdown("""
<div class="metric-card" style="border-left: 5px solid #1b5e20;">
<h4 style="margin: 0; color: #1b5e20;">👨‍💻 Lead Developer & Author</h4>
<div style="margin-top: 12px; font-size: 0.9rem; line-height: 1.75; color: #212121;">
<p style="margin: 4px 0;"><b>Developer Name:</b> Sanjay Devaraj Hegde</p>
<p style="margin: 4px 0;"><b>GitHub:</b> <a href="https://github.com/slvp89" target="_blank">@slvp89</a></p>
<p style="margin: 4px 0;"><b>LinkedIn:</b> <a href="https://linkedin.com/in/sanjay-hegde-702128354" target="_blank">sanjay-hegde</a></p>
<p style="margin: 4px 0;"><b>Official Contact Email:</b> <a href="mailto:mid81759@gmail.com">mid81759@gmail.com</a></p>
<p style="margin: 4px 0;"><b>Domain:</b> Precision Agriculture, Explainable Machine Learning (XAI)</p>
</div>
</div>
""", unsafe_allow_html=True)


def generate_admin_analytics_pdf(
    stats: Dict[str, int],
    history_df: pd.DataFrame,
    users_df: pd.DataFrame,
    tickets_df: pd.DataFrame,
) -> bytes:
    """Generate a clean executive A4 PDF report summarizing platform analytics for System Admins."""
    import io
    from datetime import datetime
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.patches import FancyBboxPatch

    buf = io.BytesIO()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    total_recs = len(history_df)
    anomalies_count = (
        int(history_df["is_anomalous"].sum())
        if (not history_df.empty and "is_anomalous" in history_df.columns)
        else 0
    )
    anom_rate = (anomalies_count / total_recs * 100.0) if total_recs > 0 else 0.0
    avg_conf = (
        float(history_df["crop_confidence"].mean())
        if (not history_df.empty and "crop_confidence" in history_df.columns)
        else 0.0
    )

    top_crop_name = "N/A"
    top_crop_count = 0
    top_crop_share = 0.0
    crop_counts = pd.Series(dtype=int)
    if not history_df.empty and "recommended_crop" in history_df.columns:
        valid_crops = history_df["recommended_crop"].dropna()
        valid_crops = valid_crops[valid_crops.astype(str).str.strip() != ""]
        if not valid_crops.empty:
            crop_counts = valid_crops.value_counts()
            top_crop_name = str(crop_counts.index[0]).title()
            top_crop_count = int(crop_counts.iloc[0])
            top_crop_share = (top_crop_count / len(valid_crops)) * 100.0

    top_fert_name = "N/A"
    top_fert_count = 0
    avg_dosage = 0.0
    fert_counts = pd.Series(dtype=int)
    if not history_df.empty and "recommended_fertilizer" in history_df.columns:
        valid_ferts = history_df["recommended_fertilizer"].dropna()
        valid_ferts = valid_ferts[valid_ferts.astype(str).str.strip() != ""]
        if not valid_ferts.empty:
            fert_counts = valid_ferts.value_counts()
            top_fert_name = str(fert_counts.index[0])
            top_fert_count = int(fert_counts.iloc[0])
    if not history_df.empty and "fertilizer_dosage_kg" in history_df.columns:
        avg_dosage = float(history_df["fertilizer_dosage_kg"].mean())

    with PdfPages(buf) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69), dpi=150)  # A4 Portrait
        fig.patch.set_facecolor("white")

        # Full-page coordinate axis for header, KPIs, highlights, and footer
        bg = fig.add_axes([0, 0, 1, 1])
        bg.set_xlim(0, 1)
        bg.set_ylim(0, 1)
        bg.axis("off")

        # Top green header banner
        banner = FancyBboxPatch(
            (0.05, 0.905), 0.90, 0.068,
            boxstyle="round,pad=0.008,rounding_size=0.012",
            facecolor="#1b5e20", edgecolor="none"
        )
        bg.add_patch(banner)
        bg.text(
            0.075, 0.948, "BhooMedha — Admin Platform Analytics Report",
            fontsize=15, fontweight="bold", color="white", va="center"
        )
        bg.text(
            0.075, 0.922,
            f"Crop Demand, Fertilizer Usage, Anomaly & Governance Summary   |   Generated: {now_str}",
            fontsize=8.5, color="#c8e6c9", va="center"
        )

        # 4 KPI Cards
        kpis = [
            ("REGISTERED USERS", str(stats.get("total_users", 0)), "Active accounts", "#1b5e20"),
            ("TOTAL RECOMMENDATIONS", str(total_recs), f"Avg conf: {avg_conf:.1f}%", "#1565c0"),
            ("ANOMALIES FLAGGED", str(anomalies_count), f"{anom_rate:.1f}% of samples", "#c62828"),
            ("OPEN SUPPORT TICKETS", str(stats.get("open_tickets", 0)), f"of {stats.get('total_tickets', 0)} total", "#e65100"),
        ]
        card_w = 0.21
        gap = 0.02
        start_x = 0.05
        for i, (label, val, sub, color) in enumerate(kpis):
            cx = start_x + i * (card_w + gap)
            card = FancyBboxPatch(
                (cx, 0.815), card_w, 0.072,
                boxstyle="round,pad=0.004,rounding_size=0.008",
                facecolor="#f8fafc", edgecolor="#cbd5e1", linewidth=0.9
            )
            bg.add_patch(card)
            accent = FancyBboxPatch(
                (cx, 0.815), 0.006, 0.072,
                boxstyle="square,pad=0", facecolor=color, edgecolor="none"
            )
            bg.add_patch(accent)
            bg.text(cx + 0.015, 0.870, label, fontsize=6.8, fontweight="bold", color="#475569", va="center")
            bg.text(cx + 0.015, 0.844, val, fontsize=15, fontweight="bold", color=color, va="center")
            bg.text(cx + 0.015, 0.824, sub, fontsize=7.0, color="#64748b", va="center")

        # Key Executive Insights Box
        hl_box = FancyBboxPatch(
            (0.05, 0.728), 0.90, 0.070,
            boxstyle="round,pad=0.005,rounding_size=0.008",
            facecolor="#f1f8e9", edgecolor="#a5d6a7", linewidth=0.9
        )
        bg.add_patch(hl_box)
        bg.text(0.068, 0.783, "Executive Highlights", fontsize=9.5, fontweight="bold", color="#1b5e20", va="center")
        bg.text(
            0.068, 0.761,
            f"• Most Recommended Crop: {top_crop_name} ({top_crop_count} recommendations, {top_crop_share:.1f}% share)",
            fontsize=8.5, color="#1f2937", va="center"
        )
        bg.text(
            0.068, 0.741,
            f"• Most Prescribed Fertilizer: {top_fert_name} ({top_fert_count} times)   |   Average Dosage: {avg_dosage:.1f} kg/acre",
            fontsize=8.5, color="#1f2937", va="center"
        )

        # Chart 1: Top Recommended Crops (Left)
        ax1 = fig.add_axes([0.14, 0.43, 0.34, 0.25])
        ax1.set_title("Top Recommended Crops", fontsize=10, fontweight="bold", color="#1b5e20", pad=8)
        if not crop_counts.empty:
            top_c = crop_counts.head(8)
            labels_c = [str(c).title() for c in top_c.index[::-1]]
            vals_c = top_c.values[::-1]
            bars1 = ax1.barh(labels_c, vals_c, color="#2e7d32", edgecolor="#1b5e20", alpha=0.9)
            ax1.set_xlabel("Count", fontsize=8)
            ax1.tick_params(axis="both", labelsize=8)
            ax1.set_xlim(0, max(vals_c) * 1.25)
            ax1.grid(axis="x", linestyle="--", alpha=0.35)
            ax1.spines["top"].set_visible(False)
            ax1.spines["right"].set_visible(False)
            for bar, v in zip(bars1, vals_c):
                ax1.text(v + max(vals_c) * 0.03, bar.get_y() + bar.get_height() / 2, str(int(v)),
                         va="center", fontsize=7.8, fontweight="bold", color="#1b5e20")
        else:
            ax1.text(0.5, 0.5, "No crop data yet", ha="center", va="center", fontsize=9, color="#64748b")
            ax1.axis("off")

        # Chart 2: Most Prescribed Fertilizers (Right)
        ax2 = fig.add_axes([0.61, 0.43, 0.34, 0.25])
        ax2.set_title("Most Prescribed Fertilizers", fontsize=10, fontweight="bold", color="#1565c0", pad=8)
        if not fert_counts.empty:
            top_f = fert_counts.head(8)
            labels_f = [str(f) for f in top_f.index[::-1]]
            vals_f = top_f.values[::-1]
            bars2 = ax2.barh(labels_f, vals_f, color="#1976d2", edgecolor="#0d47a1", alpha=0.9)
            ax2.set_xlabel("Count", fontsize=8)
            ax2.tick_params(axis="both", labelsize=8)
            ax2.set_xlim(0, max(vals_f) * 1.25)
            ax2.grid(axis="x", linestyle="--", alpha=0.35)
            ax2.spines["top"].set_visible(False)
            ax2.spines["right"].set_visible(False)
            for bar, v in zip(bars2, vals_f):
                ax2.text(v + max(vals_f) * 0.03, bar.get_y() + bar.get_height() / 2, str(int(v)),
                         va="center", fontsize=7.8, fontweight="bold", color="#0d47a1")
        else:
            ax2.text(0.5, 0.5, "No fertilizer data yet", ha="center", va="center", fontsize=9, color="#64748b")
            ax2.axis("off")

        # Bottom Table: Crop-Wise Recommendation Breakdown
        bg.text(0.05, 0.365, "Crop-Wise Recommendation Breakdown (Top 8)", fontsize=10, fontweight="bold", color="#1e293b", va="center")
        ax_tbl = fig.add_axes([0.05, 0.08, 0.90, 0.27])
        ax_tbl.axis("off")

        if not crop_counts.empty:
            rows = []
            total_valid = int(crop_counts.sum())
            for crop_key, cnt in crop_counts.head(8).items():
                sub = history_df[history_df["recommended_crop"] == crop_key]
                share = (int(cnt) / total_valid) * 100.0
                c_conf = float(sub["crop_confidence"].mean()) if "crop_confidence" in sub.columns else 0.0
                c_fert = (
                    str(sub["recommended_fertilizer"].mode().iloc[0])
                    if ("recommended_fertilizer" in sub.columns and not sub["recommended_fertilizer"].dropna().empty)
                    else "-"
                )
                c_dose = float(sub["fertilizer_dosage_kg"].mean()) if "fertilizer_dosage_kg" in sub.columns else 0.0
                rows.append([str(crop_key).title(), str(int(cnt)), f"{share:.1f}%", f"{c_conf:.1f}%", c_fert, f"{c_dose:.1f} kg/ac"])

            col_labels = ["Crop", "Count", "Share", "Avg Confidence", "Top Fertilizer", "Avg Dosage"]
            tbl = ax_tbl.table(
                cellText=rows,
                colLabels=col_labels,
                loc="upper center",
                cellLoc="center",
                colWidths=[0.20, 0.11, 0.12, 0.17, 0.22, 0.18],
            )
            tbl.auto_set_font_size(False)
            tbl.set_fontsize(8.3)
            tbl.scale(1.0, 1.55)
            for (r, c), cell in tbl.get_celld().items():
                cell.set_edgecolor("#cbd5e1")
                if r == 0:
                    cell.set_facecolor("#1b5e20")
                    cell.set_text_props(color="white", fontweight="bold")
                else:
                    cell.set_facecolor("#f8fafc" if r % 2 == 1 else "white")
                    cell.set_text_props(color="#1e293b")
        else:
            ax_tbl.text(0.5, 0.6, "No recommendations have been recorded in the database yet.", ha="center", va="center", fontsize=9, color="#64748b")

        # Footer line
        bg.plot([0.05, 0.95], [0.052, 0.052], color="#cbd5e1", linewidth=0.9)
        bg.text(
            0.05, 0.035,
            "BhooMedha — Intelligence Rooted in Nature.  |  System Administrator Analytics Export",
            fontsize=7.5, color="#64748b", va="center"
        )
        bg.text(
            0.95, 0.035,
            f"Users: {len(users_df)}  |  Tickets: {len(tickets_df)}",
            fontsize=7.5, color="#64748b", va="center", ha="right"
        )

        pdf.savefig(fig)
        plt.close(fig)

    buf.seek(0)
    return buf.getvalue()


def render_admin_section(section: str, auth_mgr, db, models_dir: str, emailjs_config: Optional[Dict[str, str]] = None):
    """Render individual Admin Console sections controlled by the left Admin sidebar."""
    import json
    import os
    from datetime import datetime
    import matplotlib.pyplot as plt

    stats = auth_mgr.get_system_stats()
    history_df = db.get_all_records()
    total_recs = len(history_df)
    anomalies_count = int(history_df["is_anomalous"].sum()) if (not history_df.empty and "is_anomalous" in history_df.columns) else 0

    if section == "📊 Overview & Analytics":
        users_df = auth_mgr.get_all_users()
        all_tickets_df = auth_mgr.get_all_tickets(limit=500)

        hdr_c1, hdr_c2 = st.columns([2.1, 1])
        with hdr_c1:
            st.markdown("### 📊 Admin Overview & Platform Analytics")
            st.markdown("Real-time summary of accounts, AI inference volume, anomaly alerts, and support queue health.")
        with hdr_c2:
            st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
            pdf_bytes = generate_admin_analytics_pdf(stats, history_df, users_df, all_tickets_df)
            st.download_button(
                "📄 Download Analytics Report (PDF)",
                data=pdf_bytes,
                file_name=f"bhoomedha_admin_analytics_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True,
                key="admin_download_analytics_pdf",
            )

        st.markdown(f"""
<div class="admin-kpi-grid">
<div class="metric-card" style="border-left-color:#1b5e20;">
<div style="font-size:0.8rem; font-weight:700; color:#4a5568; text-transform:uppercase;">Registered Users</div>
<div style="font-size:1.9rem; font-weight:800; color:#1b5e20; margin:4px 0;">{stats['total_users']}</div>
<div style="font-size:0.8rem; color:#64748b;">Active platform accounts</div>
</div>
<div class="metric-card" style="border-left-color:#1565c0;">
<div style="font-size:0.8rem; font-weight:700; color:#4a5568; text-transform:uppercase;">Total Recommendations</div>
<div style="font-size:1.9rem; font-weight:800; color:#1565c0; margin:4px 0;">{total_recs}</div>
<div style="font-size:0.8rem; color:#64748b;">Recorded AI inferences</div>
</div>
<div class="metric-card" style="border-left-color:#d32f2f;">
<div style="font-size:0.8rem; font-weight:700; color:#4a5568; text-transform:uppercase;">Anomalies Flagged</div>
<div style="font-size:1.9rem; font-weight:800; color:#d32f2f; margin:4px 0;">{anomalies_count}</div>
<div style="font-size:0.8rem; color:#64748b;">Isolation Forest alerts</div>
</div>
<div class="metric-card" style="border-left-color:#ef6c00;">
<div style="font-size:0.8rem; font-weight:700; color:#4a5568; text-transform:uppercase;">Open Support Tickets</div>
<div style="font-size:1.9rem; font-weight:800; color:#ef6c00; margin:4px 0;">{stats['open_tickets']}</div>
<div style="font-size:0.8rem; color:#64748b;">Of {stats['total_tickets']} total tickets</div>
</div>
</div>
""", unsafe_allow_html=True)

        ov_c1, ov_c2 = st.columns([1.15, 1])
        with ov_c1:
            st.markdown("#### 🌾 Top Recommended Crops")
            if not history_df.empty and "recommended_crop" in history_df.columns:
                from matplotlib.ticker import MaxNLocator
                crop_counts = history_df["recommended_crop"].value_counts().head(8)
                vals_rev = crop_counts.values[::-1]
                max_val = max(int(crop_counts.max()), 1)
                fig_c, ax_c = plt.subplots(figsize=(5.5, 3.2))
                ax_c.barh(crop_counts.index[::-1].str.title(), vals_rev, color="#2e7d32", alpha=0.92)
                ax_c.set_xlabel("Recommendations Count")
                ax_c.set_xlim(0, max(max_val * 1.22, max_val + 1))
                ax_c.xaxis.set_major_locator(MaxNLocator(integer=True))
                ax_c.spines["top"].set_visible(False)
                ax_c.spines["right"].set_visible(False)
                ax_c.grid(axis="x", linestyle="--", alpha=0.35)
                ax_c.set_axisbelow(True)
                for idx, val in enumerate(vals_rev):
                    ax_c.text(val + max_val * 0.03, idx, str(int(val)), va="center", fontweight="bold", color="#1b5e20")
                fig_c.tight_layout()
                st.pyplot(fig_c)
                plt.close(fig_c)
            else:
                st.info("No recommendation activity recorded yet.")

        with ov_c2:
            st.markdown("#### 👥 Accounts by Role")
            users_df = auth_mgr.get_all_users()
            if not users_df.empty:
                role_counts = users_df["role"].value_counts().reset_index()
                role_counts.columns = ["Role", "Users"]
                st.dataframe(role_counts, use_container_width=True, hide_index=True)

            st.markdown("#### 🎫 Latest Support Tickets")
            tickets_df = auth_mgr.get_all_tickets(limit=5)
            if tickets_df.empty:
                st.info("No support tickets in queue.")
            else:
                st.dataframe(
                    tickets_df[["id", "timestamp", "sender_name", "subject", "resolution_status"]],
                    use_container_width=True,
                    hide_index=True
                )

    elif section == "👥 User Management":
        st.markdown("### 👥 User Account Management")
        st.markdown("Search registered accounts, provision new users or admins, update roles, reset passwords, or revoke non-admin accounts.")

        users_df = auth_mgr.get_all_users()
        if users_df.empty:
            st.info("No users found.")
        else:
            f_c1, f_c2 = st.columns([1.4, 1])
            with f_c1:
                search_u = st.text_input("Search by username, name, email, or region:", placeholder="Type to filter...", key="admin_user_search")
            with f_c2:
                role_opts = ["All Roles"] + sorted(users_df["role"].dropna().unique().tolist())
                role_filter = st.selectbox("Filter by Role:", role_opts, key="admin_role_filter")

            filtered_users = users_df.copy()
            if role_filter != "All Roles":
                filtered_users = filtered_users[filtered_users["role"] == role_filter]
            if search_u.strip():
                q = search_u.strip().lower()
                mask = filtered_users.apply(lambda r: q in str(r.to_dict()).lower(), axis=1)
                filtered_users = filtered_users[mask]

            st.dataframe(filtered_users, use_container_width=True, hide_index=True)

        st.markdown("---")
        ac1, ac2 = st.columns(2, gap="medium", border=True)
        with ac1:
            with st.container(border=False, key="admin_user_left_card"):
                st.markdown("#### ➕ Provision New Account")
                with st.form("admin_create_user_form", clear_on_submit=True, border=False):
                    nu_user = st.text_input("Username *")
                    nu_name = st.text_input("Full Name *")
                    nu_email = st.text_input("Email *")
                    nu_role = st.selectbox("Role", ["Farmer / Cultivator", "Agronomist / Scientist", "Soil Testing Lab Analyst", "Extension Officer", "System Admin"])
                    nu_region = st.selectbox("Region", ["National"] + list(REGIONAL_DEPTH_PROFILES.keys()))
                    nu_pass = st.text_input("Initial Password (min 4 chars) *", type="password")
                    if st.form_submit_button("✨ Create Account", type="primary", use_container_width=True):
                        ok, msg = auth_mgr.register_user(nu_user, nu_name, nu_email, nu_pass, nu_role, nu_region)
                        if ok:
                            st.success(f"✅ {msg}")
                            st.rerun()
                        else:
                            st.error(f"❌ {msg}")

        with ac2:
            with st.container(border=False, key="admin_user_right_card"):
                st.markdown("#### 🔧 Manage Existing Account")
                if not users_df.empty:
                    all_user_map = {
                        f"#{row['id']} — {row['username']} ({row['role']})": int(row["id"])
                        for _, row in users_df.iterrows()
                    }
                    sel_user_label = st.selectbox("Select Account:", list(all_user_map.keys()), key="admin_manage_user_sel")
                    sel_uid = all_user_map[sel_user_label]

                    st.markdown("<hr style='margin:8px 0 12px 0; border:none; border-top:1px solid #e2e8f0;'>", unsafe_allow_html=True)
                    with st.form("admin_role_form", border=False):
                        new_role_val = st.selectbox(
                            "Update Role:",
                            ["Farmer / Cultivator", "Agronomist / Scientist", "Soil Testing Lab Analyst", "Extension Officer", "System Admin"]
                        )
                        if st.form_submit_button("🔄 Update Role", use_container_width=True):
                            ok, msg = auth_mgr.update_user_role(sel_uid, new_role_val)
                            if ok:
                                st.success(f"✅ {msg}")
                                st.rerun()
                            else:
                                st.error(f"❌ {msg}")

                    st.markdown("<hr style='margin:8px 0 12px 0; border:none; border-top:1px solid #e2e8f0;'>", unsafe_allow_html=True)
                    with st.form("admin_reset_pwd_form", clear_on_submit=True, border=False):
                        new_pwd = st.text_input("New Password (min 4 chars):", type="password")
                        if st.form_submit_button("🔑 Reset User Password", use_container_width=True):
                            ok, msg = auth_mgr.reset_user_password(sel_uid, new_pwd)
                            if ok:
                                st.success(f"✅ {msg}")
                            else:
                                st.error(f"❌ {msg}")

                    removable = users_df[users_df["role"] != "System Admin"]
                    if not removable.empty:
                        st.markdown("<hr style='margin:8px 0 12px 0; border:none; border-top:1px solid #e2e8f0;'>", unsafe_allow_html=True)
                        rem_map = {
                            f"#{row['id']} — {row['username']} ({row['full_name']})": int(row["id"])
                            for _, row in removable.iterrows()
                        }
                        rem_label = st.selectbox("Select Non-Admin Account to Remove:", list(rem_map.keys()), key="admin_del_user_sel")
                        if st.button("🗑️ Remove Selected Account", type="secondary", use_container_width=True):
                            ok, msg = auth_mgr.delete_user(rem_map[rem_label])
                            if ok:
                                st.success(f"✅ {msg}")
                                st.rerun()
                            else:
                                st.error(f"❌ {msg}")

    elif section == "🎫 Support Tickets":
        st.markdown("### 🎫 Support Ticket Queue & Resolution")
        st.markdown("Review incoming user/farmer inquiries, inspect full messages, and track ticket resolution status.")

        tickets_df = auth_mgr.get_all_tickets(limit=200)
        if tickets_df.empty:
            st.info("No support tickets have been submitted yet.")
        else:
            status_filter = st.radio("Filter by Status:", ["All", "Open", "In Progress", "Resolved"], horizontal=True, key="admin_ticket_status_filter")
            view_df = tickets_df if status_filter == "All" else tickets_df[tickets_df["resolution_status"] == status_filter]

            st.dataframe(view_df, use_container_width=True, hide_index=True)

            if not view_df.empty:
                st.markdown("---")
                st.markdown("#### 🔍 Inspect & Update Ticket")
                ticket_opts = {
                    f"#{row['id']} [{row['resolution_status']}] {row['subject']} — {row['sender_name']}": row
                    for _, row in view_df.iterrows()
                }
                chosen_label = st.selectbox("Select Ticket:", list(ticket_opts.keys()), key="admin_ticket_sel")
                t_row = ticket_opts[chosen_label]

                st.markdown(f"""
<div class="metric-card" style="border-left-color:#1565c0;">
<div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px;">
<b>Ticket #{t_row['id']} — {html.escape(str(t_row['subject']))}</b>
<span style="background:#e3f2fd; color:#0d47a1; padding:2px 10px; border-radius:999px; font-size:0.8rem; font-weight:600;">{html.escape(str(t_row['resolution_status']))}</span>
</div>
<p style="margin:6px 0 4px 0; font-size:0.86rem; color:#4a5568;">
<b>From:</b> {html.escape(str(t_row['sender_name']))} (&lt;{html.escape(str(t_row['sender_email']))}&gt;) &bull; <b>Category:</b> {html.escape(str(t_row['category']))} &bull; <b>Submitted:</b> {html.escape(str(t_row['timestamp']))}
</p>
<p style="margin:8px 0 0 0; color:#1f2937; white-space:pre-wrap;">{html.escape(str(t_row['message']))}</p>
</div>
""", unsafe_allow_html=True)

                tc1, tc2 = st.columns([1, 1])
                with tc1:
                    new_stat = st.selectbox("Set Resolution Status:", ["Open", "In Progress", "Resolved"], key="admin_ticket_status")
                with tc2:
                    st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                    if st.button("✅ Save Ticket Status", type="primary", use_container_width=True):
                        if auth_mgr.update_ticket_status(int(t_row["id"]), new_stat):
                            st.success(f"✅ Ticket #{t_row['id']} marked as {new_stat}.")
                            st.rerun()

    elif section == "📜 Recommendation Audit":
        st.markdown("### 📜 System-Wide Recommendation & Anomaly Audit")
        st.markdown("Inspect all logged crop/fertilizer predictions, isolate anomalous sensor submissions, and export audit reports.")

        if history_df.empty:
            st.info("No recommendations have been logged yet.")
        else:
            af1, af2 = st.columns([1.2, 1])
            with af1:
                crop_list = ["All Crops"] + sorted(history_df["recommended_crop"].dropna().unique().tolist())
                crop_filter = st.selectbox("Filter by Recommended Crop:", crop_list, key="admin_audit_crop")
            with af2:
                only_anom = st.checkbox("Show Anomalous / Flagged Soil Samples Only", value=False, key="admin_audit_anom")

            audit_df = history_df.copy()
            if crop_filter != "All Crops":
                audit_df = audit_df[audit_df["recommended_crop"] == crop_filter]
            if only_anom and "is_anomalous" in audit_df.columns:
                audit_df = audit_df[audit_df["is_anomalous"] == 1]

            st.caption(f"Showing **{len(audit_df)}** of **{len(history_df)}** logged records.")
            st.dataframe(audit_df, use_container_width=True, hide_index=True)

            exp_c1, exp_c2 = st.columns(2)
            with exp_c1:
                st.download_button(
                    "📥 Export Filtered Audit Log (CSV)",
                    data=audit_df.to_csv(index=False).encode("utf-8"),
                    file_name="bhoomedha_admin_audit_records.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            with exp_c2:
                if st.button("🗑️ Purge All Recommendation Logs", use_container_width=True, key="admin_purge_logs"):
                    db.clear_records()
                    st.success("All recommendation logs purged.")
                    st.rerun()

    elif section == "🧪 Soil Lab Directory":
        st.markdown("### 🧪 Certified Soil Testing Laboratory (STL) Directory")
        st.markdown("Administrative inventory of certified ICAR, SAU, and KVK laboratories configured in the platform.")

        labs_df = pd.DataFrame([
            {
                "Lab ID": lab["id"],
                "Laboratory Name": lab["name"],
                "State": lab["state"],
                "District": lab["district"],
                "Pincode": lab["pincode"],
                "Category": lab["type"],
                "Phone": lab["phone"],
                "Email": lab["email"]
            }
            for lab in SOIL_TEST_LABS
        ])
        lc1, lc2 = st.columns([1, 1.5])
        with lc1:
            st_opts = ["All States"] + sorted(labs_df["State"].unique().tolist())
            sel_st = st.selectbox("Filter by State:", st_opts, key="admin_lab_state")
        with lc2:
            q_lab = st.text_input("Search Lab ID, Name, District, or Email:", placeholder="Type to filter...", key="admin_lab_q")

        f_labs = labs_df if sel_st == "All States" else labs_df[labs_df["State"] == sel_st]
        if q_lab.strip():
            ql = q_lab.strip().lower()
            f_labs = f_labs[f_labs.apply(lambda r: ql in str(r.to_dict()).lower(), axis=1)]

        st.caption(f"Total Configured Labs: **{len(labs_df)}** | Matching Filter: **{len(f_labs)}**")
        st.dataframe(f_labs, use_container_width=True, hide_index=True)

    elif section == "⚙️ System & Model Health":
        st.markdown("### ⚙️ System Settings, Email Relay & ML Model Health")
        st.markdown("Manage administrative notification routing and verify deployed model accuracy and database storage.")

        sc1, sc2 = st.columns([1, 1.25])
        with sc1:
            st.markdown("#### ✉️ Support Notification Settings")
            current_admin_email = auth_mgr.get_admin_support_email()
            with st.form("admin_email_settings_form"):
                new_email = st.text_input("Support Notification Recipient Email:", value=current_admin_email)
                if st.form_submit_button("💾 Save Support Email", type="primary", use_container_width=True):
                    if "@" in new_email and "." in new_email:
                        auth_mgr.set_admin_support_email(new_email)
                        st.success(f"✅ Support recipient updated to `{new_email}`.")
                        st.rerun()
                    else:
                        st.error("Please enter a valid email address.")

            emailjs_ready = bool(
                emailjs_config
                and emailjs_config.get("service_id")
                and emailjs_config.get("template_id")
                and emailjs_config.get("public_key")
            )
            st.info(f"**EmailJS Relay Status:** {'✅ Configured & Active' if emailjs_ready else '⚠️ Local SQLite Logging Only (EmailJS keys not set)'}")

            st.markdown("#### 🗄️ Database Storage")
            auth_db_kb = round(os.path.getsize(auth_mgr.db_path) / 1024, 1) if os.path.exists(auth_mgr.db_path) else 0.0
            hist_db_kb = round(os.path.getsize(db.db_path) / 1024, 1) if os.path.exists(db.db_path) else 0.0
            st.dataframe(
                pd.DataFrame([
                    {"Database": "users_and_support.db", "Size (KB)": auth_db_kb, "Status": "Online"},
                    {"Database": "recommendations_history.db", "Size (KB)": hist_db_kb, "Status": "Online"},
                ]),
                use_container_width=True,
                hide_index=True
            )

        with sc2:
            st.markdown("#### 🧠 Deployed ML Models Performance")
            metrics_path = os.path.join(models_dir, "model_metrics.json")
            if os.path.exists(metrics_path):
                with open(metrics_path, "r", encoding="utf-8") as mf:
                    metrics = json.load(mf)
                perf_rows = [
                    {"Model": "Soil Anomaly Detector (Isolation Forest)", "Performance": f"{metrics['isolation_forest']['n_estimators']} trees | {metrics['isolation_forest']['contamination']*100:.0f}% contamination", "Coverage": f"{metrics['isolation_forest']['training_samples']} samples"},
                    {"Model": "Crop Classifier (Random Forest)", "Performance": f"{metrics['crop_classifier']['accuracy']*100:.2f}% Test Accuracy", "Coverage": f"{metrics['crop_classifier']['num_classes']} crop classes"},
                    {"Model": "Fertilizer Classifier (Random Forest)", "Performance": f"{metrics['fertilizer_classifier']['accuracy']*100:.2f}% Test Accuracy", "Coverage": f"{metrics['fertilizer_classifier']['num_classes']} formulations"},
                    {"Model": "Fertilizer Dosage Regressor (Random Forest)", "Performance": f"R² = {metrics['fertilizer_regressor']['r2_score']:.3f} | MAE = {metrics['fertilizer_regressor']['mae']:.2f} kg/acre", "Coverage": f"{metrics['fertilizer_regressor']['test_size']} test samples"},
                ]
                st.dataframe(pd.DataFrame(perf_rows), use_container_width=True, hide_index=True)
            else:
                st.warning("Model metrics file not found.")


def render_support_info_and_legal():
    """Render the 3-column platform/developer card and Terms/Privacy/Disclaimer expander (Support page only)."""
    st.markdown("""
<style>
.agrisage-footer-top {
    margin-top: 32px;
    margin-bottom: 12px;
    padding: 26px 28px 22px 28px;
    background: linear-gradient(180deg, #f7faf7 0%, #eef5ee 100%);
    border: 1px solid #d7e6d8;
    border-top: 3px solid #1b5e20;
    border-radius: 12px;
    color: #2d3748;
    font-size: 0.88rem;
}
.agrisage-footer-grid {
    display: grid;
    grid-template-columns: 1.5fr 1fr 1.1fr;
    gap: 24px;
}
@media (max-width: 900px) {
    .agrisage-footer-grid {
        grid-template-columns: 1fr;
    }
}
.agrisage-footer-title {
    font-size: 1.02rem;
    font-weight: 700;
    color: #1b5e20;
    margin: 0 0 8px 0;
}
.agrisage-footer-sub {
    font-size: 0.84rem;
    color: #4a5568;
    line-height: 1.55;
    margin: 0 0 10px 0;
}
.agrisage-footer-list {
    list-style: none;
    padding: 0;
    margin: 0;
    font-size: 0.84rem;
    line-height: 1.75;
    color: #374151;
}
.agrisage-footer-list a {
    color: #1b5e20;
    text-decoration: none;
    font-weight: 500;
}
.agrisage-footer-list a:hover {
    text-decoration: underline;
}
.agrisage-sdg-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 8px;
}
.agrisage-sdg-badge {
    display: inline-block;
    background-color: #e2f2e4;
    color: #1b5e20;
    border: 1px solid #b7dfb9;
    padding: 2px 9px;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 600;
}
</style>
<div class="agrisage-footer-top">
<div class="agrisage-footer-grid">
<div>
<div class="agrisage-footer-title">🌾 BhooMedha (भूमेधा) — Intelligence Rooted in Nature.</div>
<p class="agrisage-footer-sub">
AI-Powered Crop &amp; Fertilizer Recommendation System powered by Random Forest, Isolation Forest, and SHAP Explainable AI (XAI) for sustainable, data-driven farming.
</p>
<div class="agrisage-sdg-row">
<span class="agrisage-sdg-badge">SDG 2 • Zero Hunger</span>
<span class="agrisage-sdg-badge">SDG 12 • Responsible Production</span>
<span class="agrisage-sdg-badge">SDG 15 • Life on Land</span>
</div>
</div>
<div>
<div class="agrisage-footer-title">Platform Modules</div>
<ul class="agrisage-footer-list">
<li>🌱 Recommendation Studio &amp; Anomaly Guard</li>
<li>🔍 Explainable AI (SHAP TreeExplainer)</li>
<li>⚖️ IPNS Organic vs Chemical Allocation</li>
<li>🧪 Interactive What-If Scenario Simulator</li>
<li>📍 Certified Soil Testing Lab (STL) Locator</li>
</ul>
</div>
<div>
<div class="agrisage-footer-title">Developer &amp; Support</div>
<ul class="agrisage-footer-list">
<li>👨‍💻 <b>Sanjay Devaraj Hegde</b></li>
<li>✉️ <a href="mailto:mid81759@gmail.com">mid81759@gmail.com</a></li>
<li>💻 GitHub: <a href="https://github.com/slvp89" target="_blank">github.com/slvp89</a></li>
<li>🔗 LinkedIn: <a href="https://linkedin.com/in/sanjay-hegde-702128354" target="_blank">sanjay-hegde</a></li>
</ul>
</div>
</div>
</div>
""", unsafe_allow_html=True)

    with st.expander("📜 Terms of Use, Privacy Policy & Agronomic Disclaimer", expanded=False):
        leg_c1, leg_c2, leg_c3 = st.columns(3)
        with leg_c1:
            st.markdown("""
**⚖️ Terms of Use**
- BhooMedha (भूमेधा) is provided for educational, research, and agricultural decision-support use.
- Users agree not to misuse automated endpoints or upload malformed files intended to disrupt service availability.
- All software architecture, branding, and documentation are © 2026 BhooMedha.
""")
        with leg_c2:
            st.markdown("""
**🔒 Privacy & Data Protection**
- Account passwords are protected using salted **SHA-256** cryptographic hashing.
- Uploaded soil test cards and recommendation logs are stored exclusively in the application's database for your session audit trail and CSV exports.
- We do not sell or distribute farmer or field telemetry data to third parties.
""")
        with leg_c3:
            st.markdown("""
**🌱 Agronomic Disclaimer**
- Predictions and fertilizer dosages are decision-support recommendations generated by ML models and agronomic benchmarks.
- Always validate extreme soil anomaly alerts, salinity readings, or micronutrient deficiencies with a certified **ICAR / SAU Soil Testing Laboratory (STL)** before large-scale field application.
""")


def render_app_footer(key_prefix: str = "app"):
    """Mount a persistent, zero-flicker dark-green copyright bar directly on document.body
    outside Streamlit's React root so tab switches and reruns never unmount, lag, or flicker it.
    """
    components.html("""
<script>
(function() {
    try {
        const doc = window.parent.document;
        const styleId = "agrisage-global-footer-style";
        const footerId = "agrisage-global-footer";

        if (!doc.getElementById(styleId)) {
            const style = doc.createElement("style");
            style.id = styleId;
            style.textContent = `
                #agrisage-global-footer {
                    position: fixed;
                    left: 0;
                    right: 0;
                    bottom: 0;
                    width: 100%;
                    z-index: 9999999;
                    padding: 10px 26px;
                    background-color: #1b5e20;
                    color: #f1f8e9;
                    border-top: 2px solid #144a18;
                    box-shadow: 0 -2px 10px rgba(0, 0, 0, 0.14);
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    flex-wrap: wrap;
                    gap: 10px;
                    font-family: "Source Sans", "Source Sans Pro", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                    font-size: 0.82rem;
                    line-height: 1.4;
                    box-sizing: border-box;
                    transform: translateZ(0);
                    will-change: transform;
                }
                #agrisage-global-footer .agrisage-status-pill {
                    display: inline-flex;
                    align-items: center;
                    gap: 6px;
                    background: rgba(255, 255, 255, 0.14);
                    border: 1px solid rgba(255, 255, 255, 0.28);
                    color: #ffffff;
                    padding: 2px 10px;
                    border-radius: 999px;
                    font-weight: 600;
                    font-size: 0.74rem;
                }
                #agrisage-global-footer .agrisage-dot {
                    width: 7px;
                    height: 7px;
                    border-radius: 50%;
                    background-color: #69f0ae;
                    display: inline-block;
                }
            `;
            doc.head.appendChild(style);
        }

        let bar = doc.getElementById(footerId);
        if (!bar) {
            bar = doc.createElement("div");
            bar.id = footerId;
            doc.body.appendChild(bar);
        }
        bar.innerHTML = `
            <div>
                <b>&copy; 2026 BhooMedha (भूमेधा).</b> All rights reserved.
            </div>
            <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap;">
                <span class="agrisage-status-pill"><span class="agrisage-dot"></span>System Online</span>
                <span>Intelligence Rooted in Nature.</span>
            </div>
        `;
    } catch (e) {}
})();
</script>
""", height=0, scrolling=False)

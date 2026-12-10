"""Render database rows without asking a model to generate map features."""
import html
import folium

def build_map(result: dict) -> folium.Map:
    origin, rows = result['origin'], result['rows']
    m = folium.Map(location=origin, zoom_start=9, tiles='OpenStreetMap', control_scale=True)
    folium.Marker(origin, tooltip='Search origin',
                  icon=folium.Icon(color='black', icon='info-sign')).add_to(m)
    if result['radius_km'] is not None:
        folium.Circle(origin, radius=result['radius_km'] * 1000,
                      color='#168078', weight=2, fill=True, fill_opacity=0.06,
                      tooltip='Search radius; membership calculated by PostGIS').add_to(m)
    colors={'large_airport':'#a65328','medium_airport':'#285d91','small_airport':'#168078'}
    for r in rows:
        label=html.escape(f"{r['ident']} - {r['name']}")
        popup=f"<b>{label}</b><br>{r['distance_km']:.2f} km from origin"
        folium.CircleMarker([r['latitude'],r['longitude']], radius=6,
                            color=colors.get(r['airport_type'],'#168078'),
                            weight=1, fill=True, fill_opacity=0.85,
                            tooltip=label, popup=popup).add_to(m)
    if rows:
        m.fit_bounds([origin]+[[r['latitude'],r['longitude']] for r in rows],padding=(25,25))
    return m

import json
import logging
import os
import time
from pathlib import Path
import pandas as pd
import psycopg
import streamlit as st
from dotenv import load_dotenv
from streamlit_folium import st_folium
from agent import run_agent
from mapping import build_map
from spatial_tools import query

ROOT=Path(__file__).resolve().parent
load_dotenv(ROOT/'.env')
st.set_page_config(page_title='GeoAI Airport Explorer',page_icon='🌐',layout='wide')
st.markdown('''<style>
.stApp {background:#fafbf9} .block-container {padding-top:2.4rem;max-width:1500px}
h1,h2,h3 {color:#153e41} div[data-testid="stMetric"] {background:white;padding:14px 18px;border:1px solid #dfe8e2;border-radius:8px}
</style>''',unsafe_allow_html=True)

@st.cache_data(ttl=30)
def database_status():
    with psycopg.connect(os.environ['READ_DSN'],connect_timeout=3) as conn:
        return conn.execute('SELECT count(*) FROM airports').fetchone()[0]

with st.sidebar:
    st.markdown('### GeoAI Explorer')
    st.caption('LOCAL MODEL · SPATIAL DATABASE')
    st.divider()
    try: st.success(f'PostGIS connected · {database_status():,} airports')
    except Exception: st.error('Database unavailable. Run Start.ps1.'); st.stop()
    st.write('**Model**')
    st.code(os.getenv('OLLAMA_MODEL','llama3.2:3b'),language=None)
    mode=st.radio('Search method',['Natural language','Direct spatial search'],key='search_mode')
    st.divider()
    st.caption('Dataset: OurAirports, US small, medium and large airports. Distances are surface geodesics from the selected origin.')
    st.caption('City lookups: Sacramento, San Francisco, Los Angeles. Explicit latitude,longitude is also supported.')
    st.caption('Educational exploration. Verify current airport status separately.')
    st.link_button('OurAirports data','https://ourairports.com/data/')

st.caption('GEOSPATIAL AI / LOCAL EXPLORATION')
st.title('Find airports. Check the geography.')
st.write('Ask a question, inspect the interpreted search, and explore the airports returned by PostGIS.')
trigger=False
question=None
if mode=='Natural language':
    samples=['Within 50 km of Sacramento','5 nearest to San Francisco','Within 10 miles of Los Angeles']
    questions=['Find airports within 50 km of Sacramento.','Find the five nearest airports to San Francisco.','Find airports within 10 miles of Los Angeles.']
    columns=st.columns(3)
    for col,label,text in zip(columns,samples,questions):
        if col.button(label,use_container_width=True):
            st.session_state['question']=text
            question=text
            trigger=True
    with st.form('search'):
        value=st.text_input('Your airport question',key='question',max_chars=500,placeholder='Find airports within 50 km of Sacramento')
        submitted=st.form_submit_button('Search airports',type='primary')
        if submitted:
            question=value
            trigger=True
else:
    with st.form('direct'):
        a,b,c=st.columns(3)
        location=a.text_input('City or latitude,longitude','Sacramento',key='direct_location')
        operation=b.selectbox('Operation',['Within a radius','Nearest airports'],key='direct_operation')
        limit=c.number_input('Maximum airports',1,100,100,key='direct_limit')
        radius=st.number_input('Radius in kilometers',0.1,500.0,50.0,key='direct_radius')
        direct_submit=st.form_submit_button('Run spatial search',type='primary')
    if direct_submit:
        start=time.perf_counter()
        try:
            result=query(location,int(limit),radius if operation=='Within a radius' else None)
            result['interpretation']={'tool':'direct spatial query','arguments':{'location':location,'limit':int(limit),'radius_km':result['radius_km']},'model':'Not used in direct mode'}
            st.session_state.result=result
            st.session_state.elapsed=time.perf_counter()-start
            st.session_state.last_question=f'{operation}: {location}'
        except ValueError as exc:st.session_state.result={'error':str(exc)}
        except Exception:logging.exception('Direct search failed');st.session_state.result={'error':'Search unavailable. Check the local database.'}

if trigger:
    start=time.perf_counter()
    try:
        with st.spinner('Interpreting the request and querying PostGIS…'):
            st.session_state.result=run_agent(question)
    except Exception:
        logging.exception('Airport search failed')
        st.session_state.result={'error':'Search unavailable. Check Ollama and the local database, then try again.'}
    st.session_state.elapsed=time.perf_counter()-start
    st.session_state.last_question=question

result=st.session_state.get('result')
if not result:
    st.info('Choose an example above or enter your own radius or nearest-airport question.')
elif 'error' in result:
    st.warning(result['error'])
else:
    rows,origin=result['rows'],result['origin']
    st.divider()
    st.subheader(st.session_state.get('last_question','Search results'))
    a,b,c,d=st.columns(4)
    a.metric('Airports returned',len(rows))
    b.metric('Search radius',f"{result['radius_km']:.3f} km" if result['radius_km'] is not None else 'Nearest search')
    c.metric('Result limit',result['limit'])
    d.metric('Elapsed time',f"{st.session_state.get('elapsed',0):.2f} s")
    st.caption(f'Origin: {origin[0]:.6f}, {origin[1]:.6f} (latitude, longitude). Distances and membership are calculated by PostGIS.')
    if result['radius_km'] is not None and len(rows)==result['limit']:
        st.info('The result limit was reached. Additional matching airports may exist.')
    map_col,table_col=st.columns([1.35,1])
    with map_col:
        st.markdown('#### Airport map')
        st_folium(build_map(result),height=520,use_container_width=True,returned_objects=[])
        st.caption('Teal: small airports. Blue: medium airports. Orange: large airports. Black pin: origin.')
    with table_col:
        st.markdown('#### Database results')
        if rows:
            df=pd.DataFrame(rows)
            display=df[['ident','name','airport_type','distance_km']].rename(columns={'ident':'ID','name':'Airport','airport_type':'Type','distance_km':'Distance (km)'})
            st.dataframe(display,hide_index=True,width='stretch',height=455,column_config={'Distance (km)':st.column_config.NumberColumn(format='%.3f')})
            st.download_button('Download results as CSV',df.to_csv(index=False).encode('utf8'),'airport_results.csv','text/csv')
        else:st.info('No airports in this dataset match the search.')
    with st.expander('Inspect the interpreted query and model arguments'):
        st.json(result['interpretation'])
    st.caption('Source: OurAirports. A radius circle is a visual guide; the database determines which airports qualify.')

import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path
import os,json,time
from spec import propose,REFERENCE,reduce_doc
from generator import generate
from validator import validate
st.set_page_config(page_title='Connector Studio',layout='wide')
root=Path(__file__).parent
components.html((root/'index.html').read_text(),height=1020,scrolling=True)
if os.getenv('LOCAL_MODE')=='1':
    with st.expander('Local lab · Generate from official Calendly OpenAPI'):
        st.write('Use public vendor documentation only. A reduced excerpt goes to Gemini when you run the comparison.')
        file=st.file_uploader('OpenAPI 3',type=['yaml','json','yml'])
        models=st.multiselect('Models',['gemini-3.8-flash','gemini-3.6-flash'],default=['gemini-3.8-flash'])
        if file and st.button('Run extraction'):
            import yaml
            if file.size>8000000:st.stop()
            for model in models:
                try:
                    doc=yaml.safe_load(file.getvalue())
                    t=time.monotonic()
                    plan=propose(doc,model)
                    n=sum(a==b for a,b in zip(plan['endpoints'],REFERENCE['endpoints']))
                    st.write(model,round(time.monotonic()-t,2),'seconds',n,'/ 3 exact operations')
                    st.json(plan)
                    code=generate(plan,doc)
                    st.download_button('Download validated Python',code,'connector.py',key=model)
                except Exception as error:
                    st.error(model+' blocked. Check credentials, document and reference mapping. '+type(error).__name__)
    with st.expander('Local only · Live read-only sync'):
        token=st.text_input('Personal access token',type='password')
        if token and st.button('Read Calendly'):
            try:
                from connector import run
                from collections import Counter
                st.json(dict(Counter(r['result'] for r in run(token))))
            except Exception:st.error('Incomplete sync. Check permissions or network. Seat review withheld.')

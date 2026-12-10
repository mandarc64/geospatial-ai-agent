from pathlib import Path
from streamlit.testing.v1 import AppTest
root=Path(__file__).resolve().parents[1]
a=AppTest.from_file(str(root/'app.py'),default_timeout=15).run()
assert not a.exception
print('initial radios',a.radio[0].value,flush=True)
a.radio[0].set_value('Direct spatial search').run()
assert not a.exception
print('direct mode',a.radio[0].value, 'inputs',[(x.label,x.value) for x in a.text_input],flush=True)
a.text_input[0].set_value('38.5816,-121.4944')
a.button[0].click().run()
assert not a.exception
assert a.session_state['result']['origin']==[38.5816,-121.4944]
assert len(a.session_state['result']['rows'])==47
assert a.radio[0].value=='Direct spatial search'
print('Direct explicit coordinates: 47 airports PASS',flush=True)

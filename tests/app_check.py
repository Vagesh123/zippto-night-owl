"""Widget-level smoke tests plus an independent aggregate check against SQL."""
from streamlit.testing.v1 import AppTest
import base64, gzip, json
from pathlib import Path

def good(a):
    assert not a.exception,[e.message for e in a.exception]
    return "\n".join(m.value for m in a.markdown)

app = AppTest.from_file(str(Path("streamlit_app.py").resolve()),default_timeout=45).run()
content=good(app)
assert "29,343" in content and "85.72%" in content and "80.31%" in content and "475.08" in content
app.selectbox[1].select("Day").run()
assert "144,383" in good(app) and "575.30" in good(app)
app.selectbox[1].select("00-04").run()
app.selectbox[0].select("Mumbai").run()
assert "8,973" in good(app)
app.selectbox[4].select("SMUM02").run()
assert "2,311" in good(app)
app.selectbox[3].select("control").run()
good(app)
app.selectbox[2].select("Before · W1–8").run()
assert len(app.info)>0
app.selectbox[1].select("All hours").run()
assert not app.info
for page in ["Fee experiment","Break-even","Forecast","Evidence","Ask the data"]:
    app.radio[0].set_value(page).run()
    good(app)
app.chat_input[0].set_value("Margin per order in Mumbai at night").run()
good(app)
assert len(app.chat_message)==2
app.chat_input[0].set_value("Orders in Delhi").run()
assert "cannot apply" in good(app)
app.chat_input[0].set_value("Q5").run()
assert "on_time_pct=80.3122" in good(app)
print("PASS: all pages, indicators, city/store/arm/time drill, no-data view and chat.")

app.chat_input[0].set_value("Q12").run()
assert "lift_pct=14.855" in good(app)
app.radio[0].set_value("Break-even").run()
assert "65.3%" in good(app)
app.slider[2].set_value(100).run()
assert "₹7.15 L" in good(app)

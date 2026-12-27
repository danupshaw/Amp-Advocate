"""Browser test of packaged static panel with mock HA websocket."""
import functools
import os
import http.server
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root))
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/tests/demo.html"
(root/"docs/screenshots").mkdir(exist_ok=True)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"),args=["--no-sandbox"])
    for name,w,h,theme in [("desktop",1280,850,"light"),("mobile",390,844,"dark")]:
        p=b.new_page(viewport={"width":w,"height":h},device_scale_factor=1)
        errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto(url+"?theme="+theme)
        p.locator(".amp-name").filter(has_text="Demo Receiver").wait_for()
        p.wait_for_timeout(400)
        assert p.locator(".app-header .logo").get_attribute("src").endswith("icon-dark.png" if theme=="dark" else "icon.png")
        p.screenshot(path=str(root/f"docs/screenshots/{name}.png"))
        assert p.locator("amp-advocate-panel").evaluate("(e)=>{let s=e.shadowRoot.querySelector('.amp-scroll'); return s.scrollWidth<=s.clientWidth+1}")
        for page in ["Sound","Equalization","Speakers","Zones","Inputs","Video","Remote","Diagnostics","Amplifier settings","Overview"]:
            p.locator('select[data-action="page"]').select_option(page)
            assert p.locator('select[data-action="page"]').input_value()==page
        assert p.evaluate("calls.filter(x=>x.op==='command').length")==0
        p.locator('button[data-action="menu"]').click()
        p.locator('button[data-action="menu-amp"][data-id="demo-mqtt"]').click()
        p.locator(".amp-name").filter(has_text="Demo Tube Amplifier").wait_for()
        p.locator('select[data-action="amp"]').select_option("demo-avr")
        p.locator(".amp-name").filter(has_text="Demo Receiver").wait_for()
        p.locator('select[data-action="page"]').select_option("Equalization")
        p.locator(".eq-plot").wait_for()
        p.screenshot(path=str(root/f"docs/screenshots/{name}-eq.png"))
        p.locator('select[data-action="page"]').select_option("Overview")
        # Local slider input is only a preview. Exactly one command on commit.
        slider=p.locator('input[type="range"][data-cap="main:volume"]')
        slider.evaluate("(e)=>{for(const v of [44,45,46]){e.value=v;e.dispatchEvent(new Event('input',{bubbles:true,composed:true}))}}")
        assert p.evaluate("calls.filter(x=>x.op==='command').length")==0
        slider.evaluate("(e)=>e.dispatchEvent(new Event('change',{bubbles:true,composed:true}))")
        expect(p.locator(".status-area")).to_have_text("matching reported state (mock)")
        assert p.evaluate("calls.filter(x=>x.op==='command').length")==1
        p.locator('select[data-action="page"]').select_option("Diagnostics")
        scroller=p.locator(".amp-scroll")
        scroller.evaluate("(e)=>e.scrollTop=350")
        p.wait_for_timeout(250)
        prior_scroll=scroller.evaluate("(e)=>e.scrollTop")
        p.reload()
        expect(p.locator('select[data-action="page"]')).to_have_value("Diagnostics")
        if prior_scroll>0:
            assert abs(p.locator(".amp-scroll").evaluate("(e)=>e.scrollTop")-prior_scroll)<=5
        p.locator('select[data-action="page"]').select_option("Overview")
        # Reload reset the mock server call recording, not the saved page.
        p.locator('select[data-cap="input_mode"]').select_option("Digital")
        p.locator("dialog").get_by_role("button",name="Cancel").click()
        expect(p.locator('select[data-cap="input_mode"]')).not_to_have_value("Digital")
        assert p.evaluate("calls.filter(x=>x.op==='command').length")==0
        p.locator('select[data-cap="input_mode"]').select_option("Digital")
        p.locator("dialog").get_by_role("button",name="Confirm").click()
        expect(p.locator(".status-area")).to_have_text("matching reported state (mock)",timeout=10000)
        assert p.evaluate("calls.filter(x=>x.op==='command').length")==1
        p.locator('button[data-action="settings"]').first.click()
        p.get_by_role("heading",name="Amplifier Manager",exact=True).wait_for()
        p.locator('button[data-action="add-mqtt"]').click()
        p.get_by_text("Custom amplifier · MQTT profile",exact=True).wait_for()
        p.get_by_role("button",name="Add control",exact=True).click()
        p.get_by_text("New control · readout",exact=True).wait_for()
        p.get_by_text("New control · readout",exact=True).click()
        p.locator('input[data-profile="1"][data-control="1"][data-key="state_topic"]').fill("audio/my_amplifier/status")
        p.screenshot(path=str(root/f"docs/screenshots/{name}-settings.png"))
        p.locator('button[data-action="save"]').click()
        p.get_by_text("Settings saved.",exact=True).wait_for()
        assert not errors,errors
        padding=p.locator('button[data-action="save"]').evaluate("e=>({top:getComputedStyle(e).paddingTop,bottom:getComputedStyle(e).paddingBottom,height:e.getBoundingClientRect().height,radius:getComputedStyle(e).borderRadius})")
        print(name,padding,"navigation, isolation, confirmation, settings OK")
        p.close()
    b.close()
server.shutdown()

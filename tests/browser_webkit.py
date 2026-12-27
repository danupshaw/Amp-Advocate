"""Linux WebKit rendered regression (not a physical iOS companion app)."""
import functools,http.server,threading,json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
out=root/"docs/screenshots/v0.4.0";out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
    browser=pw.webkit.launch()
    page=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}/tests/demo.html?theme=dark")
    page.locator(".amp-name").filter(has_text="Demo Receiver").wait_for()
    page.locator('select[data-action="amp"]').select_option("demo-mqtt")
    power=page.locator('.primary-player button[data-cap="power"]')
    page.evaluate("window.deferCommand=true")
    power.click()
    spinner=power.locator(".pending-spinner")
    expect(spinner).to_be_visible()
    spinner.evaluate("e=>window.originalSpinner=e")
    bounds=power.bounding_box()
    measurements=[]
    for i in range(5):
        page.evaluate("pushState();pushState()")
        page.wait_for_timeout(4100)
        sample=spinner.evaluate("""e=>{const a=e.getBoundingClientRect(),b=e.parentElement.getBoundingClientRect();return {same:window.originalSpinner===e,time:e.getAnimations()[0].currentTime,transform:getComputedStyle(e).transform,dx:Math.abs(a.x+a.width/2-b.x-b.width/2),dy:Math.abs(a.y+a.height/2-b.y-b.height/2),w:e.offsetWidth,h:e.offsetHeight}}""")
        assert sample["same"] and sample["w"]==sample["h"]==16 and sample["dx"]<1 and sample["dy"]<1,sample
        if measurements:assert sample["time"]>measurements[-1]["time"] and sample["transform"]!=measurements[-1]["transform"]
        measurements.append(sample);assert power.bounding_box()==bounds
        if i in (0,4):page.screenshot(path=str(out/f"webkit-mobile-spinner-{i}.jpg"),type="jpeg")
    assert page.locator(".command-toast").first.is_hidden()
    page.evaluate("window.completeCommand('ok');window.deferCommand=false")
    expect(power).to_have_attribute("aria-label","Power off")
    expect(spinner).to_have_count(0)
    page.locator('button[data-action="settings"]').first.click()
    page.get_by_role("heading",name="Amplifier Manager",exact=True).wait_for()
    bar=page.locator(".savebar")
    geom=bar.evaluate("""e=>{const r=e.getBoundingClientRect(),b=[...e.querySelectorAll('button')].map(x=>x.getBoundingClientRect());return {width:r.width,height:r.height,buttons:b.map(x=>({width:x.width,height:x.height})),bottom:r.bottom-b[0].bottom,center:(b[0].left+b[1].right-r.left-r.right)/2}}""")
    assert all(32<=x["height"]<=36 for x in geom["buttons"]) and abs(geom["center"])<2 and sum(x["width"] for x in geom["buttons"])<geom["width"]*.85,geom
    page.screenshot(path=str(out/"webkit-mobile-settings.jpg"),type="jpeg")
    assert not errors,errors
    (out/"webkit-mobile-evidence.json").write_text(json.dumps({"engine":"Linux WebKit; not iOS","animation":measurements,"toolbar":geom},indent=2))
    print("Linux WebKit pending animation and toolbar",measurements[-1],geom)
    browser.close()
server.shutdown()

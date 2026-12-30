"""Browser test of packaged static panel with mock HA websocket."""
import functools
import json
import subprocess
import tempfile
import tarfile
import io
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
(root/"docs/screenshots/v0.4.1").mkdir(exist_ok=True,parents=True)
baseline=tempfile.TemporaryDirectory()
try:
    archive=subprocess.check_output(["git","archive","v0.3.0","custom_components/amp_advocate","tests/demo.html"],cwd=root)
except subprocess.CalledProcessError:
    archive=subprocess.check_output(["git","archive","HEAD","custom_components/amp_advocate","tests/demo.html"],cwd=root)
with tarfile.open(fileobj=io.BytesIO(archive)) as tf:tf.extractall(baseline.name,filter="data")
oldserver=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=baseline.name))
threading.Thread(target=oldserver.serve_forever,daemon=True).start()
def toolbar_geometry(p):
    return p.locator(".savebar").evaluate("""e=>{const r=e.getBoundingClientRect(),bs=[...e.querySelectorAll('button')].map(b=>b.getBoundingClientRect());return {width:r.width,height:r.height,buttons:bs.map(b=>({width:b.width,height:b.height})),bottom:r.bottom-Math.max(...bs.map(b=>b.bottom)),center:(bs[0].left+bs.at(-1).right)/2-(r.left+r.right)/2}}""")
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"),args=["--no-sandbox"])
    for name,w,h,theme in [("desktop",1280,850,"light"),("mobile",390,844,"dark")]:
        p=b.new_page(viewport={"width":w,"height":h},device_scale_factor=1)
        errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto(url+"?theme="+theme)
        p.locator(".amp-name").filter(has_text="Demo Receiver").wait_for()
        p.wait_for_timeout(400)
        assert p.locator(".app-header .logo").get_attribute("src").endswith("icon-dark.png" if theme=="dark" else "icon.png")
        p.evaluate("window.failSnapshot=true;pushState()")
        p.wait_for_timeout(700)
        assert p.locator(".status-area").first.is_hidden()
        if name=="desktop":
            expect(p.locator(".refresh-health")).to_be_visible(timeout=8000)
            assert p.locator(".status-area").first.is_hidden()
        p.evaluate("window.failSnapshot=false;pushState()")
        expect(p.locator(".refresh-health")).not_to_be_visible(timeout=10000)
        p.screenshot(path=str(root/f"docs/screenshots/v0.4.1/{name}.jpg"),type="jpeg",quality=84)
        assert p.locator(".overview-card").count()==1
        assert p.locator(".amp-nav button[data-action=settings]").evaluate("e=>Math.abs(e.getBoundingClientRect().width-e.parentElement.clientWidth)<30")
        # Repeated background pushes must retain the actual select node and focus.
        source=p.locator('select[data-cap="main:source"]')
        source.focus()
        source.evaluate("(e)=>window.savedSource=e")
        p.evaluate("pushState();pushState();")
        p.wait_for_timeout(650)
        assert source.evaluate("(e)=>window.savedSource===e && e===e.getRootNode().activeElement")
        assert p.locator(".overview-card").get_by_role("button",name="Help: Input Source",exact=True).count()==0
        # Save the exact secondary identity from Settings, then exercise compact / expanded cards.
        p.locator('button[data-action="settings"]').first.click()
        p.get_by_role("heading",name="Amplifier Manager",exact=True).wait_for()
        secondary=p.locator('select[data-action="secondary"]')
        expect(secondary).to_be_visible()
        assert "alternate integrations" in secondary.inner_html()
        assert "Speaker group" in secondary.inner_html()
        assert "Demo Receiver" not in secondary.inner_html()
        secondary.select_option("0")
        p.locator('button[data-action="save"]').click()
        expect(p.locator(".save-toast")).to_have_text("Settings saved successfully")
        p.locator('button[data-action="settings"]').first.click()
        expect(p.locator(".secondary-player")).to_contain_text("Example track")
        assert p.locator(".overview-card + .secondary-player").count()==1
        card=p.locator(".secondary-player")
        rect=card.evaluate("""e=>{const c=e.getBoundingClientRect(),a=e.querySelector('.art').getBoundingClientRect();return {top:a.top-c.top,bottom:c.bottom-a.bottom,width:a.width,height:a.height}}""")
        assert abs(rect["top"]-rect["bottom"])<=3 and abs(rect["width"]-rect["height"])<=1,rect
        p.evaluate("Object.assign(data.amplifiers[0].paired_player,{state:'off',source:null,title:'Old track',artist:'Old artist',volume:null,caps:['on']});pushState()")
        expect(card).to_have_class(__import__('re').compile("inactive-player"))
        assert "Old track" not in card.inner_text() and "TV Audio" not in card.inner_text() and "Volume unknown" not in card.inner_text()
        card.screenshot(path=str(root/f"docs/screenshots/v0.4.1/{name}-inactive.jpg"),type="jpeg")
        p.evaluate("Object.assign(data.amplifiers[0].paired_player,{state:'paused',title:'Example track',artist:'Example artist',volume:.42,caps:['play','pause','next','previous','volume','mute','seek','shuffle','repeat']});pushState()")
        expect(card).to_contain_text("Example track")
        if name=="desktop":
            image=root/"custom_components/amp_advocate/brand/icon.png"
            p.route("**/api/media_player_proxy/**",lambda route:route.fulfill(status=403,body="expired") if "cache=expired" in route.request.url else route.fulfill(status=200,content_type="image/png",body=image.read_bytes()))
            p.route("https://art.example.org/**",lambda route:route.fulfill(status=200,content_type="image/png",body=image.read_bytes()))
            p.evaluate("""Object.assign(data.amplifiers[0].paired_player,{artwork_key:'track-one',artwork_sources:['/api/media_player_proxy/media_player.fixture?cache=expired','https://art.example.org/test.png']});pushState()""")
            expect(card.locator(".media-art")).to_have_attribute("data-artwork-key","track-one")
            expect(card.locator(".media-art")).to_have_attribute("src","https://art.example.org/test.png",timeout=8000)
            expect(card.locator(".media-art")).to_have_class(__import__('re').compile("ready"),timeout=8000)
            p.evaluate("""Object.assign(data.amplifiers[0].paired_player,{artwork_key:'track-two',title:'New track',artwork_sources:['/api/media_player_proxy/media_player.fixture?cache=changed','https://art.example.org/test.png']});pushState()""")
            expect(card).to_contain_text("New track")
            expect(card.locator(".media-art")).to_have_attribute("src",__import__('re').compile("cache=changed"))
            expect(card.locator(".media-art")).to_have_class(__import__('re').compile("ready"))
            p.evaluate("data.amplifiers[0].paired_player.title='Example track';pushState()")
        sv=p.locator('.secondary-player input[data-media-key="volume"]')
        sv.evaluate("(e)=>{e.value=31;e.dispatchEvent(new Event('change',{bubbles:true,composed:true}))}")
        expect(p.locator(".secondary-player .pct")).to_have_text("31%")
        assert p.evaluate("data.amplifiers[0].capabilities.find(c=>c.id==='main:volume').value")==43
        assert p.evaluate("calls.filter(x=>x.op==='playback').at(-1).payload.target")=="secondary"
        p.locator(".secondary-player button[data-action=media-open]").last.click()
        expect(p.locator(".player-dialog")).to_be_visible()
        p.evaluate("pushState();pushState()")
        p.wait_for_timeout(650)
        expect(p.locator(".player-dialog")).to_be_visible()
        if name=="desktop":
            p.evaluate("""Object.assign(data.amplifiers[0].paired_player,{title:'Popup track',artwork_key:'popup-track',artwork_sources:['/api/media_player_proxy/media_player.fixture?cache=popup']});pushState()""")
            expect(p.locator(".player-dialog .signature").first).to_contain_text("Popup track")
            expect(p.locator(".player-dialog .media-art")).to_have_attribute("src",__import__('re').compile("cache=popup"))
            expect(p.locator(".secondary-player .media-art")).to_have_attribute("src",__import__('re').compile("cache=popup"))
            p.evaluate("data.amplifiers[0].paired_player.title='Example track';pushState()")
        p.screenshot(path=str(root/f"docs/screenshots/v0.4.1/{name}-popup.jpg"),type="jpeg",quality=84)
        p.locator(".player-dialog").get_by_role("button",name="Close",exact=True).click()
        expect(p.locator(".player-dialog")).not_to_be_visible()
        expect(p.locator(".save-toast")).not_to_be_visible(timeout=6000)
        p.screenshot(path=str(root/f"docs/screenshots/v0.4.1/{name}-secondary.jpg"),type="jpeg",quality=84)
        card.screenshot(path=str(root/f"docs/screenshots/v0.4.1/{name}-compact-detail.jpg"),type="jpeg",quality=84)
        p.locator('button[data-action="settings"]').first.click()
        secondary.select_option("")
        p.locator('button[data-action="save"]').click()
        expect(p.locator(".save-toast")).to_have_text("Settings saved successfully")
        p.locator('button[data-action="settings"]').first.click()
        expect(p.locator(".secondary-player")).to_have_count(0)
        assert p.evaluate("calls.filter(x=>x.op==='command').length")==0
        assert p.locator("amp-advocate-panel").evaluate("(e)=>{let s=e.shadowRoot.querySelector('.amp-scroll'); return s.scrollWidth<=s.clientWidth+1}")
        for page in ["Sound","Equalization","Speakers","Zones","Video","Remote","Amplifier settings","Overview"]:
            p.locator('select[data-action="page"]').select_option(page)
            assert p.locator('select[data-action="page"]').input_value()==page
        assert p.evaluate("calls.filter(x=>x.op==='command').length")==0
        p.locator('select[data-action="page"]').select_option("Remote")
        assert p.locator(".receiver-remote select[data-cap='main:source']").count()==1
        assert p.locator(".quick-grid button[data-cap=quick_recall]").count()==4
        assert p.locator("button[data-cap='remote:channel']").count()==0
        grid=p.locator(".remote-grid")
        labels=grid.locator("button").all_text_contents()
        assert labels==["Info","Options","Up","Left","Enter","Right","Down","Back","Setup"] or labels==["Info","Option","Up","Left","Enter","Right","Down","Back","Setup"],labels
        assert not grid.locator("button[data-cap='remote:enter']").evaluate("e=>e.classList.contains('enter')||e.classList.contains('selected')")
        assert p.locator('.remote-grid + .info-button').count()==0
        p.screenshot(path=str(root/f"docs/screenshots/v0.4.1/{name}-remote.jpg"),type="jpeg")
        p.locator("select[data-action=page]").select_option("Overview")
        p.locator('button[data-action="menu"]').click()
        p.locator('button[data-action="menu-amp"][data-id="demo-mqtt"]').click()
        p.locator(".amp-name").filter(has_text="Demo Tube Amplifier").wait_for()
        if name in ("desktop","mobile"):
            power=p.locator('.primary-player button[data-cap="power"]')
            p.evaluate("window.deferCommand=true")
            power.click()
            expect(power).to_have_attribute("aria-busy","true")
            assert power.get_attribute("aria-label")=="Power on"
            spinner=power.locator(".pending-spinner")
            spinner.evaluate("e=>window.originalSpinner=e")
            bounds=power.bounding_box()
            prior=spinner.evaluate("e=>({time:e.getAnimations()[0].currentTime,transform:getComputedStyle(e).transform})")
            for idx in range(5):
                p.evaluate("pushState();pushState()")
                p.wait_for_timeout(4100)
                now=spinner.evaluate("e=>({same:e===window.originalSpinner,time:e.getAnimations()[0].currentTime,transform:getComputedStyle(e).transform,w:e.offsetWidth,h:e.offsetHeight})")
                assert now["same"] and now["time"]>prior["time"] and now["w"]==now["h"]==16,now
                assert power.bounding_box()==bounds
                center=spinner.evaluate("""e=>{const a=e.getBoundingClientRect(),b=e.parentElement.getBoundingClientRect();return {dx:Math.abs(a.x+a.width/2-b.x-b.width/2),dy:Math.abs(a.y+a.height/2-b.y-b.height/2),inside:a.left>=b.left&&a.right<=b.right&&a.top>=b.top&&a.bottom<=b.bottom}}""")
                assert center["dx"]<1 and center["dy"]<1 and center["inside"],center
                assert now["transform"]!=prior["transform"],(now,prior)
                if idx in (0,2,4):p.screenshot(path=str(root/f"docs/screenshots/v0.4.1/{name}-spinner-{idx}.jpg"),type="jpeg")
                prior=now
            print("rendered spinner uninterrupted for >20s",now)
            assert p.locator(".command-toast").first.is_hidden()
            expect(p.locator(".power-status")).to_contain_text("Powering")
            p.emulate_media(reduced_motion="reduce")
            assert spinner.evaluate("e=>getComputedStyle(e).animationName")=="none"
            p.emulate_media(reduced_motion="no-preference")
            expect(power).to_have_attribute("aria-busy","true")
            assert p.evaluate("data.amplifiers[1].capabilities[0].value") is False
            p.evaluate("window.completeCommand('ok');window.deferCommand=false")
            expect(power).to_have_attribute("aria-label","Power off")
            expect(power).not_to_have_attribute("aria-busy","true")
            p.evaluate("window.deferCommand=true")
            power.click()
            expect(power).to_have_attribute("aria-busy","true")
            p.evaluate("window.completeCommand('timeout');window.deferCommand=false")
            expect(p.locator(".command-toast").first).to_contain_text("unconfirmed")
            expect(power).to_have_attribute("aria-label","Power off")
            p.evaluate("data.amplifiers[1].capabilities[0].value=false;pushState()")
            expect(power).to_have_attribute("aria-label","Power on")
            p.evaluate("window.deferCommand=true")
            power.click();expect(power.locator(".pending-spinner")).to_have_count(1)
            p.evaluate("window.completeCommand('reject');window.deferCommand=false")
            expect(p.locator(".command-toast").first).to_contain_text("Simulated command failure")
            expect(power.locator(".pending-spinner")).to_have_count(0)
            p.evaluate("calls.length=0")
        p.locator('select[data-action="amp"]').select_option("demo-avr")
        p.locator(".amp-name").filter(has_text="Demo Receiver").wait_for()
        p.locator('select[data-action="page"]').select_option("Equalization")
        p.locator(".eq-plot").wait_for()
        p.screenshot(path=str(root/f"docs/screenshots/v0.4.1/{name}-eq.jpg"),type="jpeg",quality=84)
        p.locator('select[data-action="page"]').select_option("Overview")
        # Local slider input is only a preview. Exactly one command on commit.
        slider=p.locator('input[type="range"][data-cap="main:volume"]')
        slider.evaluate("(e)=>{for(const v of [44,45,46]){e.value=v;e.dispatchEvent(new Event('input',{bubbles:true,composed:true}))}}")
        assert p.evaluate("calls.filter(x=>x.op==='command').length")==0
        slider.evaluate("(e)=>e.dispatchEvent(new Event('change',{bubbles:true,composed:true}))")
        expect(p.locator(".command-toast").first).to_have_text("matching reported state (mock)")
        assert p.evaluate("calls.filter(x=>x.op==='command').length")==1
        p.locator('select[data-action="page"]').select_option("Amplifier settings")
        p.locator("details.advanced-diagnostics > summary").click()
        p.locator('details[data-stable="reported"] > summary').click()
        p.locator('details[data-stable="matrix"] > summary').click()
        p.evaluate("pushState();pushState()")
        p.wait_for_timeout(650)
        assert p.locator('details[data-stable="matrix"]').evaluate("e=>e.open")
        assert p.locator("details.advanced-diagnostics").evaluate("e=>e.open")
        scroller=p.locator(".amp-scroll")
        scroller.evaluate("(e)=>e.scrollTop=350")
        p.wait_for_timeout(250)
        prior_scroll=scroller.evaluate("(e)=>e.scrollTop")
        p.reload()
        expect(p.locator('select[data-action="page"]')).to_have_value("Amplifier settings")
        if prior_scroll>0:
            assert abs(p.locator(".amp-scroll").evaluate("(e)=>e.scrollTop")-prior_scroll)<=5
        p.locator('select[data-action="page"]').select_option("Overview")
        # Reload reset the mock server call recording, not the saved page.
        p.locator('select[data-cap="input_mode"]').select_option("Digital")
        p.locator(".app-dialog").get_by_role("button",name="Cancel").click()
        expect(p.locator('select[data-cap="input_mode"]')).not_to_have_value("Digital")
        assert p.evaluate("calls.filter(x=>x.op==='command').length")==0
        p.locator('select[data-cap="input_mode"]').select_option("Digital")
        p.locator(".app-dialog").get_by_role("button",name="Confirm").click()
        expect(p.locator(".command-toast").first).to_have_text("matching reported state (mock)",timeout=10000)
        assert p.evaluate("calls.filter(x=>x.op==='command').length")==1
        p.locator('button[data-action="settings"]').first.click()
        p.get_by_role("heading",name="Amplifier Manager",exact=True).wait_for()
        p.locator('button[data-action="add-mqtt"]').click()
        p.get_by_text("Custom amplifier · MQTT profile",exact=True).wait_for()
        p.get_by_role("button",name="Add control",exact=True).click()
        p.get_by_text("New control · readout",exact=True).wait_for()
        p.get_by_text("New control · readout",exact=True).click()
        p.locator('input[data-profile="1"][data-control="1"][data-key="state_topic"]').fill("audio/my_amplifier/status")
        p.screenshot(path=str(root/f"docs/screenshots/v0.4.1/{name}-settings.jpg"),type="jpeg",quality=84)
        field=p.locator('input[data-profile="1"][data-control="1"][data-key="state_topic"]')
        p.evaluate("pushState();pushState()")
        p.wait_for_timeout(650)
        expect(field).to_have_value("audio/my_amplifier/status")
        # Navigation guard preserves destination and draft, failed persistence stays in settings.
        p.locator('button[data-action="settings"]').first.click()
        p.locator(".app-dialog").get_by_role("button",name="Cancel",exact=True).click()
        expect(field).to_have_value("audio/my_amplifier/status")
        p.evaluate("window.failSave=true")
        p.locator('button[data-action="settings"]').first.click()
        p.locator(".app-dialog").get_by_role("button",name="Save and leave").click()
        expect(p.locator(".save-toast")).to_have_text("Simulated persistence failure")
        expect(field).to_have_value("audio/my_amplifier/status")
        p.evaluate("window.failSave=false")
        previous=b.new_page(viewport={"width":w,"height":h})
        previous.goto(f"http://127.0.0.1:{oldserver.server_port}/tests/demo.html?theme={theme}")
        previous.locator('button[data-action="settings"]').first.click()
        previous.get_by_role("heading",name="Amplifier Manager",exact=True).wait_for()
        old=toolbar_geometry(previous);new=toolbar_geometry(p)
        print(name,"toolbar baseline/current",json.dumps({"before":old,"after":new}))
        assert all(32<=v["height"]<=36 for v in new["buttons"]),new
        assert sum(v["width"] for v in new["buttons"])<new["width"]*.85 and abs(new["center"])<2,new
        assert new["height"]<old["height"] and new["bottom"]<=old["bottom"]+1,(old,new)
        (root/f"docs/screenshots/v0.4.1/{name}-geometry.json").write_text(json.dumps({"before":old,"after":new},indent=2))
        previous.close()
        before=p.locator(".savebar").bounding_box()
        p.locator('button[data-action="save"]').click()
        p.get_by_text("Settings saved successfully",exact=True).wait_for()
        assert p.locator(".savebar").bounding_box()==before
        p.wait_for_timeout(3650)
        expect(p.locator(".save-toast")).not_to_be_visible()
        assert p.locator(".savebar").bounding_box()==before
        geometry=p.locator(".savebar").evaluate("e=>{const r=e.getBoundingClientRect(),shell=e.getRootNode().querySelector('.shell');return {toolbar:r.bottom,shell:shell.getBoundingClientRect().bottom,padding:getComputedStyle(shell).paddingBottom}}")
        assert abs(geometry["toolbar"]-geometry["shell"])<2,geometry
        p.locator('button[data-action="settings"]').first.click()
        expect(p.locator(".overview-card")).to_be_visible()
        assert not errors,errors
        p.locator('button[data-action="settings"]').first.click()
        p.get_by_role("heading",name="Amplifier Manager",exact=True).wait_for()
        padding=p.locator('button[data-action="save"]').evaluate("e=>({top:getComputedStyle(e).paddingTop,bottom:getComputedStyle(e).paddingBottom,height:e.getBoundingClientRect().height,radius:getComputedStyle(e).borderRadius})")
        print(name,padding,"navigation, isolation, confirmation, settings OK")
        p.close()
        comparison=b.new_page(viewport={"width":w,"height":h},device_scale_factor=1)
        comparison.goto(url.replace("demo.html","reference.html")+"?theme="+theme)
        expect(comparison.locator(".player")).to_have_count(4)
        comparison.screenshot(path=str(root/f"docs/screenshots/v0.4.1/{name}-crescendo-comparison.jpg"),type="jpeg",quality=84,full_page=True)
        metrics=comparison.locator(".player").evaluate_all("""els=>els.map(e=>{const pct=e.querySelector('.pct'),art=e.querySelector('.art'),slider=e.querySelector('.volume input[type=range]');return {pct:getComputedStyle(pct).fontFamily,art:art.getBoundingClientRect().width,slider:slider.getBoundingClientRect().width,border:getComputedStyle(e).borderColor}})""")
        assert metrics[0]["pct"]==metrics[2]["pct"] and metrics[1]["pct"]==metrics[3]["pct"],metrics
        assert abs(metrics[1]["art"]-metrics[3]["art"])<=12,metrics
        print(name,"Crescendo/Amp Advocate rendered comparison",metrics)
        comparison.close()
    b.close()
server.shutdown()

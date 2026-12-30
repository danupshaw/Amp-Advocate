"""Sustained rendered supplemental state regression (mock HA, no hardware)."""
import functools,http.server,threading,os,time,json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
out=root/"docs/screenshots/v0.4.1";out.mkdir(parents=True,exist_ok=True)
engine=sys.argv[1] if len(sys.argv)>1 else "chromium"
with sync_playwright() as pw:
    b=getattr(pw,engine).launch(**({"executable_path":os.getenv("CHROMIUM_PATH"),"args":["--no-sandbox"]} if engine=="chromium" else {}))
    pages=[];errors=[]
    for name,w,h,theme in [("desktop",1280,850,"light"),("mobile",390,844,"dark")]:
        p=b.new_page(viewport={"width":w,"height":h},device_scale_factor=1)
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto(f"http://127.0.0.1:{server.server_port}/tests/demo.html?theme={theme}")
        p.locator(".amp-name").filter(has_text="Demo Receiver").wait_for()
        # The real component, not a recreated test CSS rule.
        p.evaluate("data.amplifiers[0].integrated_player.state='on';pushState()")
        on=p.locator(".primary-player .status.on");expect(on).to_be_visible()
        green=on.evaluate("e=>getComputedStyle(e,':before').backgroundColor")
        expected_green=on.evaluate("e=>{const x=document.createElement('i');x.style.color='var(--cr-success)';e.append(x);const c=getComputedStyle(x).color;x.remove();return c}")
        assert green==expected_green,(green,expected_green)
        p.evaluate("data.amplifiers[0].integrated_player.state='off';pushState()")
        off=p.locator(".primary-player .status.off");expect(off).to_be_visible()
        orange=off.evaluate("e=>getComputedStyle(e,':before').backgroundColor")
        expected_orange=off.evaluate("e=>{const x=document.createElement('i');x.style.color='var(--cr-line)';e.append(x);const c=getComputedStyle(x).color;x.remove();return c}")
        assert orange==expected_orange and orange!=green,(orange,green)
        p.locator('select[data-action="page"]').select_option("Sound")
        p.evaluate("""()=>{const a=data.amplifiers[0];a.capabilities.find(c=>c.id==='sound').value='AURO-3D';
          const common={pages:['Sound'],zone:'Main',value:null,status:'retrieving',availability:'retrieving',hardware_capability:'supported',applicability:'applicable',writable:false,unit:'',risk:'routine',verification:'not tested',transport:'Shared Telnet'};
          a.capabilities.push({...common,id:'auro_preset',label:'Auro-Matic Preset',kind:'select',options:['Small','Medium','Large','Movie','Speech'],minimum:null,maximum:null,step:null},{...common,id:'auro_strength',label:'Auro-Matic Strength',kind:'number',options:[],minimum:0,maximum:15,step:1});pushState()}""")
        c=p.locator('[data-stable="auro_strength"]');expect(c).to_be_visible()
        expect(c.locator('input[type=range]')).to_be_disabled()
        expect(c.locator('.value')).to_have_text("Unknown")
        expect(c.locator('.pending-spinner')).to_be_visible()
        c.evaluate("e=>{window.originalControl=e;window.originalSpinner=e.querySelector('.pending-spinner');window.originalBounds=e.getBoundingClientRect().toJSON()}")
        p.screenshot(path=str(out/f"{engine}-{name}-sound-retrieving.jpg"),type="jpeg")
        pages.append((p,name,green,orange,[]))
    start=time.monotonic()
    for i in range(21):
        for p,name,green,orange,samples in pages:
            p.evaluate("pushState();pushState()")
        time.sleep(3.1)
        for p,name,green,orange,samples in pages:
            c=p.locator('[data-stable="auro_strength"]')
            if i<6:
                sample=c.evaluate("""e=>{const s=e.querySelector('.pending-spinner'),a=s.getBoundingClientRect(),b=s.parentElement.getBoundingClientRect();return {identity:e===window.originalControl,spinner:s===window.originalSpinner,time:s.getAnimations()[0].currentTime,transform:getComputedStyle(s).transform,dx:Math.abs(a.x+a.width/2-b.x-b.width/2),dy:Math.abs(a.y+a.height/2-b.y-b.height/2),bounds:e.getBoundingClientRect().toJSON()}}""")
                assert sample["identity"] and sample["spinner"] and sample["dx"]<1 and sample["dy"]<1,sample
                if samples:assert sample["time"]>samples[-1]["time"] and sample["transform"]!=samples[-1]["transform"],sample
                samples.append(sample)
                if i==5:
                    p.evaluate("""()=>{for(const c of data.amplifiers[0].capabilities.filter(c=>c.id.startsWith('auro_'))){c.availability=c.status='temporarily unavailable'}pushState()}""")
                    expect(c.locator(".supplemental-hint")).to_contain_text("Temporarily unavailable")
                    expect(c.locator(".pending-spinner")).to_have_count(0)
                    p.screenshot(path=str(out/f"{engine}-{name}-sound-unavailable.jpg"),type="jpeg")
            elif i==8:
                p.evaluate("""()=>{for(const c of data.amplifiers[0].capabilities.filter(c=>c.id.startsWith('auro_'))){c.status='available';c.availability='verified';c.writable=true;c.value=c.kind==='number'?0:'Medium'}pushState()}""")
                expect(c.locator(".value")).to_have_text("0")
                expect(c.locator('input[type=range]')).to_be_enabled()
                p.screenshot(path=str(out/f"{engine}-{name}-sound-verified.jpg"),type="jpeg")
            assert c.evaluate("e=>e===window.originalControl")
            assert c.evaluate("e=>Math.abs(e.getBoundingClientRect().height-window.originalBounds.height)<1"),c.bounding_box()
            expect(p.locator('[data-stable="auro_preset"]')).to_be_visible()
    duration=time.monotonic()-start
    assert duration>=60,duration
    for p,name,green,orange,samples in pages:
        expect(p.locator('[data-stable="auro_strength"] .value')).to_have_text("0")
        assert p.locator(".command-toast").first.is_hidden()
        p.evaluate("data.amplifiers[0].capabilities=data.amplifiers[0].capabilities.filter(c=>!c.id.startsWith('auro_'));pushState()")
        expect(p.locator('[data-stable="auro_strength"]')).to_have_count(0)
        (out/f"{engine}-{name}-sound-evidence.json").write_text(json.dumps({"engine":engine,"duration":duration,"status_colors":{"on":green,"off":orange},"animation":samples},indent=2))
    assert not errors,errors
    print(f"{engine}: stable controls, actual animated spinner, status colors, failure/recovery across {duration:.1f}s in two viewports")
    b.close()
server.shutdown()

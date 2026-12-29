"""Fictional browser interactions. No outbound requests."""
import json
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

sale = dict(site="Test lot", date="2025-01-01", city="CAPE CORAL", spelling="EXAMPLE BUYER",
            instrument="99999", case="001", folio="123", strap="123", parcel="456", auction="", county="", layer="")
data = dict(key="demo", buyers=[dict(id="I00"+str(i), name="EXAMPLE "+str(i), sales=[sale], count=1,
            flag="", license="") for i in [1,2]], filename="test.pdf", report="JVBERi0=", prior=[])
doc = Path(__file__).with_name("workbench.html").read_text().replace("/*PRIVATE_DATA*/null",json.dumps(data))
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or None)
    p = browser.new_page(viewport={"width":1300,"height":840})
    errs=[]
    p.on('pageerror',lambda e:errs.append(str(e)))
    p.route('**/*', lambda r:r.fulfill(body=doc,content_type="text/html") if r.request.url=='https://example.test/' else r.abort())
    p.goto('https://example.test/')
    p.set_default_timeout(3500)
    def paste(raw):
        p.click('#import')
        p.fill('#pasted',raw)
        p.click('#paste')
        p.click('#apply')
        p.wait_for_selector('#modal',state='hidden')
    assert p.inner_text('#count')=='2 in this view',errs
    paste('Reference,Email,Phone,Source,Extra\nI001,one@example.test,"+1 202 555 0112 | 2025550113",Demo,"a,b"')
    paste(json.dumps([{"name":"test","routes":[{"type":"email","value":"two@example.test","refs":[{"url":"https://example.test/"}]}]}]))
    p.click('#pending')
    p.click('#body summary')
    p.select_option('#body select','I002')
    p.click('[data-assign]')
    p.click('#close')
    p.click('[data-tab=Contacts]')
    assert p.locator('[data-idx]').count()==3
    p.select_option('[data-idx="0"] select','Primary')
    p.check('[data-field=identity]')
    p.check('[data-field=history]')
    assert p.evaluate('approval("I001")')==''
    p.reload()
    assert p.evaluate('approval("I001")')==''
    p.click('#export')
    with p.expect_download() as dl:
        p.click('#merge')
    txt=dl.value.path().read_text()
    assert "one@example.test" in txt and "two@example.test" not in txt
    p.click('#close')
    paste('{"Reference":"I002","email":"ONE@example.test"}\n{"Reference":"I002","Type":"Phone","Contact":"2025550199"}')
    assert 'Shared' in p.evaluate('approval("I001")')
    p.select_option('#policy','Do not contact')
    assert p.evaluate('approval("I001")')=='Do not contact'
    assert p.evaluate('state.imports[0].raw.Extra')=='a,b'
    p.set_viewport_size({'width':390,'height':844})
    for t in ['Research','Contacts','Report email']:
        p.locator('nav button').filter(has_text=t).first.click()
        assert p.evaluate('document.documentElement.scrollWidth')==390
    assert not errs,errs
    browser.close()
print("Browser checks passed")

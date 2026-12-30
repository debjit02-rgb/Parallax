"""Local Playwright smoke check. Uses a disposable DB, historical evidence and a cancellation gate."""
import json, os, re, tempfile, threading
from pathlib import Path
from unittest.mock import patch
import studio
from lab import service, sandbox
from playwright.sync_api import sync_playwright, expect

def exercise(browser,url,width,record,runtime):
    page=browser.new_page(viewport={'width':width,'height':844})
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.set_default_timeout(12000)
    loc=page.locator
    def click(selector):loc(selector).first.click()
    def fit():
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),page.url
    page.goto(url)
    fit()
    if width<600:
        click('#toggle')
        expect(loc('#menu')).to_be_visible()
        page.keyboard.press('Escape')
    click('[data-play=watch]')
    expect(loc('#demo')).to_have_class(re.compile('playing'))
    click('[data-play=toggle]')
    expect(loc('#demo')).to_have_class(re.compile('paused'))
    click('[data-play=reset]')
    expect(loc('#demo')).to_have_class(re.compile('playing'))
    page.goto(url+'#studio')
    click('#app a[href="#run/demo"]')
    expect(loc('#body .tabs')).to_be_visible()
    if width>=900:
        click('#body [data-collapse]')
        expect(loc('#body .shell')).to_have_class(re.compile('collapsed'))
        click('#body [data-collapse]')
        click('#body .choices [data-index="0"]')
        click('#body .choices [data-index="2"]')
        click('#body .choices [data-index="1"]')
    else:
        for index in ('0','2','1'):
            loc('#body .mobilePick select').select_option(index)
    click('#app a[href="#studio"]')
    click('button[data-qr]')
    click('#newRun button')
    loc('#body .tabs').wait_for()
    for i in range(6):
        click(f'#body .tabs [data-tab="{i}"]')
        if i==2:
            click('#body [data-filter]')
            click('#body [data-filter]')
    fit()
    click('#body .tabs [data-tab="4"]')
    with page.expect_download() as download:click('#body a[download]')
    assert 'age < ttl' in download.value.path().read_text()
    slider=loc('#body input[type=range]')
    if slider.is_visible():
        slider.fill('59.5')
        expect(loc('#body output')).to_have_text('59.5')
    click('#app a[href="#history"]')
    loc('#runs .run').first.wait_for()
    failed=loc("#runs .run .red").count()
    local=loc("#runs .run").filter(has_text="Local fixture").count()
    assert local>0
    loc('[aria-label="Status"]').select_option('Failed')
    expect(loc('#runs .run')).to_have_count(failed)
    click('[data-clear]')
    loc('[aria-label="Repository"]').select_option('Local fixture')
    expect(loc('#runs .run')).to_have_count(local)
    click('[data-clear]')
    loc('input[type=date]').fill('2000-01-01')
    expect(loc('#runs .run')).to_have_count(0)
    click('[data-clear]')
    loc('input[type=search]').fill('missing-example')
    expect(loc('#runs .run')).to_have_count(0)
    click('[data-clear]')
    if record:
        click('a[href="#run/aaaaaaaaaaaaaaaa"]')
        for tab in ['Overview','Investigations','Evidence','Logs','Code diff','Results']:
            click(f'[data-view="{tab}"]')
            if tab=='Evidence':click('.check summary')
        fit()
        click('.choices [data-agent="1"]')
        click('.choices [data-agent="0"]')
        with page.expect_download() as download:click('.dynamic a[download]')
        assert download.value.path().read_text()==record['agents'][0]['attempts'][-1]['diff']
        click('[data-replay]')
        click('[data-end]')
        click('[data-again]')
        expect(loc('[name=sample]')).to_have_value(record['project'])
        click('[data-close]')
    click('#app a[href="#new"]')
    loc('[name=repo]').fill('https://example.org/no/repo')
    loc('[name=bug]').fill('Test invalid input')
    click('#projectForm button')
    expect(loc('#projectForm [role=alert]')).not_to_be_empty()
    loc('[name=sample]').select_option('date')
    loc('[name=backend]').select_option('fly')
    expect(loc('[name=confirmed]')).to_be_visible()
    loc('[name=backend]').select_option('wasi')
    fit()
    click('#projectForm button')
    expect(loc('.dynamic [role=status]')).to_have_text('Failed')
    click('[data-again]')
    loc('[name=sample]').select_option('sort')
    click('#projectForm button')
    click('[data-cancel]')
    expect(loc('.dynamic [role=status]')).to_have_text('Cancelled')
    if runtime:
        with patch.dict(os.environ,WASI_HOME=runtime,MODEL_PROVIDER='search'):
            click('[data-again]')
            loc('[name=sample]').select_option('off_by_one')
            loc('[name=count]').fill('1')
            click('#projectForm button')
            expect(loc('.dynamic [role=status]')).to_have_text('Verified',timeout=45000)
            click('[data-view="Results"]')
            expect(loc('.dynamic')).to_contain_text('Python expression search')
            with page.expect_download() as download:click('.dynamic a[download]')
            assert '+    return value < limit' in download.value.path().read_text()
            fit()
    assert not errors,errors
    print(width,'passed')
    page.close()

def main():
    runtime=os.getenv('WASI_HOME')
    path=Path('bench-results.jsonl')
    if not path.exists():path=Path('evidence/qwen7b.jsonl')
    record=None
    if path.exists():
        for line in path.read_text().splitlines():
            row=json.loads(line)
            if Path('samples',row['project'],'case.json').is_file() and row.get('winner')==1 and len(row['agents'])>1 and row['verdict']=='Verified':
                record=row
    def gate(files,guards,job):
        if 'def rank(' in files['logic.py']:
            job.cancel.wait(12)
            job.check()
        return original(files,guards,job)
    original=sandbox.wasi
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'PUBLIC_HOST':'','PARALLAX_USERS':'','WASI_HOME':'','WASI_RUNTIME':'external','MODEL_PROVIDER':'ollama','ENABLE_FLY':'no','MAX_JOBS':'2'}):
        os.environ.pop('PUBLIC_HOST',None)
        studio.STORE=service.Store(tmp)
        if record:
            req=service.validate(dict(sample=record['project'],backend='wasi'))
            studio.STORE.save('local',dict(id='a'*16,date='2026-12-29T00:00:00',title='Recorded benchmark',repo=req['repo'],request=req,mode='wasi',status='Completed',events=['Imported recorded evidence',record['verdict']],result=record))
        with studio.ThreadingHTTPServer(('127.0.0.1',0),studio.Handler) as server,patch.object(sandbox,'wasi',gate),patch.object(studio,'ROOT',Path(tmp)),patch.object(studio.Handler,'log_message'):
            (Path(tmp)/'docs').symlink_to(Path('docs').resolve())
            threading.Thread(target=server.serve_forever,daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
                    for width in (1440,390):
                        exercise(browser,f'http://127.0.0.1:{server.server_port}/',width,record,runtime)
                    browser.close()
            finally:
                server.shutdown()
                studio.STORE.db.close()
if __name__=='__main__':main()

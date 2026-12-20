"""Exercise local HTML in a clean browser context. No remote requests are expected."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json
import shutil

project = Path(__file__).resolve().parents[1]
def visit(browser, path, width, label):
    page=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
    errors=[]
    network=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("request",lambda r: network.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
    page.set_default_timeout(3500)
    page.goto(path.resolve().as_uri())
    def capture():
        overflow=page.evaluate('document.documentElement.scrollWidth-innerWidth')
        assert overflow <= 1, (label,width,overflow)
        assert not errors, errors
        assert not network,network
        return overflow
    return page,capture

def lab(browser,width):
    page,capture=visit(browser,project/'docs/key-reveal-lab.html',width,'lab')
    page.wait_for_selector('#records tr')
    assert page.locator('#count').inner_text().startswith('3 new')
    capture()
    assert page.locator('.tracks .other .equal').count()==20
    page.locator('#offset').press('End')
    assert '20 / 20' in page.locator('.byteLabel').inner_text()
    assert page.locator('.bitLine').count()==3
    assert page.locator('.bitLine').last.locator('.different').count()==0
    changes=[]
    for i in range(20):
        page.locator('#segments button').nth(i).click()
        rows=page.locator('.bitLine').evaluate_all('''els => els.map(el => [
          Array.from(el.children).slice(1,9).map(b=>b.textContent).join(''),
          el.querySelectorAll('.different').length])''')
        assert int(rows[0][0],2)==int(page.locator('#segments button').nth(i).text_content(),16)
        for bits,changed in rows:
            assert changed==sum(a!=b for a,b in zip(bits,rows[0][0]))
        assert rows[2][1]==0
        changes.append(rows[1][1])
    assert str(sum(changes))+' of 160 bits differ' in page.locator('.distance').first.inner_text()
    assert 'Full match' in page.locator('.distance').last.inner_text()
    assert page.locator('.tracks .supplied .changed').count()==sum(changes)==79
    assert page.locator('.tracks .other .changed').count()==0
    assert page.locator('.tracks .other i span').count()==160
    page.locator('.tracks .other i span').nth(12).click()
    assert page.locator('#offset').input_value()=='2'
    page.locator('.distance button').first.click()
    assert int(page.locator('#offset').input_value())==1+changes.index(max(changes))
    page.locator('#offset').press('End')
    assert page.locator('#segments button').count()==20
    assert 'Script offset 22 ' in page.locator('#fieldNote').inner_text()
    page.locator('#segments button').first.click()
    assert page.locator('#offset').input_value()=='1'
    page.locator('#segments button').first.press('ArrowRight')
    assert 'Script offset 4 ' in page.locator('#fieldNote').inner_text()
    assert page.locator('#offset').input_value()=='2'
    page.locator('#diagram [data-row="3"]').press('ArrowDown')
    assert page.locator('#segments button').count()==0
    assert 'X-only output key' in page.locator('#segments').inner_text()
    assert page.locator('#rowNumber').inner_text().startswith('04')
    page.locator('#diagram [data-row="4"]').press('ArrowUp')
    assert page.locator('#rowNumber').inner_text().startswith('03')
    assert page.locator('#diagram path.existing').count()==1
    assert page.locator('#diagram path.wire:not(.existing)').count()==3
    page.click('button[data-mode=none]')
    assert page.locator('#diagram .wire').count()==1
    assert page.locator('#bits .bitLine').count()==1
    assert page.locator('.distance').count()==0
    assert page.locator('#count').inner_text().startswith('0 new')
    page.click('button[data-mode=exact]')
    assert page.locator('#count').inner_text().startswith('2 new')
    page.locator('#diagnosis > button').click()
    assert page.locator('#count').inner_text().startswith('3 new')
    page.locator('#diagram [data-row="7"]').click()
    page.locator('#diagnosis > button').click()
    assert page.locator('#rowNumber').inner_text().startswith('06')
    page.click('#only')
    assert page.locator('#records tr').count()==3
    page.click('#edit')
    key=page.locator('#key').input_value()
    scripts=page.locator('#scripts').input_value().splitlines()
    page.fill('#key','wrong')
    page.click('#run')
    page.wait_for_selector('#error:not(:empty)')
    assert not page.locator('#workspace').is_visible()
    page.fill('#key',key)
    page.fill('#scripts','\n'.join([scripts[0],scripts[1],scripts[2],'51',*scripts[3:]]))
    page.click('#run')
    page.wait_for_selector('#workspace')
    assert page.locator('#records tr').count()==8
    assert page.locator('#warning').is_visible()
    page.get_by_role('button',name='Next',exact=True).click()
    assert page.locator('#rowNumber').inner_text().startswith('08')
    with page.expect_download() as download:
        page.click('#download')
    text=Path(download.value.path()).read_text()
    assert key not in text and scripts[0][4:] not in text
    payload=json.loads(text)
    assert payload['summary']['newly_linkable']==3 and payload['summary']['incomplete']
    page.click('#edit')
    changed=scripts[0][:-1]+('0' if scripts[0][-1]!='0' else '1')
    page.fill('#scripts',changed)
    page.click('#run')
    page.wait_for_selector('#workspace')
    assert page.locator('#count').inner_text().startswith('0 new')
    assert page.locator('#count').inner_text().endswith('1 output')
    page.click('#edit')
    page.fill('#scripts','\n'.join([scripts[5],scripts[5],scripts[6]]))
    page.click('#run')
    page.wait_for_selector('#workspace')
    page.locator('#diagram [data-row="3"]').click()
    assert page.locator('#diagram path.existing').count()==2
    assert page.locator('#diagnosis > button').count()==2
    page.get_by_role('button',name='Inspect source #02').click()
    assert page.locator('#rowNumber').inner_text().startswith('02')
    page.click('#edit')
    page.click('#clear')
    assert page.locator('#key').input_value()==''
    assert not page.locator('#segments').text_content()
    page.click('#example')
    page.wait_for_selector('#workspace')
    assert page.locator('#count').inner_text().startswith('3 new')
    for value,expected in [('3','3'),('20','20'),('21','1'),('0','1'),('5junk','1')]:
        page.goto((project/'docs/key-reveal-lab.html').as_uri()+'?byte='+value)
        page.wait_for_selector('#offset')
        assert page.locator('#offset').input_value()==expected
    capture()
    page.close()
    print('Lab OK',width)

if __name__=='__main__':
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),headless=True)
        for width in (1366,390,320):
            lab(browser,width)
            for name in ('demo-report','bitcoin-demo','key-reveal-equivalent'):
                page, verify = visit(browser, project/'docs'/(name+'.html'), width, name)
                page.fill('#search','NO_MATCH_IN_THE_FIXTURE')
                assert page.locator('article:visible').count()==0
                page.fill('#search','')
                assert page.locator('article:visible').count()>0
                verify()
                page.close()
            print('Reports OK',width)
        browser.close()

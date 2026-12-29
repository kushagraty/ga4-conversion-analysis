import os,csv
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROME_PATH'))
 p=b.new_page(viewport={'width':1260,'height':900},device_scale_factor=1.25)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto((root/'Dashboard.html').as_uri())
 assert '354,857' in p.inner_text('body'),errors
 for i,name in enumerate(('overview','segments','mix','audit','test')):
  p.locator('nav button').nth(i).click()
  p.screenshot(path=root/'docs'/(name+'.png'),full_page=True)
  with p.expect_download() as dl:p.click('#export')
  assert dl.value.path().stat().st_size>0
  if i==4:
   assert '$3,775.21' in p.inner_text('body')
   p.select_option('#lift','2')
   assert '$7,550.42' in p.inner_text('body')
 p.click('#reset')
 for r in csv.DictReader(open(root/'outputs/funnel.csv')):
  p.evaluate("""r=>{t=0;for(let f of fields)$(f).value=r[f];draw()}""",r)
  assert p.locator('.card b').first.inner_text()==format(int(r['sessions']),',')
  for i in [0,1,3,4]:
   p.evaluate('t='+str(i)+';draw()')
   content=p.inner_text('#view')
   assert 'NaN' not in content and 'Infinity' not in content
 p.click('#reset');p.set_viewport_size({'width':390,'height':850})
 for i in range(5):
  p.evaluate('t='+str(i)+';draw()')
  assert p.evaluate('document.documentElement.scrollWidth')<=390,i
 assert not errors,errors
 print('Dashboard passed. All segments, 5 tabs, downloads, scenario control, reset, 390px layout.')
 b.close()

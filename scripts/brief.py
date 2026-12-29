from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from pathlib import Path
import csv
base=Path(__file__).resolve().parents[1]
def rows(name):return list(csv.DictReader(open(base/'outputs'/(name+'.csv'))))
c=Canvas(str(base/'docs/Brief.pdf'),pagesize=(600,820),invariant=1)
c.setTitle('Google Merchandise Store | Conversion and tracking')
c.setAuthor('Kushagra Tyagi')
ink='#102E39';teal='#08786F';muted='#48616C';bg='#EDF5F3';white='#FFFFFF';accent='#AB431D'
def box(x,y,w,h,col):
 c.setFillColor(HexColor(col));c.rect(x,820-y-h,w,h,fill=1,stroke=0)
def label(x,y,t,z=11,b=False,col=ink,right=False):
 c.setFillColor(HexColor(col));c.setFont('Helvetica-Bold' if b else 'Helvetica',z)
 (c.drawRightString if right else c.drawString)(x,820-y,t)
def para(y,t,w=515,x=42,z=11):
 for l in simpleSplit(t,'Helvetica',z,w):
  label(x,y,l,z);y+=15
 return y
def page(i,title,sub):
 box(0,0,600,115,ink)
 label(42,30,'GOOGLE MERCHANDISE STORE    /    GA4 SAMPLE     +     NOV 2020 TO JAN 2021',9,True,'#B9EDB2')
 label(42,69,title,24,True,white);label(42,94,sub,11,False,white)
 box(42,767,516,1,teal);label(42,786,'Kushagra Tyagi    /    Conversion and tracking analysis',9,True)
 label(558,786,'0'+str(i)+'    /    02',9,True,teal,True)
 label(42,802,'Source  |  Google Analytics obfuscated e-commerce sample via gizdevans. Methods and limitations in README.md.',8,False,muted)
def h(y,t):label(42,y,t,15,True,teal)
def table(y,values,xs):
 for i,line in enumerate(values):
  box(42,y,516,27,ink if i==0 else bg if i%2 else '#F7F9FA')
  for j,v in enumerate(line):label(xs[j],y+18,v,10,i==0,white if i==0 else ink,j>0)
  y+=27
page(1,'Where did conversion fall?','Review the product-to-cart step first. Checkout completion improved in January.')
h(148,'Five steps in the same session')
co=rows('cohort')
nums=[sum(int(r[k]) for r in co) for k in ['sessions','viewed','carted','checkouts','buyers']]
data=[['Recorded step','Sessions','Reach','Step loss']]
for i,name in enumerate(['Session start','Product view','Add to cart','Begin checkout','Purchase']):
 data.append([name,f'{nums[i]:,}',f'{nums[i]/nums[0]:.2%}',f'{1-nums[i]/nums[i-1]:.2%}' if i else '-'])
table(164,data,[54,337,443,543])
para(348,'The biggest proportional loss came after a product view. Of 75,264 sessions that reached this step, 60,372 had no subsequent cart addition. A missing step can reflect shopping behaviour or a gap in measurement.')
h(417,'December to January')
table(432,[['Start month','View to cart','Cart to checkout','Checkout to order','Full path']]+[[k]+[f'{int(r[a])/int(r[b]):.2%}' for a,b in [('carted','viewed'),('checkouts','carted'),('buyers','checkouts'),('buyers','sessions')]] for k,r in zip(['November','December','January'],co)],[54,239,351,470,543])
para(564,'The share of product viewers adding to cart fell by 10.73 percentage points. Checkout completion rose by 2.24 points. Compare item availability, promotions and cart event coverage before attributing the decline to checkout design.')
h(639,'Could device mix explain the change?')
para(661,'Holding device shares at November levels gives a January conversion rate of 0.702935%, almost identical to the observed 0.702920%. The device mix contribution versus November was about -0.000015 percentage points. Other factors, including seasonality, remain possible.')
box(42,709,516,44,bg)
para(726,'Referral visitors completed the path in 0.97% of sessions versus 0.59% for paid. These groups use first-user medium. Compare campaign costs and audience intent before changing spend.',493,53,10)
c.showPage()
page(2,'What can we trust?','Use the complete path to study friction and all recorded purchases to check coverage.')
h(148,'Two definitions of a purchase session')
para(171,'Among 354,857 started sessions, 4,745 contained a purchase (1.34%). Only 2,802 followed all five steps (0.79%). The other 1,943 may include returning carts, skipped steps or incomplete tracking. Review those paths before treating every missing event as abandonment.')
table(226,[['Tracking check','Count','Unit'],['Purchase events without a matched session start','113','events'],['Missing or masked transaction ID in started sessions','886','events'],['Repeat ID after the first occurrence in started sessions','332','events'],['No checkout at or before purchase in started sessions','3','events'],['Complete paths with at least one timestamp tie','524','sessions']],[54,443,542])
para(408,'Flags can overlap. Masked identifiers may collide. Reconcile IDs with order records and inspect event batching before changing tags. A tie permits the funnel sequence but cannot prove it.')
h(462,'Checkout opportunity at constant traffic')
para(484,'The 2,778 priced orders totalled $196,949, averaging $70.90. Each extra checkout completion is assumed to generate one order at the unrounded average. The scenarios cover all 92 days.')
table(519,[['Absolute lift','Extra orders expected','Modelled gross revenue']]+[[r['pp']+' pp','%.3f'%float(r['extra_orders']),'$'+format(float(r['extra_usd']),',.2f')] for r in rows('scenarios')],[54,330,543])
h(682,'Proposed experiment')
para(705,'Randomise eligible shoppers equally between the current and shorter checkout. Measure purchase within 24 hours of assignment. Protect average order value and monitor payment errors. Validate tracking and size the test with live data first. No uplift has been measured.')
c.save()

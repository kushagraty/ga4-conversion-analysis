"""Build a portable Power BI project with embedded source, M, TMSL and PBIR."""
from pathlib import Path
import json,base64,uuid,hashlib
base=Path(__file__).resolve().parents[1]
p=base/'powerbi'; m=p/'Conversion.SemanticModel'; r=p/'Conversion.Report'; d=r/'definition'
def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
url='https://developer.microsoft.com/json-schemas/fabric/'
def schema(path):return url+'item/report/definition/'+path+'/schema.json'
write(p/'Conversion.pbip',{'$schema':url+'pbip/pbipProperties/1.0.0/schema.json','version':'1.0','artifacts':[{'report':{'path':r.name}}],'settings':{'enableAutoRecovery':True}})
write(m/'definition.pbism',{'$schema':url+'item/semanticModel/definitionProperties/1.0.0/schema.json','version':'1.0','settings':{}})
write(r/'definition.pbir',{'$schema':url+'item/report/definitionProperties/2.0.0/schema.json','version':'4.0','datasetReference':{'byPath':{'path':'../'+m.name}}})
write(d/'version.json',{'$schema':schema('versionMetadata/1.0.0'),'version':'2.0.0'})
write(d/'report.json',{'$schema':schema('report/2.1.0'),'themeCollection':{'baseTheme':{'name':'CY24SU10','reportVersionAtImport':'5.59','type':'SharedResources'}}})
raw=base64.b64encode((base/'outputs/funnel.csv').read_bytes()).decode()
cols='cohort device channel sessions viewed carted checkouts buyers any_purchase purchase_events missing_ids repeated_ids no_checkout priced_orders priced_usd'.split()
types={k:'string' if k in cols[:3]+['Stage'] else 'double' if k in ['priced_usd','Points'] else 'int64' for k in cols+['Stage','Points']}
mtypes={'string':'type text','double':'type number','int64':'Int64.Type'}
source='''let
    Input = Csv.Document(Binary.FromText("'''+raw+'''",BinaryEncoding.Base64),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Input,[PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers,{'''+','.join('{"'+k+'",'+mtypes[types[k]]+'}' for k in cols)+'''}, "en-US")
in
    Typed'''
queries={'Journey':source,'Steps':'#table(type table [Stage = text],{{"1 Session start"},{"2 Product view"},{"3 Add to cart"},{"4 Checkout"},{"5 Purchase"}})','Lift':'#table(type table [Points = number],{{0.5},{1},{2},{5}})'}
fmt='#,0'; share='0.00%'; usd='"$"#,0.00'
measures=[]
def add(name,expr,form=fmt):
    measures.append(dict(name=name,expression=expr,formatString=form))
for title,k in zip(['Started sessions','Product views','Cart sessions','Checkout sessions','Completed paths','Purchase sessions','Purchase hits','Masked IDs','Repeated IDs','No prior checkout','Priced orders','Priced revenue'],cols[3:]):
    add(title,'SUM(Journey['+k+'])',usd if k=='priced_usd' else fmt)
add('Funnel CVR','DIVIDE([Completed paths],[Started sessions])',share)
add('Any purchase CVR','DIVIDE([Purchase sessions],[Started sessions])',share)
add('Completion rate','DIVIDE([Completed paths],[Checkout sessions])',share)
add('Cart to checkout','DIVIDE([Checkout sessions],[Cart sessions])',share)
add('Product to cart','DIVIDE([Cart sessions],[Product views])',share)
add('Stage sessions','SWITCH(SELECTEDVALUE(Steps[Stage]),"1 Session start",[Started sessions],"2 Product view",[Product views],"3 Add to cart",[Cart sessions],"4 Checkout",[Checkout sessions],"5 Purchase",[Completed paths])')
add('Share of starts','DIVIDE([Stage sessions],[Started sessions])',share)
add('Step loss','VAR previousCount = SWITCH(SELECTEDVALUE(Steps[Stage]),"2 Product view",[Started sessions],"3 Add to cart",[Product views],"4 Checkout",[Cart sessions],"5 Purchase",[Checkout sessions]) RETURN DIVIDE(previousCount-[Stage sessions],previousCount)',share)
add('Outside path','[Purchase sessions]-[Completed paths]')
add('Order value','DIVIDE([Priced revenue],[Priced orders])',usd)
add('Lift pp','SELECTEDVALUE(Lift[Points],1)','0.0')
add('Additional orders','MIN([Checkout sessions]-[Completed paths],[Checkout sessions]*[Lift pp]/100)','#,#0.0')
add('Revenue scenario','[Additional orders]*[Order value]',usd)
add('November CVR','CALCULATE([Funnel CVR], Journey[cohort]="202011")',share)
add('November mix CVR','VAR devices0 = CALCULATETABLE(VALUES(Journey[device]),Journey[cohort]="202011") VAR denominator0 = CALCULATE([Started sessions],Journey[cohort]="202011") RETURN IF(COUNTROWS(FILTER(devices0,ISBLANK([Funnel CVR])))=0,DIVIDE(SUMX(devices0,CALCULATE([Started sessions],Journey[cohort]="202011")*[Funnel CVR]),denominator0))',share)
add('Within effect pp','IF(NOT ISBLANK([November mix CVR]),100*([November mix CVR]-[November CVR]))','0.000000')
add('Mix effect pp','IF(NOT ISBLANK([November mix CVR]),100*([Funnel CVR]-[November mix CVR]))','0.000000')
model=dict(culture='en-US',sourceQueryCulture='en-US',defaultPowerBIDataSourceVersion='powerBI_V3',tables=[])
for t,fields in {'Journey':cols,'Steps':['Stage'],'Lift':['Points']}.items():
    tb=dict(name=t,columns=[dict(name=k,sourceColumn=k,dataType=types[k],summarizeBy='none',isHidden=k in cols[3:]) for k in fields],partitions=[dict(name=t,mode='import',source=dict(type='m',expression=queries[t].splitlines()))])
    if t=='Journey':tb['measures']=measures
    model['tables'].append(tb)
write(m/'model.bim',dict(name='Conversion',compatibilityLevel=1601,model=model))
(p/'Measures.dax').write_text('\n\n'.join(x['name']+' =\n'+x['expression'] for x in measures)+'\n')
(p/'PowerQuery.txt').write_text('\n\n'.join(t+'\n'+v for t,v in queries.items()))
def uid(s):return hashlib.sha1(s.encode()).hexdigest()[:20]
pages=[]
def page(title):
    global folder,idx
    name=uid(title);pages.append(name);idx=0;folder=d/'pages'/name
    write(folder/'page.json',{'$schema':schema('page/2.0.0'),'name':name,'displayName':title,'height':720,'width':1280,'displayOption':'FitToPage'})
def field(s):
    t,c=s.split('.') if '.' in s else ('Journey',s)
    if '.' not in s:assert c in {x['name'] for x in measures}
    return {'Column' if t!='Journey' else 'Measure':{'Expression':{'SourceRef':{'Entity':t}},'Property':c}}
def vis(kind,title,x,y,w,h,roles,sort=None):
    global idx
    idx+=1;name=uid(str(folder.name)+str(idx))
    def proj(s):return {'field':field(s),'queryRef':s if '.' in s else 'Journey.'+s,'nativeQueryRef':s.split('.')[-1]}
    query={'queryState':{k:{'projections':[proj(s) for s in cols]} for k,cols in roles.items()}}
    if sort:query['sortDefinition']={'sort':[{'field':field(sort),'direction':'Ascending' if '.' in sort else 'Descending'}]}
    def lit(s):return {'expr':{'Literal':{'Value':s}}}
    v=dict(visualType=kind,query=query,visualContainerObjects={'title':[{'properties':{'show':lit('true'),'text':lit("'"+title+"'")}}]})
    write(folder/'visuals'/name/'visual.json',{'$schema':schema('visualContainer/2.1.0'),'name':name,'position':dict(x=x,y=y,width=w,height=h,z=idx*1000,tabOrder=idx*1000),'visual':v})
def cards(cols):
    for i,c in enumerate(cols):vis('card',c,12+i*316,120,306,116,{'Values':[c]})
def table(title,y,cols,sort):vis('tableEx',title,12,y,1256,708-y,{'Values':cols},sort)
def filters(lift=False):
    for i,(title,k) in enumerate([('Month | YYYYMM','Journey.cohort'),('Device','Journey.device'),('First-user medium group','Journey.channel')]+([('Lift in pp | default 1','Lift.Points')] if lift else [])):
        w=316 if lift else 420
        vis('slicer',title,12+i*w,8,w-10,106,{'Values':[k]})
page('01  Shopping funnel');filters();cards(['Started sessions','Completed paths','Funnel CVR','Completion rate'])
vis('clusteredBarChart','Sessions reaching each step',12,252,620,448,{'Category':['Steps.Stage'],'Y':['Stage sessions']},'Steps.Stage')
vis('tableEx','Funnel reach and share of starts',648,252,620,448,{'Values':['Steps.Stage','Stage sessions','Share of starts','Step loss']},'Steps.Stage')
page('02  Devices and acquisition');filters();cards(['Product views','Cart sessions','Product to cart','Cart to checkout'])
table('First-user acquisition groups | not session attribution',250,['Journey.device','Journey.channel','Started sessions','Product views','Cart sessions','Checkout sessions','Completed paths','Funnel CVR','Completion rate'],'Started sessions')
page('03  Device mix')
vis('clusteredColumnChart','Observed conversion vs fixed November device weights',12,10,1250,394,{'Category':['Journey.cohort'],'Y':['Funnel CVR','November mix CVR']},'Journey.cohort')
table('Changes from November in percentage points',414,['Journey.cohort','Started sessions','Funnel CVR','November CVR','November mix CVR','Within effect pp','Mix effect pp'],'Journey.cohort')
page('04  Tracking audit');filters();cards(['Purchase hits','Masked IDs','Repeated IDs','No prior checkout'])
table('Events within sessions with recorded starts | flags can overlap',250,['Journey.cohort','Journey.device','Purchase sessions','Outside path','Any purchase CVR','Funnel CVR','Priced orders','Priced revenue'],'Journey.cohort')
page('05  Checkout scenarios');filters(True);cards(['Completion rate','Order value','Additional orders','Revenue scenario'])
table('Hypothetical only | one order per incremental completion at selected cohort AOV',250,['Lift.Points','Checkout sessions','Completed paths','Additional orders','Order value','Revenue scenario'],'Lift.Points')
write(d/'pages/pages.json',{'$schema':schema('pagesMetadata/1.0.0'),'pageOrder':pages,'activePageName':pages[0]})

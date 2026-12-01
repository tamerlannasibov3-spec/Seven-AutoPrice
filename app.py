import streamlit as st
import pandas as pd
import re, sqlite3
from io import BytesIO
from pathlib import Path

st.set_page_config(page_title="Seven AutoPrice", page_icon="💰", layout="wide")
st.title("💰 Seven AutoPrice")
st.caption("Məhsul idarəetməsi və rəqib qiymətlərinə əsaslanan təklif hesablaması")
DB = Path("seven_autoprice.db")
COLS = ["Məhsul", "Hazırkı qiymət (AZN)", "Minimum (AZN)", "Rəqib (AZN)", "Təklif (AZN)"]

def connect():
    return sqlite3.connect(DB)
def init_db():
    with connect() as c:
        c.execute('CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name TEXT UNIQUE, current REAL, minimum REAL, competitor REAL)')
def load_products():
    with connect() as c:
        rows=c.execute('SELECT name,current,minimum,competitor FROM products ORDER BY name').fetchall()
    return [{"Məhsul":n,"Hazırkı qiymət (AZN)":cur,"Minimum (AZN)":mi,"Rəqib (AZN)":co,"Təklif (AZN)":suggest(co,mi)} for n,cur,mi,co in rows]
def save_all(df):
    with connect() as c:
        c.execute('DELETE FROM products')
        for _,r in df.iterrows():
            c.execute('INSERT OR REPLACE INTO products(name,current,minimum,competitor) VALUES(?,?,?,?)',(str(r['Məhsul']).strip(),float(r['Hazırkı qiymət (AZN)']),float(r['Minimum (AZN)']),float(r['Rəqib (AZN)'])))
def suggest(competitor,minimum):
    return max(round(float(competitor)-0.01,2),round(float(minimum),2))
def norm(s):
    s=str(s).strip().lower()
    for a,b in [("ə","e"),("ı","i"),("ö","o"),("ü","u"),("ş","s"),("ç","c"),("ğ","g")]: s=s.replace(a,b)
    return re.sub(r'[^a-z0-9]+','',s)
def read_file(file):
    raw=file.getvalue()
    if file.name.lower().endswith('.xlsx'):
        return pd.read_excel(BytesIO(raw))
    for enc in ['utf-8-sig','utf-8','cp1254','latin1']:
        for sep in [None,';',',','\t']:
            try:
                d=pd.read_csv(BytesIO(raw),encoding=enc,sep=sep,engine='python' if sep is None else 'c')
                if len(d.columns)>1: return d
            except Exception: pass
    raise ValueError('CSV faylı oxunmadı.')
def match_col(cols,aliases):
    n={norm(c):c for c in cols}
    return next((n[k] for k in aliases if k in n),None)
def clean_product_import(df):
    n={norm(c):c for c in df.columns}
    aliases={
      'Məhsul':['mehsul','product','productname','ad','mal'],
      'Hazırkı qiymət (AZN)':['hazirkqiymetazn','hazirkqiymet','hazirkiqiymetazn','hazirkiqiymet','currentpriceazn','currentprice','price','satisqiymeti','qiymet'],
      'Minimum (AZN)':['minimumazn','minimum','minpriceazn','minprice','minimumicaze','minqiymet'],
      'Rəqib (AZN)':['reqibazn','reqib','competitorazn','competitorprice','competitor','reqibqiymeti']}
    chosen={k:next((n[a] for a in v if a in n),None) for k,v in aliases.items()}
    if any(v is None for v in chosen.values()):
        if len(df.columns)>=4: chosen=dict(zip(aliases.keys(),df.columns[:4]))
        else: raise ValueError('4 sütun tələb olunur: Məhsul, Hazırkı qiymət, Minimum, Rəqib.')
    x=df[[chosen[k] for k in aliases]].copy(); x.columns=list(aliases.keys())
    x['Məhsul']=x['Məhsul'].astype(str).str.strip()
    for c in COLS[1:4]: x[c]=pd.to_numeric(x[c].astype(str).str.replace(',','.',regex=False),errors='coerce')
    x=x.dropna(subset=COLS[:4]); x=x[x['Məhsul']!='']
    x['Təklif (AZN)']=x.apply(lambda r:suggest(r['Rəqib (AZN)'],r['Minimum (AZN)']),axis=1)
    return x
init_db()
if 'products' not in st.session_state: st.session_state.products=load_products()

with st.expander('📥 Məhsulları CSV / Excel ilə toplu əlavə et',expanded=False):
    sample=pd.DataFrame([{'Məhsul':'Kabel','Hazırkı qiymət (AZN)':10,'Minimum (AZN)':5,'Rəqib (AZN)':9.5},{'Məhsul':'Adapter','Hazırkı qiymət (AZN)':20,'Minimum (AZN)':15,'Rəqib (AZN)':18}])
    st.download_button('Nümunə faylı yüklə',sample.to_csv(index=False).encode('utf-8-sig'),'seven_template.csv','text/csv')
    up=st.file_uploader('Məhsul faylı',type=['csv','xlsx'],key='product_upload')
    if up:
        try:
            imp=clean_product_import(read_file(up)); st.dataframe(imp,use_container_width=True)
            if st.button('Məhsulları əlavə et',key='bulk_add'):
                existing={norm(p['Məhsul']) for p in st.session_state.products}; added=0
                for r in imp.to_dict('records'):
                    if norm(r['Məhsul']) not in existing: st.session_state.products.append(r); existing.add(norm(r['Məhsul'])); added+=1
                save_all(pd.DataFrame(st.session_state.products)); st.success(f'{added} yeni məhsul əlavə edildi (təkrar adlar buraxıldı).'); st.rerun()
        except Exception as e: st.error(str(e))

with st.expander('➕ Əl ilə məhsul əlavə et',expanded=False):
    with st.form('manual_add'):
        name=st.text_input('Məhsulun adı'); current=st.number_input('Hazırkı satış qiyməti (AZN)',min_value=0.0,value=10.0,step=0.01); minimum=st.number_input('Minimum (AZN)',min_value=0.0,value=5.0,step=0.01); competitor=st.number_input('Rəqib (AZN)',min_value=0.0,value=10.0,step=0.01); ok=st.form_submit_button('Əlavə et')
    if ok:
        if not name.strip(): st.warning('Məhsul adını daxil edin.')
        elif any(norm(p['Məhsul'])==norm(name) for p in st.session_state.products): st.warning('Bu adda məhsul artıq mövcuddur.')
        else:
            st.session_state.products.append({'Məhsul':name.strip(),'Hazırkı qiymət (AZN)':round(current,2),'Minimum (AZN)':round(minimum,2),'Rəqib (AZN)':round(competitor,2),'Təklif (AZN)':suggest(competitor,minimum)}); save_all(pd.DataFrame(st.session_state.products)); st.success('Əlavə edildi.'); st.rerun()

with st.expander('🔄 Rəqib qiymətlərini fayldan yenilə',expanded=False):
    tpl=pd.DataFrame([{'Məhsul':'Kabel','Rəqib (AZN)':8},{'Məhsul':'Adapter','Rəqib (AZN)':17}]); st.download_button('Qiymət yeniləmə nümunəsi',tpl.to_csv(index=False).encode('utf-8-sig'),'seven_price_update.csv','text/csv')
    pf=st.file_uploader('Qiymət faylı (Məhsul və Rəqib)',type=['csv','xlsx'],key='price_file')
    if pf:
        try:
            d=read_file(pf); pc=match_col(d.columns,['mehsul','product','productname','ad','mal']); cc=match_col(d.columns,['reqibazn','reqib','competitorazn','competitorprice','competitor','reqibqiymeti','yenireqibqiymeti'])
            if pc is None or cc is None: pc,cc=d.columns[:2]
            u=d[[pc,cc]].copy(); u.columns=['Məhsul','Rəqib (AZN)']; u['Məhsul']=u['Məhsul'].astype(str).str.strip(); u['Rəqib (AZN)']=pd.to_numeric(u['Rəqib (AZN)'].astype(str).str.replace(',','.',regex=False),errors='coerce'); u=u.dropna()
            st.dataframe(u,use_container_width=True)
            if st.button('Uyğun məhsulların rəqib qiymətini yenilə'):
                lookup={norm(r['Məhsul']):float(r['Rəqib (AZN)']) for _,r in u.iterrows()}; changed=0
                for p in st.session_state.products:
                    k=norm(p['Məhsul'])
                    if k in lookup: p['Rəqib (AZN)']=round(lookup[k],2); p['Təklif (AZN)']=suggest(lookup[k],p['Minimum (AZN)']); changed+=1
                save_all(pd.DataFrame(st.session_state.products)); st.success(f'{changed} məhsul yeniləndi.'); st.rerun()
        except Exception as e: st.error(f'Fayl xətası: {e}')

st.divider(); st.header('🔎 Məhsullar')
search=st.text_input('Məhsul axtar',placeholder='Ad yaz...')
if st.session_state.products:
    df=pd.DataFrame(st.session_state.products)
    if search: df=df[df['Məhsul'].astype(str).str.contains(search,case=False,na=False)]
    st.caption(f'{len(df)} məhsul göstərilir / ümumi {len(st.session_state.products)}')
    st.dataframe(df,use_container_width=True,hide_index=True)
    st.divider(); st.subheader('✏️ Redaktə et / sil')
    edit=pd.DataFrame(st.session_state.products)[COLS[:4]].copy(); edit['Sil']=False
    edited=st.data_editor(edit,use_container_width=True,num_rows='dynamic',column_config={'Məhsul':st.column_config.TextColumn(required=True),'Hazırkı qiymət (AZN)':st.column_config.NumberColumn(min_value=0,format='%.2f'),'Minimum (AZN)':st.column_config.NumberColumn(min_value=0,format='%.2f'),'Rəqib (AZN)':st.column_config.NumberColumn(min_value=0,format='%.2f'),'Sil':st.column_config.CheckboxColumn()},key='editor')
    if st.button('Redaktələri yadda saxla / işarələnənləri sil'):
        edited=edited[~edited['Sil']].drop(columns=['Sil']).dropna(subset=['Məhsul']); edited['Məhsul']=edited['Məhsul'].astype(str).str.strip(); edited=edited[edited['Məhsul']!='']; edited['Təklif (AZN)']=edited.apply(lambda r:suggest(r['Rəqib (AZN)'],r['Minimum (AZN)']),axis=1); st.session_state.products=edited.to_dict('records'); save_all(edited); st.success('Yadda saxlandı.'); st.rerun()
    final=pd.DataFrame(st.session_state.products)
    st.download_button('Bütün məhsulları CSV yüklə',final.to_csv(index=False).encode('utf-8-sig'),'seven_products.csv','text/csv')
    if st.button('Bütün siyahını sil',type='secondary'):
        st.session_state.products=[]; save_all(pd.DataFrame(columns=COLS)); st.rerun()
else: st.info('Məhsul siyahısı boşdur.')
st.caption('Rəqib qiymətləri canlı Birmarketdən alınmır. Qiymət təklifləri hesablanır, platformada avtomatik dəyişiklik edilmir.')
